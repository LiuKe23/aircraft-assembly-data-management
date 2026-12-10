from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.api import routes_ingest
from app.main import app
from app.services import ingest_service
from app.services.jsonld_event_ingest_service import (
    EVENT_JSONLD_CONTEXT,
    entity_iri,
    parse_jsonld_event_document,
    to_jsonld_event_document,
)
from app.services.jsonld_object_ingest_service import OBJECT_JSONLD_CONTEXT
from app.services import outbox_service
from app.services.mapping_executor import MappingBundle
from app.services.ingest_service import _order_records_for_write
from tools.simulate_ingest import (
    build_manifest,
    build_planning_manifest,
    encode_event_multipart,
)


def test_simulator_emits_generic_event_graph_for_all_existing_handlers() -> None:
    core, _ = build_manifest("SIM-EVENT-CORE", 2, with_files=True)
    plan, _ = build_planning_manifest("SIM-EVENT-PLAN")
    core_doc = to_jsonld_event_document(core)
    plan_doc = to_jsonld_event_document(plan)

    assert core_doc["@context"] == EVENT_JSONLD_CONTEXT
    assert "ingest" not in core_doc["@context"]
    assert "ingestSchemaVersion" not in core_doc
    assert core_doc["@type"] == "urn:aircraft-assembly:ingest:EventDocument"
    assert all(not str(node["@type"]).startswith("ingest:") for node in core_doc["@graph"])
    assert {"batch_id", "records", "attachments"}.isdisjoint(core_doc)
    assert {"record_type", "business_key", "payload"}.isdisjoint(core_doc["@graph"][0])
    parsed_core, _ = parse_jsonld_event_document(core_doc)
    parsed_plan, _ = parse_jsonld_event_document(plan_doc)
    assert {record.record_type for record in parsed_core.records + parsed_plan.records} == {
        "task_status", "equipment_status", "hole_quality", "equipment_process_sample",
        "assembly_object", "assembly_object_relation", "process_operation", "operation_target",
        "operation_dependency", "operation_resource", "process_parameter_set",
        "resource_capability", "resource_status_snapshot", "extracted_fact",
    }
    assert len(parsed_core.attachments) == 3
    assert all(item.asset_version_id is None for item in parsed_core.attachments)
    assert all(item.asset_version_id for item in parsed_plan.attachments)


def test_attachment_accepts_asset_version_code_and_derives_stable_version_id() -> None:
    plan, _ = build_planning_manifest("SIM-EVENT-ASSET-CODE")
    document = to_jsonld_event_document(plan)
    event = next(node for node in document["@graph"] if node.get("usage") == "process_document")
    event["assetVersionCode"] = event.pop("versionCode")
    event.pop("assetVersionId")
    event.pop("assetName")
    document["@graph"] = [event]

    parsed, _ = parse_jsonld_event_document(document)
    attachment = parsed.attachments[0]
    assert attachment.asset_id == event["assetId"]
    assert attachment.version_code == event["assetVersionCode"]
    assert attachment.asset_name == event["assetId"]
    assert attachment.asset_version_id.startswith("ASSETVER-")

    event["@id"] += "-another-event"
    assert parse_jsonld_event_document(document)[0].attachments[0].asset_version_id == attachment.asset_version_id

    event["versionCode"] = "DIFFERENT"
    with pytest.raises(ValueError, match="assetVersionCode and versionCode must match"):
        parse_jsonld_event_document(document)


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda doc: doc.update({"@context": "https://example.org/remote.jsonld"}), "local DMO-V4 context"),
        (lambda doc: doc.update({"ontologyVersion": "DMO-V3"}), "ontologyVersion"),
        (lambda doc: doc["@graph"][0].pop("eventTime"), "eventTime is required"),
        (lambda doc: doc["@graph"][0].update({"unknownProperty": "x"}), "Unknown property"),
        (
            lambda doc: doc["@graph"][0].update(
                {"@type": "urn:aircraft-assembly:ingest:UnregisteredEvent"}
            ),
            "Unsupported JSON-LD event @type",
        ),
    ],
)
def test_event_document_rejects_unknown_or_untrusted_terms(mutation, message) -> None:
    manifest, _ = build_manifest("SIM-EVENT-INVALID", 1, with_files=False)
    document = to_jsonld_event_document(manifest)
    mutation(document)

    with pytest.raises(ValueError, match=message):
        parse_jsonld_event_document(document)


def test_event_document_rejects_compact_ingest_type_prefix() -> None:
    manifest, _ = build_manifest("SIM-EVENT-COMPACT-TYPE", 1, with_files=False)
    document = to_jsonld_event_document(manifest)
    document["@graph"][0]["@type"] = "ingest:EquipmentStatusEvent"

    with pytest.raises(ValueError, match="does not define event type prefix"):
        parse_jsonld_event_document(document)


def test_event_document_rejects_duplicate_event_iri_and_wrong_relation_kind() -> None:
    plan, _ = build_planning_manifest("SIM-EVENT-RELATION")
    document = to_jsonld_event_document(plan)
    document["@graph"][1]["@id"] = document["@graph"][0]["@id"]
    with pytest.raises(ValueError, match="Duplicate event @id"):
        parse_jsonld_event_document(document)

    document = to_jsonld_event_document(plan)
    target = next(
        node for node in document["@graph"]
        if node["@type"] == "urn:aircraft-assembly:ingest:OperationTargetEvent"
    )
    target["operation"] = {"@id": entity_iri("assembly_object", "NOT-AN-OPERATION")}
    with pytest.raises(ValueError, match="kind process_operation"):
        parse_jsonld_event_document(document)


