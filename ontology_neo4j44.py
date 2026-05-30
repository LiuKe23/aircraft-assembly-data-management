from __future__ import annotations

from contextlib import contextmanager
from typing import Any

from neo4j import GraphDatabase


NEO4J_URI = "neo4j://localhost:7693"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "123456"
NEO4J_DATABASE = "neo4j"
ONTOLOGY_VERSION_ID = "DMO-V1"


CLASS_ROWS = [
    {
        "name": "ProductInstance",
        "label": "产品实例",
        "comment": "活动翼面群机制造 Demo 产品实例",
        "source_table": "product_instances",
        "source_alias": "p",
        "id_field": "p.instance_id",
        "label_field": "p.instance_name",
        "where_clause": "p.instance_type='ProductInstance'",
        "property_fields": ["p.sequence_no", "p.variant_note"],
    },
    {
        "name": "PanelInstance",
        "label": "壁板实例",
        "comment": "产品结构中的壁板实例",
        "source_table": "product_instances",
        "source_alias": "p",
        "id_field": "p.instance_id",
        "label_field": "p.instance_name",
        "where_clause": "p.instance_type='PanelInstance'",
        "property_fields": ["p.sequence_no", "p.variant_note"],
    },
    {
        "name": "HoleGroup",
        "label": "孔组",
        "comment": "壁板上按工艺或任务划分的孔组",
        "source_table": "hole_groups",
        "source_alias": "g",
        "id_field": "g.group_id",
        "label_field": "g.group_name",
        "where_clause": "",
        "property_fields": ["g.group_code", "g.hole_count"],
    },
    {
        "name": "HoleFeature",
        "label": "孔特征",
        "comment": "孔组中的具体孔特征",
        "source_table": "feature_instances",
        "source_alias": "f",
        "id_field": "f.feature_id",
        "label_field": "f.feature_name",
        "where_clause": "f.feature_type='HoleFeature'",
        "property_fields": ["f.diameter_mm", "f.x", "f.y", "f.z"],
    },
    {
        "name": "TaskGroup",
        "label": "任务组",
        "comment": "壁板级任务组",
        "source_table": "tasks",
        "source_alias": "t",
        "id_field": "t.taskID",
        "label_field": "t.taskCode",
        "where_clause": "t.taskType='TaskGroup' AND t.taskID LIKE 'TG-PANEL-%'",
        "property_fields": ["t.progress", "t.status", "t.updated_at"],
    },
    {
        "name": "Task",
        "label": "孔组任务",
        "comment": "面向孔组执行的任务",
        "source_table": "tasks",
        "source_alias": "t",
        "id_field": "t.taskID",
        "label_field": "t.taskCode",
        "where_clause": "t.taskType='Task' AND t.taskID LIKE 'T-HG-%'",
        "property_fields": ["t.progress", "t.status", "t.updated_at"],
    },
    {
        "name": "Process",
        "label": "工艺",
        "comment": "制孔、检测等工艺过程",
        "source_table": "process_catalog",
        "source_alias": "p",
        "id_field": "p.process_id",
        "label_field": "p.process_name",
        "where_clause": "",
        "property_fields": ["p.process_code", "p.description"],
    },
    {
        "name": "Equipment",
        "label": "设备",
        "comment": "设备或站位资源",
        "source_table": "equipment_catalog",
        "source_alias": "e",
        "id_field": "e.equipment_id",
        "label_field": "e.equipment_name",
        "where_clause": "",
        "property_fields": ["e.status", "e.capability", "e.updated_at"],
    },
    {
        "name": "DigitalModel",
        "label": "数字模型",
        "comment": "通过 hasModel 关联形成业务语义的数模对象",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "id_field": "b.object_id",
        "label_field": "o.object_key",
        "where_clause": "b.semantic_class='DigitalModel'",
        "join_clause": "JOIN minio_objects o ON o.object_id=b.object_id",
        "property_fields": ["o.bucket", "o.object_key", "o.storage_url", "o.size_bytes", "o.content_type"],
    },
    {
        "name": "ProcessDocument",
        "label": "工艺文档",
        "comment": "通过 hasAttachment 关联形成业务语义的工艺文档",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "id_field": "b.object_id",
        "label_field": "o.object_key",
        "where_clause": "b.semantic_class='ProcessDocument'",
        "join_clause": "JOIN minio_objects o ON o.object_id=b.object_id",
        "property_fields": ["o.bucket", "o.object_key", "o.storage_url", "o.size_bytes", "o.content_type"],
    },
    {
        "name": "Image",
        "label": "图片",
        "comment": "通过 hasAttachment 关联形成业务语义的图片对象",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "id_field": "b.object_id",
        "label_field": "o.object_key",
        "where_clause": "b.semantic_class='Image'",
        "join_clause": "JOIN minio_objects o ON o.object_id=b.object_id",
        "property_fields": ["o.bucket", "o.object_key", "o.storage_url", "o.size_bytes", "o.content_type"],
    },
    {
        "name": "Document",
        "label": "文档",
        "comment": "项目文档对象",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "id_field": "b.object_id",
        "label_field": "o.object_key",
        "where_clause": "b.semantic_class='Document'",
        "join_clause": "JOIN minio_objects o ON o.object_id=b.object_id",
        "property_fields": ["o.bucket", "o.object_key", "o.storage_url", "o.size_bytes", "o.content_type"],
    },
    {
        "name": "OntologyFile",
        "label": "本体文件",
        "comment": "本体版本导出文件",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "id_field": "b.object_id",
        "label_field": "o.object_key",
        "where_clause": "b.semantic_class='OntologyFile'",
        "join_clause": "JOIN minio_objects o ON o.object_id=b.object_id",
        "property_fields": ["o.bucket", "o.object_key", "o.storage_url", "o.size_bytes", "o.content_type"],
    },
]


