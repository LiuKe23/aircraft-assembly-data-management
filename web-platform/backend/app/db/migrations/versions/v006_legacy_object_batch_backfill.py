from __future__ import annotations


def upgrade(cursor) -> None:
    cursor.execute(
        """
        UPDATE minio_objects o
        JOIN ingest_records r
          ON r.entity_type='AttachmentBinding' AND r.entity_id=o.object_id
        SET o.batch_id=COALESCE(o.batch_id, r.batch_id)
        WHERE o.batch_id IS NULL
        """
    )
    cursor.execute(
        """
        UPDATE object_bindings b
        JOIN minio_objects o ON o.object_id=b.file_object_id
        SET b.batch_id=COALESCE(b.batch_id, o.batch_id)
        WHERE b.batch_id IS NULL AND o.batch_id IS NOT NULL
        """
    )
