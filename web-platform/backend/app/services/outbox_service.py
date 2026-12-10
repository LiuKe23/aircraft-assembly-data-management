from __future__ import annotations

import json
import uuid
from typing import Any

import mysql.connector

from app.core.config import settings
from app.db.graph_schema import ensure_graph_schema
from app.services.ingest_service import neo4j_endpoint_available
from app.services.legacy.data_access import mysql_config, neo4j_session
from app.services.mapping_executor import (
    MappingBundle,
    load_mapping_bundle,
    project_event_from_mappings,
)
from app.services.ontology_version_service import resolve_version


CORE_ENTITY_TYPES = {
    "Task",
    "Equipment",
    "HoleFeature",
    "ProcessSampleSummary",
    "AttachmentBinding",
}


def _parse_payload(raw: Any) -> dict[str, Any]:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return raw
    return json.loads(str(raw))


def _claim_events(limit: int) -> tuple[str, list[dict[str, Any]]]:
    safe_limit = max(1, min(int(limit), 250))
    lease_owner = uuid.uuid4().hex
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        conn.start_transaction()
        cursor.execute(
            """
            UPDATE sync_outbox
            SET sync_status=CASE WHEN retry_count+1>=%s THEN 'DEAD' ELSE 'FAILED' END,
                retry_count=retry_count+1,
                error_message='Outbox processing lease expired',
                available_at=NOW(3), lease_owner=NULL, lease_expires_at=NULL
            WHERE sync_status='PROCESSING' AND lease_expires_at<NOW(3)
            """,
            (settings.outbox_max_retries,),
        )
        cursor.execute(
            "UPDATE sync_outbox SET sync_status='DEAD', available_at=NULL WHERE sync_status='FAILED' AND retry_count>=%s",
            (settings.outbox_max_retries,),
        )
        cursor.execute(
            f"""
            SELECT o.event_id
            FROM sync_outbox o
            LEFT JOIN ingest_batches b ON b.batch_id=o.batch_id
            WHERE o.synced_at IS NULL
              AND o.sync_status IN ('PENDING','FAILED')
              AND COALESCE(o.available_at, o.created_at)<=NOW(3)
              AND (o.batch_id IS NULL OR b.status IN ('COMMITTED','ACCEPTED'))
            ORDER BY o.event_id
            LIMIT {safe_limit}
            FOR UPDATE SKIP LOCKED
            """
        )
        event_ids = [int(row["event_id"]) for row in cursor.fetchall()]
        if not event_ids:
            conn.commit()
            return lease_owner, []
        placeholders = ",".join(["%s"] * len(event_ids))
        cursor.execute(
            f"""
            UPDATE sync_outbox
            SET sync_status='PROCESSING', lease_owner=%s,
                lease_expires_at=DATE_ADD(NOW(3), INTERVAL %s SECOND),
                last_attempt_at=NOW(3)
            WHERE event_id IN ({placeholders})
            """,
            (lease_owner, settings.outbox_lease_seconds, *event_ids),
        )
        conn.commit()
        cursor.execute(
            f"""
            SELECT event_id, batch_id, record_id, event_key, entity_type, entity_id,
                   operation, payload_json, created_at, retry_count
            FROM sync_outbox
            WHERE lease_owner=%s AND sync_status='PROCESSING' AND event_id IN ({placeholders})
            ORDER BY event_id
            """,
            (lease_owner, *event_ids),
        )
        return lease_owner, cursor.fetchall()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _mark_synced(event_id: int, lease_owner: str) -> None:
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE sync_outbox
            SET synced_at=NOW(), sync_status='SYNCED', error_message=NULL,
                latency_ms=TIMESTAMPDIFF(MICROSECOND, created_at, NOW(3)) DIV 1000,
                lease_owner=NULL, lease_expires_at=NULL, available_at=NULL
            WHERE event_id=%s AND lease_owner=%s AND sync_status='PROCESSING'
            """,
            (event_id, lease_owner),
        )
        if cursor.rowcount != 1:
            raise RuntimeError(f"Lost outbox lease for event {event_id}")
        conn.commit()
    finally:
        conn.close()


def _mark_failed(event: dict[str, Any], lease_owner: str, error: str) -> str:
    retry_count = int(event.get("retry_count") or 0) + 1
    status = "DEAD" if retry_count >= settings.outbox_max_retries else "FAILED"
    backoff_seconds = min(300, 2 ** min(retry_count, 8))
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE sync_outbox
            SET sync_status=%s, retry_count=%s, error_message=%s,
                available_at=CASE WHEN %s='FAILED'
                  THEN DATE_ADD(NOW(3), INTERVAL %s SECOND) ELSE NULL END,
                lease_owner=NULL, lease_expires_at=NULL
            WHERE event_id=%s AND lease_owner=%s AND sync_status='PROCESSING'
            """,
            (status, retry_count, error[:4000], status, backoff_seconds, event["event_id"], lease_owner),
        )
        conn.commit()
        return status
    finally:
        conn.close()


