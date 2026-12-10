from __future__ import annotations

import json
from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api import routes_ingest
from app.main import app


def json_manifest() -> dict:
    return {
        "schema_version": "1.0",
        "batch_id": "INGEST-API-JSON",
        "source": "pytest",
        "records": [
            {
                "record_id": "INGEST-API-JSON-TASK",
                "record_type": "task_status",
                "event_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "business_key": {
                    "product_id": "PANEL-API",
                    "task_id": "TASK-API",
                    "domain_id": "DOMAIN-API",
                    "equipment_id": "E-API",
                },
                "payload": {"status": "RUNNING", "progress": 10},
            }
        ],
        "attachments": [],
    }


def test_json_ingest_content_type(monkeypatch) -> None:
    captured: dict = {}

    def fake_ingest(manifest, files):
        captured["manifest"] = manifest
        captured["files"] = files
        return {"ok": True, "batch_id": manifest.batch_id}

    monkeypatch.setattr(routes_ingest, "ingest_batch", fake_ingest)
    with TestClient(app) as client:
        response = client.post("/api/ingest/batches", json=json_manifest())

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert captured["files"] == {}


def test_legacy_jsonld_batch_manifest_is_rejected_with_event_api_guidance() -> None:
    document = {
        "@context": {},
        "@id": "urn:aircraft-assembly:batch:OLD-001",
        "@type": "urn:aircraft-assembly:ingest:IngestBatch",
    }
    with TestClient(app) as client:
        response = client.post(
            "/api/ingest/batches",
            content=json.dumps(document),
            headers={"Content-Type": "application/ld+json"},
        )

    assert response.status_code == 422
    assert "use POST /api/ingest/events" in response.json()["detail"]["message"]


def test_legacy_jsonld_normalized_schema_version_is_not_a_public_batch_contract() -> None:
    payload = json_manifest()
    payload["schema_version"] = "3.0"
    with TestClient(app) as client:
        response = client.post("/api/ingest/batches", json=payload)

    assert response.status_code == 422
    assert "Legacy JSON-LD batch manifests" in response.json()["detail"]["message"]


def test_json_ingest_rejects_files_in_manifest() -> None:
    payload = json_manifest()
    payload["attachments"] = [
        {
            "record_id": "ATT-API",
            "object_id": "OBJ-API",
            "file_field": "file_api",
            "usage": "quality_image",
            "business_object_kind": "task",
            "business_object_id": "TASK-API",
            "bucket": "aero-images",
            "object_key": "api/file.bin",
            "content_type": "application/octet-stream",
        }
    ]
    with TestClient(app) as client:
        response = client.post("/api/ingest/batches", json=payload)

    assert response.status_code == 422
    assert "Missing upload files" in response.json()["detail"]["message"]


def test_multipart_ingest_maps_file_field_from_filename(monkeypatch) -> None:
    payload = json_manifest()
    payload["attachments"] = [
        {
            "record_id": "ATT-API-MULTIPART",
            "object_id": "OBJ-API-MULTIPART",
            "file_field": "quality_image_001",
            "usage": "quality_image",
            "business_object_kind": "task",
            "business_object_id": "TASK-API",
            "bucket": "aero-images",
            "object_key": "api/multipart.bin",
            "content_type": "application/octet-stream",
        }
    ]
    captured: dict = {}

    def fake_ingest(manifest, files):
        captured["manifest"] = manifest
        captured["files"] = files
        return {"ok": True, "batch_id": manifest.batch_id}

    monkeypatch.setattr(routes_ingest, "ingest_batch", fake_ingest)
    files = [
        ("manifest", (None, json.dumps(payload), "application/json")),
        ("files", ("quality_image_001", b"image-bytes", "application/octet-stream")),
    ]
    with TestClient(app) as client:
        response = client.post("/api/ingest/batches", files=files)

    assert response.status_code == 200
    assert captured["files"]["quality_image_001"]["content"] == b"image-bytes"