RELATION_ROWS = [
    {
        "name": "hasComponent",
        "label": "组成关系",
        "domain": "ProductInstance",
        "range": "PanelInstance",
        "comment": "产品由壁板组成",
        "source_table": "product_instances",
        "source_alias": "p",
        "join_clause": "",
        "where_clause": "p.parent_id IS NOT NULL AND p.instance_type='PanelInstance'",
        "from_field": "p.parent_id",
        "to_field": "p.instance_id",
        "property_fields": [],
    },
    {
        "name": "hasHoleGroup",
        "label": "孔组划分",
        "domain": "PanelInstance",
        "range": "HoleGroup",
        "comment": "壁板划分为孔组",
        "source_table": "hole_groups",
        "source_alias": "g",
        "join_clause": "",
        "where_clause": "",
        "from_field": "g.panel_id",
        "to_field": "g.group_id",
        "property_fields": [],
    },
    {
        "name": "contains",
        "label": "包含",
        "domain": "HoleGroup",
        "range": "HoleFeature",
        "comment": "孔组包含具体孔",
        "source_table": "feature_instances",
        "source_alias": "f",
        "join_clause": "",
        "where_clause": "f.feature_type='HoleFeature'",
        "from_field": "f.owner_instance_id",
        "to_field": "f.feature_id",
        "property_fields": [],
    },
    {
        "name": "contains",
        "label": "包含",
        "domain": "TaskGroup",
        "range": "Task",
        "comment": "任务组包含孔组任务",
        "source_table": "tasks",
        "source_alias": "t",
        "join_clause": "",
        "where_clause": "t.parentTaskID IS NOT NULL AND t.taskType='Task' AND t.taskID LIKE 'T-HG-%'",
        "from_field": "t.parentTaskID",
        "to_field": "t.taskID",
        "property_fields": [],
    },
    {
        "name": "operatesOn",
        "label": "作用对象",
        "domain": "TaskGroup",
        "range": "PanelInstance",
        "comment": "任务组作用于壁板",
        "source_table": "tasks",
        "source_alias": "t",
        "join_clause": "",
        "where_clause": "t.taskType='TaskGroup'",
        "from_field": "t.taskID",
        "to_field": "t.target_id",
        "property_fields": [],
    },
    {
        "name": "operatesOn",
        "label": "作用对象",
        "domain": "Task",
        "range": "HoleGroup",
        "comment": "孔组任务作用于孔组",
        "source_table": "tasks",
        "source_alias": "t",
        "join_clause": "",
        "where_clause": "t.taskType='Task'",
        "from_field": "t.taskID",
        "to_field": "t.target_id",
        "property_fields": [],
    },
    {
        "name": "allocatedTo",
        "label": "设备分配",
        "domain": "Task",
        "range": "Equipment",
        "comment": "孔组任务分配到设备",
        "source_table": "resource_bindings",
        "source_alias": "r",
        "join_clause": "",
        "where_clause": "",
        "from_field": "r.task_id",
        "to_field": "r.equipment_id",
        "property_fields": ["r.binding_reason"],
    },
    {
        "name": "requiresProcess",
        "label": "工艺需求",
        "domain": "HoleGroup",
        "range": "Process",
        "comment": "孔组需要工艺",
        "source_table": "hole_groups",
        "source_alias": "g",
        "join_clause": "",
        "where_clause": "",
        "from_field": "g.group_id",
        "to_field": "g.process_id",
        "property_fields": [],
    },
    {
        "name": "hasModel",
        "label": "模型指针",
        "domain": "PanelInstance",
        "range": "DigitalModel",
        "comment": "壁板关联数模对象",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "join_clause": "",
        "where_clause": "b.relation_name='hasModel' AND b.semantic_class='DigitalModel'",
        "from_field": "b.owner_id",
        "to_field": "b.object_id",
        "property_fields": [],
    },
    {
        "name": "hasAttachment",
        "label": "附件",
        "domain": "HoleGroup",
        "range": "ProcessDocument",
        "comment": "孔组关联工艺文档",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "join_clause": "",
        "where_clause": "b.relation_name='hasAttachment' AND b.semantic_class='ProcessDocument'",
        "from_field": "b.owner_id",
        "to_field": "b.object_id",
        "property_fields": [],
    },
    {
        "name": "hasAttachment",
        "label": "附件",
        "domain": "HoleFeature",
        "range": "Image",
        "comment": "孔特征关联图片附件",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "join_clause": "",
        "where_clause": "b.relation_name='hasAttachment' AND b.semantic_class='Image'",
        "from_field": "b.owner_id",
        "to_field": "b.object_id",
        "property_fields": [],
    },
    {
        "name": "usesOntology",
        "label": "使用本体",
        "domain": "ProductInstance",
        "range": "OntologyFile",
        "comment": "产品图谱使用的本体版本",
        "source_table": "object_semantic_bindings",
        "source_alias": "b",
        "join_clause": "",
        "where_clause": "b.relation_name='usesOntology' AND b.semantic_class='OntologyFile'",
        "from_field": "b.owner_id",
        "to_field": "b.object_id",
        "property_fields": [],
    },
]