def sync_mysql_once(confirm: bool = False, limit: int = 250) -> dict[str, Any]:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改图谱，需要确认后执行。"}
    if not neo4j_endpoint_available():
        return {
            "executed": False,
            "message": f"Neo4j 不可达：{settings.neo4j_uri}，未领取 outbox 事件。",
        }
    graph_schema = ensure_graph_schema()
    if not graph_schema["ok"]:
        return {
            "executed": False,
            "message": "Neo4j 索引或约束未就绪，未领取 outbox 事件。",
            "graph_schema": graph_schema,
        }
    try:
        version_id = resolve_version()
        mapping_bundle = load_mapping_bundle(version_id)
    except Exception as exc:
        return {
            "executed": False,
            "message": f"读取本体映射失败，未领取 outbox 事件：{exc}",
            "error": str(exc),
        }
    try:
        lease_owner, events = _claim_events(limit)
    except Exception as exc:
        return {"executed": False, "message": f"领取 MySQL outbox 事件失败：{exc}", "error": str(exc)}

    results: list[dict[str, Any]] = []
    synced = 0
    failed = 0
    dead = 0
    for event in events:
        try:
            projection = _apply_event(event, mapping_bundle, version_id)
            _mark_synced(int(event["event_id"]), lease_owner)
            synced += 1
            results.append(
                {
                    "event_id": event["event_id"],
                    "status": "SYNCED",
                    "applied": projection["applied"],
                    "projection": projection,
                }
            )
        except Exception as exc:
            failed += 1
            status = _mark_failed(event, lease_owner, str(exc))
            dead += int(status == "DEAD")
            results.append({"event_id": event["event_id"], "status": status, "error": str(exc)})
    return {
        "executed": True,
        "message": f"已同步 {synced} 条 MySQL outbox 事件，失败 {failed} 条，死信 {dead} 条。",
        "claimed": len(events),
        "synced": synced,
        "failed": failed,
        "dead": dead,
        "results": results,
    }


def _apply_event(
    event: dict[str, Any],
    mapping_bundle: MappingBundle,
    version_id: str,
) -> dict[str, Any]:
    payload = _parse_payload(event.get("payload_json"))
    event = {**event, "projection_event_time": payload.get("event_time")}
    with neo4j_session() as session:
        return session.execute_write(
            _apply_event_transaction,
            event,
            payload,
            mapping_bundle,
            version_id,
        )


def _apply_event_transaction(
    tx,
    event: dict[str, Any],
    payload: dict[str, Any],
    mapping_bundle: MappingBundle,
    version_id: str,
) -> dict[str, Any]:
    entity_type = event["entity_type"]
    core_projection = entity_type in CORE_ENTITY_TYPES
    if entity_type == "Task":
        _project_task(tx, event, payload, version_id)
    elif entity_type == "Equipment":
        _project_equipment(tx, event, payload, version_id)
    elif entity_type == "HoleFeature":
        _project_hole(tx, event, payload, version_id)
    elif entity_type == "ProcessSampleSummary":
        _project_sample_summary(tx, event, payload, version_id)
    else:
        if entity_type == "AttachmentBinding":
            _project_attachment(tx, event, payload, version_id)

    mapping_result = project_event_from_mappings(
        tx,
        event,
        version_id,
        mapping_bundle,
    )
    matched_mappings = (
        mapping_result["matched_class_mappings"]
        + mapping_result["matched_relation_mappings"]
    )
    if not core_projection and matched_mappings == 0:
        raise ValueError(
            f"Outbox entity_type {entity_type} 没有核心投影器，也没有匹配的增量映射"
        )

    return {
        "applied": True,
        "core_projection": core_projection,
        **mapping_result,
    }


