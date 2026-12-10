from __future__ import annotations

from typing import Any

from app.services.legacy.data_access import neo4j_session, run_cypher
from app.services.ontology_service import complete_revision, publish_version
from app.services.projection_service import mapping_preflight, regenerate_graph


DMO_V3 = "DMO-V3"

CLASS_INCREMENTAL_CONFIG = [
    {"key": "Attachment", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "DigitalModel", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "Equipment", "event_types": "Equipment", "filter_field": "e.equipment_id"},
    {
        "key": "HoleFeature",
        "event_types": "HoleFeature",
        "filter_field": "",
    },
    {"key": "Image", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "OntologyFile", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "ProcessDocument", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "Task", "event_types": "Task", "filter_field": "t.taskID"},
    {
        "key": "TaskDomain",
        "event_types": "ProcessSampleSummary",
        "filter_field": "td.domain_id",
    },
]

RELATION_INCREMENTAL_CONFIG = [
    {"key": "RULE-001", "event_types": "ProcessSampleSummary", "filter_field": "h.domain_id"},
    {"key": "RULE-002", "event_types": "Task", "filter_field": "t.taskID"},
    {"key": "RULE-003", "event_types": "ProcessSampleSummary", "filter_field": "td.domain_id"},
    {"key": "RULE-004", "event_types": "ProcessSampleSummary", "filter_field": "td.domain_id"},
    {"key": "RULE-005", "event_types": "ProcessSampleSummary", "filter_field": "td.domain_id"},
    {"key": "RULE-006", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "RULE-007", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "RULE-008", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
    {"key": "RULE-009", "event_types": "AttachmentBinding", "filter_field": "b.file_object_id"},
]


def _apply_incremental_config(tx) -> None:
    tx.run(
        """
        UNWIND $configs AS config
        MATCH (m:ClassMapping {version_id:$version_id, class_name:config.key})
        SET m.event_entity_types=config.event_types,
            m.event_filter_field=config.filter_field,
            m.updated_at=datetime()
        """,
        version_id=DMO_V3,
        configs=CLASS_INCREMENTAL_CONFIG,
    ).consume()
    tx.run(
        """
        UNWIND $configs AS config
        MATCH (m:RelationMapping {version_id:$version_id, relation_rule_id:config.key})
        SET m.event_entity_types=config.event_types,
            m.event_filter_field=config.filter_field,
            m.updated_at=datetime()
        """,
        version_id=DMO_V3,
        configs=RELATION_INCREMENTAL_CONFIG,
    ).consume()


def _incremental_config_matches() -> bool:
    class_rows = run_cypher(
        """
        MATCH (m:ClassMapping {version_id:$version_id})
        WHERE m.class_name IN $keys
        RETURN m.class_name AS key, m.event_entity_types AS event_types,
               m.event_filter_field AS filter_field
        """,
        version_id=DMO_V3,
        keys=[item["key"] for item in CLASS_INCREMENTAL_CONFIG],
    )
    relation_rows = run_cypher(
        """
        MATCH (m:RelationMapping {version_id:$version_id})
        WHERE m.relation_rule_id IN $keys
        RETURN m.relation_rule_id AS key, m.event_entity_types AS event_types,
               m.event_filter_field AS filter_field
        """,
        version_id=DMO_V3,
        keys=[item["key"] for item in RELATION_INCREMENTAL_CONFIG],
    )

    def normalized(rows: list[dict[str, Any]]) -> dict[str, tuple[str, str]]:
        return {
            str(row["key"]): (
                str(row.get("event_types") or ""),
                str(row.get("filter_field") or ""),
            )
            for row in rows
        }

    expected_classes = {
        item["key"]: (item["event_types"], item["filter_field"])
        for item in CLASS_INCREMENTAL_CONFIG
    }
    expected_relations = {
        item["key"]: (item["event_types"], item["filter_field"])
        for item in RELATION_INCREMENTAL_CONFIG
    }
    return normalized(class_rows) == expected_classes and normalized(relation_rows) == expected_relations


def _repair_existing_incremental_config() -> dict[str, Any]:
    with neo4j_session() as session:
        session.execute_write(lambda tx: _apply_incremental_config(tx))
    preflight = mapping_preflight(DMO_V3)
    if not preflight.get("ok"):
        return {
            "ok": False,
            "executed": False,
            "version_id": DMO_V3,
            "message": "DMO-V3 增量映射已更新，但映射预检失败。",
            "preflight": preflight,
        }
    projection = regenerate_graph(confirm=True, version_id=DMO_V3)
    if not projection.get("executed"):
        return {
            "ok": False,
            "executed": False,
            "version_id": DMO_V3,
            "message": "DMO-V3 增量映射已更新，但实例图重建失败。",
            "preflight": preflight,
            "projection": projection,
        }
    return {
        "ok": True,
        "executed": True,
        "repaired": True,
        "version_id": DMO_V3,
        "message": "DMO-V3 增量映射已补全，实例图已按新映射重建。",
        "preflight": preflight,
        "projection": projection,
    }


def _version_status(version_id: str) -> str | None:
    rows = run_cypher(
        "MATCH (v:OntologyVersion {version_id:$version_id}) RETURN v.status AS status",
        version_id=version_id,
    )
    return str(rows[0]["status"]) if rows else None


def _apply_dmo_v3_revision() -> None:
    with neo4j_session() as session:
        tx = session.begin_transaction()
        try:
            tx.run(
                """
                MATCH (c:OntologyClass {version_id:$version_id, name:'HoleFeature'})
                MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping)
                SET m.source_table='hole', m.source_alias='h',
                    m.id_field="CONCAT(h.domain_id, ':', h.hole_id)",
                    m.label_field='h.hole_id', m.join_clause='', m.where_clause='',
                    m.property_fields_json='h.hole_id,h.domain_id,h.diameter_mm,h.x,h.y,h.z,h.generated_at',
                    m.updated_at=datetime()
                """,
                version_id=DMO_V3,
            ).consume()
            _apply_incremental_config(tx)
            tx.run(
                """
                MATCH (c:OntologyClass {version_id:$version_id, name:'Process'})
                MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping)
                SET m.source_table='process', m.source_alias='p',
                    m.id_field='p.process_id', m.label_field='p.process_name',
                    m.join_clause='', m.where_clause='',
                    m.property_fields_json='p.process_code,p.description,p.status,p.source,p.updated_at',
                    m.updated_at=datetime()
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (v:OntologyVersion {version_id:$version_id})
                MATCH (old:OntologyClass {version_id:$version_id, name:'ProcessPrameter'})
                MERGE (current:OntologyClass {version_id:$version_id, name:'ProcessParameter'})
                ON CREATE SET current.uri='http://example.org/data-management-demo#ProcessParameter',
                              current.label='Process Parameter',
                              current.comment=old.comment,
                              current.active=coalesce(old.active,true),
                              current.deleted=false,
                              current.created_at=datetime()
                SET current.updated_at=datetime()
                MERGE (v)-[:HAS_CLASS]->(current)
                WITH old, current
                MATCH (old)-[:HAS_CLASS_MAPPING]->(source:ClassMapping)
                MERGE (mapping:ClassMapping {version_id:$version_id, class_name:'ProcessParameter'})
                SET mapping.source_type=source.source_type,
                    mapping.source_table=source.source_table,
                    mapping.source_alias=source.source_alias,
                    mapping.id_field=source.id_field,
                    mapping.label_field=source.label_field,
                    mapping.join_clause=source.join_clause,
                    mapping.where_clause=source.where_clause,
                    mapping.property_fields_json=source.property_fields_json,
                    mapping.event_entity_types=source.event_entity_types,
                    mapping.event_filter_field=source.event_filter_field,
                    mapping.active=coalesce(source.active,true),
                    mapping.deleted=false,
                    mapping.updated_at=datetime()
                MERGE (current)-[:HAS_CLASS_MAPPING]->(mapping)
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (target:OntologyClass {version_id:$version_id, name:'ProcessParameter'})
                MATCH (r:OntologyRelation {version_id:$version_id})
                WHERE r.rule_id IN ['RULE-010','RULE-011']
                OPTIONAL MATCH (r)-[old_range:RANGE]->()
                DELETE old_range
                SET r.name='hasProcessParameter', r.label='hasProcessParameter',
                    r.updated_at=datetime()
                MERGE (r)-[:RANGE]->(target)
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (m:RelationMapping {version_id:$version_id, relation_rule_id:'RULE-006'})
                SET m.join_clause='JOIN product p ON p.product_id=b.business_object_id',
                    m.updated_at=datetime()
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (m:RelationMapping {version_id:$version_id, relation_rule_id:'RULE-007'})
                SET m.join_clause='JOIN task_domain td ON td.domain_id=b.business_object_id',
                    m.updated_at=datetime()
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (m:RelationMapping {version_id:$version_id, relation_rule_id:'RULE-008'})
                SET m.join_clause="JOIN hole h ON CONCAT(h.domain_id, ':', h.hole_id)=b.business_object_id",
                    m.updated_at=datetime()
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (m:RelationMapping {version_id:$version_id, relation_rule_id:'RULE-009'})
                SET m.join_clause='JOIN product p ON p.product_id=b.business_object_id',
                    m.updated_at=datetime()
                """,
                version_id=DMO_V3,
            ).consume()
            tx.run(
                """
                MATCH (old:OntologyClass {version_id:$version_id, name:'ProcessPrameter'})
                OPTIONAL MATCH (old)-[:HAS_CLASS_MAPPING]->(mapping:ClassMapping)
                DETACH DELETE mapping, old
                """,
                version_id=DMO_V3,
            ).consume()
            tx.commit()
        except Exception:
            tx.rollback()
            raise


def prepare_dmo_v3(confirm: bool = False) -> dict[str, Any]:
    if confirm is not True:
        return {"ok": False, "executed": False, "message": "发布 DMO-V3 需要显式确认。"}
    status = _version_status(DMO_V3)
    created = False
    if status is None:
        result = publish_version("DMO-V1", DMO_V3, "Stable ontology-driven projection based on DMO-V1")
        if not result.get("ok"):
            return {"ok": False, "executed": False, **result}
        status = "REVISING"
        created = True
    if status == "REVISING":
        _apply_dmo_v3_revision()
        preflight = mapping_preflight(DMO_V3)
        if not preflight.get("ok"):
            return {
                "ok": False,
                "executed": False,
                "created": created,
                "version_id": DMO_V3,
                "message": "DMO-V3 已保留为修订状态，映射预检未通过。",
                "preflight": preflight,
            }
        completed = complete_revision(DMO_V3)
        return {
            "ok": bool(completed.get("ok")),
            "executed": bool(completed.get("ok")),
            "created": created,
            "version_id": DMO_V3,
            "message": completed.get("message"),
            "preflight": preflight,
        }
    if not _incremental_config_matches():
        return _repair_existing_incremental_config()
    preflight = mapping_preflight(DMO_V3)
    return {
        "ok": bool(preflight.get("ok")),
        "executed": False,
        "created": False,
        "version_id": DMO_V3,
        "message": f"DMO-V3 已存在，当前状态为 {status}。",
        "preflight": preflight,
    }
