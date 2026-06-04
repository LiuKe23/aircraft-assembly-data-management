from __future__ import annotations

import re
from typing import Any, Callable

import mysql.connector

from app.services.legacy.data_access import minio_client, mysql_config, mysql_rows, run_cypher


def _safe_id(value: Any, fallback: str) -> str:
    text = str(value or "").strip()
    if not text:
        return fallback
    text = re.sub(r"[^0-9A-Za-z_\-.]+", "-", text)
    return text.strip("-") or fallback


def _run_write_operation(operation_name: str, fn: Callable[[], dict]) -> dict:
    try:
        return fn()
    except Exception as exc:
        return {
            "executed": False,
            "operation": operation_name,
            "error": str(exc),
            "message": f"{operation_name}执行失败：{exc}",
        }


def sync_mysql_once(confirm: bool = False) -> dict:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改图谱，需要确认后执行。"}

    def _operation() -> dict:
        from app.services.legacy.data_access import run_cypher

        events = mysql_rows(
            """
            SELECT event_id, entity_type, entity_id, operation, payload_json, created_at
            FROM sync_outbox
            WHERE synced_at IS NULL
            ORDER BY event_id
            LIMIT 250
            """
        )
        synced = 0
        for event in events:
            if event["entity_type"] == "Equipment":
                run_cypher(
                    """
                    MATCH (e:DemoEntity:Equipment {node_id:$node_id})
                    SET e.status=$status,
                        e.updated_at=toString(datetime()),
                        e.mysql_sync_version=coalesce(e.mysql_sync_version,0)+1
                    """,
                    node_id=event["entity_id"],
                    status=_payload_value(event.get("payload_json"), "status", "UNKNOWN"),
                )
                synced += 1
            elif event["entity_type"] == "Task":
                payload = _parse_payload(event.get("payload_json"))
                if event["operation"] == "DELETE":
                    run_cypher(
                        """
                        MATCH (t:DemoEntity:Task {node_id:$node_id})
                        DETACH DELETE t
                        """,
                        node_id=event["entity_id"],
                    )
                else:
                    run_cypher(
                        """
                        MERGE (t:DemoEntity:Task {node_id:$node_id})
                        SET t.label=coalesce($label,t.label),
                            t.progress=coalesce($progress,t.progress),
                            t.status=coalesce($status,t.status),
                            t.updated_at=toString(datetime()),
                            t.ontology_version_id='DMO-V1',
                            t.mysql_sync_version=coalesce(t.mysql_sync_version,0)+1
                        """,
                        node_id=event["entity_id"],
                        label=payload.get("taskCode") or event["entity_id"],
                        progress=payload.get("progress"),
                        status=payload.get("status"),
                    )
                synced += 1

        if events:
            conn = mysql.connector.connect(**mysql_config())
            try:
                cursor = conn.cursor()
                cursor.executemany(
                    "UPDATE sync_outbox SET synced_at=NOW(), sync_status='SYNCED' WHERE event_id=%s",
                    [(event["event_id"],) for event in events],
                )
                conn.commit()
            finally:
                conn.close()

        return {"executed": True, "message": f"已同步 {synced} 条 MySQL outbox 事件。", "synced": synced, "events": events}

    return _run_write_operation("同步一次 MySQL 事件", _operation)


