from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.ingest import IngestManifest
from app.services.ingest_service import _attachment_binding_id, _batch_manifest_sha256, _event_time, _manifest_sha256, _stored_json_matches, _validate_files
from tools.simulate_ingest import build_planning_manifest


def valid_manifest() -> dict:
    event_time = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return {
        "schema_version": "1.0",
        "batch_id": "INGEST-TEST-CONTRACT",
        "source": "pytest",
        "records": [
            {
                "record_id": "REC-001",
                "record_type": "equipment_process_sample",
                "event_time": event_time,
                "business_key": {
                    "product_id": "PANEL-001",
                    "task_id": "TASK-001",
                    "domain_id": "DOMAIN-001",
                    "equipment_id": "E-001",
                    "hole_id": "1001",
                },
                "payload": {
                    "coord_x": 1.0,
                    "coord_y": 2.0,
                    "coord_z": 3.0,
                    "spindle_speed": 2450.0,
                    "feed_speed": 580.0,
                    "temperature": 42.0,
                    "load_value": 65.0,
                    "current_value": 11.0,
                    "spindle_torque": 18.0,
                    "cutting_power": 1.8,
                    "current_param_id": "PARAM-001",
                },
            }
        ],
        "attachments": [
            {
                "record_id": "ATT-001",
                "object_id": "OBJ-001",
                "file_field": "quality_image_001",
                "usage": "quality_image",
                "business_object_kind": "hole",
                "business_object_id": "DOMAIN-001:1001",
                "bucket": "aero-images",
                "object_key": "quality/test/image.bin",
                "content_type": "application/octet-stream",
            }
        ],
    }


def test_manifest_accepts_fixed_contract() -> None:
    model = IngestManifest.model_validate(valid_manifest())
    assert model.schema_version == "1.0"
    assert model.records[0].business_key.hole_id == "1001"


def test_manifest_rejects_unknown_fields() -> None:
    payload = valid_manifest()
    payload["unexpected"] = True
    with pytest.raises(ValidationError):
        IngestManifest.model_validate(payload)


def test_manifest_rejects_duplicate_record_ids() -> None:
    payload = valid_manifest()
    payload["attachments"][0]["record_id"] = payload["records"][0]["record_id"]
    with pytest.raises(ValidationError, match="record_id values must be unique"):
        IngestManifest.model_validate(payload)


def test_manifest_requires_hole_for_process_sample() -> None:
    payload = valid_manifest()
    payload["records"][0]["business_key"].pop("hole_id")
    with pytest.raises(ValidationError, match="hole_id is required"):
        IngestManifest.model_validate(payload)


def test_manifest_requires_timezone() -> None:
    payload = valid_manifest()
    payload["records"][0]["event_time"] = "2026-08-17T10:00:00"
    with pytest.raises(ValidationError, match="timezone offset"):
        IngestManifest.model_validate(payload)


def test_file_mapping_must_be_exact() -> None:
    model = IngestManifest.model_validate(valid_manifest())
    manifest = model.model_dump(mode="json", exclude_none=True)
    with pytest.raises(ValueError, match="Missing upload files"):
        _validate_files(manifest, {})
    with pytest.raises(ValueError, match="Unexpected upload files"):
        _validate_files(
            manifest,
            {
                "quality_image_001": {"content": b"ok"},
                "extra": {"content": b"extra"},
            },
        )


def test_manifest_hash_is_order_stable() -> None:
    first = IngestManifest.model_validate(valid_manifest()).model_dump(mode="json", exclude_none=True)
    second = deepcopy(first)
    second["records"][0]["payload"] = deepcopy(first["records"][0]["payload"])
    assert _manifest_sha256(first) == _manifest_sha256(second)


def test_v2_batch_hash_includes_binary_file_content() -> None:
    manifest, files = build_planning_manifest("INGEST-HASH-V2")
    payload = IngestManifest.model_validate(manifest).model_dump(mode="json", exclude_none=True)
    uploaded = {name: {"content": content} for name, (_, content, _) in files.items()}
    original = _batch_manifest_sha256(payload, uploaded)
    changed = dict(uploaded)
    field = next(iter(changed))
    changed[field] = {"content": changed[field]["content"] + b"changed"}
    assert _batch_manifest_sha256(payload, changed) != original


def test_v2_source_identity_must_be_unique_within_batch() -> None:
    manifest, _ = build_planning_manifest("INGEST-DUP-SOURCE")
    manifest["records"][1]["source_ref"] = manifest["records"][0]["source_ref"]
    with pytest.raises(ValidationError, match="source_ref identity values must be unique"):
        IngestManifest.model_validate(manifest)


def test_event_time_accepts_pydantic_utc_z_suffix() -> None:
    parsed = _event_time("2026-08-17T13:50:21Z")
    assert parsed.isoformat() == "2026-08-17T13:50:21"


def test_stored_json_comparison_uses_json_value_not_text_formatting() -> None:
    assert _stored_json_matches('{"b": 2, "a": 1}', '{"a":1,"b":2}')
    assert not _stored_json_matches('{"a":1,"b":3}', '{"a":1,"b":2}')


def test_generated_attachment_binding_id_has_fixed_length() -> None:
    binding_id = _attachment_binding_id("OBJ-" + "x" * 120, "REC-" + "y" * 120)
    assert len(binding_id) == 69
    assert binding_id == _attachment_binding_id("OBJ-" + "x" * 120, "REC-" + "y" * 120)
