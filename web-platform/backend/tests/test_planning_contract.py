from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

WEB_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WEB_ROOT))

from tools.simulate_ingest import build_manifest, build_planning_manifest
from app.models.ingest import IngestManifest
from app.services.planning_service import _dump


def test_v1_contract_remains_compatible() -> None:
    manifest, _ = build_manifest("INGEST-V1-COMPAT", 1, with_files=False)
    validated = IngestManifest.model_validate(manifest)
    assert validated.schema_version == "1.0"
    assert {record.record_type for record in validated.records} == {"task_status", "equipment_status", "hole_quality", "equipment_process_sample"}


def test_v2_planning_simulator_contract_validates() -> None:
    manifest, files = build_planning_manifest("INGEST-PLAN-TEST")
    validated = IngestManifest.model_validate(manifest)
    assert validated.schema_version == "2.0"
    assert len(validated.attachments) == 2
    assert len(files) == 2
    assert sum(record.record_type == "extracted_fact" for record in validated.records) == 2
    assert sum(record.record_type == "operation_target" for record in validated.records) == 3


def test_v2_requires_source_identity_for_each_record() -> None:
    manifest, _ = build_planning_manifest("INGEST-PLAN-SOURCE")
    manifest["records"][0].pop("source_ref")
    with pytest.raises(ValidationError, match="source_ref is required"):
        IngestManifest.model_validate(manifest)


def test_v2_requires_immutable_asset_version_metadata() -> None:
    manifest, _ = build_planning_manifest("INGEST-PLAN-ASSET")
    manifest["attachments"][0].pop("version_code")
    with pytest.raises(ValidationError, match="attachment.version_code is required"):
        IngestManifest.model_validate(manifest)


def test_v1_cannot_use_planning_record_types() -> None:
    manifest, _ = build_planning_manifest("INGEST-PLAN-VERSION")
    manifest["schema_version"] = "1.0"
    with pytest.raises(ValidationError, match="requires schema_version 2.0"):
        IngestManifest.model_validate(manifest)


def test_planning_snapshot_json_serializes_mysql_decimal_values_as_numbers() -> None:
    assert _dump({"integer": Decimal("6.000"), "measurement": Decimal("0.125")}) == (
        '{"integer":6,"measurement":0.125}'
    )
