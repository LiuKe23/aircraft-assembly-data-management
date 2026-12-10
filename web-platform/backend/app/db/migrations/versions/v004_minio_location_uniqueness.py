from __future__ import annotations

from app.db.migrations.versions.v002_pipeline_stability import _add_column, _add_index


def upgrade(cursor) -> None:
    _add_column(cursor, "minio_objects", "location_hash", "location_hash CHAR(64) NULL")
    cursor.execute(
        """
        UPDATE minio_objects o
        LEFT JOIN (
          SELECT bucket, object_key
          FROM minio_objects
          GROUP BY bucket, object_key
          HAVING COUNT(*) > 1
        ) duplicate_location
          ON duplicate_location.bucket=o.bucket AND duplicate_location.object_key=o.object_key
        SET o.location_hash=SHA2(CONCAT(CHAR_LENGTH(o.bucket), ':', o.bucket, o.object_key), 256)
        WHERE duplicate_location.bucket IS NULL AND o.location_hash IS NULL
        """
    )
    _add_index(cursor, "minio_objects", "uq_minio_location_hash", "UNIQUE KEY uq_minio_location_hash (location_hash)")
