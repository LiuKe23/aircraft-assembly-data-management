from __future__ import annotations

from app.services.ingest_service import neo4j_endpoint_available
from app.services.legacy.data_access import mysql_rows, run_cypher, safe_call
from app.services.ontology_version_service import resolve_version


def summary() -> dict:
    mysql_summary = safe_call(
        lambda: {
            "tasks": mysql_rows("SELECT COUNT(*) AS n FROM task")[0]["n"],
            "outbox_synced": mysql_rows("SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='SYNCED'")[0]["n"],
            "outbox_failed": mysql_rows("SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='FAILED'")[0]["n"],
            "outbox_dead": mysql_rows("SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='DEAD'")[0]["n"],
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
        lambda exc: {"error": str(exc), "tasks": 0, "outbox_synced": 0, "outbox_failed": 0, "outbox_dead": 0, "minio_objects": 0, "recent_events": []},
    )
    graph_stats = (
        safe_call(
            lambda: run_cypher(
                """
                MATCH (n:DemoEntity {ontology_version_id:$version_id})
                WITH count(n) AS nodes
                OPTIONAL MATCH (:DemoEntity {ontology_version_id:$version_id})-[r {ontology_version_id:$version_id}]->(:DemoEntity {ontology_version_id:$version_id})
                RETURN nodes, count(r) AS edges
                """,
                version_id=resolve_version(),
            )[0],
            lambda exc: {"error": str(exc), "nodes": 0, "edges": 0},
        )
        if neo4j_endpoint_available()
        else {"error": f"Neo4j endpoint is not reachable: {settings.neo4j_uri}", "nodes": 0, "edges": 0}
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
