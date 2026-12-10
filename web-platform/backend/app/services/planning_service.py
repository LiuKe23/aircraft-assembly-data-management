from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

import mysql.connector

from app.core.config import settings
from app.models.planning import FactReviewRequest, PlanningSnapshotCreate, ResourceRefreshRequest
from app.services.legacy.data_access import jsonable, mysql_config, mysql_rows
from app.services.ontology_version_service import resolve_version
from app.services.projection_service import mapping_preflight


def _dump(value: Any) -> str:
    def encode_extra(item: Any) -> int | float:
        if isinstance(item, Decimal):
            return int(item) if item == item.to_integral_value() else float(item)
        raise TypeError(f"Object of type {type(item).__name__} is not JSON serializable")

    return json.dumps(
        jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=encode_extra
    )


def _row_values(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [jsonable(row) for row in rows]


def _outbox(cursor, event_key: str, entity_type: str, entity_id: str, payload: dict[str, Any]) -> None:
    cursor.execute(
        """
        INSERT INTO sync_outbox(
          batch_id,record_id,event_key,entity_type,entity_id,operation,payload_json,sync_status,available_at
        ) VALUES(NULL,%s,%s,%s,%s,'UPDATE',%s,'PENDING',NOW(3))
        """,
        (event_key[:128], event_key[:255], entity_type, entity_id, _dump(payload)),
    )


def list_objects(product_id: str | None = None, object_type: str | None = None) -> dict[str, Any]:
    clauses = []
    params: list[Any] = []
    if product_id:
        clauses.append("o.product_id=%s")
        params.append(product_id)
    if object_type:
        clauses.append("o.object_type=%s")
        params.append(object_type)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = mysql_rows(
        f"""
        SELECT o.object_id,o.product_id,o.object_code,o.object_name,o.object_type,o.parent_object_id,
               (SELECT COUNT(*) FROM process_operations op JOIN operation_targets ot ON ot.operation_id=op.operation_id
                WHERE op.product_id=o.product_id AND ot.object_id=o.object_id) AS operation_count,
               (SELECT COUNT(*) FROM assembly_objects ch WHERE ch.parent_object_id=o.object_id) AS child_count
        FROM assembly_objects o {where}
        ORDER BY o.product_id, o.parent_object_id, o.object_type, o.object_code
        """,
        tuple(params),
    )
    return {"items": _row_values(rows), "count": len(rows)}


def object_context(object_id: str) -> dict[str, Any] | None:
    objects = mysql_rows("SELECT * FROM assembly_objects WHERE object_id=%s", (object_id,))
    if not objects:
        return None
    operations = mysql_rows(
        """
        WITH RECURSIVE object_tree AS (
          SELECT object_id FROM assembly_objects WHERE object_id=%s
          UNION DISTINCT
          SELECT child.object_id FROM assembly_objects child
          JOIN object_tree parent ON child.parent_object_id=parent.object_id
        )
        SELECT DISTINCT op.*, ot.target_role, ot.object_id AS target_object_id
        FROM process_operations op JOIN operation_targets ot ON ot.operation_id=op.operation_id
        WHERE ot.object_id IN (SELECT object_id FROM object_tree)
        ORDER BY op.sequence_no, op.operation_id
        """,
        (object_id,),
    )
    relations = mysql_rows(
        """SELECT * FROM assembly_object_relations WHERE source_object_id=%s OR target_object_id=%s
           ORDER BY relation_type, relation_id""",
        (object_id, object_id),
    )
    assets = mysql_rows(
        """
        WITH RECURSIVE object_tree AS (
          SELECT object_id FROM assembly_objects WHERE object_id=%s
          UNION DISTINCT
          SELECT child.object_id FROM assembly_objects child JOIN object_tree parent ON child.parent_object_id=parent.object_id
        )
        SELECT av.*, a.asset_type,a.asset_name,ao.object_id AS applicable_object_id,
               mo.bucket,mo.object_key,mo.content_type,mo.size_bytes
        FROM asset_version_applicability ao
        JOIN object_tree ot ON ot.object_id=ao.object_id
        JOIN engineering_asset_versions av ON av.asset_version_id=ao.asset_version_id
        JOIN engineering_assets a ON a.asset_id=av.asset_id
        JOIN minio_objects mo ON mo.object_id=av.file_object_id
        ORDER BY av.asset_id,av.created_at DESC
        """,
        (object_id,),
    )
    parameters = mysql_rows(
        """
        SELECT DISTINCT ps.* FROM process_parameter_sets ps
        JOIN operation_parameter_bindings pb ON pb.parameter_set_id=ps.parameter_set_id
        JOIN operation_targets ot ON ot.operation_id=pb.operation_id
        WHERE ot.object_id=%s OR ot.object_id IN (SELECT object_id FROM assembly_objects WHERE parent_object_id=%s)
        ORDER BY ps.parameter_code,ps.created_at DESC
        """,
        (object_id, object_id),
    )
    capabilities = mysql_rows(
        """SELECT rc.*, e.equipment_name FROM resource_capabilities rc
           JOIN operation_resource_bindings rb ON rb.equipment_id=rc.equipment_id
           JOIN operation_targets ot ON ot.operation_id=rb.operation_id
           JOIN equipment e ON e.equipment_id=rc.equipment_id
           WHERE ot.object_id=%s OR ot.object_id IN (SELECT object_id FROM assembly_objects WHERE parent_object_id=%s)
           ORDER BY rc.equipment_id,rc.capability_type,rc.version_code""",
        (object_id, object_id),
    )
    statuses = mysql_rows(
        """SELECT DISTINCT s.* FROM resource_status_snapshots s
           JOIN operation_resource_bindings rb ON rb.equipment_id=s.equipment_id
           JOIN operation_targets ot ON ot.operation_id=rb.operation_id
           WHERE ot.object_id=%s OR ot.object_id IN (SELECT object_id FROM assembly_objects WHERE parent_object_id=%s)
           ORDER BY s.observed_at DESC""",
        (object_id, object_id),
    )
    facts = mysql_rows(
        """WITH RECURSIVE object_tree AS (
             SELECT object_id FROM assembly_objects WHERE object_id=%s
             UNION DISTINCT
             SELECT child.object_id FROM assembly_objects child JOIN object_tree parent ON child.parent_object_id=parent.object_id
           )
           SELECT f.* FROM extracted_facts f JOIN object_tree t ON t.object_id=f.subject_object_id
           ORDER BY f.created_at DESC""",
        (object_id,),
    )
    return {
        "object": jsonable(objects[0]),
        "children": _row_values(mysql_rows("SELECT * FROM assembly_objects WHERE parent_object_id=%s ORDER BY object_code", (object_id,))),
        "descendants": _row_values(mysql_rows(
            """WITH RECURSIVE object_tree AS (
                 SELECT object_id FROM assembly_objects WHERE object_id=%s
                 UNION DISTINCT
                 SELECT child.object_id FROM assembly_objects child
                 JOIN object_tree parent ON child.parent_object_id=parent.object_id
               ) SELECT o.* FROM assembly_objects o JOIN object_tree t ON t.object_id=o.object_id
               WHERE o.object_id<>%s ORDER BY o.object_id""", (object_id, object_id))),
        "relations": _row_values(relations),
        "operations": _row_values(operations),
        "assets": _row_values(assets),
        "parameter_sets": _row_values(parameters),
        "facts": _row_values(facts),
        "resource_capabilities": _row_values(capabilities),
        "resource_status": _row_values(statuses),
    }


def operation_context(operation_id: str) -> dict[str, Any] | None:
    operations = mysql_rows("SELECT * FROM process_operations WHERE operation_id=%s", (operation_id,))
    if not operations:
        return None
    return {
        "operation": jsonable(operations[0]),
        "targets": _row_values(mysql_rows(
            """SELECT t.*,o.object_type,o.object_name FROM operation_targets t
               JOIN assembly_objects o ON o.object_id=t.object_id
               WHERE t.operation_id=%s ORDER BY t.object_id""", (operation_id,))),
        "resources": _row_values(mysql_rows(
            "SELECT * FROM operation_resource_bindings WHERE operation_id=%s ORDER BY equipment_id", (operation_id,))),
        "assets": _row_values(mysql_rows(
            """SELECT DISTINCT av.*,ap.object_id AS applicable_object_id,mo.bucket,mo.object_key,mo.content_type,mo.size_bytes
               FROM object_bindings b JOIN engineering_asset_versions av ON av.file_object_id=b.file_object_id
               JOIN asset_version_applicability ap ON ap.asset_version_id=av.asset_version_id
               JOIN minio_objects mo ON mo.object_id=av.file_object_id
               WHERE b.business_object_kind='process_operation' AND b.business_object_id=%s
               ORDER BY av.asset_version_id,ap.object_id""", (operation_id,))),
    }


def resource_context(equipment_id: str) -> dict[str, Any] | None:
    equipment = mysql_rows("SELECT * FROM equipment WHERE equipment_id=%s", (equipment_id,))
    if not equipment:
        return None
    return {
        "equipment": jsonable(equipment[0]),
        "capabilities": _row_values(mysql_rows(
            "SELECT * FROM resource_capabilities WHERE equipment_id=%s ORDER BY capability_type,version_code", (equipment_id,))),
        **resource_status(equipment_id),
    }


def asset_versions(asset_id: str, version_code: str | None = None, object_id: str | None = None) -> dict[str, Any]:
    filters = ["av.asset_id=%s"]
    params = [asset_id]
    if version_code is not None:
        filters.append("av.version_code=%s")
        params.append(version_code)
    if object_id is not None:
        filters.append("EXISTS (SELECT 1 FROM asset_version_applicability scope WHERE scope.asset_version_id=av.asset_version_id AND scope.object_id=%s)")
        params.append(object_id)
    rows = mysql_rows(
        f"""
        SELECT av.*,a.asset_type,a.asset_name,mo.bucket,mo.object_key,mo.content_type,mo.size_bytes,
               GROUP_CONCAT(DISTINCT ap.object_id ORDER BY ap.object_id) AS applicable_object_ids
        FROM engineering_asset_versions av
        JOIN engineering_assets a ON a.asset_id=av.asset_id
        JOIN minio_objects mo ON mo.object_id=av.file_object_id
        LEFT JOIN asset_version_applicability ap ON ap.asset_version_id=av.asset_version_id
        WHERE {' AND '.join(filters)} GROUP BY av.asset_version_id ORDER BY av.created_at DESC,av.asset_version_id
        """,
        tuple(params),
    )
    return {"asset_id": asset_id, "versions": _row_values(rows)}


def list_facts(object_id: str | None = None, status: str | None = "PENDING") -> dict[str, Any]:
    clauses = []
    params: list[Any] = []
    if object_id:
        clauses.append("f.subject_object_id=%s")
        params.append(object_id)
    if status:
        normalized = status.upper()
        if normalized not in {"PENDING", "CONFIRMED", "REJECTED"}:
            raise ValueError("status must be PENDING, CONFIRMED or REJECTED")
        clauses.append("f.review_status=%s")
        params.append(normalized)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = mysql_rows(
        f"""SELECT f.*,a.asset_name FROM extracted_facts f
            LEFT JOIN engineering_asset_versions av ON av.asset_version_id=f.source_asset_version_id
            LEFT JOIN engineering_assets a ON a.asset_id=av.asset_id {where}
            ORDER BY f.created_at DESC""",
        tuple(params),
    )
    return {"items": _row_values(rows), "count": len(rows)}


def review_fact(fact_id: str, request: FactReviewRequest) -> dict[str, Any]:
    if request.confirm is not True:
        return {"ok": False, "executed": False, "message": "审核候选事实需要显式确认。"}
    if request.decision == "REJECTED" and not request.rejection_reason:
        raise ValueError("rejection_reason is required when rejecting a fact")
    conn = mysql.connector.connect(**mysql_config())
    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM extracted_facts WHERE fact_id=%s FOR UPDATE", (fact_id,))
        fact = cursor.fetchone()
        if not fact:
            raise LookupError(f"Candidate fact not found: {fact_id}")
        if fact["review_status"] != "PENDING":
            raise ValueError(f"Candidate fact already reviewed as {fact['review_status']}; create a new fact to correct it")
        value = request.corrected_value if request.corrected_value is not None else fact["value_json"]
        applicability = request.applicability if request.applicability is not None else fact["applicability_json"]
        cursor.execute(
            """
            UPDATE extracted_facts SET review_status=%s,reviewed_value_json=%s,applicability_json=%s,
              reviewer=%s,reviewed_at=NOW(3),rejection_reason=%s WHERE fact_id=%s AND review_status='PENDING'
            """,
            (request.decision, _dump(value), _dump(applicability), request.reviewer, request.rejection_reason, fact_id),
        )
        if request.decision == "CONFIRMED":
            _outbox(
                cursor,
                f"fact:{fact_id}:confirmed",
                "ConfirmedFact",
                fact_id,
                {"fact_id": fact_id, "subject_object_id": fact["subject_object_id"], "fact_type": fact["fact_type"]},
            )
        conn.commit()
        return {"ok": True, "fact_id": fact_id, "decision": request.decision, "outbox_created": request.decision == "CONFIRMED"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def refresh_resource(equipment_id: str, request: ResourceRefreshRequest) -> dict[str, Any]:
    if request.confirm is not True:
        return {"ok": False, "executed": False, "message": "刷新资源状态需要显式确认。"}
    equipment = mysql_rows("SELECT equipment_id,equipment_name FROM equipment WHERE equipment_id=%s", (equipment_id,))
    if not equipment:
        raise LookupError(f"Equipment not found: {equipment_id}")
    observed = datetime.now(timezone.utc)
    snapshot_id = f"RS-{uuid.uuid4().hex[:24]}"
    if request.simulate_failure:
        conn = mysql.connector.connect(**mysql_config())
        try:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO resource_status_snapshots(
                    snapshot_id,equipment_id,status,observed_at,expires_at,fetch_status,error_message,source_system
                    ) VALUES(%s,%s,NULL,%s,%s,'FAILED',%s,'simulated-resource-adapter')""",
                (snapshot_id, equipment_id, observed.replace(tzinfo=None), (observed + timedelta(seconds=request.ttl_seconds)).replace(tzinfo=None), "Simulated adapter failure"),
            )
            conn.commit()
        finally:
            conn.close()
        return {"ok": False, "snapshot_id": snapshot_id, "fetch_status": "FAILED", "error_message": "Simulated adapter failure", "current_status_updated": False}

    seed = int(hashlib.sha256(equipment_id.encode("utf-8")).hexdigest()[:8], 16)
    status = "AVAILABLE" if seed % 5 else "MAINTENANCE"
    expires = observed + timedelta(seconds=request.ttl_seconds)
    conn = mysql.connector.connect(**mysql_config())
    try:
        conn.start_transaction()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO resource_status_snapshots(
                snapshot_id,equipment_id,status,observed_at,expires_at,fetch_status,source_system
                ) VALUES(%s,%s,%s,%s,%s,'SUCCESS','simulated-resource-adapter')""",
            (snapshot_id, equipment_id, status, observed.replace(tzinfo=None), expires.replace(tzinfo=None)),
        )
        _outbox(cursor, f"resource-status:{snapshot_id}", "ResourceStatusSnapshot", snapshot_id, {
            "snapshot_id": snapshot_id, "equipment_id": equipment_id, "status": status,
            "observed_at": observed.isoformat(), "expires_at": expires.isoformat(), "fetch_status": "SUCCESS",
        })
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return {"ok": True, "snapshot_id": snapshot_id, "equipment_id": equipment_id, "status": status,
            "observed_at": observed.isoformat(), "expires_at": expires.isoformat(), "fetch_status": "SUCCESS", "is_stale": False}


def resource_status(equipment_id: str) -> dict[str, Any]:
    rows = mysql_rows(
        "SELECT * FROM resource_status_snapshots WHERE equipment_id=%s ORDER BY observed_at DESC LIMIT 20",
        (equipment_id,),
    )
    current = next((row for row in rows if row["fetch_status"] == "SUCCESS"), None)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    stale = bool(current and current["expires_at"] <= now)
    return {
        "equipment_id": equipment_id,
        "current": ({**jsonable(current), "is_stale": stale} if current else None),
        "latest_attempt": jsonable(rows[0]) if rows else None,
        "history": _row_values(rows),
    }


def _get_rows(cursor, sql: str, params: tuple[Any, ...]) -> list[dict[str, Any]]:
    cursor.execute(sql, params)
    return cursor.fetchall()


def create_snapshot(request: PlanningSnapshotCreate) -> dict[str, Any]:
    if request.confirm is not True:
        return {"ok": False, "executed": False, "message": "确认规划依据并创建不可变快照需要显式确认。"}
    version_id = resolve_version()
    if version_id != "DMO-V4":
        raise ValueError(f"Planning snapshots require active DMO-V4; active version is {version_id}")
    preflight = mapping_preflight(version_id)
    if not preflight.get("ok"):
        raise ValueError("Active ontology mappings are not healthy; snapshot refused")
    snapshot_id = f"PLAN-{uuid.uuid4().hex}"
    conn = mysql.connector.connect(**mysql_config())
    try:
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)
        if not _get_rows(cursor, "SELECT object_id FROM assembly_objects WHERE object_id=%s", (request.object_id,)):
            raise LookupError(f"Assembly object not found: {request.object_id}")
        scoped_objects = _get_rows(
            cursor,
            """WITH RECURSIVE object_tree AS (
                 SELECT object_id FROM assembly_objects WHERE object_id=%s
                 UNION DISTINCT
                 SELECT child.object_id FROM assembly_objects child JOIN object_tree parent ON child.parent_object_id=parent.object_id
               ) SELECT object_id FROM object_tree""",
            (request.object_id,),
        )
        scoped_object_ids = {str(row["object_id"]) for row in scoped_objects}
        operations = _get_rows(cursor, f"SELECT * FROM process_operations WHERE operation_id IN ({','.join(['%s'] * len(request.operation_ids))})" if request.operation_ids else "SELECT * FROM process_operations WHERE 1=0", tuple(request.operation_ids))
        if len(operations) != len(set(request.operation_ids)):
            raise ValueError("One or more operation_ids do not exist")
        if request.operation_ids:
            targets = _get_rows(cursor, f"SELECT * FROM operation_targets WHERE operation_id IN ({','.join(['%s'] * len(request.operation_ids))})", tuple(request.operation_ids))
            if not any(str(row["object_id"]) in scoped_object_ids for row in targets):
                raise ValueError("Selected operations do not target the selected assembly object")
        facts = _get_rows(cursor, f"SELECT * FROM extracted_facts WHERE fact_id IN ({','.join(['%s'] * len(request.fact_ids))}) FOR UPDATE" if request.fact_ids else "SELECT * FROM extracted_facts WHERE 1=0", tuple(request.fact_ids))
        if len(facts) != len(set(request.fact_ids)) or any(row["review_status"] != "CONFIRMED" for row in facts):
            raise ValueError("Every selected fact must exist and be CONFIRMED")
        if any(str(row["subject_object_id"]) not in scoped_object_ids for row in facts):
            raise ValueError("Selected facts must apply to the snapshot object")
        pending_facts = _get_rows(
            cursor,
            f"SELECT fact_id FROM extracted_facts WHERE subject_object_id IN ({','.join(['%s'] * len(scoped_object_ids))}) AND review_status='PENDING'",
            tuple(scoped_object_ids),
        )
        if pending_facts:
            raise ValueError(f"Object scope still has {len(pending_facts)} pending facts; review them before snapshot")
        assets = _get_rows(cursor, f"SELECT av.*,a.asset_name,a.asset_type FROM engineering_asset_versions av JOIN engineering_assets a ON a.asset_id=av.asset_id WHERE av.asset_version_id IN ({','.join(['%s'] * len(request.asset_version_ids))})" if request.asset_version_ids else "SELECT av.*,a.asset_name,a.asset_type FROM engineering_asset_versions av JOIN engineering_assets a ON a.asset_id=av.asset_id WHERE 1=0", tuple(request.asset_version_ids))
        if len(assets) != len(set(request.asset_version_ids)):
            raise ValueError("One or more selected asset versions do not exist")
        if assets:
            applicable = _get_rows(cursor, f"SELECT asset_version_id,object_id FROM asset_version_applicability WHERE asset_version_id IN ({','.join(['%s'] * len(request.asset_version_ids))})", tuple(request.asset_version_ids))
            applicable_versions = {row["asset_version_id"] for row in applicable if str(row["object_id"]) in scoped_object_ids}
            if applicable_versions != set(request.asset_version_ids):
                raise ValueError("Selected engineering asset versions are not applicable to the object")
        parameters = _get_rows(cursor, f"SELECT * FROM process_parameter_sets WHERE parameter_set_id IN ({','.join(['%s'] * len(request.parameter_set_ids))})" if request.parameter_set_ids else "SELECT * FROM process_parameter_sets WHERE 1=0", tuple(request.parameter_set_ids))
        if len(parameters) != len(set(request.parameter_set_ids)):
            raise ValueError("One or more parameter set versions do not exist")
        required_parameters = _get_rows(
            cursor,
            f"SELECT DISTINCT parameter_set_id FROM operation_parameter_bindings WHERE operation_id IN ({','.join(['%s'] * len(request.operation_ids))})" if request.operation_ids else "SELECT parameter_set_id FROM operation_parameter_bindings WHERE 1=0",
            tuple(request.operation_ids),
        )
        missing_parameters = {str(row["parameter_set_id"]) for row in required_parameters} - set(request.parameter_set_ids)
        if missing_parameters:
            raise ValueError(f"Snapshot must include parameter sets required by selected operations: {sorted(missing_parameters)}")
        resource_snapshots = _get_rows(cursor, f"SELECT * FROM resource_status_snapshots WHERE snapshot_id IN ({','.join(['%s'] * len(request.resource_snapshot_ids))}) FOR UPDATE" if request.resource_snapshot_ids else "SELECT * FROM resource_status_snapshots WHERE 1=0", tuple(request.resource_snapshot_ids))
        if len(resource_snapshots) != len(set(request.resource_snapshot_ids)):
            raise ValueError("One or more resource snapshots do not exist")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if any(row["fetch_status"] != "SUCCESS" or row["expires_at"] <= now for row in resource_snapshots):
            raise ValueError("Planning snapshots cannot use failed or expired resource states")
        required_resources = _get_rows(
            cursor,
            f"SELECT DISTINCT equipment_id FROM operation_resource_bindings WHERE operation_id IN ({','.join(['%s'] * len(request.operation_ids))})" if request.operation_ids else "SELECT equipment_id FROM operation_resource_bindings WHERE 1=0",
            tuple(request.operation_ids),
        )
        selected_equipment_ids = {str(row["equipment_id"]) for row in resource_snapshots}
        missing_resources = {str(row["equipment_id"]) for row in required_resources} - selected_equipment_ids
        if missing_resources:
            raise ValueError(f"Snapshot must include a fresh resource state for: {sorted(missing_resources)}")
        payload = {
            "snapshot_id": snapshot_id, "snapshot_code": request.snapshot_code,
            "object_id": request.object_id, "ontology_version_id": version_id,
            "mapping_fingerprint": preflight["mapping_fingerprint"],
            "operations": jsonable(operations), "assets": jsonable(assets),
            "parameter_sets": jsonable(parameters), "facts": jsonable(facts),
            "resource_snapshots": jsonable(resource_snapshots),
        }
        cursor.execute(
            """INSERT INTO planning_snapshots(
                snapshot_id,snapshot_code,object_id,ontology_version_id,mapping_fingerprint,
                snapshot_json,confirmed_by,confirmed_at,note
                ) VALUES(%s,%s,%s,%s,%s,%s,%s,NOW(3),%s)""",
            (snapshot_id, request.snapshot_code, request.object_id, version_id, preflight["mapping_fingerprint"], _dump(payload), request.confirmed_by, request.note),
        )
        items = []
        for item_type, rows in (("operation", operations), ("asset_version", assets), ("parameter_set", parameters), ("fact", facts), ("resource_snapshot", resource_snapshots)):
            for row in rows:
                ref_id = str(row.get("operation_id") or row.get("asset_version_id") or row.get("parameter_set_id") or row.get("fact_id") or row.get("snapshot_id"))
                items.append((snapshot_id, item_type, ref_id, _dump(row)))
        if items:
            cursor.executemany("INSERT INTO planning_snapshot_items(snapshot_id,item_type,item_ref_id,captured_json) VALUES(%s,%s,%s,%s)", items)
        _outbox(cursor, f"planning-snapshot:{snapshot_id}", "PlanningSnapshot", snapshot_id, {"snapshot_id": snapshot_id, "object_id": request.object_id, "snapshot_code": request.snapshot_code})
        conn.commit()
        return {"ok": True, "snapshot_id": snapshot_id, **payload}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_snapshot(snapshot_id: str) -> dict[str, Any] | None:
    rows = mysql_rows("SELECT * FROM planning_snapshots WHERE snapshot_id=%s", (snapshot_id,))
    if not rows:
        return None
    snapshot = rows[0]
    items = mysql_rows("SELECT item_type,item_ref_id,captured_json FROM planning_snapshot_items WHERE snapshot_id=%s ORDER BY item_type,item_ref_id", (snapshot_id,))
    return {"snapshot": jsonable(snapshot), "items": _row_values(items)}


def provenance(entity_kind: str, entity_id: str) -> dict[str, Any]:
    rows = mysql_rows(
        """SELECT source_system,source_record_id,source_version,source_locator,batch_id,created_at
           FROM source_identities WHERE entity_kind=%s AND entity_id=%s ORDER BY created_at""",
        (entity_kind, entity_id),
    )
    return {"entity_kind": entity_kind, "entity_id": entity_id, "sources": _row_values(rows)}
