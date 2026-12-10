from __future__ import annotations

from contextlib import contextmanager

import pytest

from app.services import ontology_version_service, projection_service


def test_active_version_requires_exactly_one_active_version(monkeypatch) -> None:
    monkeypatch.setattr(
        ontology_version_service,
        "run_cypher",
        lambda *_args, **_kwargs: [
            {"version_id": "DMO-V1", "status": "ACTIVE"},
            {"version_id": "DMO-V3", "status": "ACTIVE"},
        ],
    )

    with pytest.raises(RuntimeError, match="当前为 2"):
        ontology_version_service.active_version()


def test_preflight_failure_never_opens_neo4j_write_transaction(monkeypatch) -> None:
    failed_runs: list[tuple[str, str, list[dict]]] = []
    monkeypatch.setattr(projection_service, "resolve_version", lambda _version=None: "DMO-V3")
    monkeypatch.setattr(projection_service, "_start_run", lambda *_args: None)
    monkeypatch.setattr(
        projection_service,
        "_projection_snapshot",
        lambda _version: {
            "ok": False,
            "version_id": "DMO-V3",
            "errors": [{"kind": "class", "mapping": "HoleFeature", "error": "unknown column"}],
            "class_snapshots": [],
            "relation_snapshots": [],
        },
    )
    monkeypatch.setattr(
        projection_service,
        "_fail_run",
        lambda run_id, phase, errors: failed_runs.append((run_id, phase, errors)),
    )
    monkeypatch.setattr(
        projection_service,
        "neo4j_session",
        lambda: (_ for _ in ()).throw(AssertionError("write transaction must not open")),
    )

    result = projection_service.regenerate_graph(confirm=True, version_id="DMO-V3")

    assert result["executed"] is False
    assert result["phase"] == "preflight"
    assert result["previous_graph_preserved"] is True
    assert failed_runs[0][1] == "preflight"


def test_neo4j_failure_reports_atomic_preservation(monkeypatch) -> None:
    failed_runs: list[tuple[str, str, list[dict]]] = []

    class FailingSession:
        def execute_write(self, *_args, **_kwargs):
            raise RuntimeError("simulated Neo4j failure")

    @contextmanager
    def fake_session():
        yield FailingSession()

    snapshot = {
        "ok": True,
        "version_id": "DMO-V3",
        "mapping_fingerprint": "fingerprint",
        "nodes": 1,
        "edges": 0,
        "errors": [],
        "class_mappings": [],
        "relation_mappings": [],
        "class_snapshots": [],
        "relation_snapshots": [],
    }
    monkeypatch.setattr(projection_service, "resolve_version", lambda _version=None: "DMO-V3")
    monkeypatch.setattr(projection_service, "_start_run", lambda *_args: None)
    monkeypatch.setattr(projection_service, "_projection_snapshot", lambda _version: snapshot)
    monkeypatch.setattr(projection_service, "ensure_graph_schema", lambda: {"ok": True, "errors": []})
    monkeypatch.setattr(projection_service, "neo4j_session", fake_session)
    monkeypatch.setattr(
        projection_service,
        "_fail_run",
        lambda run_id, phase, errors: failed_runs.append((run_id, phase, errors)),
    )

    result = projection_service.regenerate_graph(confirm=True, version_id="DMO-V3")

    assert result["executed"] is False
    assert result["phase"] == "commit"
    assert result["previous_graph_preserved"] is True
    assert "simulated Neo4j failure" in result["message"]
    assert failed_runs[0][1] == "commit"
