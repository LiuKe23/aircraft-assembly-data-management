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
                FROM task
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
                UPDATE task
                SET progress=%s, status=%s, updated_at=NOW()
                WHERE taskID=%s AND taskType='Task'
                """,
                (new_progress, new_task_status, task["taskID"]),
            )

            cursor.execute(
                """
                SELECT equipment_id, status
                FROM equipment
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
                UPDATE equipment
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
            CREATE TABLE IF NOT EXISTS product (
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
            CREATE TABLE IF NOT EXISTS task_domain (
              domain_id VARCHAR(64) PRIMARY KEY,
              domain_code VARCHAR(64) NOT NULL,
              domain_name VARCHAR(128) NOT NULL,
              product_id VARCHAR(64) NOT NULL,
              task_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              equipment_id VARCHAR(64) NULL,
              domain_seq INT NOT NULL,
              hole_count INT NOT NULL,
              generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              KEY idx_task_domain_product (product_id),
              KEY idx_task_domain_task (task_id),
              KEY idx_task_domain_process (process_id),
              KEY idx_task_domain_equipment (equipment_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hole (
              hole_id VARCHAR(64) NOT NULL,
              domain_id VARCHAR(64) NOT NULL,
              diameter_mm DECIMAL(10,3) NOT NULL,
              x DECIMAL(12,3) NOT NULL,
              y DECIMAL(12,3) NOT NULL,
              z DECIMAL(12,3) NOT NULL,
              generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              PRIMARY KEY (domain_id, hole_id),
              KEY idx_hole_domain (domain_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hole_measurement (
              measurement_id VARCHAR(96) PRIMARY KEY,
              hole_id VARCHAR(96) NOT NULL,
              domain_id VARCHAR(64) NOT NULL,
              diameter_measured DECIMAL(10,3) NULL,
              countersink_depth DECIMAL(10,3) NULL,
              measured_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
              KEY idx_hole_measurement_hole (hole_id),
              KEY idx_hole_measurement_domain (domain_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS hole_normal_correction (
              correction_id VARCHAR(96) PRIMARY KEY,
              hole_id VARCHAR(96) NOT NULL,
              domain_id VARCHAR(64) NOT NULL,
              theory_a DECIMAL(12,6) NULL,
              theory_b DECIMAL(12,6) NULL,
              theory_c DECIMAL(12,6) NULL,
              actual_a DECIMAL(12,6) NULL,
              actual_b DECIMAL(12,6) NULL,
              actual_c DECIMAL(12,6) NULL,
              corrected_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
              KEY idx_hole_normal_hole (hole_id),
              KEY idx_hole_normal_domain (domain_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS process_parameters (
              param_id VARCHAR(64) PRIMARY KEY,
              domain_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              tool_id VARCHAR(64) NOT NULL DEFAULT 'TOOL-DRILL-6',
              nominal_diameter DECIMAL(10,3) NULL,
              press_force DECIMAL(10,3) NULL,
              countersink_speed DECIMAL(10,3) NULL,
              countersink_feed DECIMAL(10,3) NULL,
              countersink_depth DECIMAL(10,3) NULL,
              oil_enabled TINYINT NOT NULL DEFAULT 0,
              oil_time DECIMAL(10,3) NULL,
              advance_distance DECIMAL(10,3) NULL,
              fast_feed DECIMAL(10,3) NULL,
              fast_return DECIMAL(10,3) NULL,
              slow_return_speed DECIMAL(10,3) NULL,
              safe_value_layer_2 DECIMAL(10,3) NULL,
              safe_value_layer_3 DECIMAL(10,3) NULL,
              safe_value_layer_4 DECIMAL(10,3) NULL,
              created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
              KEY idx_process_parameters_domain (domain_id),
              KEY idx_process_parameters_process (process_id)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS object_bindings (
              binding_id VARCHAR(64) PRIMARY KEY,
              business_object_id VARCHAR(96) NOT NULL,
              business_object_kind VARCHAR(64) NOT NULL,
              file_object_id VARCHAR(64) NOT NULL,
              file_usage VARCHAR(64) NOT NULL,
              description VARCHAR(255) NULL,
              KEY idx_object_binding_owner (business_object_id),
              KEY idx_object_binding_kind (business_object_kind),
              KEY idx_object_binding_usage (file_usage)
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
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS data_integration_demo.object_bindings (
              binding_id VARCHAR(64) PRIMARY KEY,
              business_object_id VARCHAR(96) NOT NULL,
              business_object_kind VARCHAR(64) NOT NULL,
              file_object_id VARCHAR(64) NOT NULL,
              file_usage VARCHAR(64) NOT NULL,
              description VARCHAR(255) NULL,
              KEY idx_object_binding_owner (business_object_id),
              KEY idx_object_binding_kind (business_object_kind),
              KEY idx_object_binding_usage (file_usage)
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        cursor.execute("SHOW TABLES LIKE 'object_semantic_bindings'")
        if cursor.fetchone():
            cursor.execute(
                """
                INSERT INTO data_integration_demo.object_bindings(
                  binding_id, business_object_id, business_object_kind, file_object_id, file_usage, description
                )
                SELECT binding_id,
                       owner_id,
                       CASE
                         WHEN semantic_class IN ('DigitalModel','OntologyFile') THEN 'product_batch'
                         WHEN semantic_class='ProcessDocument' THEN 'task_domain'
                         WHEN semantic_class='Image' THEN 'hole'
                         ELSE 'business_object'
                       END,
                       object_id,
                       CASE
                         WHEN semantic_class='DigitalModel' THEN 'geometry_model'
                         WHEN semantic_class='ProcessDocument' THEN 'process_document'
                         WHEN semantic_class='Image' THEN 'quality_image'
                         WHEN semantic_class='OntologyFile' THEN 'ontology_file'
                         ELSE LOWER(semantic_class)
                       END,
                       description
                FROM data_integration_demo.object_semantic_bindings
                ON DUPLICATE KEY UPDATE
                  business_object_id=VALUES(business_object_id),
                  business_object_kind=VALUES(business_object_kind),
                  file_object_id=VALUES(file_object_id),
                  file_usage=VALUES(file_usage),
                  description=VALUES(description)
                """
            )
            cursor.execute("DROP TABLE data_integration_demo.object_semantic_bindings")
        cursor.execute("DROP TABLE IF EXISTS data_integration_demo.product_task_process_equipment")
        cursor.execute("SHOW COLUMNS FROM data_integration_demo.product")
        product_columns = {row["Field"] for row in cursor.fetchall()}
        for column in ["source_schema", "source_table"]:
            if column in product_columns:
                cursor.execute(f"ALTER TABLE data_integration_demo.product DROP COLUMN {column}")
        if "material_profile" not in product_columns:
            cursor.execute("ALTER TABLE data_integration_demo.product ADD COLUMN material_profile VARCHAR(255) NULL AFTER fixture_id")

        cursor.execute("SHOW COLUMNS FROM data_integration_demo.task_domain")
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
                cursor.execute(f"ALTER TABLE data_integration_demo.task_domain DROP COLUMN {column}")
        if "equipment_id" not in domain_columns:
            cursor.execute("ALTER TABLE data_integration_demo.task_domain ADD COLUMN equipment_id VARCHAR(64) NULL AFTER process_id")
        if "allocation_note" in domain_columns:
            cursor.execute("ALTER TABLE data_integration_demo.task_domain DROP COLUMN allocation_note")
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
    domain_rows = mysql_rows("SELECT domain_id, generated_at FROM task_domain")
    generated_domains = {str(row["domain_id"]): row.get("generated_at") for row in domain_rows if row.get("domain_id")}
    product_rows = mysql_rows("SELECT product_id, generated_at FROM product")
    generated_product = {str(row["product_id"]): row.get("generated_at") for row in product_rows if row.get("product_id")}
    rows = []
    for item in sources:
        is_generated = item["domain_id"] in generated_domains
        rows.append(
            {
                "source_id": item["source_id"],
                "source_table": f"{item['source_schema']}.{item['source_table']}",
                "fixture_id": item["fixture_id"],
                "sortie_code": item["sortie_code"],
                "task_no": item["source_task_id"],
                "hole_count": item["hole_count"],
                "first_hole_id": item["first_hole_id"],
                "last_hole_id": item["last_hole_id"],
                "product_id": item["product_id"],
                "task_id": item["task_id"],
                "domain_id": item["domain_id"],
                "generated_product_id": item["product_id"] if is_generated else None,
                "generated_task_id": item["task_id"] if is_generated else None,
                "generated_domain_id": item["domain_id"] if is_generated else None,
                "generated_at": generated_domains.get(item["domain_id"]) or generated_product.get(item["product_id"]) if is_generated else None,
                "_order": item["source_id"],
            }
        )
    rows.sort(key=lambda item: (item["generated_task_id"] is not None, item["_order"]))
    for item in rows:
        item.pop("_order", None)
    return rows[:20]


def _pick_next_source() -> dict:
    for source in _holeschedule_sources(limit=100):
        existing = mysql_rows("SELECT COUNT(*) AS n FROM task_domain WHERE domain_id=%s", (source["domain_id"],))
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
        FROM equipment e
        LEFT JOIN task_domain d ON d.equipment_id=e.equipment_id
        WHERE d.equipment_id IS NULL
        ORDER BY e.equipment_id
        LIMIT 1
        """
    )
    row = cursor.fetchone()
    if not row:
        raise RuntimeError("没有空闲设备：当前约束为 1 个设备只对应 1 个任务域。")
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
        domain_seq = source_id
        task_id = f"TASK-{product_id}"
        process_id = _first_value(cursor, "SELECT process_id FROM process ORDER BY process_id LIMIT 1", "PROC-DRILL")
        equipment_id = _pick_available_equipment(cursor)
        process_doc_object_id = _process_doc_id(domain_seq)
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

        cursor.execute("DELETE FROM object_bindings WHERE binding_id LIKE %s", (f"OSB-{source_id:03d}-%",))
        cursor.execute("DELETE FROM process_parameters WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM hole_measurement WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM hole_normal_correction WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM hole WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM task_domain WHERE domain_id=%s", (domain_id,))

        cursor.execute(
            """
            INSERT INTO product(product_id, product_batch, product_label, fixture_id, material_profile)
            VALUES(%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
              product_batch=VALUES(product_batch),
              product_label=VALUES(product_label),
              fixture_id=VALUES(fixture_id),
              material_profile=COALESCE(product.material_profile, VALUES(material_profile))
            """,
            (
                product_id,
                str(source["sortie_code"]),
                f"Batch {source['sortie_code']}",
                str(source["fixture_id"]),
                material_profile,
            ),
        )
        cursor.execute("SELECT COUNT(*) AS n FROM task WHERE taskID=%s AND taskType='Task'", (task_id,))
        if int(cursor.fetchone()["n"]) == 0:
            cursor.execute(
                """
                INSERT INTO task(taskID, taskCode, productID, planStart, planEnd, progress, status, parentTaskID, taskType, target_id)
                VALUES(%s, %s, %s, CURRENT_DATE(), CURRENT_DATE(), 0, 'PLANNED', NULL, 'Task', %s)
                """,
                (task_id, f"TASK-{product_id}", product_id, product_id),
            )
        else:
            cursor.execute(
                """
                UPDATE task
                SET productID=%s, target_id=%s
                WHERE taskID=%s AND taskType='Task'
                """,
                (product_id, product_id, task_id),
            )
        cursor.execute(
            """
            INSERT INTO task_domain(
              domain_id, domain_code, domain_name, product_id, task_id, process_id,
              equipment_id, domain_seq, hole_count
            )
            VALUES(%s, %s, %s, %s, %s, %s, %s, %s, 3)
            """,
            (domain_id, f"DOMAIN-{source_id:03d}", f"任务域{source_id:03d}", product_id, task_id, process_id, equipment_id, domain_seq),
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
            INSERT INTO process_parameters(
              param_id, domain_id, process_id, tool_id, nominal_diameter,
              press_force, countersink_speed, countersink_feed, oil_enabled
            )
            VALUES(%s, %s, %s, 'TOOL-DRILL-6', %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
              domain_id=VALUES(domain_id),
              process_id=VALUES(process_id),
              nominal_diameter=VALUES(nominal_diameter),
              press_force=VALUES(press_force),
              countersink_speed=VALUES(countersink_speed),
              countersink_feed=VALUES(countersink_feed),
              oil_enabled=VALUES(oil_enabled)
            """,
            (
                f"PRAM-{source_id:03d}",
                domain_id,
                process_id,
                process_params.get("Diameter"),
                process_params.get("UpPress") or process_params.get("DownPress"),
                process_params.get("RotVel1"),
                process_params.get("Vel1"),
                1 if process_params.get("OilInjection") else 0,
            ),
        )
        cursor.execute(
            """
            SELECT h.HoleID,
                   COALESCE(n.actual_x, n.theory_x, 0) AS x,
                   COALESCE(n.actual_y, n.theory_y, 0) AS y,
                   COALESCE(n.actual_z, n.theory_z, 0) AS z,
                   n.theory_a AS nx, n.theory_b AS ny, n.theory_c AS nz,
                   n.actual_a, n.actual_b, n.actual_c,
                   m.DiamMeasResult, m.CounterSink,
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
            LEFT JOIN ame.holesmeas m
              ON CAST(m.HoleID AS CHAR)=CAST(h.HoleID AS CHAR)
             AND CAST(m.fixtureID AS CHAR)=CAST(h.fixtureID AS CHAR)
             AND CAST(m.SortieCode AS CHAR)=CAST(h.SortieCode AS CHAR)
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
        for index, hole in enumerate(holes, start=1):
            hole_id = str(int(hole["HoleID"]))
            hole_ids.append(hole_id)
            cursor.execute(
                """
                INSERT INTO hole(hole_id, domain_id, diameter_mm, x, y, z)
                VALUES(%s, %s, %s, %s, %s, %s)
                """,
                (hole_id, domain_id, hole["diameter_mm"], hole["x"], hole["y"], hole["z"]),
            )
            cursor.execute(
                """
                INSERT INTO hole_measurement(measurement_id, hole_id, domain_id, diameter_measured, countersink_depth)
                VALUES(%s, %s, %s, %s, %s)
                """,
                (f"HMEAS-{source_id:03d}-{index:02d}", hole_id, domain_id, hole.get("DiamMeasResult"), hole.get("CounterSink")),
            )
            cursor.execute(
                """
                INSERT INTO hole_normal_correction(
                  correction_id, hole_id, domain_id, theory_a, theory_b, theory_c, actual_a, actual_b, actual_c
                )
                VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    f"HNORM-{source_id:03d}-{index:02d}",
                    hole_id,
                    domain_id,
                    hole.get("nx"),
                    hole.get("ny"),
                    hole.get("nz"),
                    hole.get("actual_a"),
                    hole.get("actual_b"),
                    hole.get("actual_c"),
                ),
            )

        for file_usage, object_id, business_object_id, business_object_kind in [
            ("geometry_model", "OBJ-GEOM-001", product_id, "product_batch"),
            ("process_document", process_doc_object_id, domain_id, "task_domain"),
            ("quality_image", "OBJ-IMG-001", f"{domain_id}:{hole_ids[0]}", "hole"),
        ]:
            cursor.execute("SELECT object_id FROM minio_objects WHERE object_id=%s LIMIT 1", (object_id,))
            if cursor.fetchone():
                cursor.execute(
                    """
                    INSERT INTO object_bindings(
                      binding_id, business_object_id, business_object_kind, file_object_id, file_usage, description
                    )
                    VALUES(%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        f"OSB-{source_id:03d}-{file_usage}",
                        business_object_id,
                        business_object_kind,
                        object_id,
                        file_usage,
                        f"generated {file_usage} binding",
                    ),
                )

        conn.commit()
        return {
            "input": {
                "fixture_id": source["fixture_id"],
                "product_batch": source["sortie_code"],
                "task_no": source["source_task_id"],
                "hole_count": source["hole_count"],
            },
            "internal": {"candidate_id": source_id},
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
    source_id = int(business["internal"]["candidate_id"])
    product_id = business["product_id"]
    task_id = business["task_id"]
    domain_id = business["task_domain_id"]
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("DELETE FROM object_bindings WHERE binding_id LIKE %s", (f"OSB-{source_id:03d}-%",))
        cursor.execute("DELETE FROM process_parameters WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM hole WHERE domain_id=%s", (domain_id,))
        cursor.execute("DELETE FROM task_domain WHERE domain_id=%s", (domain_id,))
        cursor.execute("SELECT COUNT(*) AS n FROM task_domain WHERE task_id=%s", (task_id,))
        if int(cursor.fetchone()["n"]) == 0:
            cursor.execute("DELETE FROM task WHERE taskID=%s AND taskType='Task'", (task_id,))
        cursor.execute("SELECT COUNT(*) AS n FROM task WHERE target_id=%s AND taskType='Task'", (product_id,))
        if int(cursor.fetchone()["n"]) == 0:
            cursor.execute("DELETE FROM product WHERE product_id=%s", (product_id,))
        conn.commit()
    finally:
        conn.close()


def _merge_object_resource(row: dict) -> None:
    labels = {
        "geometry_model": "DigitalModel",
        "process_document": "ProcessDocument",
        "quality_image": "Image",
        "ontology_file": "OntologyFile",
    }
    label = labels.get(row["file_usage"], "Attachment")
    run_cypher(
        f"""
        MERGE (o:DemoEntity:ObjectResource:Attachment:{label} {{node_id:$node_id}})
        SET o.label=$label,
            o.file_usage=$file_usage,
            o.bucket=$bucket,
            o.object_key=$object_key,
            o.content_type=$content_type,
            o.size_bytes=$size_bytes,
            o.storage_url=$storage_url,
            o.ontology_version_id='DMO-V1'
        """,
        node_id=row["file_object_id"],
        label=row["object_key"],
        file_usage=row["file_usage"],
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

    for row in mysql_rows("SELECT product_id, product_label, product_batch, fixture_id, material_profile FROM product"):
        run_cypher(
            """
            MERGE (p:DemoEntity:Product {node_id:$node_id})
            SET p.label=$label,
                p.product_batch=$product_batch,
                p.fixture_id=$fixture_id,
                p.material_profile=$material_profile,
                p.ontology_version_id='DMO-V1'
            """,
            node_id=row["product_id"],
            label=row["product_label"],
            product_batch=row["product_batch"],
            fixture_id=row["fixture_id"],
            material_profile=row["material_profile"],
        )
        nodes_loaded += 1

    for row in mysql_rows("SELECT taskID, taskCode, progress, status, updated_at, target_id FROM task WHERE taskType='Task'"):
        run_cypher(
            """
            MERGE (t:DemoEntity:Task {node_id:$node_id})
            SET t.label=$label,
                t.progress=$progress,
                t.status=$status,
                t.updated_at=coalesce(toString($updated_at), toString(datetime())),
                t.ontology_version_id='DMO-V1'
            WITH t
            MATCH (p:DemoEntity:Product {node_id:$product_id})
            MERGE (t)-[:operatesOn {ontology_version_id:'DMO-V1'}]->(p)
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

    for row in mysql_rows("SELECT process_id, process_code, process_name, description FROM process"):
        run_cypher(
            """
            MERGE (p:DemoEntity:Process {node_id:$node_id})
            SET p.label=$label,
                p.process_code=$process_code,
                p.description=$description,
                p.ontology_version_id='DMO-V1'
            """,
            node_id=row["process_id"],
            label=row["process_name"],
            process_code=row["process_code"],
            description=row["description"],
        )
        nodes_loaded += 1

    for row in mysql_rows("SELECT equipment_id, equipment_name, status, capability, updated_at FROM equipment"):
        run_cypher(
            """
            MERGE (e:DemoEntity:Equipment {node_id:$node_id})
            SET e.label=$label,
                e.status=$status,
                e.capability=$capability,
                e.updated_at=coalesce(toString($updated_at), toString(datetime())),
                e.ontology_version_id='DMO-V1'
            """,
            node_id=row["equipment_id"],
            label=row["equipment_name"],
            status=row["status"],
            capability=row["capability"],
            updated_at=row["updated_at"],
        )
        nodes_loaded += 1

    for row in mysql_rows("SELECT domain_id, domain_name, domain_code, task_id, process_id, equipment_id, hole_count FROM task_domain"):
        run_cypher(
            """
            MERGE (d:DemoEntity:TaskDomain {node_id:$node_id})
            SET d.label=$label,
                d.domain_code=$domain_code,
                d.hole_count=$hole_count,
                d.ontology_version_id='DMO-V1'
            WITH d
            MATCH (t:DemoEntity:Task {node_id:$task_id})
            MATCH (p:DemoEntity:Process {node_id:$process_id})
            MERGE (d)-[:belongsTo {ontology_version_id:'DMO-V1'}]->(t)
            MERGE (d)-[:requiresProcess {ontology_version_id:'DMO-V1'}]->(p)
            WITH d
            OPTIONAL MATCH (e:DemoEntity:Equipment {node_id:$equipment_id})
            FOREACH (_ IN CASE WHEN e IS NULL THEN [] ELSE [1] END |
              MERGE (d)-[:allocatedTo {ontology_version_id:'DMO-V1'}]->(e)
            )
            """,
            node_id=row["domain_id"],
            label=row["domain_name"],
            domain_code=row["domain_code"],
            hole_count=row["hole_count"],
            task_id=row["task_id"],
            process_id=row["process_id"],
            equipment_id=row["equipment_id"],
        )
        nodes_loaded += 1
        edges_loaded += 3

    for row in mysql_rows(
        """
        SELECT param_id, domain_id, process_id, tool_id, nominal_diameter, press_force,
               countersink_speed, countersink_feed, countersink_depth, oil_enabled,
               oil_time, advance_distance, fast_feed, fast_return, slow_return_speed
        FROM process_parameters
        """
    ):
        run_cypher(
            """
            MERGE (pp:DemoEntity:ProcessPrameter {node_id:$node_id})
            SET pp.label=$label,
                pp.tool_id=$tool_id,
                pp.diameter_mm=$diameter_mm,
                pp.foot_pressure=$foot_pressure,
                pp.countersink_speed=$countersink_speed,
                pp.countersink_feed=$countersink_feed,
                pp.countersink_depth=$countersink_depth,
                pp.oil_enabled=$oil_enabled,
                pp.oil_time=$oil_time,
                pp.advance_distance=$advance_distance,
                pp.fast_feed=$fast_feed,
                pp.fast_return=$fast_return,
                pp.slow_return_speed=$slow_return_speed,
                pp.ontology_version_id='DMO-V1'
            WITH pp
            MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id})
            MATCH (p:DemoEntity:Process {node_id:$process_id})
            MERGE (d)-[:hasProcessPram {ontology_version_id:'DMO-V1'}]->(pp)
            MERGE (p)-[:hasProcessPram {ontology_version_id:'DMO-V1'}]->(pp)
            """,
            node_id=row["param_id"],
            label=f"Process parameter {row['param_id']}",
            tool_id=row["tool_id"],
            diameter_mm=float(row["nominal_diameter"]) if row["nominal_diameter"] is not None else None,
            foot_pressure=float(row["press_force"]) if row["press_force"] is not None else None,
            countersink_speed=float(row["countersink_speed"]) if row["countersink_speed"] is not None else None,
            countersink_feed=float(row["countersink_feed"]) if row["countersink_feed"] is not None else None,
            countersink_depth=float(row["countersink_depth"]) if row["countersink_depth"] is not None else None,
            oil_enabled=bool(row["oil_enabled"]),
            oil_time=float(row["oil_time"]) if row["oil_time"] is not None else None,
            advance_distance=float(row["advance_distance"]) if row["advance_distance"] is not None else None,
            fast_feed=float(row["fast_feed"]) if row["fast_feed"] is not None else None,
            fast_return=float(row["fast_return"]) if row["fast_return"] is not None else None,
            slow_return_speed=float(row["slow_return_speed"]) if row["slow_return_speed"] is not None else None,
            domain_id=row["domain_id"],
            process_id=row["process_id"],
        )
        nodes_loaded += 1
        edges_loaded += 2

    for row in mysql_rows("SELECT hole_id, domain_id, diameter_mm, x, y, z FROM hole"):
        run_cypher(
            """
            MERGE (h:DemoEntity:HoleFeature {node_id:$node_id})
            SET h.label=$label,
                h.hole_id=$hole_id,
                h.diameter_mm=$diameter_mm,
                h.x=$x,
                h.y=$y,
                h.z=$z,
                h.ontology_version_id='DMO-V1'
            WITH h
            MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id})
            MERGE (d)-[:contains {ontology_version_id:'DMO-V1'}]->(h)
            """,
            node_id=f"{row['domain_id']}:{row['hole_id']}",
            label=f"Hole {row['hole_id']}",
            hole_id=row["hole_id"],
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
        SELECT b.business_object_id, b.business_object_kind, b.file_usage, b.file_object_id, o.*
        FROM object_bindings b
        JOIN minio_objects o ON o.object_id=b.file_object_id
        """
    )
    for row in object_rows:
        _merge_object_resource(row)
        nodes_loaded += 1
        run_cypher(
            """
            MATCH (owner:DemoEntity {node_id:$owner_id})
            MATCH (obj:DemoEntity:Attachment {node_id:$object_id})
            MERGE (owner)-[:hasAttachment {ontology_version_id:'DMO-V1'}]->(obj)
            """,
            owner_id=row["business_object_id"],
            object_id=row["file_object_id"],
        )
        edges_loaded += 1

    return {
        "nodes_loaded": nodes_loaded,
        "edges_loaded": edges_loaded,
        "node_mappings": 7,
        "relation_mappings": 7,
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
            {"step": "读取批次数据", "detail": "选择下一条未生成的 holeschedule 批次数据。"},
            {
                "step": "写入 MySQL 中心端业务表",
                "detail": (
                    f"写入 product={business['product_id']}、task={business['task_id']}"
                    f"、task_domain={business['task_domain_id']}、hole={len(business['holes'])} 个；孔测量结果进入 hole_measurement，法向修正进入 hole_normal_correction。"
                ),
            },
            {"step": "按本体语义入图", "detail": "生成 Task->Product、TaskDomain->Task、TaskDomain->Equipment、TaskDomain->HoleFeature 等有向关系。"},
            {
                "step": "生成 Neo4j 实例图",
                "detail": f"生成/更新节点 {graph_result.get('nodes_loaded', 0)} 个，关系 {graph_result.get('edges_loaded', 0)} 条。",
            },
        ]
        return {
            "executed": True,
            "message": f"已基于 holeschedule 批次生成 {business['product_id']} 的实例图。",
            "generated": {
                "fixture_id": business["input"]["fixture_id"],
                "product_batch": business["input"]["product_batch"],
                "task_no": business["input"]["task_no"],
                "hole_count": business["input"]["hole_count"],
                "product_id": business["product_id"],
                "task_id": business["task_id"],
                "task_domain_id": business["task_domain_id"],
                "process_id": business["process_id"],
                "equipment_id": business["equipment_id"],
                "holes": business["holes"],
            },
            "steps": steps,
            **graph_result,
        }

    return _run_write_operation("生成实例图", _operation)
