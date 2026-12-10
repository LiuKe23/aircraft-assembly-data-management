from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.semantic import CandidateReview, OntologyProposal, SemanticJobRequest
from app.services import semantic_jobs, semantic_validation
from app.services.semantic_document import digest, inspect_document
from app.services.semantic_llm import LocalOntologyLLM
from app.services.semantic_validation import validate_candidate
from app.vendor.evoontology.reference_validation import validate_records


NS = "http://example.org/aircraft-assembly#"


def document():
    return {"@context": {"@vocab": NS, "operatesOn": {"@type": "@id"}},
        "@id": "urn:semantic:fixture", "@graph": [
            {"@id": "urn:part:P1", "@type": "Part", "diameterMm": 6.25},
            {"@id": "urn:op:OP1", "@type": "ProcessOperation", "operatesOn": "urn:part:P1"},
        ]}


def proposal(doc):
    result = {k: [] for k in OntologyProposal.model_fields}
    for fact in inspect_document(doc).facts:
        kind = {"class": "classes", "property": "properties", "relation": "relations"}[fact["kind"]]
        claim = {k: v for k, v in fact.items() if k not in {"kind", "evidence"}}
        claim["evidence"] = [fact["evidence"]]
        if kind == "classes":
            claim["label"] = claim["iri"].split("#")[-1]
        result[kind].append(claim)
    return result


def parent():
    return {"version_id": "DMO-V4", "classes": [{"iri": NS + "Part", "name": "Part", "label": "Part"}], "relations": [], "mappings": []}


def test_valid_candidate_and_standard_artifacts():
    result = validate_candidate(document(), proposal(document()), parent())
    assert result["validation"]["ok"], result["validation"]
    assert result["validation"]["shacl_conforms"]
    assert {"owl", "jsonld", "report", "shapes"} == set(result["artifacts"])
    assert result["diff"]["reused"] == [{"kind": "class", "iri": NS + "Part"}]
    assert all(x["pointer"].startswith("/@graph/") for x in result["evidence"])


@pytest.mark.parametrize("context", ["https://attacker.invalid/context", ["https://attacker.invalid/context"], {"@import": "https://attacker.invalid/context"}])
def test_remote_context_is_rejected(context):
    doc = document()
    doc["@context"] = context
    with pytest.raises(ValueError):
        inspect_document(doc)


def test_missing_reference_and_duplicate_identity():
    doc = document()
    doc["@graph"][1]["operatesOn"] = "urn:part:MISSING"
    with pytest.raises(ValueError, match="not declared"):
        inspect_document(doc)
    doc = document()
    doc["@graph"].append(deepcopy(doc["@graph"][0]))
    with pytest.raises(ValueError, match="Duplicate"):
        inspect_document(doc)


@pytest.mark.parametrize("evidence", [["/@graph/999/@type"], ["/@graph/0/diameterMm"]])
def test_fabricated_or_unrelated_evidence_is_not_accepted(evidence):
    raw = proposal(document())
    raw["classes"][0]["evidence"] = evidence
    assert not validate_candidate(document(), raw, parent())["validation"]["ok"]


def test_wrong_datatype_is_detected_by_grounding_and_shacl():
    raw = proposal(document())
    raw["properties"][0]["datatype"] = "http://www.w3.org/2001/XMLSchema#integer"
    report = validate_candidate(document(), raw, parent())["validation"]
    assert not report["ok"]
    assert not report["shacl_conforms"]


def test_unsubstantiated_hierarchy_and_cardinality_are_rejected():
    raw = proposal(document())
    raw["hierarchies"] = [{"child": NS + "Part", "parent": NS + "ProcessOperation", "evidence": ["/@graph/0/@type"]}]
    raw["constraints"] = [{"target_class": NS + "Part", "path": NS + "diameterMm", "min_count": 1, "evidence": ["/@graph/0/diameterMm"]}]
    assert not validate_candidate(document(), raw, parent())["validation"]["ok"]


def test_parent_relation_conflict_and_no_implicit_uri_merge():
    old = parent()
    old["relations"] = [{"iri": NS + "operatesOn", "domain": NS + "Part", "range": NS + "ProcessOperation"}]
    checked = validate_candidate(document(), proposal(document()), old)
    assert checked["diff"]["conflicts"]
    assert not checked["validation"]["ok"]
    old = parent()
    old["classes"][0]["iri"] = "http://example.org/old#Part"
    checked = validate_candidate(document(), proposal(document()), old)
    assert checked["diff"]["possible_duplicates"][0]["automatic_merge"] is False