def _base_params(event: dict[str, Any], version_id: str) -> dict[str, Any]:
    return {
        "event_id": int(event["event_id"]),
        "node_id": str(event["entity_id"]),
        "version_id": version_id,
        "event_time": event.get("projection_event_time"),
    }


def _project_task(tx, event: dict[str, Any], payload: dict[str, Any], version_id: str) -> None:
    params = {
        **_base_params(event, version_id),
        "product_id": payload.get("productID") or payload.get("product_id") or f"PRODUCT-{event['entity_id']}",
        "label": payload.get("taskCode") or str(event["entity_id"]),
        "progress": payload.get("progress"),
        "status": payload.get("status"),
    }
    if event.get("operation") == "DELETE":
        tx.run(
            "MATCH (t:DemoEntity:Task {node_id:$node_id, ontology_version_id:$version_id}) DETACH DELETE t",
            **params,
        ).consume()
        return
    tx.run(
        """
        MERGE (p:DemoEntity:Product {node_id:$product_id, ontology_version_id:$version_id})
        ON CREATE SET p.label=$product_id
        WITH p
        MERGE (t:DemoEntity:Task {node_id:$node_id, ontology_version_id:$version_id})
        WITH p, t, CASE
          WHEN $event_time IS NULL THEN coalesce(t.last_outbox_event_id,0)<$event_id
          WHEN t.last_event_time IS NULL THEN coalesce(t.last_outbox_event_id,0)<$event_id
          WHEN datetime($event_time)>datetime(t.last_event_time) THEN true
          WHEN datetime($event_time)=datetime(t.last_event_time) THEN coalesce(t.last_outbox_event_id,0)<$event_id
          ELSE false END AS current
        SET t.label=CASE WHEN current THEN $label ELSE t.label END,
            t.progress=CASE WHEN current THEN $progress ELSE t.progress END,
            t.status=CASE WHEN current THEN $status ELSE t.status END,
            t.product_id=CASE WHEN current THEN $product_id ELSE t.product_id END,
            t.updated_at=CASE WHEN current THEN toString(datetime()) ELSE t.updated_at END,
            t.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE t.last_outbox_event_id END,
            t.last_event_time=CASE WHEN current THEN $event_time ELSE t.last_event_time END
        MERGE (t)-[:operatesOn {ontology_version_id:$version_id}]->(p)
        """,
        **params,
    ).consume()


def _project_equipment(tx, event: dict[str, Any], payload: dict[str, Any], version_id: str) -> None:
    if payload.get("profile_only"):
        tx.run(
            """
            MERGE (e:DemoEntity:Equipment {node_id:$node_id, ontology_version_id:$version_id})
            ON CREATE SET e.status=$status
            SET e.label=$label
            """,
            **_base_params(event, version_id),
            label=payload["equipment_name"],
            status=payload.get("status", "UNKNOWN"),
        ).consume()
        return
    tx.run(
        """
        MERGE (e:DemoEntity:Equipment {node_id:$node_id, ontology_version_id:$version_id})
        WITH e, CASE
          WHEN $event_time IS NULL THEN coalesce(e.last_outbox_event_id,0)<$event_id
          WHEN e.last_event_time IS NULL THEN coalesce(e.last_outbox_event_id,0)<$event_id
          WHEN datetime($event_time)>datetime(e.last_event_time) THEN true
          WHEN datetime($event_time)=datetime(e.last_event_time) THEN coalesce(e.last_outbox_event_id,0)<$event_id
          ELSE false END AS current
        SET e.label=CASE WHEN current THEN $label ELSE e.label END,
            e.status=CASE WHEN current THEN $status ELSE e.status END,
            e.capability=CASE WHEN current THEN coalesce($capability,e.capability) ELSE e.capability END,
            e.updated_at=CASE WHEN current THEN toString(datetime()) ELSE e.updated_at END,
            e.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE e.last_outbox_event_id END,
            e.last_event_time=CASE WHEN current THEN $event_time ELSE e.last_event_time END
        """,
        **_base_params(event, version_id),
        label=payload.get("equipment_name") or str(event["entity_id"]),
        status=payload.get("status", "UNKNOWN"),
        capability=payload.get("capability"),
    ).consume()


