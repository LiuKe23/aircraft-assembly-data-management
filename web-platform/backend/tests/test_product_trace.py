from __future__ import annotations

import pytest

from app.services import trace_service


def test_product_options_resolves_active_version(monkeypatch) -> None:
    seen: dict = {}

    monkeypatch.setattr(trace_service, "resolve_version", lambda version_id=None: "DMO-V3")

    def fake_run(query: str, **params):
        seen.update(params)
        return [{"product_id": "PANEL-001", "label": "Panel 001", "task_count": 1, "domain_count": 1}]

    monkeypatch.setattr(trace_service, "run_cypher", fake_run)
    result = trace_service.product_options()

    assert result["version_id"] == "DMO-V3"
    assert result["items"][0]["product_id"] == "PANEL-001"
    assert seen["version_id"] == "DMO-V3"


def test_product_trace_combines_graph_and_mysql_facts(monkeypatch) -> None:
    monkeypatch.setattr(trace_service, "resolve_version", lambda version_id=None: version_id or "DMO-V3")

    def fake_run(query: str, **params):
        if "MATCH (p:Product" in query and "RETURN properties(p)" in query:
            return [{"properties": {"node_id": "PANEL-001", "label": "Panel 001"}}]
        if "RETURN properties(t)" in query:
            return [{"properties": {"node_id": "TASK-001", "label": "Task 001", "status": "RUNNING"}}]
        if "RETURN properties(d)" in query:
            return [{
                "domain_properties": {"node_id": "DOMAIN-001", "label": "Domain 001"},
                "equipment_properties": [{"node_id": "E-001", "status": "READY"}],
                "process_properties": [{"node_id": "PROC-DRILL", "label": "Drilling"}],
            }]
        if "RETURN properties(h)" in query:
            return [{"properties": {"node_id": "DOMAIN-001:1001", "diameter_mm": 6.0}, "image_properties": []}]
        if "RETURN properties(a)" in query:
            return [{"properties": {"node_id": "OBJ-DOC", "bucket": "aero-docs", "object_key": "doc/a.xml"}}]
        raise AssertionError(f"unexpected cypher: {query}")

    def fake_mysql(sql: str, params=None):
        if "FROM process_parameters" in sql and "SELECT pp.*" in sql:
            return [{"param_id": "PARAM-001", "domain_id": "DOMAIN-001", "process_id": "PROC-DRILL"}]
        if "FROM process_layer_parameters" in sql:
            return [{"param_id": "PARAM-001", "layer_no": 1}]
        if "ROW_NUMBER" in sql:
            return [{"domain_id": "DOMAIN-001", "sample_time": "2026-10-26 10:00:00", "rn": 1}]
        raise AssertionError(f"unexpected mysql sql: {sql}")

    monkeypatch.setattr(trace_service, "run_cypher", fake_run)
    monkeypatch.setattr(trace_service, "mysql_rows", fake_mysql)

    result = trace_service.product_trace("PANEL-001")

    assert result["version_id"] == "DMO-V3"
    assert result["product"]["node_id"] == "PANEL-001"
    assert result["tasks"][0]["node_id"] == "TASK-001"
    assert result["domains"][0]["node_id"] == "DOMAIN-001"
    assert result["holes"][0]["node_id"] == "DOMAIN-001:1001"
    assert result["process_parameters"][0]["param_id"] == "PARAM-001"
    assert result["latest_samples"][0]["domain_id"] == "DOMAIN-001"


def test_product_trace_unknown_product_is_explicit(monkeypatch) -> None:
    monkeypatch.setattr(trace_service, "resolve_version", lambda version_id=None: "DMO-V3")
    monkeypatch.setattr(trace_service, "run_cypher", lambda query, **params: [])

    with pytest.raises(LookupError, match="产品 PANEL-MISSING 不存在"):
        trace_service.product_trace("PANEL-MISSING")