def update_task_equipment_status_demo(confirm: bool = False) -> dict:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改 MySQL 任务进度和设备状态，需要确认后执行。"}

    def _operation() -> dict:
        conn = mysql.connector.connect(**mysql_config())
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT taskID, progress, status
                FROM tasks
                WHERE taskType='Task'
                ORDER BY taskID
                LIMIT 1
                """
            )
            task = cursor.fetchone()
            if not task:
                raise RuntimeError("没有可更新的任务，请先生成实例图。")

            old_progress = int(task.get("progress") or 0)
            new_progress = 0 if old_progress >= 100 else min(old_progress + 25, 100)
            new_task_status = "DONE" if new_progress >= 100 else "RUNNING"
            cursor.execute(
                """
                UPDATE tasks
                SET progress=%s, status=%s, updated_at=NOW()
                WHERE taskID=%s AND taskType='Task'
                """,
                (new_progress, new_task_status, task["taskID"]),
            )

            cursor.execute(
                """
                SELECT equipment_id, status
                FROM equipment_catalog
                ORDER BY equipment_id
                LIMIT 1
                """
            )
            equipment = cursor.fetchone()
            if not equipment:
                raise RuntimeError("没有可更新的设备。")
            next_equipment_status = "BUSY" if equipment.get("status") != "BUSY" else "IDLE"
            cursor.execute(
                """
                UPDATE equipment_catalog
                SET status=%s, updated_at=NOW()
                WHERE equipment_id=%s
                """,
                (next_equipment_status, equipment["equipment_id"]),
            )
            conn.commit()
        finally:
            conn.close()

        sync_result = sync_mysql_once(confirm=True)
        return {
            "executed": True,
            "message": (
                f"已更新 MySQL：任务 {task['taskID']} 进度 {old_progress}->{new_progress}，"
                f"设备 {equipment['equipment_id']} 状态 {equipment.get('status')}->{next_equipment_status}；"
                f"并同步 {sync_result.get('synced', 0)} 条事件到 Neo4j。"
            ),
            "task_id": task["taskID"],
            "progress_before": old_progress,
            "progress_after": new_progress,
            "task_status": new_task_status,
            "equipment_id": equipment["equipment_id"],
            "equipment_status_before": equipment.get("status"),
            "equipment_status_after": next_equipment_status,
            "sync": sync_result,
        }

    return _run_write_operation("演示同步任务进度和设备状态", _operation)


def _parse_payload(raw: Any) -> dict:
    if not raw:
        return {}
    import json

    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(str(raw))
    except Exception:
        return {}


def _payload_value(raw: Any, key: str, fallback: Any = None) -> Any:
    return _parse_payload(raw).get(key, fallback)


def regenerate_graph(confirm: bool = False) -> dict:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改图谱，需要确认后执行。"}
    return _run_write_operation("生成实例图", _import_business_graph_to_neo4j)


def _ensure_generation_schema() -> None:
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
              product_id VARCHAR(64) PRIMARY KEY,
              product_batch VARCHAR(64) NOT NULL,
              product_label VARCHAR(128) NOT NULL,
              fixture_id VARCHAR(64) NULL,
              material_profile VARCHAR(255) NULL,
              generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS task_domains (
              domain_id VARCHAR(64) PRIMARY KEY,
              domain_code VARCHAR(64) NOT NULL,
              domain_name VARCHAR(128) NOT NULL,
              product_id VARCHAR(64) NOT NULL,
              task_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              source_id INT NOT NULL,
              hole_count INT NOT NULL,
              generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              KEY idx_task_domains_product (product_id),
              KEY idx_task_domains_task (task_id),
              KEY idx_task_domains_process (process_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hole_features (
              hole_id VARCHAR(96) PRIMARY KEY,
              source_hole_id INT NOT NULL,
              domain_id VARCHAR(64) NOT NULL,
              diameter_mm DECIMAL(10,3) NOT NULL,
              x DECIMAL(12,3) NOT NULL,
              y DECIMAL(12,3) NOT NULL,
              z DECIMAL(12,3) NOT NULL,
              generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              KEY idx_hole_features_domain (domain_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS process_pram (
              param_id VARCHAR(64) PRIMARY KEY,
              domain_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              drill_mode VARCHAR(64) NULL,
              diameter_mm DECIMAL(10,3) NULL,
              spindle_speed VARCHAR(32) NULL,
              feed_speed VARCHAR(32) NULL,
              foot_pressure VARCHAR(32) NULL,
              fasten_type VARCHAR(64) NULL,
              rivet_thickness VARCHAR(32) NULL,
              oil_injection VARCHAR(32) NULL,
              source_task_id INT NOT NULL,
              generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              KEY idx_process_pram_domain (domain_id),
              KEY idx_process_pram_process (process_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS resource_bindings (
              binding_id VARCHAR(64) PRIMARY KEY,
              domain_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              equipment_id VARCHAR(64) NOT NULL,
              binding_reason VARCHAR(255) NOT NULL,
              KEY idx_resource_domain (domain_id),
              KEY idx_resource_equipment (equipment_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS object_semantic_bindings (
              binding_id VARCHAR(64) PRIMARY KEY,
              owner_id VARCHAR(96) NOT NULL,
              relation_name VARCHAR(64) NOT NULL,
              object_id VARCHAR(64) NOT NULL,
              semantic_class VARCHAR(64) NOT NULL,
                description VARCHAR(255) NULL,
              KEY idx_object_owner (owner_id),
              KEY idx_object_semantic (semantic_class)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        conn.commit()
    finally:
        conn.close()


def ensure_runtime_schema() -> None:
    """Migrate demo-owned tables without touching source databases."""
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("DROP TABLE IF EXISTS data_integration_demo.product_task_process_equipment")
        cursor.execute("SHOW COLUMNS FROM data_integration_demo.products")
        product_columns = {row["Field"] for row in cursor.fetchall()}
        for column in ["source_schema", "source_table"]:
            if column in product_columns:
                cursor.execute(f"ALTER TABLE data_integration_demo.products DROP COLUMN {column}")
        if "material_profile" not in product_columns:
            cursor.execute("ALTER TABLE data_integration_demo.products ADD COLUMN material_profile VARCHAR(255) NULL AFTER fixture_id")

        cursor.execute("SHOW COLUMNS FROM data_integration_demo.task_domains")
        domain_columns = {row["Field"] for row in cursor.fetchall()}
        obsolete_domain_columns = [
            "drill_mode",
            "diameter_mm",
            "spindle_speed",
            "feed_speed",
            "foot_pressure",
            "fasten_type",
            "material_profile",
            "process_doc_object_id",
        ]
        for column in obsolete_domain_columns:
            if column in domain_columns:
                cursor.execute(f"ALTER TABLE data_integration_demo.task_domains DROP COLUMN {column}")
        conn.commit()
    finally:
        conn.close()


def _ensure_minio_process_doc_catalog(cursor) -> None:
    docs = [
        ("OBJ-PROCESS-DOC-PARAMS", "aero-docs", "process/process_params.xml"),
        ("OBJ-PROCESS-DOC-TASK", "aero-docs", "process/task.xml"),
        ("OBJ-PROCESS-DOC-MACHINING", "aero-docs", "process/加工数据文件.xml"),
        ("OBJ-PROCESS-DOC-TECH", "aero-docs", "process/工艺参数文件.xml"),
        ("OBJ-PROCESS-DOC-MAPPING", "aero-docs", "process/工艺映射文件.xml"),
    ]
    client = minio_client()
    for object_id, bucket, object_key in docs:
        try:
            stat = client.stat_object(bucket, object_key)
            etag = stat.etag or object_id
            size = int(stat.size or 0)
            content_type = stat.content_type or "application/octet-stream"
        except Exception:
            etag = object_id
            size = 0
            content_type = "application/octet-stream"
        cursor.execute(
            """
            INSERT INTO minio_objects(object_id, bucket, object_key, etag, content_type, source_path, size_bytes, storage_url)
            VALUES(%s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
              bucket=VALUES(bucket),
              object_key=VALUES(object_key),
              etag=VALUES(etag),
              content_type=VALUES(content_type),
              source_path=VALUES(source_path),
              size_bytes=VALUES(size_bytes),
              storage_url=VALUES(storage_url)
            """,
            (
                object_id,
                bucket,
                object_key,
                etag,
                content_type,
                f"minio://{bucket}/{object_key}",
                size,
                f"minio://{bucket}/{object_key}",
            ),
        )


def _process_doc_id(source_id: int) -> str:
    docs = [
        "OBJ-PROCESS-DOC-PARAMS",
        "OBJ-PROCESS-DOC-TASK",
        "OBJ-PROCESS-DOC-MACHINING",
        "OBJ-PROCESS-DOC-TECH",
        "OBJ-PROCESS-DOC-MAPPING",
    ]
    return docs[(source_id - 1) % len(docs)]


def _holeschedule_sources(limit: int = 100) -> list[dict]:
    rows = mysql_rows(
        """
        SELECT CAST(fixtureID AS CHAR) AS fixture_id,
               CAST(SortieCode AS CHAR) AS sortie_code,
               CAST(TaskId AS SIGNED) AS source_task_id,
               COUNT(DISTINCT HoleID) AS hole_count,
               MIN(HoleID) AS first_hole_id,
               MAX(HoleID) AS last_hole_id,
               MIN(Time) AS first_time
        FROM ame.holeschedule
        WHERE fixtureID IS NOT NULL
          AND SortieCode IS NOT NULL
          AND TaskId IS NOT NULL
          AND HoleID IS NOT NULL
        GROUP BY fixtureID, SortieCode, TaskId
        HAVING COUNT(DISTINCT HoleID) >= 3
        ORDER BY MIN(Time), fixtureID, SortieCode, TaskId
        LIMIT %s
        """,
        (limit,),
    )
    sources: list[dict] = []
    for index, row in enumerate(rows, start=1):
        source_id = index
        product_id = _safe_id(row["sortie_code"], f"SRC-{source_id:03d}")
        task_id = f"TASK-{product_id}"
        domain_id = f"DOMAIN-{source_id:03d}"
        sources.append(
            {
                "source_id": source_id,
                "source_schema": "ame",
                "source_table": "holeschedule",
                "fixture_id": row["fixture_id"],
                "sortie_code": row["sortie_code"],
                "source_task_id": row["source_task_id"],
                "hole_count": row["hole_count"],
                "first_hole_id": row["first_hole_id"],
                "last_hole_id": row["last_hole_id"],
                "product_id": product_id,
                "task_id": task_id,
                "domain_id": domain_id,
            }
        )
    return sources


def generation_candidates() -> list[dict]:
    _ensure_generation_schema()
    ensure_runtime_schema()
    sources = _holeschedule_sources(limit=100)
    domain_rows = mysql_rows("SELECT domain_id, generated_at FROM task_domains")
    generated_domains = {str(row["domain_id"]): row.get("generated_at") for row in domain_rows if row.get("domain_id")}
    product_rows = mysql_rows("SELECT product_id, generated_at FROM products")
    generated_products = {str(row["product_id"]): row.get("generated_at") for row in product_rows if row.get("product_id")}
    for item in sources:
        is_generated = item["domain_id"] in generated_domains
        item["generated_product_id"] = item["product_id"] if is_generated else None
        item["generated_task_id"] = item["task_id"] if is_generated else None
        item["generated_domain_id"] = item["domain_id"] if is_generated else None
        item["generated_at"] = generated_domains.get(item["domain_id"]) or generated_products.get(item["product_id"]) if is_generated else None
    sources.sort(key=lambda item: (item["generated_task_id"] is not None, item["source_id"]))
    return sources[:20]


def _pick_next_source() -> dict:
    for source in _holeschedule_sources(limit=100):
        existing = mysql_rows("SELECT COUNT(*) AS n FROM task_domains WHERE domain_id=%s", (source["domain_id"],))
        if not existing or int(existing[0]["n"]) == 0:
            return source
    raise RuntimeError("没有待生成的 holeschedule 来源数据，请检查 ame.holeschedule。")


def _first_value(cursor, sql: str, fallback: str) -> str:
    cursor.execute(sql)
    row = cursor.fetchone()
    if not row:
        return fallback
    value = next(iter(row.values()))
    return str(value) if value is not None else fallback


def _pick_available_equipment(cursor) -> str:
    cursor.execute(
        """
        SELECT e.equipment_id
        FROM equipment_catalog e
        LEFT JOIN resource_bindings r ON r.equipment_id=e.equipment_id
        WHERE r.equipment_id IS NULL
        ORDER BY e.equipment_id
        LIMIT 1
        """
    )
    row = cursor.fetchone()
    if not row:
        raise RuntimeError("没有空闲设备：当前约束为 1 个设备只能对应 1 个任务域。")
    return str(row["equipment_id"])


def _insert_business_rows_from_source(source: dict) -> dict:
    ensure_runtime_schema()
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        _ensure_minio_process_doc_catalog(cursor)
        source_id = int(source["source_id"])
        batch_id = _safe_id(source["sortie_code"], f"SRC-{source_id:03d}")
        product_id = batch_id
        domain_id = f"DOMAIN-{source_id:03d}"
        task_id = f"TASK-{product_id}"
        process_id = _first_value(cursor, "SELECT process_id FROM process_catalog ORDER BY process_id LIMIT 1", "PROC-DRILL")
        equipment_id = _pick_available_equipment(cursor)
        process_doc_object_id = _process_doc_id(source_id)
        cursor.execute(
            """
            SELECT FastenType, MaxMaterialThickness, MinMaterialThickness, RivetThickness
            FROM ame.drillprocess
            WHERE ID=%s
            LIMIT 1
            """,
            (source["source_task_id"],),
        )
        material_params = cursor.fetchone() or {}
        material_profile = (
            f"fasten={material_params.get('FastenType') or '-'}; "
            f"thickness={material_params.get('MinMaterialThickness') or '-'}~{material_params.get('MaxMaterialThickness') or '-'}; "
            f"rivet_thickness={material_params.get('RivetThickness') or '-'}"
        )

        cursor.execute("DELETE FROM object_semantic_bindings WHERE binding_id LIKE %s", (f"OSB-{source_id:03d}-%",))
        cursor.execute("DELETE FROM resource_bindings WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM process_pram WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM hole_features WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM task_domains WHERE domain_id=%s", (domain_id,))

        cursor.execute(
            """
            INSERT INTO products(product_id, product_batch, product_label, fixture_id, material_profile)
            VALUES(%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
              product_batch=VALUES(product_batch),
              product_label=VALUES(product_label),
              fixture_id=VALUES(fixture_id),
              material_profile=COALESCE(products.material_profile, VALUES(material_profile))
            """,
            (
                product_id,
                str(source["sortie_code"]),
                f"批次{source['sortie_code']}",
                str(source["fixture_id"]),
                material_profile,
            ),
        )
        cursor.execute("SELECT COUNT(*) AS n FROM tasks WHERE taskID=%s AND taskType='Task'", (task_id,))
        if int(cursor.fetchone()["n"]) == 0:
            cursor.execute(
                """
                INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, progress, status, parentTaskID, taskType, target_id)
                VALUES(%s, %s, %s, CURRENT_DATE(), CURRENT_DATE(), 0, 'PLANNED', NULL, 'Task', %s)
                """,
                (task_id, f"TASK-{product_id}", product_id, product_id),
            )
        else:
            cursor.execute(
                """
                UPDATE tasks
                SET productID=%s, target_id=%s
                WHERE taskID=%s AND taskType='Task'
                """,
                (product_id, product_id, task_id),
            )
        cursor.execute(
            """
            INSERT INTO task_domains(domain_id, domain_code, domain_name, product_id, task_id, process_id, source_id, hole_count)
            VALUES(%s, %s, %s, %s, %s, %s, %s, 3)
            """,
            (domain_id, f"DOMAIN-{source_id:03d}", f"任务域{source_id:03d}", product_id, task_id, process_id, source_id),
        )
        cursor.execute(
            """
            SELECT DrillMode, Diameter, RotVel1, Vel1, UpPress, DownPress,
                   FastenType, RivetThickness, OilInjection
            FROM ame.drillprocess
            WHERE ID=%s
            LIMIT 1
            """,
            (source["source_task_id"],),
        )
        process_params = cursor.fetchone() or {}
        cursor.execute(
            """
            INSERT INTO process_pram(
              param_id, domain_id, process_id, drill_mode, diameter_mm,
              spindle_speed, feed_speed, foot_pressure, fasten_type,
              rivet_thickness, oil_injection, source_task_id
            )
            VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                f"PRAM-{source_id:03d}",
                domain_id,
                process_id,
                process_params.get("DrillMode"),
                process_params.get("Diameter"),
                process_params.get("RotVel1"),
                process_params.get("Vel1"),
                process_params.get("UpPress") or process_params.get("DownPress"),
                process_params.get("FastenType"),
                process_params.get("RivetThickness"),
                process_params.get("OilInjection"),
                source["source_task_id"],
            ),
        )
        cursor.execute(
            """
            SELECT h.HoleID,
                   COALESCE(n.actual_x, n.theory_x, 0) AS x,
                   COALESCE(n.actual_y, n.theory_y, 0) AS y,
                   COALESCE(n.actual_z, n.theory_z, 0) AS z,
                   COALESCE(CAST(dp.Diameter AS DECIMAL(10,3)), 10.000) AS diameter_mm
            FROM (
              SELECT DISTINCT HoleID, fixtureID, SortieCode
              FROM ame.holeschedule
              WHERE fixtureID=%s AND SortieCode=%s AND TaskId=%s
              ORDER BY HoleID
              LIMIT 3
            ) h
            LEFT JOIN ame.hole_normalmodify n
              ON CAST(n.pointName AS CHAR)=CAST(h.HoleID AS CHAR)
             AND CAST(n.fixtureID AS CHAR)=CAST(h.fixtureID AS CHAR)
             AND CAST(n.SortieCode AS CHAR)=CAST(h.SortieCode AS CHAR)
            LEFT JOIN ame.drillprocess dp
              ON dp.ID=%s
            ORDER BY h.HoleID
            """,
            (source["fixture_id"], source["sortie_code"], source["source_task_id"], source["source_task_id"]),
        )
        holes = cursor.fetchall()
        if len(holes) < 3:
            raise RuntimeError("来源数据不足 3 个孔，无法生成任务域实例。")

        hole_ids: list[str] = []
        for hole in holes:
            hole_id = f"HOLE-{source['source_task_id']}-{batch_id}-{int(hole['HoleID']):06d}"
            hole_ids.append(hole_id)
            cursor.execute(
                """
                INSERT INTO hole_features(hole_id, source_hole_id, domain_id, diameter_mm, x, y, z)
                VALUES(%s, %s, %s, %s, %s, %s, %s)
                """,
                (hole_id, int(hole["HoleID"]), domain_id, hole["diameter_mm"], hole["x"], hole["y"], hole["z"]),
            )

        cursor.execute(
            """
            INSERT INTO resource_bindings(binding_id, domain_id, process_id, equipment_id, binding_reason)
            VALUES(%s, %s, %s, %s, '任务域按中心端映射规则分配设备')
            """,
            (f"BIND-{source_id:03d}", domain_id, process_id, equipment_id),
        )

        for semantic_class, object_id, owner_id, relation_name in [
            ("DigitalModel", "OBJ-GEOM-001", product_id, "hasModel"),
            ("ProcessDocument", process_doc_object_id, domain_id, "hasAttachment"),
            ("Image", "OBJ-IMG-001", hole_ids[0], "hasAttachment"),
        ]:
            cursor.execute("SELECT object_id FROM minio_objects WHERE object_id=%s LIMIT 1", (object_id,))
            if cursor.fetchone():
                cursor.execute(
                    """
                    INSERT INTO object_semantic_bindings(binding_id, owner_id, relation_name, object_id, semantic_class, description)
                    VALUES(%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        f"OSB-{source_id:03d}-{semantic_class}",
                        owner_id,
                        relation_name,
                        object_id,
                        semantic_class,
                        f"source_id={source_id} generated {semantic_class} binding",
                    ),
                )

        conn.commit()
        return {
            "source": {
                "source_id": source_id,
                "source_schema": "ame",
                "source_table": "holeschedule",
                "fixture_id": source["fixture_id"],
                "sortie_code": source["sortie_code"],
                "source_task_id": source["source_task_id"],
                "source_hole_count": source["hole_count"],
            },
            "product_id": product_id,
            "task_id": task_id,
            "task_domain_id": domain_id,
            "process_id": process_id,
            "equipment_id": equipment_id,
            "holes": hole_ids,
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _cleanup_business_rows(business: dict) -> None:
    source_id = int(business["source"]["source_id"])
    product_id = business["product_id"]
    task_id = business["task_id"]
    domain_id = business["task_domain_id"]
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("DELETE FROM object_semantic_bindings WHERE binding_id LIKE %s", (f"OSB-{source_id:03d}-%",))
        cursor.execute("DELETE FROM resource_bindings WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM process_pram WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM hole_features WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM task_domains WHERE domain_id=%s", (domain_id,))
        cursor.execute("SELECT COUNT(*) AS n FROM task_domains WHERE task_id=%s", (task_id,))
        if int(cursor.fetchone()["n"]) == 0:
            cursor.execute("DELETE FROM tasks WHERE taskID=%s AND taskType='Task'", (task_id,))
        cursor.execute("SELECT COUNT(*) AS n FROM tasks WHERE target_id=%s AND taskType='Task'", (product_id,))
        if int(cursor.fetchone()["n"]) == 0:
            cursor.execute("DELETE FROM products WHERE product_id=%s", (product_id,))
        conn.commit()
    finally:
        conn.close()


def _merge_object_resource(row: dict) -> None:
    labels = {
        "DigitalModel": "DigitalModel",
        "ProcessDocument": "ProcessDocument",
        "Image": "Image",
        "Document": "Document",
        "OntologyFile": "OntologyFile",
    }
    label = labels.get(row["semantic_class"], "ObjectResource")
    run_cypher(
        f"""
        MERGE (o:DemoEntity:ObjectResource:{label} {{node_id:$node_id}})
        SET o.label=$label,
            o.bucket=$bucket,
            o.object_key=$object_key,
            o.content_type=$content_type,
            o.size_bytes=$size_bytes,
            o.storage_url=$storage_url,
            o.ontology_version_id='DMO-V1',
            o.source='minio_objects'
        """,
        node_id=row["object_id"],
        label=row["object_key"],
        bucket=row["bucket"],
        object_key=row["object_key"],
        content_type=row["content_type"],
        size_bytes=row["size_bytes"],
        storage_url=row["storage_url"],
    )


def _import_business_graph_to_neo4j() -> dict:
    _ensure_generation_schema()
    ensure_runtime_schema()
    run_cypher(
        """
        MATCH (n:DemoEntity)
        WHERE n:Product OR n:Task OR n:TaskDomain OR n:HoleFeature
           OR n:Equipment OR n:Process OR n:ProcessPrameter OR n:ObjectResource
           OR n:ProductInstance OR n:PanelInstance OR n:HoleGroup
        DETACH DELETE n
        """
    )
    nodes_loaded = 0
    edges_loaded = 0

    for row in mysql_rows("SELECT product_id, product_label, product_batch, fixture_id, material_profile FROM products"):
        run_cypher(
            """
            MERGE (p:DemoEntity:Product {node_id:$node_id})
            SET p.label=$label,
                p.product_batch=$product_batch,
                p.fixture_id=$fixture_id,
                p.material_profile=$material_profile,
                p.ontology_version_id='DMO-V1',
                p.source='products'
            """,
            node_id=row["product_id"],
            label=row["product_label"],
            product_batch=row["product_batch"],
            fixture_id=row["fixture_id"],
            material_profile=row["material_profile"],
        )
        nodes_loaded += 1

    for row in mysql_rows("SELECT taskID, taskCode, progress, status, updated_at, target_id FROM tasks WHERE taskType='Task'"):
        run_cypher(
            """
            MERGE (t:DemoEntity:Task {node_id:$node_id})
            SET t.label=$label,
                t.progress=$progress,
                t.status=$status,
                t.updated_at=coalesce(toString($updated_at), toString(datetime())),
                t.ontology_version_id='DMO-V1',
                t.source='tasks'
            WITH t
            MATCH (p:DemoEntity:Product {node_id:$product_id})
            MERGE (t)-[:operatesOn {ontology_version_id:'DMO-V1', source:'tasks'}]->(p)
            """,
            node_id=row["taskID"],
            label=row["taskCode"] or row["taskID"],
            progress=row["progress"],
            status=row["status"],
            updated_at=row["updated_at"],
            product_id=row["target_id"],
        )
        nodes_loaded += 1
        edges_loaded += 1

    for row in mysql_rows("SELECT process_id, process_code, process_name, description FROM process_catalog"):
        run_cypher(
            """
            MERGE (p:DemoEntity:Process {node_id:$node_id})
            SET p.label=$label,
                p.process_code=$process_code,
                p.description=$description,
                p.ontology_version_id='DMO-V1',
                p.source='process_catalog'
            """,
            node_id=row["process_id"],
            label=row["process_name"],
            process_code=row["process_code"],
            description=row["description"],
        )
        nodes_loaded += 1

    for row in mysql_rows("SELECT equipment_id, equipment_name, status, capability, updated_at FROM equipment_catalog"):
        run_cypher(
            """
            MERGE (e:DemoEntity:Equipment {node_id:$node_id})
            SET e.label=$label,
                e.status=$status,
                e.capability=$capability,
                e.updated_at=coalesce(toString($updated_at), toString(datetime())),
                e.ontology_version_id='DMO-V1',
                e.source='equipment_catalog'
            """,
            node_id=row["equipment_id"],
            label=row["equipment_name"],
            status=row["status"],
            capability=row["capability"],
            updated_at=row["updated_at"],
        )
        nodes_loaded += 1

    for row in mysql_rows("SELECT domain_id, domain_name, domain_code, task_id, process_id, hole_count FROM task_domains"):
        run_cypher(
            """
            MERGE (d:DemoEntity:TaskDomain {node_id:$node_id})
            SET d.label=$label,
                d.domain_code=$domain_code,
                d.hole_count=$hole_count,
                d.ontology_version_id='DMO-V1',
                d.source='task_domains'
            WITH d
            MATCH (t:DemoEntity:Task {node_id:$task_id})
            MATCH (p:DemoEntity:Process {node_id:$process_id})
            MERGE (d)-[:belongsTo {ontology_version_id:'DMO-V1', source:'task_domains'}]->(t)
            MERGE (d)-[:requiresProcess {ontology_version_id:'DMO-V1', source:'task_domains'}]->(p)
            """,
            node_id=row["domain_id"],
            label=row["domain_name"],
            domain_code=row["domain_code"],
            hole_count=row["hole_count"],
            task_id=row["task_id"],
            process_id=row["process_id"],
        )
        nodes_loaded += 1
        edges_loaded += 2

    for row in mysql_rows(
        """
        SELECT param_id, domain_id, process_id, drill_mode, diameter_mm,
               spindle_speed, feed_speed, foot_pressure, fasten_type,
               rivet_thickness, oil_injection, source_task_id
        FROM process_pram
        """
    ):
        run_cypher(
            """
            MERGE (pp:DemoEntity:ProcessPrameter {node_id:$node_id})
            SET pp.label=$label,
                pp.drill_mode=$drill_mode,
                pp.diameter_mm=$diameter_mm,
                pp.spindle_speed=$spindle_speed,
                pp.feed_speed=$feed_speed,
                pp.foot_pressure=$foot_pressure,
                pp.fasten_type=$fasten_type,
                pp.rivet_thickness=$rivet_thickness,
                pp.oil_injection=$oil_injection,
                pp.source_task_id=$source_task_id,
                pp.ontology_version_id='DMO-V1',
                pp.source='process_pram'
            WITH pp
            MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id})
            MATCH (p:DemoEntity:Process {node_id:$process_id})
            MERGE (d)-[:hasProcessPram {ontology_version_id:'DMO-V1', source:'process_pram'}]->(pp)
            MERGE (p)-[:hasProcessPram {ontology_version_id:'DMO-V1', source:'process_pram'}]->(pp)
            """,
            node_id=row["param_id"],
            label=f"工艺参数{row['param_id']}",
            drill_mode=row["drill_mode"],
            diameter_mm=float(row["diameter_mm"]) if row["diameter_mm"] is not None else None,
            spindle_speed=row["spindle_speed"],
            feed_speed=row["feed_speed"],
            foot_pressure=row["foot_pressure"],
            fasten_type=row["fasten_type"],
            rivet_thickness=row["rivet_thickness"],
            oil_injection=row["oil_injection"],
            source_task_id=row["source_task_id"],
            domain_id=row["domain_id"],
            process_id=row["process_id"],
        )
        nodes_loaded += 1
        edges_loaded += 2

    for row in mysql_rows("SELECT binding_id, domain_id, equipment_id, process_id, binding_reason FROM resource_bindings"):
        run_cypher(
            """
            MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id})
            MATCH (e:DemoEntity:Equipment {node_id:$equipment_id})
            MERGE (d)-[r:allocatedTo {ontology_version_id:'DMO-V1', source:'resource_bindings'}]->(e)
            SET r.binding_id=$binding_id,
                r.process_id=$process_id,
                r.binding_reason=$binding_reason
            """,
            domain_id=row["domain_id"],
            equipment_id=row["equipment_id"],
            binding_id=row["binding_id"],
            process_id=row["process_id"],
            binding_reason=row["binding_reason"],
        )
        edges_loaded += 1

    for row in mysql_rows("SELECT hole_id, source_hole_id, domain_id, diameter_mm, x, y, z FROM hole_features"):
        run_cypher(
            """
            MERGE (h:DemoEntity:HoleFeature {node_id:$node_id})
            SET h.label=$label,
                h.source_hole_id=$source_hole_id,
                h.diameter_mm=$diameter_mm,
                h.x=$x,
                h.y=$y,
                h.z=$z,
                h.ontology_version_id='DMO-V1',
                h.source='hole_features'
            WITH h
            MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id})
            MERGE (d)-[:contains {ontology_version_id:'DMO-V1', source:'hole_features'}]->(h)
            """,
            node_id=row["hole_id"],
            label=f"孔{row['source_hole_id']}",
            source_hole_id=row["source_hole_id"],
            diameter_mm=float(row["diameter_mm"]),
            x=float(row["x"]),
            y=float(row["y"]),
            z=float(row["z"]),
            domain_id=row["domain_id"],
        )
        nodes_loaded += 1
        edges_loaded += 1

    object_rows = mysql_rows(
        """
        SELECT b.owner_id, b.relation_name, b.semantic_class, o.*
        FROM object_semantic_bindings b
        JOIN minio_objects o ON o.object_id=b.object_id
        """
    )
    for row in object_rows:
        _merge_object_resource(row)
        nodes_loaded += 1
        if row["relation_name"] == "hasModel":
            run_cypher(
                """
                MATCH (owner:DemoEntity:Product {node_id:$owner_id})
                MATCH (obj:DemoEntity:ObjectResource {node_id:$object_id})
                MERGE (owner)-[:hasModel {ontology_version_id:'DMO-V1', source:'object_semantic_bindings'}]->(obj)
                """,
                owner_id=row["owner_id"],
                object_id=row["object_id"],
            )
            edges_loaded += 1
        elif row["relation_name"] == "hasAttachment":
            run_cypher(
                """
                MATCH (owner:DemoEntity {node_id:$owner_id})
                MATCH (obj:DemoEntity:ObjectResource {node_id:$object_id})
                MERGE (owner)-[:hasAttachment {ontology_version_id:'DMO-V1', source:'object_semantic_bindings'}]->(obj)
                """,
                owner_id=row["owner_id"],
                object_id=row["object_id"],
            )
            edges_loaded += 1

    return {
        "nodes_loaded": nodes_loaded,
        "edges_loaded": edges_loaded,
        "node_mappings": 7,
        "relation_mappings": 8,
    }


def generate_next_panel_instance(confirm: bool = False) -> dict:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改图谱，需要确认后执行。"}

    def _operation() -> dict:
        _ensure_generation_schema()
        source = _pick_next_source()

        business = _insert_business_rows_from_source(source)
        try:
            graph_result = _import_business_graph_to_neo4j()
        except Exception:
            _cleanup_business_rows(business)
            raise
        steps = [
            {"step": "读取来源", "detail": f"从 ame.holeschedule 选择 source_id={business['source']['source_id']} 的未生成批次。"},
            {
                "step": "写入 MySQL 业务表",
                "detail": f"写入 Product={business['product_id']}、Task={business['task_id']}、TaskDomain={business['task_domain_id']}、HoleFeature={len(business['holes'])} 个。",
            },
            {
                "step": "按本体语义入图",
                "detail": "生成 Task→Product、TaskDomain→Task、TaskDomain→Equipment、TaskDomain→HoleFeature 等有向关系。",
            },
            {
                "step": "生成 Neo4j 实例图",
                "detail": f"生成/更新节点 {graph_result.get('nodes_loaded', 0)} 个，关系 {graph_result.get('edges_loaded', 0)} 条。",
            },
        ]
        return {
            "executed": True,
            "message": f"已基于 holeschedule 来源生成 {business['product_id']} 的实例图。",
            "generated": business,
            "steps": steps,
            **graph_result,
        }

    return _run_write_operation("生成实例图", _operation)
