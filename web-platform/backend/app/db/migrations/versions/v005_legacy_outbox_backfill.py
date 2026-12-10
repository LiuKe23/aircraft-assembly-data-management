from __future__ import annotations


def upgrade(cursor) -> None:
    cursor.execute(
        """
        UPDATE sync_outbox o
        JOIN ingest_records r
          ON r.record_id=COALESCE(
            o.record_id,
            JSON_UNQUOTE(JSON_EXTRACT(o.payload_json, '$.record_id'))
          )
        SET o.record_id=r.record_id,
            o.batch_id=COALESCE(o.batch_id, r.batch_id),
            o.event_key=COALESCE(o.event_key, CONCAT('legacy:', o.event_id))
        WHERE o.record_id IS NULL OR o.batch_id IS NULL OR o.event_key IS NULL
        """
    )
