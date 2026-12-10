from __future__ import annotations


def _add_column(cursor, table: str, column: str, definition: str) -> None:
    cursor.execute(
        """
        SELECT COUNT(*) AS count
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND COLUMN_NAME=%s
        """,
        (table, column),
    )
    if not cursor.fetchone()["count"]:
        cursor.execute(f"ALTER TABLE `{table}` ADD COLUMN `{column}` {definition}")


def _add_index(cursor, table: str, index: str, definition: str) -> None:
    cursor.execute(
        """
        SELECT COUNT(*) AS count
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s AND INDEX_NAME=%s
        """,
        (table, index),
    )
    if not cursor.fetchone()["count"]:
        cursor.execute(f"ALTER TABLE `{table}` ADD {definition}")


def upgrade(cursor) -> None:
    _add_column(cursor, "task", "last_event_time", "TIMESTAMP(3) NULL")
    _add_column(cursor, "equipment", "last_event_time", "TIMESTAMP(3) NULL")
    _add_column(cursor, "hole", "last_event_time", "TIMESTAMP(3) NULL")
    _add_column(cursor, "ingest_batches", "submission_iri", "VARCHAR(512) NULL")
    _add_index(
        cursor,
        "ingest_batches",
        "uq_ingest_submission_iri",
        "UNIQUE KEY uq_ingest_submission_iri (submission_iri)",
    )
    _add_column(cursor, "ingest_records", "input_iri", "VARCHAR(512) NULL")
    _add_column(cursor, "ingest_records", "input_type_iri", "VARCHAR(512) NULL")
    _add_column(cursor, "ingest_records", "event_time", "TIMESTAMP(3) NULL")
    _add_column(cursor, "ingest_records", "ontology_version_id", "VARCHAR(64) NULL")
    _add_column(cursor, "ingest_records", "source_ref_json", "JSON NULL")
    _add_column(cursor, "ingest_records", "relations_json", "JSON NULL")
    _add_column(cursor, "ingest_records", "content_json", "JSON NULL")
    _add_index(
        cursor,
        "ingest_records",
        "uq_ingest_record_input_iri",
        "UNIQUE KEY uq_ingest_record_input_iri (input_iri)",
    )
    _add_index(
        cursor,
        "ingest_records",
        "idx_ingest_record_entity_time",
        "KEY idx_ingest_record_entity_time (entity_type, entity_id, event_time)",
    )
    _add_index(
        cursor,
        "ingest_records",
        "idx_ingest_record_type_time",
        "KEY idx_ingest_record_type_time (input_type_iri(191), event_time)",
    )