@contextmanager
def driver_session():
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        with driver.session(database=NEO4J_DATABASE) as session:
            yield session
    finally:
        driver.close()


def run_query(query: str, **params: Any) -> list[dict[str, Any]]:
    with driver_session() as session:
        result = session.run(query, **params)
        return [record.data() for record in result]


def ensure_constraints() -> None:
    queries = [
        "CREATE CONSTRAINT ontology_version_id IF NOT EXISTS FOR (v:OntologyVersion) REQUIRE v.version_id IS UNIQUE",
        "CREATE CONSTRAINT ontology_class_key IF NOT EXISTS FOR (c:OntologyClass) REQUIRE (c.version_id, c.name) IS UNIQUE",
        "CREATE CONSTRAINT ontology_relation_key IF NOT EXISTS FOR (r:OntologyRelation) REQUIRE (r.version_id, r.rule_id) IS UNIQUE",
        "CREATE CONSTRAINT class_mapping_key IF NOT EXISTS FOR (m:ClassMapping) REQUIRE (m.version_id, m.class_name) IS UNIQUE",
        "CREATE CONSTRAINT relation_mapping_key IF NOT EXISTS FOR (m:RelationMapping) REQUIRE (m.version_id, m.relation_rule_id) IS UNIQUE",
    ]
    with driver_session() as session:
        for query in queries:
            session.run(query).consume()


