from __future__ import annotations

from app.services.legacy.data_access import mysql_rows, run_cypher, safe_call


def summary() -> dict:
    mysql_summary = safe_call(
        lambda: {
            "tasks": mysql_rows("SELECT COUNT(*) AS n FROM tasks")[0]["n"],
            "outbox_synced": mysql_rows("SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='SYNCED'")[0]["n"],
            "outbox_failed": mysql_rows("SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='FAILED'")[0]["n"],
            "minio_objects": mysql_rows("SELECT COUNT(*) AS n FROM minio_objects")[0]["n"],
            "recent_events": mysql_rows(
                """
                SELECT event_id, entity_type, entity_id, operation, sync_status, latency_ms, created_at, synced_at
                FROM sync_outbox
                ORDER BY event_id DESC
                LIMIT 10
                """
            ),
        },
        lambda exc: {"error": str(exc), "tasks": 0, "outbox_synced": 0, "outbox_failed": 0, "minio_objects": 0, "recent_events": []},
    )
    graph_stats = safe_call(
        lambda: run_cypher(
            """
            MATCH (n:DemoEntity {ontology_version_id:'DMO-V1'})
            WITH count(n) AS nodes
            MATCH (:DemoEntity)-[r {ontology_version_id:'DMO-V1'}]->(:DemoEntity)
            RETURN nodes, count(r) AS edges
            """
        )[0],
        lambda exc: {"error": str(exc), "nodes": 0, "edges": 0},
    )
    files = safe_call(
        lambda: mysql_rows(
            """
            SELECT object_id, bucket, object_key, content_type, size_bytes, storage_url
            FROM minio_objects
            ORDER BY bucket, object_key
            LIMIT 30
            """
        ),
        lambda exc: [],
    )
    return {"mysql": mysql_summary, "neo4j": graph_stats, "files": files}


def sync_events(limit: int = 30) -> list[dict]:
    return safe_call(
        lambda: mysql_rows(
            """
            SELECT event_id, entity_type, entity_id, operation, sync_status, latency_ms, created_at, synced_at
            FROM sync_outbox
            ORDER BY event_id DESC
            LIMIT %s
            """,
            (limit,),
        ),
        lambda exc: [],
    )