def test_evoontology_reference_checker_is_used():
    report = validate_records({"terms": [{"id": "T", "evidence": ["missing"]}], "relations": [{"id": "R", "source": "T", "target": "absent"}]})
    assert not report["passed"]
    assert any("unresolved evidence" in e for e in report["errors"])
    assert any("unresolved target" in e for e in report["errors"])


@pytest.mark.parametrize("mode", ["timeout", "invalid", "truncated"])
def test_model_failure_is_recorded_without_fake_candidate(mode):
    def handle(request):
        if mode == "timeout":
            raise httpx.ReadTimeout("test timeout", request=request)
        return httpx.Response(200, json={"choices": [{"finish_reason": "length" if mode == "truncated" else "stop", "message": {"content": "not json"}}]})
    calls = []
    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        with pytest.raises((ValueError, httpx.ReadTimeout)):
            LocalOntologyLLM()._call(client, [], {}, calls, lambda v: None, "fragment", 100)
    assert calls[0].get("error")
    assert calls[0]["phase"] == "fragment"


def test_api_jobs_and_missing_items(monkeypatch):
    monkeypatch.setattr(semantic_jobs, "create_job", lambda r: {"job_id": "SEM-test", "status": "PENDING"})
    monkeypatch.setattr(semantic_jobs, "get_job", lambda key: None)
    with TestClient(app) as client:
        response = client.post("/api/semantic/jobs", json={"document": document(), "goal": "Find evidenced planning concepts"})
        assert response.status_code == 202
        assert client.get("/api/semantic/jobs/missing").status_code == 404
        assert client.post("/api/semantic/candidates/x/review", json={"decision": "REJECTED", "reviewer": "engineer", "confirm": True}).status_code == 422


def test_review_guards_and_transaction(monkeypatch):
    candidate = {"status": "PENDING_REVIEW", "parent_version_id": "DMO-V4", "parent_fingerprint": digest(parent()),
        "proposal_json": {}, "content_sha256": digest({}), "validation_json": {"ok": True}}
    monkeypatch.setattr(semantic_jobs, "get_candidate", lambda key: candidate)
    monkeypatch.setattr(semantic_jobs, "parent_snapshot", lambda version: parent())
    class Cursor:
        def execute(self, sql, params=()):
            if sql.startswith("UPDATE ontology_candidates"):
                candidate["status"] = params[0]
        def fetchone(self):
            return candidate.copy()
    @contextmanager
    def tx():
        yield Cursor()
    monkeypatch.setattr(semantic_jobs, "transaction", tx)
    request = CandidateReview(decision="APPROVED", reviewer="test-engineer", confirm=True)
    assert semantic_jobs.review_candidate("C", request)["published"] is False
    with pytest.raises(semantic_jobs.SemanticConflict, match="immutable"):
        semantic_jobs.review_candidate("C", request)
    monkeypatch.setattr(semantic_jobs, "parent_snapshot", lambda v: {**parent(), "changed": True})
    with pytest.raises(semantic_jobs.SemanticConflict, match="Parent ontology changed"):
        semantic_jobs.review_candidate("C", request)


@pytest.mark.parametrize("failure", ["minio", "mysql"])
def test_archive_failure_never_creates_reviewable_candidate(monkeypatch, failure):
    job = {"job_id": "J", "request_json": {"document": document(), "goal": "test"}, "parent_json": parent(),
        "parent_version_id": "DMO-V4", "parent_fingerprint": digest(parent())}
    monkeypatch.setattr(semantic_jobs, "_persist_calls", lambda *args: None)
    monkeypatch.setattr(LocalOntologyLLM, "generate", lambda *args: OntologyProposal.model_validate(proposal(document())))
    monkeypatch.setattr(semantic_jobs, "mysql_rows", lambda *args: [])
    removed = []
    class Store:
        count = 0
        def bucket_exists(self, name): return True
        def put_object(self, *args, **kwargs):
            self.count += 1
            if failure == "minio" and self.count == 2:
                raise RuntimeError("MinIO upload failed")
        def remove_object(self, bucket, key): removed.append(key)
    store = Store()
    monkeypatch.setattr(semantic_jobs, "minio_client", lambda: store)
    writes = []
    class Cursor:
        def execute(self, sql, params=()):
            writes.append((sql, params))
            if failure == "mysql" and "INSERT INTO ontology_candidates" in sql:
                raise RuntimeError("MySQL insert failed")
        def fetchone(self): return {"status": "RUNNING", "worker_owner": "owner"}
    @contextmanager
    def tx(): yield Cursor()
    monkeypatch.setattr(semantic_jobs, "transaction", tx)
    semantic_jobs.run_job(job, "owner")
    assert len(removed) == (2 if failure == "minio" else 4)
    if failure == "minio":
        assert not any("INSERT INTO ontology_candidates" in sql for sql, _ in writes)
    assert any("status='FAILED'" in sql for sql, _ in writes)


