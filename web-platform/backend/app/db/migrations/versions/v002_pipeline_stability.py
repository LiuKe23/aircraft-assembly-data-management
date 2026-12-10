from __future__ import annotations


def _column_exists(cursor, table: str, column: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*) AS n
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND COLUMN_NAME=%s
        """,
        (table, column),
    )
    return bool(cursor.fetchone()["n"])


def _index_exists(cursor, table: str, index_name: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*) AS n
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND INDEX_NAME=%s
        """,
        (table, index_name),
    )
    return bool(cursor.fetchone()["n"])


def _constraint_exists(cursor, constraint_name: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*) AS n
        FROM information_schema.REFERENTIAL_CONSTRAINTS
        WHERE CONSTRAINT_SCHEMA=DATABASE() AND CONSTRAINT_NAME=%s
        """,
        (constraint_name,),
    )
    return bool(cursor.fetchone()["n"])


def _add_column(cursor, table: str, column: str, ddl: str) -> None:
    if not _column_exists(cursor, table, column):
        cursor.execute(f"ALTER TABLE `{table}` ADD COLUMN {ddl}")


def _add_index(cursor, table: str, index_name: str, ddl: str) -> None:
    if not _index_exists(cursor, table, index_name):
        cursor.execute(f"ALTER TABLE `{table}` ADD {ddl}")


def _add_foreign_key(cursor, table: str, name: str, ddl: str, orphan_sql: str) -> None:
    if _constraint_exists(cursor, name):
        return
    cursor.execute(orphan_sql)
    if int(cursor.fetchone()["n"]) == 0:
        cursor.execute(f"ALTER TABLE `{table}` ADD CONSTRAINT `{name}` {ddl}")


def upgrade(cursor) -> None:
    _add_column(cursor, "ingest_batches", "schema_version", "schema_version VARCHAR(16) NOT NULL DEFAULT '1.0'")
    _add_column(cursor, "ingest_batches", "manifest_sha256", "manifest_sha256 CHAR(64) NULL")
    _add_column(cursor, "ingest_batches", "manifest_json", "manifest_json JSON NULL")
    _add_column(cursor, "ingest_batches", "compensation_status", "compensation_status VARCHAR(32) NULL")
    _add_column(cursor, "ingest_batches", "completed_at", "completed_at TIMESTAMP NULL")
    _add_index(cursor, "ingest_batches", "idx_ingest_batch_status_updated", "KEY idx_ingest_batch_status_updated (status, updated_at)")

    _add_column(cursor, "minio_objects", "batch_id", "batch_id VARCHAR(96) NULL")
    _add_column(cursor, "minio_objects", "sha256", "sha256 CHAR(64) NULL")
    _add_column(cursor, "minio_objects", "object_status", "object_status VARCHAR(32) NOT NULL DEFAULT 'COMMITTED'")
    _add_column(cursor, "minio_objects", "staging_object_key", "staging_object_key VARCHAR(512) NULL")
    _add_index(cursor, "minio_objects", "idx_minio_batch_status", "KEY idx_minio_batch_status (batch_id, object_status)")

    _add_column(cursor, "object_bindings", "batch_id", "batch_id VARCHAR(96) NULL")
    _add_index(cursor, "object_bindings", "idx_object_binding_batch", "KEY idx_object_binding_batch (batch_id)")

    _add_column(cursor, "sync_outbox", "batch_id", "batch_id VARCHAR(96) NULL")
    _add_column(cursor, "sync_outbox", "record_id", "record_id VARCHAR(128) NULL")
    _add_column(cursor, "sync_outbox", "event_key", "event_key VARCHAR(255) NULL")
    _add_column(cursor, "sync_outbox", "available_at", "available_at TIMESTAMP(3) NULL DEFAULT CURRENT_TIMESTAMP(3)")
    _add_column(cursor, "sync_outbox", "lease_owner", "lease_owner VARCHAR(64) NULL")
    _add_column(cursor, "sync_outbox", "lease_expires_at", "lease_expires_at TIMESTAMP(3) NULL")
    _add_column(cursor, "sync_outbox", "last_attempt_at", "last_attempt_at TIMESTAMP(3) NULL")
    _add_index(cursor, "sync_outbox", "uq_sync_event_key", "UNIQUE KEY uq_sync_event_key (event_key)")
    _add_index(cursor, "sync_outbox", "idx_sync_claim", "KEY idx_sync_claim (sync_status, available_at, lease_expires_at, event_id)")
    _add_index(cursor, "sync_outbox", "idx_sync_batch", "KEY idx_sync_batch (batch_id, event_id)")

    _add_foreign_key(
        cursor,
        "ingest_records",
        "fk_ingest_record_batch",
        "FOREIGN KEY (batch_id) REFERENCES ingest_batches(batch_id) ON DELETE CASCADE",
        """
        SELECT COUNT(*) AS n FROM ingest_records r
        LEFT JOIN ingest_batches b ON b.batch_id=r.batch_id
        WHERE b.batch_id IS NULL
        """,
    )
    _add_foreign_key(
        cursor,
        "object_bindings",
        "fk_object_binding_file",
        "FOREIGN KEY (file_object_id) REFERENCES minio_objects(object_id) ON DELETE CASCADE",
        """
        SELECT COUNT(*) AS n FROM object_bindings b
        LEFT JOIN minio_objects o ON o.object_id=b.file_object_id
        WHERE o.object_id IS NULL
        """,
    )
