from __future__ import annotations

from types import SimpleNamespace

import pytest
from minio.error import S3Error

from app.services import ingest_service, outbox_service


class FakeMinio:
    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], bytes] = {}
        self.put_count = 0
        self.removed: list[tuple[str, str]] = []

    def bucket_exists(self, _bucket: str) -> bool:
        return True

    def make_bucket(self, _bucket: str) -> None:
        raise AssertionError("bucket should already exist")

    def stat_object(self, bucket: str, object_key: str):
        content = self.objects.get((bucket, object_key))
        if content is None:
            raise S3Error(None, "NoSuchKey", "missing", object_key, "request", "host", bucket, object_key)
        return SimpleNamespace(size=len(content))

    def put_object(self, bucket: str, object_key: str, stream, length: int, content_type: str):
        self.put_count += 1
        if self.put_count == 2:
            raise RuntimeError("simulated MinIO write failure")
        content = stream.read()
        assert len(content) == length
        self.objects[(bucket, object_key)] = content
        return SimpleNamespace(etag="etag-1", content_type=content_type)

    def remove_object(self, bucket: str, object_key: str) -> None:
        self.removed.append((bucket, object_key))
        self.objects.pop((bucket, object_key), None)


def test_partial_staging_failure_removes_previously_uploaded_objects(monkeypatch) -> None:
    fake = FakeMinio()
    monkeypatch.setattr(ingest_service, "minio_client", lambda: fake)
    manifest = {
        "batch_id": "INGEST-COMPENSATION-TEST",
        "attachments": [
            {
                "record_id": "ATT-1",
                "object_id": "OBJ-1",
                "file_field": "file_1",
                "bucket": "aero-images",
                "object_key": "test/one.bin",
                "content_type": "application/octet-stream",
            },
            {
                "record_id": "ATT-2",
                "object_id": "OBJ-2",
                "file_field": "file_2",
                "bucket": "aero-images",
                "object_key": "test/two.bin",
                "content_type": "application/octet-stream",
            },
        ],
    }
    files = {
        "file_1": {"content": b"first"},
        "file_2": {"content": b"second"},
    }

    with pytest.raises(RuntimeError, match="simulated MinIO write failure"):
        ingest_service._stage_files(manifest, files)

    assert fake.objects == {}
    assert ("aero-images", ".staging/INGEST-COMPENSATION-TEST/OBJ-1") in fake.removed


def test_sync_does_not_claim_events_while_neo4j_is_offline(monkeypatch) -> None:
    claimed = False

    def unexpected_claim(_limit: int):
        nonlocal claimed
        claimed = True
        return "lease", []

    monkeypatch.setattr(outbox_service, "neo4j_endpoint_available", lambda: False)
    monkeypatch.setattr(outbox_service, "_claim_events", unexpected_claim)

    result = outbox_service.sync_mysql_once(confirm=True)

    assert result["executed"] is False
    assert claimed is False