def _project_hole(tx, event: dict[str, Any], payload: dict[str, Any], version_id: str) -> None:
    tx.run(
        """
        MERGE (h:DemoEntity:HoleFeature {node_id:$node_id, ontology_version_id:$version_id})
        WITH h, CASE
          WHEN $event_time IS NULL THEN coalesce(h.last_outbox_event_id,0)<$event_id
          WHEN h.last_event_time IS NULL THEN coalesce(h.last_outbox_event_id,0)<$event_id
          WHEN datetime($event_time)>datetime(h.last_event_time) THEN true
          WHEN datetime($event_time)=datetime(h.last_event_time) THEN coalesce(h.last_outbox_event_id,0)<$event_id
          ELSE false END AS current
        SET h.label=CASE WHEN current THEN $label ELSE h.label END,
            h.hole_id=CASE WHEN current THEN $hole_id ELSE h.hole_id END,
            h.domain_id=CASE WHEN current THEN $domain_id ELSE h.domain_id END,
            h.diameter_mm=CASE WHEN current THEN $diameter_mm ELSE h.diameter_mm END,
            h.quality_status=CASE WHEN current THEN $quality_status ELSE h.quality_status END,
            h.updated_at=CASE WHEN current THEN toString(datetime()) ELSE h.updated_at END,
            h.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE h.last_outbox_event_id END,
            h.last_event_time=CASE WHEN current THEN $event_time ELSE h.last_event_time END
        WITH h
        OPTIONAL MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id, ontology_version_id:$version_id})
        FOREACH (_ IN CASE WHEN d IS NULL THEN [] ELSE [1] END |
          MERGE (d)-[:contains {ontology_version_id:$version_id}]->(h)
        )
        """,
        **_base_params(event, version_id),
        label=f"Hole {payload.get('hole_id') or event['entity_id']}",
        hole_id=payload.get("hole_id"),
        domain_id=payload.get("domain_id"),
        diameter_mm=payload.get("diameter_mm"),
        quality_status=payload.get("quality_status"),
    ).consume()


