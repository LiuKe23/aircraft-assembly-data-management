from __future__ import annotations

from app.core.config import settings
from app.services.legacy.data_access import run_cypher


GRAPH_SCHEMA_STATEMENTS = [
    (
        "drop_legacy_demo_entity_index",
        "DROP INDEX demo_entity_node_version IF EXISTS",
    ),
    (
        "uq_demo_entity_node_version",
        "CREATE CONSTRAINT uq_demo_entity_node_version IF NOT EXISTS "
        "FOR (n:DemoEntity) REQUIRE (n.node_id, n.ontology_version_id) IS UNIQUE",
    ),
    (
        "uq_outbox_event_id",
        "CREATE CONSTRAINT uq_outbox_event_id IF NOT EXISTS "
        "FOR (e:OutboxEvent) REQUIRE e.event_id IS UNIQUE",
    ),
    (
        "uq_projection_run_id",
        "CREATE CONSTRAINT uq_projection_run_id IF NOT EXISTS "
        "FOR (r:GraphProjectionRun) REQUIRE r.run_id IS UNIQUE",
    ),
    (
        "projection_run_version_status",
        "CREATE INDEX projection_run_version_status IF NOT EXISTS "
        "FOR (r:GraphProjectionRun) ON (r.version_id, r.status)",
    ),
    (
        "task_node_version",
        "CREATE INDEX task_node_version IF NOT EXISTS FOR (n:Task) ON (n.node_id, n.ontology_version_id)",
    ),
    (
        "equipment_node_version",
        "CREATE INDEX equipment_node_version IF NOT EXISTS FOR (n:Equipment) ON (n.node_id, n.ontology_version_id)",
    ),
    (
        "attachment_node_version",
        "CREATE INDEX attachment_node_version IF NOT EXISTS FOR (n:Attachment) ON (n.node_id, n.ontology_version_id)",
    ),
]


def ensure_graph_schema() -> dict[str, object]:
    applied: list[str] = []
    errors: list[dict[str, str]] = []
    for name, statement in GRAPH_SCHEMA_STATEMENTS:
        try:
            run_cypher(statement)
            applied.append(name)
        except Exception as exc:
            errors.append({"name": name, "error": str(exc)})
    if any(error["name"] == "uq_demo_entity_node_version" for error in errors):
        try:
            run_cypher(
                "CREATE INDEX demo_entity_node_version IF NOT EXISTS "
                "FOR (n:DemoEntity) ON (n.node_id, n.ontology_version_id)"
            )
        except Exception as exc:
            errors.append({"name": "restore_demo_entity_index", "error": str(exc)})
    try:
        from app.services.ontology_version_service import resolve_version

        runtime_version = resolve_version()
    except Exception:
        runtime_version = settings.ontology_version_id
    return {
        "ok": not errors,
        "database": settings.neo4j_database,
        "version": runtime_version,
        "applied": applied,
        "errors": errors,
    }