def test_nonlocal_model_configuration_is_rejected(monkeypatch):
    from app.core.config import settings
    monkeypatch.setattr(settings, "semantic_llm_base_url", "https://external.invalid/v1")
    with pytest.raises(ValueError, match="loopback"):
        LocalOntologyLLM()


def test_fragment_schema_preserves_exact_pointer_and_forbids_invented_classes():
    fact = {"kind": "relation", "iri": NS + "operatesOn", "domain": NS + "ProcessOperation", "range": NS + "Part", "evidence": "/@graph/1/operatesOn"}
    schema = LocalOntologyLLM._schema([fact])
    assert schema["properties"]["classes"]["maxItems"] == 0
    item = schema["properties"]["relations"]["items"]["anyOf"][0]
    assert item["properties"]["evidence"]["items"]["const"] == fact["evidence"]


def test_no_silent_loss_of_unsupported_jsonld_shapes():
    doc = document()
    doc["ignored_root_data"] = "must not silently disappear"
    with pytest.raises(ValueError, match="unsupported root"):
        inspect_document(doc)
    doc = document()
    doc["@graph"][0]["@reverse"] = {}
    with pytest.raises(ValueError, match="flat nodes"):
        inspect_document(doc)


def test_integral_json_number_has_matching_rdf_datatype():
    doc = document()
    doc["@graph"][0]["diameterMm"] = 6.0
    checked = validate_candidate(doc, proposal(doc), parent())
    assert checked["validation"]["ok"]
    assert checked["proposal"]["properties"][0]["datatype"].endswith("#integer")


def test_discovery_can_propose_a_type_outside_formal_ingest_registry():
    doc = document()
    doc["@graph"][0]["@type"] = "Tool"
    checked = validate_candidate(doc, proposal(doc), parent())
    assert checked["validation"]["ok"]
    assert {"kind": "class", "iri": NS + "Tool"} in checked["diff"]["added"]


def test_interrupted_job_marks_failure_without_automatic_resubmission(monkeypatch):
    statements = []
    key = "candidates/CAND-" + "a" * 32 + "/owl"
    import json
    class Cursor:
        def execute(self, sql, params=()): statements.append((sql, params))
        def fetchall(self): return [{"job_id": "interrupted", "calls_json": json.dumps([{"phase": "archive", "artifacts": {"owl": {"bucket": "candidate-test", "object_key": key}}}])}]
        def fetchone(self): return None
    removed = []
    class Store:
        def remove_object(self, bucket, path): removed.append((bucket, path))
    monkeypatch.setattr(semantic_jobs, "minio_client", lambda: Store())
    assert semantic_jobs.recover_interrupted_jobs(Cursor()) == 1
    assert removed == [("candidate-test", key)]
    assert any("status='FAILED'" in sql for sql, _ in statements)
    assert not any("INSERT" in sql for sql, _ in statements)


def test_explicit_retry_only_for_failed_jobs(monkeypatch):
    request = SemanticJobRequest(document=document(), goal="test").model_dump()
    old = {"status": "FAILED", "request_json": request}
    monkeypatch.setattr(semantic_jobs, "get_job", lambda key: old)
    monkeypatch.setattr(semantic_jobs, "create_job", lambda r: {"job_id": "new-id", "status": "PENDING"})
    assert semantic_jobs.retry_job("old-id")["job_id"] == "new-id"
    old["status"] = "RUNNING"
    with pytest.raises(semantic_jobs.SemanticConflict):
        semantic_jobs.retry_job("old-id")


def test_migration_only_creates_candidate_tables_and_is_repeatable():
    from app.db.migrations.versions.v012_semantic_candidates import upgrade
    statements = []
    class Cursor:
        def execute(self, sql): statements.append(sql)
    upgrade(Cursor())
    upgrade(Cursor())
    assert len(statements) == 6
    assert all("CREATE TABLE IF NOT EXISTS" in sql for sql in statements)
    assert not any("sync_outbox" in sql or "ALTER TABLE" in sql for sql in statements)