def init_dmo_v1() -> dict[str, int]:
    ensure_constraints()
    with driver_session() as session:
        for query in [
            "MATCH (m:ClassMapping {version_id:$version_id}) DETACH DELETE m",
            "MATCH (m:RelationMapping {version_id:$version_id}) DETACH DELETE m",
            "MATCH (c:OntologyClass {version_id:$version_id}) DETACH DELETE c",
            "MATCH (r:OntologyRelation {version_id:$version_id}) DETACH DELETE r",
            "MATCH (v:OntologyVersion {version_id:$version_id}) DETACH DELETE v",
        ]:
            session.run(query, version_id=ONTOLOGY_VERSION_ID).consume()
        session.run(
            """
            MERGE (v:OntologyVersion {version_id:$version_id})
            SET v.status='ACTIVE',
                v.created_at=coalesce(v.created_at, datetime()),
                v.description='孔组任务视角的数据管理 Demo 本体版本'
            WITH v
            MATCH (old:OntologyVersion)
            WHERE old.version_id <> $version_id AND old.status='ACTIVE'
            SET old.status='INACTIVE'
            """,
            version_id=ONTOLOGY_VERSION_ID,
        ).consume()
        for row in CLASS_ROWS:
            session.run(
                """
                MATCH (v:OntologyVersion {version_id:$version_id})
                MERGE (c:OntologyClass {version_id:$version_id, name:$name})
                SET c.uri=$uri,
                    c.label=$label,
                    c.comment=$comment,
                    c.active=true,
                    c.deleted=false,
                    c.updated_at=datetime()
                MERGE (v)-[:HAS_CLASS]->(c)
                MERGE (m:ClassMapping {version_id:$version_id, class_name:$name})
                SET m.source_type='mysql_table',
                    m.source_table=$source_table,
                    m.source_alias=$source_alias,
                    m.id_field=$id_field,
                    m.label_field=$label_field,
                    m.where_clause=$where_clause,
                    m.join_clause=$join_clause,
                    m.property_fields_json=$property_fields_json,
                    m.active=true,
                    m.deleted=false,
                    m.updated_at=datetime()
                REMOVE m.source_name
                REMOVE m.node_type_field
                MERGE (c)-[:HAS_CLASS_MAPPING]->(m)
                """,
                version_id=ONTOLOGY_VERSION_ID,
                name=row["name"],
                uri=f"http://example.org/data-management-demo#{row['name']}",
                label=row["label"],
                comment=row["comment"],
                source_table=row["source_table"],
                source_alias=row["source_alias"],
                id_field=row["id_field"],
                label_field=row["label_field"],
                where_clause=row["where_clause"],
                join_clause=row.get("join_clause", ""),
                property_fields_json=",".join(row["property_fields"]),
            ).consume()
        for idx, row in enumerate(RELATION_ROWS, start=1):
            rule_id = f"RULE-{idx:03d}"
            session.run(
                """
                MATCH (v:OntologyVersion {version_id:$version_id})
                MATCH (d:OntologyClass {version_id:$version_id, name:$domain})
                MATCH (g:OntologyClass {version_id:$version_id, name:$range})
                MERGE (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
                SET r.uri=$uri,
                    r.name=$name,
                    r.label=$label,
                    r.comment=$comment,
                    r.active=true,
                    r.deleted=false,
                    r.updated_at=datetime()
                MERGE (v)-[:HAS_RELATION]->(r)
                MERGE (r)-[:DOMAIN]->(d)
                MERGE (r)-[:RANGE]->(g)
                MERGE (m:RelationMapping {version_id:$version_id, relation_rule_id:$rule_id})
                SET m.relation_name=$name,
                    m.source_type='mysql_table',
                    m.source_table=$source_table,
                    m.source_alias=$source_alias,
                    m.join_clause=$join_clause,
                    m.where_clause=$where_clause,
                    m.from_field=$from_field,
                    m.to_field=$to_field,
                    m.property_fields_json=$property_fields_json,
                    m.active=true,
                    m.deleted=false,
                    m.updated_at=datetime()
                REMOVE m.source_name
                MERGE (r)-[:HAS_RELATION_MAPPING]->(m)
                """,
                version_id=ONTOLOGY_VERSION_ID,
                rule_id=rule_id,
                uri=f"http://example.org/data-management-demo#{row['name']}",
                name=row["name"],
                label=row["label"],
                domain=row["domain"],
                range=row["range"],
                comment=row["comment"],
                source_table=row["source_table"],
                source_alias=row["source_alias"],
                join_clause=row["join_clause"],
                where_clause=row["where_clause"],
                from_field=row["from_field"],
                to_field=row["to_field"],
                property_fields_json=",".join(row["property_fields"]),
            ).consume()
    return {
        "classes": len(CLASS_ROWS),
        "relations": len(RELATION_ROWS),
        "class_mappings": len(CLASS_ROWS),
        "relation_mappings": len(RELATION_ROWS),
    }


