import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pyld import jsonld

from app.api import routes_ingest
from app.main import app
from app.services import ingest_service
from app.services.jsonld_object_ingest_service import parse_jsonld_object_document


def examples():
    path = Path(__file__).resolve().parents[2] / "docs" / "jsonld-event-ingest-contract.md"
    return [json.loads(block) for block in re.findall(r"```json\n(.*?)\n```", path.read_text(encoding="utf-8"), re.S)]


def test_document_examples_expand_to_the_expected_rdf():
    status, combined = examples()
    for doc in (status, combined):
        manifest, submission = parse_jsonld_object_document(doc)
        rdf = jsonld.to_rdf(doc, {"format": "application/n-quads"})
        assert submission == "urn:aircraft-assembly:ingest:" + doc["@id"]
        assert "<http://example.org/aircraft-assembly#equipment> <urn:aircraft-assembly:ingest:object:equipment:DEMO-DRILL-02>" in rdf
        assert '"2026-11-15T10:15:00+08:00"^^<http://www.w3.org/2001/XMLSchema#dateTime>' in rdf
        if doc is combined:
            assert "<http://example.org/aircraft-assembly#operatesOn> <urn:aircraft-assembly:ingest:object:part:DEMO-PART-01>" in rdf
            assert "<http://example.org/aircraft-assembly#applicableTo> <urn:aircraft-assembly:ingest:object:part:DEMO-PART-01>" in rdf
            assert {a.bucket for a in manifest.attachments} == {"aero-docs", "aero-geometry"}
            assert {a.version_code for a in manifest.attachments} == {"V1", "V2"}
            objects = [record["payload"] for record in ingest_service._order_records_for_write(manifest.model_dump(mode="json")["records"])
                       if record["record_type"] == "assembly_object"]
            assert [obj["object_id"] for obj in objects] == ["DEMO-PANEL-001", "DEMO-ASSY-001", "DEMO-PART-01"]
        else:
            assert {rec.record_type for rec in manifest.records} == {"equipment_profile", "resource_status_snapshot"}
            assert all(rec.business_key.product_id is None for rec in manifest.records)
            assert not manifest.attachments


def test_action_identifiers_are_unique_and_stable_across_reordering():
    _, doc = examples()
    first, _ = parse_jsonld_object_document(doc)
    actions = [item.input_iri for item in first.records + first.attachments]
    assert len(set(actions)) == len(actions)
    doc["@graph"].reverse()
    assert parse_jsonld_object_document(doc)[0] == first
    doc["@id"] = "submission:OBJECT-ASSEMBLY-002"
    second, _ = parse_jsonld_object_document(doc)
    assert set(actions).isdisjoint(item.input_iri for item in second.records + second.attachments)


def test_api_accepts_new_jsonld_and_multipart_formats(monkeypatch):
    calls = []

    def ingest(manifest, files, *, submission_iri):
        ingest_service._validate_files(manifest.model_dump(mode="json"), files)
        calls.append((manifest, files))
        return {"accepted": len(manifest.records) + len(manifest.attachments)}

    monkeypatch.setattr(routes_ingest, "ingest_batch", ingest)
    client = TestClient(app)
    status, combined = examples()
    response = client.post("/api/ingest/events", json=status, headers={"Content-Type": "application/ld+json"})
    assert response.status_code == 200
    assert calls[-1][1] == {}
    files = {"process_pdf": ("drill.pdf", b"%PDF-1.4\n", "application/pdf"),
             "digital_model": ("part.step", b"ISO-10303-21;", "model/step")}
    response = client.post("/api/ingest/events", data={"document": json.dumps(combined)}, files=files)
    assert response.status_code == 200, response.text
    assert {name: info["content"] for name, info in calls[-1][1].items()} == {name: item[1] for name, item in files.items()}
    response = client.post("/api/ingest/events", data={"document": json.dumps(combined)},
                           files={"process_pdf": files["process_pdf"]})
    assert response.status_code == 422
    assert "Missing upload files" in response.text
    status["@graph"][1]["expiresAt"] = "2026-11-15T09:00:00+08:00"
    response = client.post("/api/ingest/events", json=status, headers={"Content-Type": "application/ld+json"})
    assert response.status_code == 422
    assert "expires_at must be later" in response.text


@pytest.mark.parametrize(("field", "value", "error"), [
    ("equipment", "eq:UNKNOWN", "declared in @graph"),
    ("observedAt", "2026-11-15T10:15:00", "date-time with timezone"),
    ("expiresAt", "2026-11-15T09:00:00+08:00", "must be later"),
    ("payload", {"status": "FAULT"}, "unexpected"),
])
def test_rejects_invalid_object_documents(field, value, error):
    status, _ = examples()
    status["@graph"][1][field] = value
    with pytest.raises(ValueError, match=error):
        parse_jsonld_object_document(status)
