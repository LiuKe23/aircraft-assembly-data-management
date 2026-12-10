from __future__ import annotations

from typing import Any

from app.services.legacy.data_access import neo4j_session, run_cypher
from app.services.ontology_service import complete_revision, publish_version
from app.services.projection_service import activation_readiness, mapping_preflight, regenerate_graph


VERSION_ID = "DMO-V4"

CLASS_DEFINITIONS = [
    {
        "name": "AssemblyObject", "label": "Assembly Object", "comment": "装配层级中的对象基类",
        "table": "assembly_objects", "alias": "ao", "id": "ao.object_id", "label_field": "ao.object_name",
        "props": "ao.object_code,ao.product_id,ao.object_type,ao.parent_object_id,ao.description",
        "where": "", "events": "AssemblyObject", "filter": "ao.object_id",
    },
    {
        "name": "Assembly", "label": "Assembly", "comment": "装配体对象",
        "table": "assembly_objects", "alias": "ao", "id": "ao.object_id", "label_field": "ao.object_name",
        "props": "ao.object_code,ao.product_id,ao.object_type,ao.parent_object_id,ao.description",
        "where": "ao.object_type='ASSEMBLY'", "events": "AssemblyObject", "filter": "ao.object_id",
    },
    {
        "name": "Part", "label": "Part", "comment": "零件对象",
        "table": "assembly_objects", "alias": "ao", "id": "ao.object_id", "label_field": "ao.object_name",
        "props": "ao.object_code,ao.product_id,ao.object_type,ao.parent_object_id,ao.description",
        "where": "ao.object_type='PART'", "events": "AssemblyObject", "filter": "ao.object_id",
    },
    {
        "name": "ConnectionFeature", "label": "Connection Feature", "comment": "连接或配合特征",
        "table": "assembly_objects", "alias": "ao", "id": "ao.object_id", "label_field": "ao.object_name",
        "props": "ao.object_code,ao.product_id,ao.object_type,ao.parent_object_id,ao.description",
        "where": "ao.object_type='CONNECTION_FEATURE'", "events": "AssemblyObject", "filter": "ao.object_id",
    },
    {
        "name": "ProcessOperation", "label": "Process Operation", "comment": "面向工艺规划的操作",
        "table": "process_operations", "alias": "op", "id": "op.operation_id", "label_field": "op.operation_name",
        "props": "op.product_id,op.operation_code,op.operation_type,op.sequence_no,op.description",
        "where": "", "events": "ProcessOperation", "filter": "op.operation_id",
    },
    {
        "name": "EngineeringAssetVersion", "label": "Engineering Asset Version", "comment": "不可变工程文件版本",
        "table": "engineering_asset_versions", "alias": "av", "id": "av.asset_version_id", "label_field": "a.asset_name",
        "props": "av.asset_id,av.version_code,av.sha256,av.file_object_id,mo.bucket,mo.object_key,mo.content_type",
        "join": "JOIN engineering_assets a ON a.asset_id=av.asset_id JOIN minio_objects mo ON mo.object_id=av.file_object_id",
        "where": "", "events": "EngineeringAssetVersion", "filter": "av.asset_version_id",
    },
    {
        "name": "ParameterSet", "label": "Parameter Set", "comment": "不可变工艺参数版本",
        "table": "process_parameter_sets", "alias": "ps", "id": "ps.parameter_set_id", "label_field": "ps.parameter_code",
        "props": "ps.version_code,ps.sha256,ps.created_at",
        "where": "", "events": "ParameterSet", "filter": "ps.parameter_set_id",
    },
    {
        "name": "ConfirmedFact", "label": "Confirmed Fact", "comment": "经工艺人员确认的候选事实",
        "table": "extracted_facts", "alias": "f", "id": "f.fact_id", "label_field": "f.predicate",
        "props": "f.fact_type,f.subject_object_id,f.predicate,JSON_UNQUOTE(f.reviewed_value_json) AS confirmed_value,f.source_locator,f.confidence,f.reviewer,f.reviewed_at",
        "where": "f.review_status='CONFIRMED'", "events": "ConfirmedFact", "filter": "f.fact_id",
    },
    {
        "name": "ResourceStatusSnapshot", "label": "Resource Status Snapshot", "comment": "带有效期的资源状态快照",
        "table": "resource_status_snapshots", "alias": "rs", "id": "rs.snapshot_id", "label_field": "rs.status",
        "props": "rs.equipment_id,rs.status,rs.observed_at,rs.expires_at,rs.fetch_status",
        "where": "rs.fetch_status='SUCCESS'", "events": "ResourceStatusSnapshot", "filter": "rs.snapshot_id",
    },
    {
        "name": "PlanningSnapshot", "label": "Planning Snapshot", "comment": "规划确认时采用的数据依据快照",
        "table": "planning_snapshots", "alias": "s", "id": "s.snapshot_id", "label_field": "s.snapshot_code",
        "props": "s.object_id,s.ontology_version_id,s.mapping_fingerprint,s.confirmed_by,s.confirmed_at,s.note",
        "where": "", "events": "PlanningSnapshot", "filter": "s.snapshot_id",
    },
]