def active_version() -> str:
    rows = run_query("MATCH (v:OntologyVersion {status:'ACTIVE'}) RETURN v.version_id AS version_id LIMIT 1")
    return rows[0]["version_id"] if rows else ONTOLOGY_VERSION_ID


def class_mappings(version_id: str | None = None) -> list[dict[str, Any]]:
    version = version_id or active_version()
    return run_query(
        """
        MATCH (:OntologyVersion {version_id:$version})-[:HAS_CLASS]->(c:OntologyClass {active:true})
        MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping {active:true})
        WHERE coalesce(c.deleted,false)=false AND coalesce(m.deleted,false)=false
        RETURN c.name AS class_name,
               m.source_type AS source_type,
               m.source_table AS source_table,
               m.source_alias AS source_alias,
               m.id_field AS id_field,
               m.label_field AS label_field,
               m.where_clause AS where_clause,
               m.join_clause AS join_clause,
               m.property_fields_json AS property_fields_json
        ORDER BY c.name
        """,
        version=version,
    )


def relation_mappings(version_id: str | None = None) -> list[dict[str, Any]]:
    version = version_id or active_version()
    return run_query(
        """
        MATCH (:OntologyVersion {version_id:$version})-[:HAS_RELATION]->(r:OntologyRelation {active:true})
        MATCH (r)-[:DOMAIN]->(d:OntologyClass {active:true})
        MATCH (r)-[:RANGE]->(g:OntologyClass {active:true})
        MATCH (r)-[:HAS_RELATION_MAPPING]->(m:RelationMapping {active:true})
        WHERE coalesce(r.deleted,false)=false
          AND coalesce(d.deleted,false)=false
          AND coalesce(g.deleted,false)=false
          AND coalesce(m.deleted,false)=false
        RETURN r.rule_id AS rule_id,
               r.name AS relation_name,
               d.name AS domain,
               g.name AS range,
               m.source_type AS source_type,
               m.source_table AS source_table,
               m.source_alias AS source_alias,
               m.join_clause AS join_clause,
               m.where_clause AS where_clause,
               m.from_field AS from_field,
               m.to_field AS to_field,
               m.property_fields_json AS property_fields_json
        ORDER BY r.rule_id
        """,
        version=version,
    )


def ontology_rules(version_id: str | None = None) -> list[dict[str, Any]]:
    return relation_mappings(version_id)


if __name__ == "__main__":
    print(init_dmo_v1())
    print(relation_mappings(ONTOLOGY_VERSION_ID))
