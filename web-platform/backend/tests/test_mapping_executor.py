from __future__ import annotations

from app.services import mapping_executor, mapping_service
from app.services.mapping_executor import MappingBundle


class FakeResult:
    def __init__(self, projected: int = 1, reconciled: int = 0) -> None:
        self.projected = projected
        self.reconciled = reconciled

    def single(self):
        return {"projected": self.projected, "reconciled": self.reconciled}

    def consume(self):
        return self


class FakeTx:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def run(self, query: str, **params):
        self.calls.append((query, params))
        return FakeResult()


def test_new_class_is_incrementally_projected_from_mapping(monkeypatch) -> None:
    mysql_calls: list[tuple[str, tuple]] = []

    def fake_mysql_rows(sql: str, params: tuple):
        mysql_calls.append((sql, params))
        return [{"node_id": "REPORT-001", "node_label": "首件检验报告", "status": "PASS"}]

    monkeypatch.setattr(mapping_executor, "mysql_rows", fake_mysql_rows)
    bundle = MappingBundle(
        class_mappings=[
            {
                "class_name": "InspectionReport",
                "source_table": "inspection_report",
                "source_alias": "r",
                "id_field": "r.report_id",
                "label_field": "r.report_name",
                "join_clause": "",
                "where_clause": "r.deleted=0",
                "property_fields_json": "r.status",
                "event_entity_types": "InspectionReport",
                "event_filter_field": "r.report_id",
            }
        ],
        relation_mappings=[],
    )
    tx = FakeTx()

    result = mapping_executor.project_event_from_mappings(
        tx,
        {"event_id": 101, "entity_type": "InspectionReport", "entity_id": "REPORT-001", "operation": "UPSERT"},
        "DMO-V2",
        bundle,
    )

    assert result == {
        "matched_class_mappings": 1,
        "matched_relation_mappings": 0,
        "projected_nodes": 1,
        "projected_relationships": 0,
        "reconciled_relationships": 0,
    }
    assert mysql_calls[0][1] == ("REPORT-001",)
    assert "WHERE (r.deleted=0) AND (r.report_id=%s)" in mysql_calls[0][0]
    assert any("SET n:`InspectionReport`" in query for query, _ in tx.calls)
    assert tx.calls[-1][1]["version_id"] == "DMO-V2"


def test_new_relation_is_incrementally_projected_from_mapping(monkeypatch) -> None:
    def fake_mysql_rows(sql: str, params: tuple):
        assert "(r.report_id=%s)" in sql
        assert params == ("REPORT-001",)
        return [{"source_id": "TASK-001", "target_id": "REPORT-001", "confidence": 0.98}]

    monkeypatch.setattr(mapping_executor, "mysql_rows", fake_mysql_rows)
    bundle = MappingBundle(
        class_mappings=[],
        relation_mappings=[
            {
                "rule_id": "RULE-HAS-REPORT",
                "relation_name": "hasInspectionReport",
                "domain": "Task",
                "range": "InspectionReport",
                "source_table": "inspection_report",
                "source_alias": "r",
                "join_clause": "",
                "where_clause": "",
                "from_field": "r.task_id",
                "to_field": "r.report_id",
                "property_fields_json": "r.confidence",
                "event_entity_types": "InspectionReport",
                "event_filter_field": "r.report_id",
            }
        ],
    )
    tx = FakeTx()

    result = mapping_executor.project_event_from_mappings(
        tx,
        {"event_id": 102, "entity_type": "InspectionReport", "entity_id": "REPORT-001", "operation": "UPSERT"},
        "DMO-V2",
        bundle,
    )

    assert result["matched_relation_mappings"] == 1
    assert result["projected_relationships"] == 1
    assert result["reconciled_relationships"] == 0
    assert any("[rel:`hasInspectionReport`" in query for query, _ in tx.calls)
    assert any(params.get("rule_id") == "RULE-HAS-REPORT" for _, params in tx.calls)


def test_incremental_mapping_fields_are_validated_and_normalized() -> None:
    event_types, filter_field = mapping_service._incremental_fields(
        {
            "event_entity_types": "Task, InspectionReport,Task",
            "event_filter_field": "r.report_id",
        }
    )

    assert event_types == "InspectionReport,Task"
    assert filter_field == "r.report_id"


def test_property_expression_with_alias_is_not_aliased_twice() -> None:
    sql, aliases = mapping_executor.select_sql_for_class(
        {
            "source_table": "inspection_report",
            "source_alias": "r",
            "id_field": "r.report_id",
            "label_field": "r.report_name",
            "property_fields_json": "UPPER(r.status) AS status_label",
        }
    )

    assert "AS status_label AS" not in sql
    assert "UPPER(r.status) AS status_label" in sql
    assert aliases == ["status_label"]