def _project_sample_summary(tx, event: dict[str, Any], payload: dict[str, Any], version_id: str) -> None:
    key = payload.get("business_key") or {}
    latest = payload.get("latest") or {}
    tx.run(
        """
        MERGE (d:DemoEntity:TaskDomain {node_id:$domain_id, ontology_version_id:$version_id})
        WITH d, CASE
          WHEN d.latest_sample_time IS NULL THEN true
          WHEN $sample_time IS NULL THEN false
          WHEN datetime($sample_time)>datetime(d.latest_sample_time) THEN true
          WHEN datetime($sample_time)=datetime(d.latest_sample_time)
            THEN coalesce(d.last_outbox_event_id,0)<$event_id
          ELSE false
        END AS current
        SET d.label=coalesce(d.label,$domain_id),
            d.latest_sample_time=CASE WHEN current THEN $sample_time ELSE d.latest_sample_time END,
            d.latest_spindle_speed=CASE WHEN current THEN $spindle_speed ELSE d.latest_spindle_speed END,
            d.latest_feed_speed=CASE WHEN current THEN $feed_speed ELSE d.latest_feed_speed END,
            d.latest_temperature=CASE WHEN current THEN $temperature ELSE d.latest_temperature END,
            d.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE d.last_outbox_event_id END,
            d.last_event_time=CASE WHEN current THEN $sample_time ELSE d.last_event_time END
        WITH d
        OPTIONAL MATCH (t:DemoEntity:Task {node_id:$task_id, ontology_version_id:$version_id})
        FOREACH (_ IN CASE WHEN t IS NULL THEN [] ELSE [1] END |
          MERGE (d)-[:belongsTo {ontology_version_id:$version_id}]->(t)
        )
        WITH d
        OPTIONAL MATCH (e:DemoEntity:Equipment {node_id:$equipment_id, ontology_version_id:$version_id})
        FOREACH (_ IN CASE WHEN e IS NULL THEN [] ELSE [1] END |
          MERGE (d)-[:allocatedTo {ontology_version_id:$version_id}]->(e)
        )
        """,
        event_id=int(event["event_id"]),
        event_time=event.get("projection_event_time"),
        version_id=version_id,
        domain_id=key.get("domain_id") or str(event["entity_id"]),
        task_id=key.get("task_id"),
        equipment_id=key.get("equipment_id"),
        sample_time=payload.get("sample_time") or payload.get("event_time"),
        spindle_speed=latest.get("spindle_speed"),
        feed_speed=latest.get("feed_speed"),
        temperature=latest.get("temperature"),
    ).consume()


def _project_attachment(tx, event: dict[str, Any], payload: dict[str, Any], version_id: str) -> None:
    labels = {
        "geometry_model": "DigitalModel",
        "process_document": "ProcessDocument",
        "quality_image": "Image",
        "ontology_file": "OntologyFile",
    }
    label = labels.get(payload.get("file_usage"), "Attachment")
    tx.run(
        f"""
        MERGE (o:DemoEntity {{node_id:$node_id, ontology_version_id:$version_id}})
        SET o:ObjectResource:Attachment:{label}
        WITH o, CASE
          WHEN $event_time IS NULL THEN coalesce(o.last_outbox_event_id,0)<$event_id
          WHEN o.last_event_time IS NULL THEN coalesce(o.last_outbox_event_id,0)<$event_id
          WHEN datetime($event_time)>datetime(o.last_event_time) THEN true
          WHEN datetime($event_time)=datetime(o.last_event_time) THEN coalesce(o.last_outbox_event_id,0)<$event_id
          ELSE false END AS current
        SET o.label=CASE WHEN current THEN $object_key ELSE o.label END,
            o.file_usage=CASE WHEN current THEN $file_usage ELSE o.file_usage END,
            o.bucket=CASE WHEN current THEN $bucket ELSE o.bucket END,
            o.object_key=CASE WHEN current THEN $object_key ELSE o.object_key END,
            o.content_type=CASE WHEN current THEN $content_type ELSE o.content_type END,
            o.size_bytes=CASE WHEN current THEN $size_bytes ELSE o.size_bytes END,
            o.sha256=CASE WHEN current THEN $sha256 ELSE o.sha256 END,
            o.storage_url=CASE WHEN current THEN $storage_url ELSE o.storage_url END,
            o.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE o.last_outbox_event_id END,
            o.last_event_time=CASE WHEN current THEN $event_time ELSE o.last_event_time END
        WITH o
        MATCH (owner:DemoEntity {{node_id:$owner_id, ontology_version_id:$version_id}})
        MERGE (owner)-[:hasAttachment {{ontology_version_id:$version_id}}]->(o)
        """,
        **_base_params(event, version_id),
        object_key=payload.get("object_key"),
        file_usage=payload.get("file_usage"),
        bucket=payload.get("bucket"),
        content_type=payload.get("content_type"),
        size_bytes=payload.get("size_bytes"),
        sha256=payload.get("sha256"),
        storage_url=payload.get("storage_url"),
        owner_id=(
            payload.get("business_object_id")
            if payload.get("business_object_kind") in {
                "product", "product_batch", "task_domain", "hole", "assembly_object", "process_operation"
            }
            else None
        ),
    ).consume()
