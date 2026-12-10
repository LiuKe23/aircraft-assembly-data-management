from __future__ import annotations

import mysql.connector

from app.db.migrations.versions import (
    v001_ingest_pipeline,
    v002_pipeline_stability,
    v003_outbox_operations,
    v004_minio_location_uniqueness,
    v005_legacy_outbox_backfill,
    v006_legacy_object_batch_backfill,
    v007_guard_legacy_outbox_triggers,
    v008_process_master,
    v009_assembly_read_model,
    v010_planning_integration,
    v011_jsonld_event_documents,
    v012_semantic_candidates,
)
from app.services.legacy.data_access import mysql_config


MIGRATIONS = [
    ("001", "ingest_pipeline", v001_ingest_pipeline.upgrade),
    ("002", "pipeline_stability", v002_pipeline_stability.upgrade),
    ("003", "outbox_operations", v003_outbox_operations.upgrade),
    ("004", "minio_location_uniqueness", v004_minio_location_uniqueness.upgrade),
    ("005", "legacy_outbox_backfill", v005_legacy_outbox_backfill.upgrade),
    ("006", "legacy_object_batch_backfill", v006_legacy_object_batch_backfill.upgrade),
    ("007", "guard_legacy_outbox_triggers", v007_guard_legacy_outbox_triggers.upgrade),
    ("008", "process_master", v008_process_master.upgrade),
    ("009", "assembly_read_model", v009_assembly_read_model.upgrade),
    ("010", "planning_integration", v010_planning_integration.upgrade),
    ("011", "jsonld_event_documents", v011_jsonld_event_documents.upgrade),
    ("012", "semantic_candidates", v012_semantic_candidates.upgrade),
]


def apply_migrations() -> list[str]:
    conn = mysql.connector.connect(**mysql_config())
    applied: list[str] = []
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
              version VARCHAR(32) PRIMARY KEY,
              name VARCHAR(128) NOT NULL,
              applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) DEFAULT CHARSET=utf8mb4
            """
        )
        conn.commit()
        cursor.execute("SELECT version FROM schema_migrations")
        existing = {str(row["version"]) for row in cursor.fetchall()}
        for version, name, upgrade in MIGRATIONS:
            if version in existing:
                continue
            upgrade(cursor)
            cursor.execute(
                "INSERT INTO schema_migrations(version, name) VALUES(%s, %s)",
                (version, name),
            )
            conn.commit()
            applied.append(version)
        return applied
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def migration_status() -> dict[str, object]:
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT version, name, applied_at
            FROM schema_migrations
            ORDER BY version
            """
        )
        rows = cursor.fetchall()
        expected = [version for version, _, _ in MIGRATIONS]
        installed = [str(row["version"]) for row in rows]
        return {
            "current": installed[-1] if installed else None,
            "expected": expected[-1] if expected else None,
            "pending": [version for version in expected if version not in installed],
            "applied": rows,
        }
    finally:
        conn.close()