def test_event_filter_wraps_existing_or_clause() -> None:
    mapping = {"where_clause": "t.taskType='MAIN' OR t.taskType IS NULL"}
    sql = "SELECT t.taskID AS node_id FROM task t WHERE t.taskType='MAIN' OR t.taskType IS NULL"

    filtered = mapping_executor._append_event_filter(sql, mapping, "t.taskID")

    assert filtered.endswith(
        "WHERE (t.taskType='MAIN' OR t.taskType IS NULL) AND (t.taskID=%s)"
    )


def test_expression_id_is_valid_default_event_filter() -> None:
    mapping = {
        "class_name": "HoleFeature",
        "id_field": "CONCAT(h.domain_id, ':', h.hole_id)",
        "event_entity_types": "HoleFeature",
        "event_filter_field": "",
    }

    assert mapping_executor.class_event_filter(mapping, "HoleFeature") == mapping["id_field"]


def test_mapping_without_explicit_event_type_is_not_incremental() -> None:
    assert mapping_executor.class_event_filter(
        {"class_name": "Task", "id_field": "t.taskID", "event_entity_types": ""},
        "Task",
    ) is None
    assert mapping_executor.relation_event_filter(
        {
            "rule_id": "RULE-002",
            "domain": "Task",
            "range": "Product",
            "from_field": "t.taskID",
            "to_field": "t.target_id",
            "event_entity_types": "",
        },
        "Task",
    ) is None


def test_relation_projection_reconciles_stale_mapping_edges(monkeypatch) -> None:
    class ReconcilingTx(FakeTx):
        def run(self, query: str, **params):
            self.calls.append((query, params))
            if "AS reconciled" in query:
                return FakeResult(projected=0, reconciled=2)
            return FakeResult()

    monkeypatch.setattr(
        mapping_executor,
        "mysql_rows",
        lambda sql, params: [{"source_id": "TASK-NEW", "target_id": "REPORT-001"}],
    )
    bundle = MappingBundle(
        class_mappings=[],
        relation_mappings=[
            {
                "rule_id": "RULE-HAS-REPORT",
                "relation_name": "hasInspectionReport",
                "domain": "Task",
                "range": "InspectionReport",
                "source_table": "inspection_report",
                "source_alias": "r",
                "join_clause": "",
                "where_clause": "",
                "from_field": "r.task_id",
                "to_field": "r.report_id",
                "property_fields_json": "",
                "event_entity_types": "InspectionReport",
                "event_filter_field": "r.report_id",
            }
        ],
    )
    tx = ReconcilingTx()

    result = mapping_executor.project_event_from_mappings(
        tx,
        {"event_id": 103, "entity_type": "InspectionReport", "entity_id": "REPORT-001", "operation": "UPDATE"},
        "DMO-V2",
        bundle,
    )

    assert result["projected_relationships"] == 1
    assert result["reconciled_relationships"] == 2
    cleanup_query, cleanup_params = next(
        (query, params) for query, params in tx.calls if "AS reconciled" in query
    )
    assert "dst.node_id=$anchor_id" in cleanup_query
    assert "rel.mapping_rule_id IS NULL OR rel.mapping_rule_id=$rule_id" in cleanup_query
    assert cleanup_params["current_pairs"] == [["TASK-NEW", "REPORT-001"]]


def test_class_mapping_preflight_checks_sample_and_incremental_sql(monkeypatch) -> None:
    mysql_calls: list[tuple[str, tuple | None]] = []

    def fake_mysql_rows(sql: str, params: tuple | None = None):
        mysql_calls.append((sql, params))
        if sql.startswith("EXPLAIN"):
            return [{"table": "task"}]
        return [{"node_id": "TASK-001", "node_label": "TASK-001", "status": "RUNNING"}]

    monkeypatch.setattr(mapping_executor, "mysql_rows", fake_mysql_rows)
    result = mapping_executor.validate_class_mapping(
        {
            "class_name": "Task",
            "source_table": "task",
            "source_alias": "t",
            "id_field": "t.taskID",
            "label_field": "t.taskCode",
            "join_clause": "",
            "where_clause": "t.taskType='MAIN' OR t.taskType IS NULL",
            "property_fields_json": "t.status",
            "event_entity_types": "Task",
            "event_filter_field": "t.taskID",
        }
    )

    assert result["ok"] is True
    assert result["sample_rows"] == 1
    assert result["delete_supported"] is True
    assert mysql_calls[1][0].startswith("EXPLAIN SELECT")
    assert "WHERE (t.taskType='MAIN' OR t.taskType IS NULL) AND (t.taskID=%s)" in mysql_calls[1][0]