def test_event_document_rejects_unresolved_object_reference_before_upload(monkeypatch) -> None:
    plan, _ = build_planning_manifest("SIM-EVENT-UNRESOLVED")
    document = to_jsonld_event_document(plan)
    relation = next(
        node for node in document["@graph"]
        if node["@type"] == "urn:aircraft-assembly:ingest:AssemblyObjectRelationEvent"
    )
    relation["sourceObject"] = {"@id": entity_iri("assembly_object", "MISSING-OBJECT")}
    parsed, _ = parse_jsonld_event_document(document)
    monkeypatch.setattr(ingest_service, "mysql_rows", lambda *args, **kwargs: [])

    with pytest.raises(ValueError, match="Unresolved JSON-LD object reference.*assembly_object:MISSING-OBJECT"):
        ingest_service._validate_jsonld_event_references(parsed.model_dump(mode="json", exclude_none=True))


def test_graph_record_order_uses_dependencies_not_input_array_order() -> None:
    plan, _ = build_planning_manifest("SIM-EVENT-ORDER")
    parsed, _ = parse_jsonld_event_document(to_jsonld_event_document(plan))
    ordered = _order_records_for_write(
        list(reversed(parsed.model_dump(mode="json", exclude_none=True)["records"]))
    )
    positions = {record["record_type"]: index for index, record in enumerate(ordered)}
    assert positions["assembly_object"] < positions["assembly_object_relation"]
    assert positions["process_operation"] < positions["operation_target"]
    assert positions["operation_target"] < positions["extracted_fact"]


def test_neo4j_projection_replay_uses_stable_entity_not_event_marker(monkeypatch) -> None:
    queries = []

    class Result:
        def consume(self):
            return None

    class Transaction:
        def run(self, query, **params):
            queries.append(query)
            return Result()

    monkeypatch.setattr(
        outbox_service,
        "project_event_from_mappings",
        lambda *args, **kwargs: {
            "matched_class_mappings": 0,
            "matched_relation_mappings": 0,
            "projected_nodes": 0,
            "projected_relationships": 0,
            "reconciled_relationships": 0,
        },
    )
    result = outbox_service._apply_event_transaction(
        Transaction(),
        {
            "event_id": 101,
            "entity_type": "Task",
            "entity_id": "TASK-101",
            "operation": "UPDATE",
            "projection_event_time": "2026-11-12T10:00:00+00:00",
        },
        {"taskCode": "TASK-101", "productID": "PANEL-101", "progress": 20, "status": "RUNNING"},
        MappingBundle(class_mappings=[], relation_mappings=[]),
        "DMO-V4",
    )

    assert result["applied"] is True
    assert len(queries) == 1
    assert "OutboxEvent" not in queries[0]
    assert "last_event_time" in queries[0]
    assert "datetime($event_time)" in queries[0]
    assert "MERGE" in queries[0]


def test_event_api_accepts_jsonld_and_uses_submission_idempotency(monkeypatch) -> None:
    manifest, _ = build_manifest("SIM-EVENT-HTTP", 1, with_files=False)
    document = to_jsonld_event_document(manifest)
    captured = {}

    def fake_ingest(payload, files, *, submission_iri=None):
        captured.update(payload=payload, files=files, submission_iri=submission_iri)
        return {"ok": True, "idempotent": False, "accepted": len(payload.records)}

    monkeypatch.setattr(routes_ingest, "ingest_batch", fake_ingest)
    client = TestClient(app)
    response = client.post(
        "/api/ingest/events",
        content=json.dumps(document),
        headers={"Content-Type": "application/ld+json"},
    )

    assert response.status_code == 200
    assert response.json()["submission_id"] == document["@id"]
    assert "batch_id" not in response.json()
    assert captured["submission_iri"] == document["@id"]
    assert captured["files"] == {}


def test_event_api_multipart_maps_file_field_names_to_binary_parts(monkeypatch) -> None:
    manifest, files = build_manifest("SIM-EVENT-MULTIPART", 1, with_files=True)
    document = to_jsonld_event_document(manifest)
    body, boundary = encode_event_multipart(document, files)
    captured = {}

    def fake_ingest(payload, file_payloads, *, submission_iri=None):
        captured.update(payload=payload, files=file_payloads, submission_iri=submission_iri)
        return {"ok": True, "accepted": len(payload.records) + len(payload.attachments)}

    monkeypatch.setattr(routes_ingest, "ingest_batch", fake_ingest)
    client = TestClient(app)
    response = client.post(
        "/api/ingest/events",
        content=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )

    assert response.status_code == 200
    assert set(captured["files"]) == set(files)
    for file_field, (_, content, _) in files.items():
        assert captured["files"][file_field]["content"] == content
    assert "batch_id" not in response.json()


def test_event_context_endpoint_returns_local_context() -> None:
    response = TestClient(app).get("/api/ingest/events/context")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/ld+json")
    assert response.json() == OBJECT_JSONLD_CONTEXT
