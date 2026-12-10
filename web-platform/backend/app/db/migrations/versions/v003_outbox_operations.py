from __future__ import annotations

from app.db.migrations.versions.v002_pipeline_stability import (
    _add_column,
    _add_foreign_key,
    _add_index,
)


def upgrade(cursor) -> None:
    _add_column(cursor, "sync_outbox", "latency_ms", "latency_ms BIGINT NULL")
    _add_index(cursor, "ingest_records", "idx_ingest_record_batch_status", "KEY idx_ingest_record_batch_status (batch_id, status)")
    _add_index(cursor, "sync_outbox", "idx_sync_batch_status", "KEY idx_sync_batch_status (batch_id, sync_status, event_id)")

    _add_foreign_key(
        cursor,
        "minio_objects",
        "fk_minio_object_batch",
        "FOREIGN KEY (batch_id) REFERENCES ingest_batches(batch_id) ON DELETE SET NULL",
        """
        SELECT COUNT(*) AS n FROM minio_objects o
        LEFT JOIN ingest_batches b ON b.batch_id=o.batch_id
        WHERE o.batch_id IS NOT NULL AND b.batch_id IS NULL
        """,
    )
    _add_foreign_key(
        cursor,
        "object_bindings",
        "fk_object_binding_batch",
        "FOREIGN KEY (batch_id) REFERENCES ingest_batches(batch_id) ON DELETE SET NULL",
        """
        SELECT COUNT(*) AS n FROM object_bindings o
        LEFT JOIN ingest_batches b ON b.batch_id=o.batch_id
        WHERE o.batch_id IS NOT NULL AND b.batch_id IS NULL
        """,
    )
    _add_foreign_key(
        cursor,
        "sync_outbox",
        "fk_sync_outbox_batch",
        "FOREIGN KEY (batch_id) REFERENCES ingest_batches(batch_id) ON DELETE SET NULL",
        """
        SELECT COUNT(*) AS n FROM sync_outbox o
        LEFT JOIN ingest_batches b ON b.batch_id=o.batch_id
        WHERE o.batch_id IS NOT NULL AND b.batch_id IS NULL
        """,
    )