RELATION_DEFINITIONS = [
    ("V4-R014", "hasAttachment", "ProcessOperation", "Attachment", "object_bindings", "b", "b.business_object_id", "b.file_object_id", "b.business_object_kind='process_operation'", "AttachmentBinding", "b.file_object_id"),
    ("V4-R015", "hasAttachment", "AssemblyObject", "Attachment", "object_bindings", "b", "b.business_object_id", "b.file_object_id", "b.business_object_kind='assembly_object'", "AttachmentBinding", "b.file_object_id"),
    ("V4-R013", "hasPart", "AssemblyObject", "Assembly", "assembly_objects", "child", "child.parent_object_id", "child.object_id", "child.object_type='ASSEMBLY' AND child.parent_object_id IS NOT NULL", "AssemblyObject", "child.object_id"),
    ("V4-R001", "hasPart", "Assembly", "Part", "assembly_objects", "child", "child.parent_object_id", "child.object_id", "child.object_type='PART'", "AssemblyObject", "child.object_id"),
    ("V4-R002", "hasFeature", "AssemblyObject", "ConnectionFeature", "assembly_objects", "child", "child.parent_object_id", "child.object_id", "child.object_type='CONNECTION_FEATURE'", "AssemblyObject", "child.object_id"),
    ("V4-R003", "connectsObject", "ConnectionFeature", "AssemblyObject", "assembly_object_relations", "r", "r.source_object_id", "r.target_object_id", "r.relation_type IN ('CONNECTED_TO','MATES_WITH')", "AssemblyObjectRelation", "r.source_object_id"),
    ("V4-R004", "operatesOn", "ProcessOperation", "AssemblyObject", "operation_targets", "ot", "ot.operation_id", "ot.object_id", "", "OperationTarget", "ot.operation_id"),
    ("V4-R005", "dependsOn", "ProcessOperation", "ProcessOperation", "operation_dependencies", "d", "d.predecessor_operation_id", "d.successor_operation_id", "", "OperationDependency", "d.predecessor_operation_id"),
    ("V4-R006", "usesParameterSet", "ProcessOperation", "ParameterSet", "operation_parameter_bindings", "pb", "pb.operation_id", "pb.parameter_set_id", "", "ParameterSet", "pb.parameter_set_id"),
    ("V4-R007", "requiresResource", "ProcessOperation", "Equipment", "operation_resource_bindings", "rb", "rb.operation_id", "rb.equipment_id", "", "OperationResource", "rb.operation_id"),
    ("V4-R008", "describedBy", "AssemblyObject", "EngineeringAssetVersion", "asset_version_applicability", "ap", "ap.object_id", "ap.asset_version_id", "", "EngineeringAssetVersion", "ap.asset_version_id"),
    ("V4-R009", "derivedFrom", "ConfirmedFact", "EngineeringAssetVersion", "extracted_facts", "f", "f.fact_id", "f.source_asset_version_id", "f.review_status='CONFIRMED' AND f.source_asset_version_id IS NOT NULL", "ConfirmedFact", "f.fact_id"),
    ("V4-R010", "applicableTo", "EngineeringAssetVersion", "AssemblyObject", "asset_version_applicability", "ap", "ap.asset_version_id", "ap.object_id", "", "EngineeringAssetVersion", "ap.asset_version_id"),
    ("V4-R011", "usesVersion", "PlanningSnapshot", "EngineeringAssetVersion", "planning_snapshot_items", "i", "i.snapshot_id", "i.item_ref_id", "i.item_type='asset_version'", "PlanningSnapshot", "i.snapshot_id"),
    ("V4-R012", "usesResourceSnapshot", "PlanningSnapshot", "ResourceStatusSnapshot", "planning_snapshot_items", "i", "i.snapshot_id", "i.item_ref_id", "i.item_type='resource_snapshot'", "PlanningSnapshot", "i.snapshot_id"),
]


def _configure_revision() -> None:
    with neo4j_session() as session:
        tx = session.begin_transaction()
        try:
            for definition in CLASS_DEFINITIONS:
                tx.run(
                    """
                    MATCH (v:OntologyVersion {version_id:$version_id})
                    MERGE (c:OntologyClass {version_id:$version_id,name:$name})
                    ON CREATE SET c.uri=$uri,c.created_at=datetime()
                    SET c.label=$label,c.comment=$comment,c.active=true,c.deleted=false,c.updated_at=datetime()
                    MERGE (v)-[:HAS_CLASS]->(c)
                    MERGE (m:ClassMapping {version_id:$version_id,class_name:$name})
                    SET m.source_type='mysql',m.source_table=$table,m.source_alias=$alias,
                        m.id_field=$id_field,m.label_field=$label_field,m.join_clause=$join,
                        m.where_clause=$where,m.property_fields_json=$props,
                        m.event_entity_types=$events,m.event_filter_field=$filter,
                        m.active=true,m.deleted=false,m.updated_at=datetime()
                    MERGE (c)-[:HAS_CLASS_MAPPING]->(m)
                    """,
                    version_id=VERSION_ID,
                    name=definition["name"],
                    uri=f"http://example.org/aircraft-assembly#{definition['name']}",
                    label=definition["label"], comment=definition["comment"],
                    table=definition["table"], alias=definition["alias"],
                    id_field=definition["id"], label_field=definition["label_field"],
                    join=definition.get("join", ""), where=definition["where"],
                    props=definition["props"], events=definition["events"], filter=definition["filter"],
                ).consume()
            for rule_id, name, domain, range_name, table, alias, from_field, to_field, where, event_type, filter_field in RELATION_DEFINITIONS:
                tx.run(
                    """
                    MATCH (v:OntologyVersion {version_id:$version_id})
                    MATCH (d:OntologyClass {version_id:$version_id,name:$domain})
                    MATCH (g:OntologyClass {version_id:$version_id,name:$range_name})
                    MERGE (r:OntologyRelation {version_id:$version_id,rule_id:$rule_id})
                    ON CREATE SET r.uri=$uri,r.created_at=datetime()
                    SET r.name=$name,r.label=$name,r.comment=$comment,r.active=true,r.deleted=false,r.updated_at=datetime()
                    MERGE (v)-[:HAS_RELATION]->(r)
                    WITH r,d,g
                    OPTIONAL MATCH (r)-[old_d:DOMAIN]->()
                    OPTIONAL MATCH (r)-[old_g:RANGE]->()
                    DELETE old_d,old_g
                    MERGE (r)-[:DOMAIN]->(d)
                    MERGE (r)-[:RANGE]->(g)
                    MERGE (m:RelationMapping {version_id:$version_id,relation_rule_id:$rule_id})
                    SET m.source_type='mysql',m.source_table=$table,m.source_alias=$alias,
                        m.join_clause='',m.where_clause=$where,m.from_field=$from_field,m.to_field=$to_field,
                        m.property_fields_json='',m.event_entity_types=$event_type,
                        m.event_filter_field=$filter_field,m.active=true,m.deleted=false,m.updated_at=datetime()
                    MERGE (r)-[:HAS_RELATION_MAPPING]->(m)
                    """,
                    version_id=VERSION_ID, rule_id=rule_id, name=name, domain=domain, range_name=range_name,
                    uri=f"http://example.org/aircraft-assembly#{name}", comment=f"DMO-V4 {name} mapping",
                    table=table, alias=alias, where=where, from_field=from_field, to_field=to_field,
                    event_type=event_type, filter_field=filter_field,
                ).consume()
            tx.commit()
        except Exception:
            tx.rollback()
            raise


def prepare_dmo_v4(confirm: bool = False) -> dict[str, Any]:
    if confirm is not True:
        return {"ok": False, "executed": False, "message": "创建并重建 DMO-V4 需要显式确认。"}
    try:
        versions = run_cypher(
            "MATCH (v:OntologyVersion {version_id:$version_id}) RETURN v.status AS status",
            version_id=VERSION_ID,
        )
        created = not versions
        if created:
            published = publish_version("DMO-V3", VERSION_ID, "Ontology projection for offline aircraft assembly process planning")
            if not published.get("ok"):
                return {"ok": False, "executed": False, "phase": "publish", "publish": published}
            status = "REVISING"
        else:
            status = str(versions[0]["status"])
        if status == "ACTIVE":
            preflight = mapping_preflight(VERSION_ID)
            readiness = activation_readiness(VERSION_ID)
            return {"ok": bool(readiness.get("ok")), "executed": False, "created": False,
                    "version_id": VERSION_ID, "activated": True, "preflight": preflight,
                    "activation_readiness": readiness,
                    "message": "DMO-V4 已是活动版本，本次未修改活动映射。"}
        _configure_revision()
        preflight = mapping_preflight(VERSION_ID)
        if not preflight.get("ok"):
            return {"ok": False, "executed": False, "phase": "preflight", "created": created, "version_id": VERSION_ID, "preflight": preflight, "previous_version_preserved": True}
        if status == "REVISING":
            completed = complete_revision(VERSION_ID)
            if not completed.get("ok"):
                return {"ok": False, "executed": False, "phase": "complete_revision", "preflight": preflight, "completion": completed}
        projection = regenerate_graph(confirm=True, version_id=VERSION_ID)
        if not projection.get("executed"):
            return {"ok": False, "executed": False, "phase": projection.get("phase", "projection"), "preflight": preflight, "projection": projection, "previous_version_preserved": True}
        readiness = activation_readiness(VERSION_ID)
        return {
            "ok": bool(readiness["ok"]),
            "executed": True,
            "created": created,
            "version_id": VERSION_ID,
            "message": "DMO-V4 已完成预检和原子全量投影；只有 Outbox 健康且确认投影新鲜后才能显式激活。",
            "preflight": preflight,
            "projection": projection,
            "activation_readiness": readiness,
            "activated": False,
        }
    except Exception as exc:
        return {"ok": False, "executed": False, "phase": "release", "version_id": VERSION_ID, "message": str(exc), "previous_version_preserved": True}
