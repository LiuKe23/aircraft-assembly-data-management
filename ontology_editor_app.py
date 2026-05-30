from __future__ import annotations

import json
import re
from typing import Any

import mysql.connector
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from minio import Minio
from neo4j import GraphDatabase

from run_data_management_demo import (
    cleanup_instance_redundant_properties,
    import_template_graph_to_neo4j,
    sync_outbox_once,
)


NEO4J_URI = "neo4j://localhost:7693"
NEO4J_AUTH = ("neo4j", "123456")
NEO4J_DATABASE = "neo4j"

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "123456",
    "database": "data_integration_demo",
    "charset": "utf8mb4",
    "use_unicode": True,
}

MINIO_ENDPOINT = "localhost:9000"
MINIO_ACCESS_KEY = "minio"
MINIO_SECRET_KEY = "12345678"


st.set_page_config(page_title="数据管理 Demo 本体与孔组任务", layout="wide")


def run_cypher(query: str, **params: Any) -> list[dict[str, Any]]:
    driver = GraphDatabase.driver(NEO4J_URI, auth=NEO4J_AUTH)
    try:
        with driver.session(database=NEO4J_DATABASE) as session:
            return [record.data() for record in session.run(query, **params)]
    finally:
        driver.close()


def mysql_rows(sql: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    conn = mysql.connector.connect(**MYSQL_CONFIG)
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        return cursor.fetchall()
    finally:
        conn.close()


@st.cache_resource
def minio_client() -> Minio:
    return Minio(MINIO_ENDPOINT, access_key=MINIO_ACCESS_KEY, secret_key=MINIO_SECRET_KEY, secure=False)


def read_minio_object(bucket: str, object_key: str) -> bytes:
    response = minio_client().get_object(bucket, object_key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()


def versions() -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (v:OntologyVersion)
        RETURN v.version_id AS version_id, v.status AS status, v.description AS description
        ORDER BY v.created_at DESC, v.version_id
        """
    )


def classes(version_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
        WHERE coalesce(c.deleted,false)=false
        RETURN c.name AS name, c.label AS label, c.comment AS comment, coalesce(c.active,true) AS active
        ORDER BY c.active DESC, c.name
        """,
        version_id=version_id,
    )


def relations(version_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
        WHERE coalesce(r.deleted,false)=false
        OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
        RETURN r.rule_id AS rule_id, r.name AS name, r.label AS label,
               d.name AS domain, g.name AS range, r.comment AS comment, coalesce(r.active,true) AS active
        ORDER BY r.active DESC, r.rule_id
        """,
        version_id=version_id,
    )


def class_mapping_rows(version_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
        WHERE coalesce(c.deleted,false)=false
        OPTIONAL MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping)
        RETURN c.name AS class_name,
               m.source_table AS source_table,
               m.source_alias AS source_alias,
               m.id_field AS id_field,
               m.label_field AS label_field,
               m.join_clause AS join_clause,
               m.where_clause AS where_clause,
               m.property_fields_json AS property_fields_json,
               coalesce(m.active,false) AS active
        ORDER BY c.name
        """,
        version_id=version_id,
    )


def relation_mapping_rows(version_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
        WHERE coalesce(r.deleted,false)=false
        OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
        OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(m:RelationMapping)
        RETURN r.rule_id AS rule_id, r.name AS relation_name, d.name AS domain, g.name AS range,
               m.source_table AS source_table,
               m.source_alias AS source_alias,
               m.join_clause AS join_clause,
               m.where_clause AS where_clause,
               m.from_field AS from_field,
               m.to_field AS to_field,
               m.property_fields_json AS property_fields_json,
               coalesce(m.active,false) AS active
        ORDER BY r.rule_id
        """,
        version_id=version_id,
    )


def safe_name(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value or ""))


def add_class(version_id: str, name: str, label: str, comment: str) -> str:
    if not safe_name(name):
        return "类名只能使用英文、数字、下划线，并以字母开头。"
    existing = run_cypher(
        "MATCH (c:OntologyClass {version_id:$version_id, name:$name}) WHERE coalesce(c.deleted,false)=false RETURN c",
        version_id=version_id,
        name=name,
    )
    if existing:
        return f"类 {name} 已存在。"
    run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        CREATE (c:OntologyClass {
          version_id:$version_id, name:$name, uri:$uri, label:$label, comment:$comment,
          active:true, deleted:false, created_at:datetime(), updated_at:datetime()
        })
        CREATE (v)-[:HAS_CLASS]->(c)
        """,
        version_id=version_id,
        name=name,
        uri=f"http://example.org/data-management-demo#{name}",
        label=label,
        comment=comment,
    )
    return "ok"


def add_relation(version_id: str, rule_id: str, name: str, label: str, domain: str, range_: str, comment: str) -> str:
    if not safe_name(name):
        return "关系名只能使用英文、数字、下划线，并以字母开头。"
    if not rule_id:
        rule_id = f"{name}_{domain}_{range_}"
    existing = run_cypher(
        """
        MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
        WHERE coalesce(r.deleted,false)=false
        RETURN r
        """,
        version_id=version_id,
        rule_id=rule_id,
    )
    if existing:
        return f"规则 {rule_id} 已存在。"
    run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        MATCH (d:OntologyClass {version_id:$version_id, name:$domain})
        MATCH (g:OntologyClass {version_id:$version_id, name:$range})
        CREATE (r:OntologyRelation {
          version_id:$version_id, rule_id:$rule_id, uri:$uri, name:$name, label:$label,
          comment:$comment, active:true, deleted:false, created_at:datetime(), updated_at:datetime()
        })
        CREATE (v)-[:HAS_RELATION]->(r)
        CREATE (r)-[:DOMAIN]->(d)
        CREATE (r)-[:RANGE]->(g)
        """,
        version_id=version_id,
        rule_id=rule_id,
        uri=f"http://example.org/data-management-demo#{name}",
        name=name,
        label=label,
        domain=domain,
        range=range_,
        comment=comment,
    )
    return "ok"


def set_class_active(version_id: str, name: str, active: bool) -> None:
    run_cypher(
        "MATCH (c:OntologyClass {version_id:$version_id, name:$name}) SET c.active=$active, c.updated_at=datetime()",
        version_id=version_id,
        name=name,
        active=active,
    )


def set_relation_active(version_id: str, rule_id: str, active: bool) -> None:
    run_cypher(
        "MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id}) SET r.active=$active, r.updated_at=datetime()",
        version_id=version_id,
        rule_id=rule_id,
        active=active,
    )


def soft_delete_class(version_id: str, name: str) -> None:
    run_cypher(
        """
        MATCH (c:OntologyClass {version_id:$version_id, name:$name})
        SET c.active=false, c.deleted=true, c.deleted_at=datetime(), c.updated_at=datetime()
        """,
        version_id=version_id,
        name=name,
    )


def soft_delete_relation(version_id: str, rule_id: str) -> None:
    run_cypher(
        """
        MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
        SET r.active=false, r.deleted=true, r.deleted_at=datetime(), r.updated_at=datetime()
        """,
        version_id=version_id,
        rule_id=rule_id,
    )


def publish_version(source_version: str, new_version: str, description: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", new_version or ""):
        return "新版本号只能使用英文、数字、下划线或短横线。"
    existing = run_cypher(
        "MATCH (v:OntologyVersion {version_id:$new_version}) RETURN v",
        new_version=new_version,
    )
    if existing:
        return f"版本 {new_version} 已存在。"
    run_cypher(
        """
        MATCH (src:OntologyVersion {version_id:$source_version})
        SET src.status='INACTIVE'
        CREATE (dst:OntologyVersion {
          version_id:$new_version,
          status:'ACTIVE',
          description:$description,
          created_at:datetime(),
          source_version:$source_version
        })
        WITH src, dst
        MATCH (src)-[:HAS_CLASS]->(c:OntologyClass)
        CREATE (nc:OntologyClass)
        SET nc = properties(c),
            nc.version_id=$new_version,
            nc.created_at=datetime(),
            nc.updated_at=datetime()
        CREATE (dst)-[:HAS_CLASS]->(nc)
        WITH src, dst, c, nc
        OPTIONAL MATCH (c)-[:HAS_CLASS_MAPPING]->(cm:ClassMapping)
        FOREACH (_ IN CASE WHEN cm IS NULL THEN [] ELSE [1] END |
          CREATE (ncm:ClassMapping)
          SET ncm = properties(cm),
              ncm.version_id=$new_version,
              ncm.created_at=datetime(),
              ncm.updated_at=datetime()
          CREATE (nc)-[:HAS_CLASS_MAPPING]->(ncm)
        )
        WITH src, dst
        MATCH (src)-[:HAS_RELATION]->(r:OntologyRelation)
        OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
        CREATE (nr:OntologyRelation)
        SET nr = properties(r),
            nr.version_id=$new_version,
            nr.created_at=datetime(),
            nr.updated_at=datetime()
        CREATE (dst)-[:HAS_RELATION]->(nr)
        WITH dst, r, nr, d, g
        OPTIONAL MATCH (dst)-[:HAS_CLASS]->(nd:OntologyClass {name:d.name})
        OPTIONAL MATCH (dst)-[:HAS_CLASS]->(ng:OntologyClass {name:g.name})
        FOREACH (_ IN CASE WHEN nd IS NULL THEN [] ELSE [1] END | CREATE (nr)-[:DOMAIN]->(nd))
        FOREACH (_ IN CASE WHEN ng IS NULL THEN [] ELSE [1] END | CREATE (nr)-[:RANGE]->(ng))
        WITH r, nr
        OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(rm:RelationMapping)
        FOREACH (_ IN CASE WHEN rm IS NULL THEN [] ELSE [1] END |
          CREATE (nrm:RelationMapping)
          SET nrm = properties(rm),
              nrm.version_id=$new_version,
              nrm.created_at=datetime(),
              nrm.updated_at=datetime()
          CREATE (nr)-[:HAS_RELATION_MAPPING]->(nrm)
        )
        """,
        source_version=source_version,
        new_version=new_version,
        description=description,
    )
    return "ok"


def save_class_mapping(version_id: str, class_name: str, values: dict[str, str]) -> None:
    run_cypher(
        """
        MATCH (c:OntologyClass {version_id:$version_id, name:$class_name})
        MERGE (m:ClassMapping {version_id:$version_id, class_name:$class_name})
        SET m.source_type='mysql_table',
            m.source_table=$source_table,
            m.source_alias=$source_alias,
            m.id_field=$id_field,
            m.label_field=$label_field,
            m.join_clause=$join_clause,
            m.where_clause=$where_clause,
            m.property_fields_json=$property_fields_json,
            m.active=$active,
            m.deleted=false,
            m.updated_at=datetime()
        REMOVE m.source_name, m.node_type_field
        MERGE (c)-[:HAS_CLASS_MAPPING]->(m)
        """,
        version_id=version_id,
        class_name=class_name,
        **values,
    )


def save_relation_mapping(version_id: str, rule_id: str, values: dict[str, str]) -> None:
    run_cypher(
        """
        MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
        MERGE (m:RelationMapping {version_id:$version_id, relation_rule_id:$rule_id})
        SET m.source_type='mysql_table',
            m.source_table=$source_table,
            m.source_alias=$source_alias,
            m.join_clause=$join_clause,
            m.where_clause=$where_clause,
            m.from_field=$from_field,
            m.to_field=$to_field,
            m.property_fields_json=$property_fields_json,
            m.active=$active,
            m.deleted=false,
            m.updated_at=datetime()
        REMOVE m.source_name
        MERGE (r)-[:HAS_RELATION_MAPPING]->(m)
        """,
        version_id=version_id,
        rule_id=rule_id,
        **values,
    )


def preview_class_sql(row: dict[str, Any]) -> str:
    fields = [row.get("id_field") or "", row.get("label_field") or ""]
    for field in (row.get("property_fields_json") or "").split(","):
        if field.strip():
            fields.append(field.strip())
    sql = f"SELECT {', '.join(fields)} FROM {row.get('source_table')} {row.get('source_alias') or 's'}"
    if row.get("join_clause"):
        sql += f" {row['join_clause']}"
    if row.get("where_clause"):
        sql += f" WHERE {row['where_clause']}"
    return sql


def preview_relation_sql(row: dict[str, Any]) -> str:
    fields = [f"{row.get('from_field')} AS source_id", f"{row.get('to_field')} AS target_id"]
    for field in (row.get("property_fields_json") or "").split(","):
        if field.strip():
            fields.append(field.strip())
    sql = f"SELECT {', '.join(fields)} FROM {row.get('source_table')} {row.get('source_alias') or 's'}"
    if row.get("join_clause"):
        sql += f" {row['join_clause']}"
    if row.get("where_clause"):
        sql += f" WHERE {row['where_clause']}"
    return sql


def task_options() -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (t:Task)
        WHERE coalesce(t.ontology_version_id,'DMO-V1')='DMO-V1'
        RETURN t.node_id AS task_id, t.label AS label, t.progress AS progress, t.status AS status
        ORDER BY t.node_id
        """
    )


def task_context(task_id: str) -> dict[str, Any]:
    rows = run_cypher(
        """
        MATCH (task:Task {node_id:$task_id})
        OPTIONAL MATCH (tg:TaskGroup)-[:contains]->(task)
        OPTIONAL MATCH (tg)-[:operatesOn]->(panel:PanelInstance)
        OPTIONAL MATCH (task)-[:operatesOn]->(group:HoleGroup)
        OPTIONAL MATCH (task)-[:allocatedTo]->(eq:Equipment)
        OPTIONAL MATCH (group)-[:requiresProcess]->(proc:Process)
        OPTIONAL MATCH (group)-[:hasAttachment]->(doc:ProcessDocument)
        OPTIONAL MATCH (panel)-[:hasModel]->(model:DigitalModel)
        RETURN task.node_id AS task_id, task.label AS task_label, task.progress AS progress,
               task.status AS task_status, task.updated_at AS task_updated_at,
               tg.node_id AS task_group_id, tg.label AS task_group_label,
               panel.node_id AS panel_id, panel.label AS panel_label,
               group.node_id AS group_id, group.label AS group_label, group.group_code AS group_code,
               group.hole_count AS hole_count,
               eq.node_id AS equipment_id, eq.label AS equipment_label, eq.status AS equipment_status,
               eq.updated_at AS equipment_updated_at,
               proc.node_id AS process_id, proc.label AS process_label, proc.description AS process_description,
               doc.node_id AS doc_id, doc.label AS doc_label, doc.bucket AS doc_bucket,
               doc.object_key AS doc_object_key, doc.content_type AS doc_content_type,
               doc.size_bytes AS doc_size_bytes,
               model.node_id AS model_id, model.label AS model_label, model.bucket AS model_bucket,
               model.object_key AS model_object_key, model.content_type AS model_content_type,
               model.size_bytes AS model_size_bytes
        """,
        task_id=task_id,
    )
    return rows[0] if rows else {}


def holes_for_task(task_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:Task {node_id:$task_id})-[:operatesOn]->(group:HoleGroup)-[:contains]->(hole:HoleFeature)
        OPTIONAL MATCH (hole)-[:hasAttachment]->(img:Image)
        RETURN hole.node_id AS hole_id, hole.label AS label, hole.diameter_mm AS diameter_mm,
               hole.x AS x, hole.y AS y, hole.z AS z,
               img.node_id AS image_id, img.bucket AS image_bucket, img.object_key AS image_object_key,
               img.content_type AS image_content_type, img.size_bytes AS image_size_bytes
        ORDER BY hole.node_id
        """,
        task_id=task_id,
    )


def latest_outbox(entity_id: str) -> list[dict[str, Any]]:
    return mysql_rows(
        """
        SELECT event_id, entity_type, entity_id, operation, sync_status, latency_ms, created_at, synced_at
        FROM sync_outbox
        WHERE entity_id=%s OR entity_id='E-DRILL-02'
        ORDER BY event_id DESC
        LIMIT 10
        """,
        (entity_id,),
    )


def validation_rows(version_id: str) -> list[dict[str, Any]]:
    rows = run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
        WHERE coalesce(c.active,true)=true AND coalesce(c.deleted,false)=false
        OPTIONAL MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping {active:true})
        WITH collect(CASE WHEN m IS NULL THEN c.name END) AS missing_class_mappings
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
        WHERE coalesce(r.active,true)=true AND coalesce(r.deleted,false)=false
        OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
        OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(rm:RelationMapping {active:true})
        RETURN missing_class_mappings,
               collect(CASE WHEN rm IS NULL THEN r.rule_id END) AS missing_relation_mappings,
               collect(CASE WHEN d IS NULL OR g IS NULL THEN r.rule_id END) AS missing_domain_range
        """,
        version_id=version_id,
    )
    return rows


def graph_stats() -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (n:DemoEntity {ontology_version_id:'DMO-V1'})
        UNWIND labels(n) AS label
        WITH label, count(DISTINCT n) AS count
        WHERE label IN ['ProductInstance','PanelInstance','HoleGroup','HoleFeature','TaskGroup','Task','Process','Equipment','DigitalModel','ProcessDocument','Image','Document','OntologyFile']
        RETURN label AS item, count, 'node' AS kind
        UNION ALL
        MATCH (:DemoEntity)-[r {ontology_version_id:'DMO-V1'}]->(:DemoEntity)
        RETURN type(r) AS item, count(r) AS count, 'edge' AS kind
        ORDER BY kind, item
        """
    )


GRAPH_LABELS = [
    "ProductInstance",
    "PanelInstance",
    "HoleGroup",
    "HoleFeature",
    "TaskGroup",
    "Task",
    "Process",
    "Equipment",
    "DigitalModel",
    "ProcessDocument",
    "Image",
    "OntologyFile",
]

GRAPH_RELATIONS = [
    "hasComponent",
    "hasHoleGroup",
    "contains",
    "operatesOn",
    "allocatedTo",
    "requiresProcess",
    "hasModel",
    "hasAttachment",
    "usesOntology",
]

GRAPH_PROPERTIES = [
    "node_id",
    "label",
    "progress",
    "status",
    "updated_at",
    "diameter_mm",
    "x",
    "y",
    "z",
    "capability",
    "bucket",
    "object_key",
    "content_type",
    "size_bytes",
    "storage_url",
]

DEFAULT_GRAPH_LABELS = [
    "ProductInstance",
    "PanelInstance",
    "HoleGroup",
    "TaskGroup",
    "Task",
    "Equipment",
    "Process",
    "ProcessDocument",
    "Image",
]

DEFAULT_GRAPH_RELATIONS = [
    "hasComponent",
    "hasHoleGroup",
    "contains",
    "operatesOn",
    "allocatedTo",
    "requiresProcess",
    "hasAttachment",
]


def graph_select_options(version_id: str) -> list[dict[str, str]]:
    rows = run_cypher(
        """
        MATCH (n:DemoEntity {ontology_version_id:$version_id})
        RETURN n.node_id AS node_id,
               coalesce(n.label, n.node_id) AS label,
               labels(n) AS labels
        """,
        version_id=version_id,
    )
    order = {
        "PanelInstance": 0,
        "HoleGroup": 1,
        "Task": 2,
        "Equipment": 3,
        "Process": 4,
        "ProcessDocument": 5,
        "Image": 6,
        "DigitalModel": 7,
        "ProductInstance": 8,
        "TaskGroup": 9,
        "HoleFeature": 10,
        "OntologyFile": 11,
    }
    options = [
        {
            "node_id": row["node_id"],
            "label": row["label"],
            "primary_label": graph_label(row["labels"]),
        }
        for row in rows
        if row.get("node_id")
    ]
    return sorted(options, key=lambda item: (order.get(item["primary_label"], 99), item["label"], item["node_id"]))


def available_graph_labels(version_id: str) -> list[str]:
    rows = run_cypher(
        """
        MATCH (n:DemoEntity {ontology_version_id:$version_id})
        UNWIND labels(n) AS label
        WITH DISTINCT label
        WHERE label IN $allowed
        RETURN label
        ORDER BY label
        """,
        version_id=version_id,
        allowed=GRAPH_LABELS,
    )
    found = [row["label"] for row in rows]
    return found or GRAPH_LABELS


def available_graph_relations(version_id: str) -> list[str]:
    rows = run_cypher(
        """
        MATCH (:DemoEntity {ontology_version_id:$version_id})-[r]->(:DemoEntity {ontology_version_id:$version_id})
        WITH DISTINCT type(r) AS rel
        WHERE rel IN $allowed
        RETURN rel
        ORDER BY rel
        """,
        version_id=version_id,
        allowed=GRAPH_RELATIONS,
    )
    found = [row["rel"] for row in rows]
    return found or GRAPH_RELATIONS


def compact_props(raw: dict[str, Any]) -> dict[str, Any]:
    compact: dict[str, Any] = {}
    for key, value in raw.items():
        if value is None:
            continue
        if hasattr(value, "iso_format"):
            compact[key] = value.iso_format()
        elif hasattr(value, "isoformat"):
            compact[key] = value.isoformat()
        else:
            compact[key] = value
    return compact


def graph_label(labels: list[str]) -> str:
    for label in GRAPH_LABELS:
        if label in labels:
            return label
    return labels[0] if labels else "DemoEntity"


def graph_color(labels: list[str]) -> str:
    main = graph_label(labels)
    if main in {"ProductInstance", "PanelInstance"}:
        return "#2563eb"
    if main in {"HoleGroup", "HoleFeature"}:
        return "#16a34a"
    if main in {"TaskGroup", "Task"}:
        return "#f97316"
    if main == "Equipment":
        return "#dc2626"
    if main == "Process":
        return "#7c3aed"
    return "#64748b"


def rows_to_graph(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for row in rows:
        for node in row.get("nodes", []) or []:
            node_id = node.get("id")
            if node_id:
                nodes[node_id] = {
                    "id": node_id,
                    "labels": node.get("labels", []),
                    "props": compact_props(node.get("props", {})),
                }
        for edge in row.get("edges", []) or []:
            source = edge.get("source")
            target = edge.get("target")
            rel_type = edge.get("type")
            rel_id = edge.get("id") or f"{source}-{rel_type}-{target}"
            if source and target and rel_type:
                edges[(rel_id, source, rel_type, target)] = {
                    "id": rel_id,
                    "source": source,
                    "target": target,
                    "type": rel_type,
                    "props": compact_props(edge.get("props", {})),
                }
    return list(nodes.values()), list(edges.values())


def query_graph_by_filters(version_id: str, labels: list[str], relations: list[str], limit: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows = run_cypher(
        """
        MATCH (a:DemoEntity {ontology_version_id:$version_id})-[r]->(b:DemoEntity {ontology_version_id:$version_id})
        WHERE type(r) IN $relations
          AND any(label IN labels(a) WHERE label IN $labels)
          AND any(label IN labels(b) WHERE label IN $labels)
        WITH collect(DISTINCT {
          id: a.node_id,
          labels: labels(a),
          props: properties(a)
        }) + collect(DISTINCT {
          id: b.node_id,
          labels: labels(b),
          props: properties(b)
        }) AS nodes,
        collect(DISTINCT {
          id: toString(id(r)),
          source: startNode(r).node_id,
          target: endNode(r).node_id,
          type: type(r),
          props: properties(r)
        }) AS edges
        RETURN nodes, edges
        LIMIT $limit
        """,
        version_id=version_id,
        labels=labels,
        relations=relations,
        limit=limit,
    )
    return rows_to_graph(rows)


def query_graph_by_label(version_id: str, q: str, labels: list[str], relations: list[str], depth: int, limit: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rows = run_cypher(
        f"""
        MATCH (seed:DemoEntity {{ontology_version_id:$version_id}})
        WHERE toLower(coalesce(seed.label,'')) CONTAINS toLower($q)
           OR toLower(seed.node_id) CONTAINS toLower($q)
        MATCH p=(seed)-[*0..{depth}]-(n:DemoEntity {{ontology_version_id:$version_id}})
        WITH p
        LIMIT $limit
        WITH collect(DISTINCT p) AS paths
        UNWIND paths AS path
        UNWIND nodes(path) AS node
        WITH paths, collect(DISTINCT node) AS raw_nodes
        UNWIND paths AS path2
        UNWIND relationships(path2) AS rel
        WITH raw_nodes, collect(DISTINCT rel) AS raw_edges
        WITH [node IN raw_nodes
              WHERE any(label IN labels(node) WHERE label IN $labels) |
              {{id: node.node_id, labels: labels(node), props: properties(node)}}] AS nodes,
             [rel IN raw_edges
              WHERE type(rel) IN $relations |
              {{id: toString(id(rel)), source: startNode(rel).node_id, target: endNode(rel).node_id, type: type(rel), props: properties(rel)}}] AS edges
        RETURN nodes, edges
        """,
        version_id=version_id,
        q=q,
        labels=labels,
        relations=relations,
        limit=limit,
    )
    return rows_to_graph(rows)


def node_detail(version_id: str, node_id: str) -> dict[str, Any]:
    rows = run_cypher(
        """
        MATCH (n:DemoEntity {ontology_version_id:$version_id, node_id:$node_id})
        OPTIONAL MATCH (n)-[r]-(m:DemoEntity {ontology_version_id:$version_id})
        RETURN labels(n) AS labels,
               properties(n) AS props,
               collect({
                 relation: type(r),
                 source: startNode(r).node_id,
                 target: endNode(r).node_id,
                 other_node: m.node_id,
                 other_label: coalesce(m.label,m.node_id),
                 other_labels: labels(m),
                 props: properties(r)
               }) AS relations
        """,
        version_id=version_id,
        node_id=node_id,
    )
    return rows[0] if rows else {}


def detail_keys_for_label(label: str) -> list[str]:
    if label == "Task":
        return ["node_id", "label", "progress", "status", "updated_at"]
    if label == "Equipment":
        return ["node_id", "label", "status", "capability", "updated_at"]
    if label in {"Image", "ProcessDocument", "DigitalModel", "OntologyFile"}:
        return ["node_id", "label", "bucket", "object_key", "content_type", "size_bytes", "storage_url"]
    if label == "HoleFeature":
        return ["node_id", "label", "diameter_mm", "x", "y", "z"]
    if label == "HoleGroup":
        return ["node_id", "label", "group_code", "hole_count"]
    return ["node_id", "label", "ontology_version_id"]


def render_neo4j_style_graph(
    nodes: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    selected_node_id: str | None = None,
    node_label_property: str = "label",
) -> str:
    node_ids = {node["id"] for node in nodes}
    graph_nodes = []
    for node in nodes:
        props = node["props"]
        labels = node["labels"]
        node_id = node["id"]
        main = graph_label(labels)
        if node_label_property == "class":
            caption = main
        else:
            caption = props.get(node_label_property) or props.get("label") or node_id
        graph_nodes.append(
            {
                "id": node_id,
                "label": str(caption),
                "primaryLabel": main,
                "labels": labels,
                "color": graph_color(labels),
                "props": props,
                "size": 42 if main in {"PanelInstance", "Task", "Equipment"} else 36,
            }
        )
    graph_edges = []
    for edge in edges:
        if edge["source"] not in node_ids or edge["target"] not in node_ids:
            continue
        graph_edges.append(
            {
                "id": edge["id"],
                "from": edge["source"],
                "to": edge["target"],
                "label": edge["type"],
                "type": edge["type"],
                "props": edge.get("props", {}),
            }
        )
    selected = selected_node_id if selected_node_id in node_ids else (graph_nodes[0]["id"] if graph_nodes else None)
    adjacency: dict[str, set[str]] = {node["id"]: set() for node in graph_nodes}
    for edge in graph_edges:
        adjacency.setdefault(edge["from"], set()).add(edge["to"])
        adjacency.setdefault(edge["to"], set()).add(edge["from"])
    depths: dict[str, int] = {}
    if selected:
        queue = [(selected, 0)]
        while queue:
            current, depth = queue.pop(0)
            if current in depths:
                continue
            depths[current] = depth
            for neighbor in sorted(adjacency.get(current, [])):
                if neighbor not in depths:
                    queue.append((neighbor, depth + 1))
    for node in graph_nodes:
        depths.setdefault(node["id"], 3)
    layers: dict[int, list[dict[str, Any]]] = {}
    for node in graph_nodes:
        layers.setdefault(min(depths[node["id"]], 3), []).append(node)
    positions: dict[str, dict[str, float]] = {}
    layer_x = {0: 360, 1: 190, 2: 540, 3: 740}
    for depth, layer_nodes in layers.items():
        count = len(layer_nodes)
        for index, node in enumerate(layer_nodes):
            if depth == 0:
                x, y = 360, 315
            else:
                gap = 480 / (count + 1)
                x = layer_x.get(depth, 740)
                y = 80 + gap * (index + 1)
            positions[node["id"]] = {"x": x, "y": y}
    payload = {
        "nodes": graph_nodes,
        "edges": graph_edges,
        "selected": selected,
        "positions": positions,
    }
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""
<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    width: 100%;
    height: 100%;
    overflow: hidden;
    font-family: "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
    color: #1f2937;
    background: #ffffff;
  }}
  .neo-shell {{
    display: grid;
    grid-template-columns: minmax(0, 1fr) 292px;
    width: 100%;
    height: 680px;
    border: 1px solid #d7dde8;
    border-radius: 8px;
    overflow: hidden;
    background: #ffffff;
  }}
  #neoGraph {{
    position: relative;
    min-width: 0;
    height: 100%;
    cursor: grab;
    background:
      radial-gradient(circle at 1px 1px, #e5e7eb 1px, transparent 0) 0 0 / 22px 22px,
      #fbfdff;
  }}
  #neoGraph:active {{ cursor: grabbing; }}
  svg {{
    width: 100%;
    height: 100%;
    display: block;
    touch-action: none;
  }}
  .edge-path {{
    stroke: #9ca3af;
    stroke-width: 1.7;
    fill: none;
  }}
  .edge-label {{
    fill: #475569;
    font-size: 12px;
    paint-order: stroke;
    stroke: rgba(255,255,255,.92);
    stroke-width: 5px;
    stroke-linejoin: round;
  }}
  .node-circle {{
    cursor: grab;
    stroke: #ffffff;
    stroke-width: 2.5;
    filter: drop-shadow(0 3px 5px rgba(15, 23, 42, .18));
  }}
  .node-circle:active {{ cursor: grabbing; }}
  .node-circle.selected {{
    stroke: #111827;
    stroke-width: 4;
  }}
  .node-label {{
    pointer-events: none;
    fill: #ffffff;
    font-size: 12px;
    font-weight: 700;
    text-anchor: middle;
    dominant-baseline: middle;
  }}
  .detail {{
    border-left: 1px solid #e5e7eb;
    background: #f8fafc;
    padding: 18px;
    overflow: auto;
  }}
  .detail-kicker {{
    font-size: 12px;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: .04em;
    margin-bottom: 8px;
  }}
  .detail-title {{
    font-size: 20px;
    line-height: 1.25;
    font-weight: 700;
    color: #111827;
    margin-bottom: 8px;
    word-break: break-word;
  }}
  .detail-id {{
    display: inline-flex;
    max-width: 100%;
    padding: 3px 8px;
    border-radius: 999px;
    background: #e0f2fe;
    color: #0369a1;
    font-size: 12px;
    word-break: break-all;
  }}
  .detail-section {{
    margin-top: 18px;
    display: grid;
    gap: 9px;
  }}
  .prop {{
    display: grid;
    grid-template-columns: 92px minmax(0, 1fr);
    gap: 10px;
    padding: 9px 0;
    border-bottom: 1px solid #e5e7eb;
  }}
  .prop-key {{ color: #64748b; font-size: 12px; }}
  .prop-val {{ color: #111827; font-size: 13px; word-break: break-word; }}
  .legend {{
    position: absolute;
    left: 16px;
    bottom: 14px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    max-width: 72%;
    pointer-events: none;
  }}
  .legend-item {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 8px;
    border-radius: 999px;
    background: rgba(255,255,255,.88);
    border: 1px solid #e5e7eb;
    color: #475569;
    font-size: 12px;
  }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
  .graph-tools {{
    position: absolute;
    right: 14px;
    bottom: 14px;
    display: flex;
    gap: 8px;
  }}
  .graph-tools button {{
    width: 34px;
    height: 34px;
    border-radius: 18px;
    border: 1px solid #d1d5db;
    background: rgba(255,255,255,.92);
    color: #334155;
    font-size: 18px;
    line-height: 1;
    cursor: pointer;
    box-shadow: 0 2px 8px rgba(15,23,42,.08);
  }}
  .graph-tools button:hover {{ background: #eff6ff; border-color: #93c5fd; }}
</style>
</head>
<body>
<div class="neo-shell">
  <div id="neoGraph">
    <svg viewBox="0 0 820 680" preserveAspectRatio="xMidYMid meet" id="graphSvg">
      <defs>
        <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 0 L 10 5 L 0 10 z" fill="#9ca3af"></path>
        </marker>
      </defs>
      <g id="viewport">
        <g id="edgeLayer"></g>
        <g id="nodeLayer"></g>
      </g>
    </svg>
    <div class="legend" id="legend"></div>
    <div class="graph-tools">
      <button id="zoomOut" title="缩小">−</button>
      <button id="zoomFit" title="居中">⌂</button>
      <button id="zoomIn" title="放大">+</button>
    </div>
  </div>
  <aside class="detail" id="detail"></aside>
</div>
<script>
const graph = {payload_json};
const priorityKeys = {{
  Task: ["progress", "status", "updated_at"],
  Equipment: ["status", "capability", "updated_at"],
  Image: ["bucket", "object_key", "content_type", "size_bytes"],
  ProcessDocument: ["bucket", "object_key", "content_type", "size_bytes"],
  DigitalModel: ["bucket", "object_key", "content_type", "size_bytes", "storage_url"],
  OntologyFile: ["bucket", "object_key", "content_type", "size_bytes"],
  HoleFeature: ["diameter_mm", "x", "y", "z"],
  HoleGroup: ["group_code", "hole_count"]
}};
const nodesById = new Map(graph.nodes.map(n => [n.id, n]));
const svg = document.getElementById("graphSvg");
const viewport = document.getElementById("viewport");
let selectedNodeId = graph.selected;
let view = {{ x: 0, y: 0, k: 1 }};
let panState = null;
let dragNode = null;
function esc(value) {{
  return String(value ?? "").replace(/[&<>"']/g, ch => ({{"&":"&amp;","<":"&lt;",">":"&gt;","\\"":"&quot;","'":"&#39;"}}[ch]));
}}
function svgEl(name, attrs = {{}}, text = "") {{
  const el = document.createElementNS("http://www.w3.org/2000/svg", name);
  Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, value));
  if (text) el.textContent = text;
  return el;
}}
function shortText(value, max = 15) {{
  const text = String(value ?? "");
  return text.length > max ? text.slice(0, max - 1) + "…" : text;
}}
function labelLines(value) {{
  const text = String(value ?? "");
  if (text.length <= 7) return [text];
  if (/^[A-Za-z0-9_.-]+$/.test(text)) {{
    return [shortText(text, 11)];
  }}
  return [shortText(text.slice(0, 7), 8), shortText(text.slice(7), 8)].filter(Boolean);
}}
function applyView() {{
  viewport.setAttribute("transform", `translate(${{view.x}} ${{view.y}}) scale(${{view.k}})`);
}}
function clamp(value, min, max) {{
  return Math.max(min, Math.min(max, value));
}}
function clientToSvg(event) {{
  const point = svg.createSVGPoint();
  point.x = event.clientX;
  point.y = event.clientY;
  return point.matrixTransform(svg.getScreenCTM().inverse());
}}
function deltaToSvg(dx, dy) {{
  const rect = svg.getBoundingClientRect();
  return {{ x: dx * 820 / rect.width, y: dy * 680 / rect.height }};
}}
function zoomAt(svgPoint, factor) {{
  const nextK = clamp(view.k * factor, 0.35, 4);
  const graphX = (svgPoint.x - view.x) / view.k;
  const graphY = (svgPoint.y - view.y) / view.k;
  view.x = svgPoint.x - graphX * nextK;
  view.y = svgPoint.y - graphY * nextK;
  view.k = nextK;
  applyView();
}}
function fitView() {{
  view = {{ x: 0, y: 0, k: 1 }};
  applyView();
}}
function drawGraph(selectedId) {{
  selectedNodeId = selectedId;
  const edgeLayer = document.getElementById("edgeLayer");
  const nodeLayer = document.getElementById("nodeLayer");
  edgeLayer.innerHTML = "";
  nodeLayer.innerHTML = "";
  graph.edges.forEach(edge => {{
    const from = graph.positions[edge.from];
    const to = graph.positions[edge.to];
    if (!from || !to) return;
    const dx = to.x - from.x;
    const dy = to.y - from.y;
    const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 1);
    const sourceNode = nodesById.get(edge.from);
    const targetNode = nodesById.get(edge.to);
    const startOffset = sourceNode ? sourceNode.size + 2 : 28;
    const endOffset = targetNode ? targetNode.size + 9 : 35;
    const x1 = from.x + dx / dist * startOffset;
    const y1 = from.y + dy / dist * startOffset;
    const x2 = to.x - dx / dist * endOffset;
    const y2 = to.y - dy / dist * endOffset;
    const curve = Math.min(40, dist / 5);
    const cx = (x1 + x2) / 2 - dy / dist * curve;
    const cy = (y1 + y2) / 2 + dx / dist * curve;
    edgeLayer.appendChild(svgEl("path", {{ d: `M ${{x1}} ${{y1}} Q ${{cx}} ${{cy}} ${{x2}} ${{y2}}`, class: "edge-path", "marker-end": "url(#arrow)" }}));
    edgeLayer.appendChild(svgEl("text", {{ x: cx, y: cy - 5, class: "edge-label", "text-anchor": "middle" }}, edge.label));
  }});
  graph.nodes.forEach(node => {{
    const pos = graph.positions[node.id];
    if (!pos) return;
    const group = svgEl("g", {{ "data-node-id": node.id }});
    const circle = svgEl("circle", {{
      cx: pos.x,
      cy: pos.y,
      r: node.size,
      fill: node.color,
      class: `node-circle${{node.id === selectedId ? " selected" : ""}}`
    }});
    group.appendChild(circle);
    const label = svgEl("text", {{ x: pos.x, y: pos.y, class: "node-label" }});
    const lines = labelLines(node.label);
    lines.forEach((line, index) => {{
      label.appendChild(svgEl(
        "tspan",
        {{ x: pos.x, dy: lines.length === 1 ? "0" : (index === 0 ? "-0.35em" : "1.15em") }},
        line
      ));
    }});
    group.appendChild(label);
    group.addEventListener("pointerdown", event => {{
      event.preventDefault();
      event.stopPropagation();
      renderDetail(node.id);
      dragNode = {{
        id: node.id,
        pointerId: event.pointerId
      }};
      group.setPointerCapture(event.pointerId);
      drawGraph(node.id);
    }});
    nodeLayer.appendChild(group);
  }});
}}
function renderDetail(nodeId) {{
  const node = nodesById.get(nodeId) || graph.nodes[0];
  const detail = document.getElementById("detail");
  if (!node) {{
    detail.innerHTML = "<div class='detail-title'>没有节点</div>";
    return;
  }}
  const props = node.props || {{}};
  const firstKeys = priorityKeys[node.primaryLabel] || [];
  const keys = ["node_id", "label", ...firstKeys, ...Object.keys(props)]
    .filter((key, index, arr) => arr.indexOf(key) === index && props[key] !== undefined && props[key] !== null && props[key] !== "");
  const propHtml = keys.map(key => `<div class="prop"><div class="prop-key">${{esc(key)}}</div><div class="prop-val">${{esc(props[key])}}</div></div>`).join("");
  detail.innerHTML = `
    <div class="detail-kicker">${{esc(node.primaryLabel)}}</div>
    <div class="detail-title">${{esc(props.label || node.label || node.id)}}</div>
    <div class="detail-id">${{esc(node.id)}}</div>
    <div class="detail-section">${{propHtml || "<div class='prop-val'>暂无属性</div>"}}</div>
  `;
}}
function paintLegend() {{
  const seen = new Map();
  graph.nodes.forEach(n => {{ if (!seen.has(n.primaryLabel)) seen.set(n.primaryLabel, n.color); }});
  document.getElementById("legend").innerHTML = Array.from(seen.entries()).map(([label, color]) =>
    `<span class="legend-item"><span class="dot" style="background:${{color}}"></span>${{esc(label)}}</span>`
  ).join("");
}}
paintLegend();
renderDetail(graph.selected);
drawGraph(graph.selected);
applyView();
svg.addEventListener("wheel", event => {{
  event.preventDefault();
  zoomAt(clientToSvg(event), event.deltaY < 0 ? 1.16 : 0.86);
}}, {{ passive: false }});
svg.addEventListener("pointerdown", event => {{
  if (event.target.closest && event.target.closest("g[data-node-id]")) return;
  const start = clientToSvg(event);
  panState = {{ pointerId: event.pointerId, startX: start.x, startY: start.y, viewX: view.x, viewY: view.y, clientX: event.clientX, clientY: event.clientY }};
  svg.setPointerCapture(event.pointerId);
}});
svg.addEventListener("pointermove", event => {{
  if (dragNode) {{
    const point = clientToSvg(event);
    graph.positions[dragNode.id] = {{
      x: (point.x - view.x) / view.k,
      y: (point.y - view.y) / view.k
    }};
    drawGraph(selectedNodeId);
    return;
  }}
  if (!panState) return;
  const delta = deltaToSvg(event.clientX - panState.clientX, event.clientY - panState.clientY);
  view.x = panState.viewX + delta.x;
  view.y = panState.viewY + delta.y;
  applyView();
}});
function endPointer(event) {{
  if (dragNode) {{
    dragNode = null;
  }}
  if (panState && panState.pointerId === event.pointerId) {{
    panState = null;
  }}
}}
svg.addEventListener("pointerup", endPointer);
svg.addEventListener("pointercancel", endPointer);
document.getElementById("zoomIn").addEventListener("click", () => zoomAt({{ x: 410, y: 340 }}, 1.2));
document.getElementById("zoomOut").addEventListener("click", () => zoomAt({{ x: 410, y: 340 }}, 0.84));
document.getElementById("zoomFit").addEventListener("click", fitView);
</script>
</body>
</html>
"""


st.title("数据管理 Demo：本体优先 + 孔组任务视角")

version_rows = versions()
if not version_rows:
    st.error("Neo4j 中没有本体版本，请先运行 run_data_management_demo.py。")
    st.stop()

version_ids = [row["version_id"] for row in version_rows]
default_index = version_ids.index("DMO-V1") if "DMO-V1" in version_ids else 0
version_id = st.sidebar.selectbox("本体版本", version_ids, index=default_index)
st.sidebar.caption("Neo4j 4.4: localhost:7693 | MySQL: data_integration_demo | MinIO: localhost:9000")

st.sidebar.markdown("---")
st.sidebar.markdown("### 发布新版本")
new_version_id = st.sidebar.text_input("新版本号", value="")
new_version_desc = st.sidebar.text_area("版本说明", value="", height=90)
if st.sidebar.button("发布版本", use_container_width=True):
    result = publish_version(version_id, new_version_id.strip(), new_version_desc.strip())
    if result == "ok":
        st.sidebar.success(f"已发布 {new_version_id.strip()}")
        st.rerun()
    else:
        st.sidebar.warning(result)

with st.sidebar.expander("Demo 操作", expanded=False):
    if st.button("重新生成实例图", use_container_width=True):
        with st.spinner("正在按当前本体和映射规则重新生成实例图..."):
            result = import_template_graph_to_neo4j()
            cleanup_instance_redundant_properties()
        st.success(f"已生成：{result['nodes_loaded']} 个节点，{result['edges_loaded']} 条候选边")
        st.rerun()

    if st.button("同步一次 MySQL 事件", use_container_width=True):
        with st.spinner("正在读取 sync_outbox 并同步到 Neo4j..."):
            synced = sync_outbox_once(limit=250)
            cleanup_instance_redundant_properties()
        st.success(f"已同步 {len(synced)} 条事件")
        st.rerun()

    if st.button("刷新页面数据", use_container_width=True):
        st.rerun()

tab_class, tab_relation, tab_mapping, tab_graph, tab_task, tab_validate = st.tabs(
    ["本体类", "本体关系", "映射规则", "Neo4j 图谱查询", "孔组任务数据管理", "校验与图谱"]
)

with tab_class:
    st.subheader("本体类")
    class_rows = classes(version_id)
    if class_rows:
        edited = st.data_editor(
            pd.DataFrame(class_rows),
            hide_index=True,
            use_container_width=True,
            disabled=["name", "label", "comment"],
            column_config={"active": st.column_config.CheckboxColumn("active")},
            key="class_active_editor",
        )
        if st.button("保存类 active 状态"):
            for _, row in edited.iterrows():
                set_class_active(version_id, str(row["name"]), bool(row["active"]))
            st.success("已保存。")
            st.rerun()

    with st.form("add_class_form"):
        st.markdown("新增类默认启用")
        name = st.text_input("Class name", placeholder="InspectionReport")
        label = st.text_input("中文标签", placeholder="检测报告")
        comment = st.text_input("说明")
        submitted = st.form_submit_button("新增类")
        if submitted:
            result = add_class(version_id, name.strip(), label.strip(), comment.strip())
            if result == "ok":
                st.success("已新增类。")
                st.rerun()
            else:
                st.warning(result)

    if class_rows:
        delete_name = st.selectbox("删除类（软删除本体类，不影响已生成实例）", [row["name"] for row in class_rows])
        if st.button("删除所选类"):
            soft_delete_class(version_id, delete_name)
            st.success(f"已删除 {delete_name}。")
            st.rerun()

with tab_relation:
    st.subheader("本体关系")
    relation_rows = relations(version_id)
    if relation_rows:
        edited = st.data_editor(
            pd.DataFrame(relation_rows),
            hide_index=True,
            use_container_width=True,
            disabled=["rule_id", "name", "label", "domain", "range", "comment"],
            column_config={"active": st.column_config.CheckboxColumn("active")},
            key="relation_active_editor",
        )
        if st.button("保存关系 active 状态"):
            for _, row in edited.iterrows():
                set_relation_active(version_id, str(row["rule_id"]), bool(row["active"]))
            st.success("已保存。")
            st.rerun()

    class_names = [row["name"] for row in class_rows]
    with st.form("add_relation_form"):
        st.markdown("新增关系默认启用")
        c1, c2, c3 = st.columns(3)
        with c1:
            rule_id = st.text_input("rule_id", placeholder="hasInspectionReport_HoleFeature_InspectionReport")
            rel_name = st.text_input("关系名", placeholder="hasInspectionReport")
        with c2:
            domain = st.selectbox("Domain", class_names)
            range_ = st.selectbox("Range", class_names)
        with c3:
            rel_label = st.text_input("中文标签", placeholder="关联检测报告")
            rel_comment = st.text_input("说明")
        submitted = st.form_submit_button("新增关系")
        if submitted:
            result = add_relation(version_id, rule_id.strip(), rel_name.strip(), rel_label.strip(), domain, range_, rel_comment.strip())
            if result == "ok":
                st.success("已新增关系。")
                st.rerun()
            else:
                st.warning(result)

    if relation_rows:
        delete_rule = st.selectbox("删除关系（软删除本体关系）", [row["rule_id"] for row in relation_rows])
        if st.button("删除所选关系"):
            soft_delete_relation(version_id, delete_rule)
            st.success(f"已删除 {delete_rule}。")
            st.rerun()

with tab_mapping:
    st.subheader("字段级映射规则")
    st.caption("本体决定业务语义；映射规则只说明 MySQL 哪张表、哪些字段投影到本体对象和关系。Neo4j 实例节点不再保存 node_type、task_id、process_id、owner_instance_id 这类外键冗余。")

    class_maps = class_mapping_rows(version_id)
    relation_maps = relation_mapping_rows(version_id)

    st.markdown("### 映射规则总表")
    class_overview = [
        {
            "本体类": row.get("class_name"),
            "源表": row.get("source_table"),
            "别名": row.get("source_alias"),
            "ID字段": row.get("id_field"),
            "显示字段": row.get("label_field"),
            "业务属性字段": row.get("property_fields_json"),
            "JOIN": row.get("join_clause"),
            "过滤条件": row.get("where_clause"),
            "active": row.get("active"),
        }
        for row in class_maps
    ]
    relation_overview = [
        {
            "本体关系": f"{row.get('domain')} -[{row.get('relation_name')}]-> {row.get('range')}",
            "规则ID": row.get("rule_id"),
            "源表": row.get("source_table"),
            "别名": row.get("source_alias"),
            "source字段": row.get("from_field"),
            "target字段": row.get("to_field"),
            "关系属性字段": row.get("property_fields_json"),
            "JOIN": row.get("join_clause"),
            "过滤条件": row.get("where_clause"),
            "active": row.get("active"),
        }
        for row in relation_maps
    ]
    st.markdown("#### 类映射总表")
    st.dataframe(pd.DataFrame(class_overview), hide_index=True, use_container_width=True)
    st.markdown("#### 关系映射总表")
    st.dataframe(pd.DataFrame(relation_overview), hide_index=True, use_container_width=True)

    st.markdown("---")
    st.markdown("### 单条映射编辑")
    left, right = st.columns(2)

    with left:
        st.markdown("### 类映射")
        selected_class = st.selectbox("选择类", [row["class_name"] for row in class_maps], key="class_mapping_select")
        current = next((row for row in class_maps if row["class_name"] == selected_class), {})
        with st.form("class_mapping_form"):
            values = {
                "source_table": st.text_input("source_table", value=current.get("source_table") or ""),
                "source_alias": st.text_input("source_alias", value=current.get("source_alias") or "s"),
                "id_field": st.text_input("id_field", value=current.get("id_field") or ""),
                "label_field": st.text_input("label_field", value=current.get("label_field") or ""),
                "join_clause": st.text_area("join_clause", value=current.get("join_clause") or "", height=80),
                "where_clause": st.text_area("where_clause", value=current.get("where_clause") or "", height=80),
                "property_fields_json": st.text_area("业务属性字段", value=current.get("property_fields_json") or "", height=80),
                "active": st.checkbox("active", value=bool(current.get("active"))),
            }
            st.code(preview_class_sql({**current, **values}), language="sql")
            if st.form_submit_button("保存类映射"):
                save_class_mapping(version_id, selected_class, values)
                st.success("已保存类映射。")
                st.rerun()

    with right:
        st.markdown("### 关系映射")
        selected_rule = st.selectbox(
            "选择关系规则",
            [f"{row['rule_id']} | {row['domain']} -[{row['relation_name']}]-> {row['range']}" for row in relation_maps],
            key="relation_mapping_select",
        )
        selected_rule_id = selected_rule.split(" | ", 1)[0]
        current_rel = next((row for row in relation_maps if row["rule_id"] == selected_rule_id), {})
        with st.form("relation_mapping_form"):
            values = {
                "source_table": st.text_input("source_table", value=current_rel.get("source_table") or ""),
                "source_alias": st.text_input("source_alias", value=current_rel.get("source_alias") or "s"),
                "join_clause": st.text_area("join_clause", value=current_rel.get("join_clause") or "", height=80),
                "where_clause": st.text_area("where_clause", value=current_rel.get("where_clause") or "", height=80),
                "from_field": st.text_input("from_field", value=current_rel.get("from_field") or ""),
                "to_field": st.text_input("to_field", value=current_rel.get("to_field") or ""),
                "property_fields_json": st.text_area("关系属性字段", value=current_rel.get("property_fields_json") or "", height=80),
                "active": st.checkbox("active", value=bool(current_rel.get("active")), key="rel_mapping_active"),
            }
            st.code(preview_relation_sql({**current_rel, **values}), language="sql")
            if st.form_submit_button("保存关系映射"):
                save_relation_mapping(version_id, selected_rule_id, values)
                st.success("已保存关系映射。")
                st.rerun()

with tab_graph:
    st.subheader("Neo4j 图谱查询")
    st.caption("选择业务对象后，后台自动查询 Neo4j，并用只读图谱展示结果。点击图谱节点可在右侧查看属性。")

    available_labels = available_graph_labels(version_id)
    available_relations = available_graph_relations(version_id)
    select_options = graph_select_options(version_id)
    default_labels = [label for label in DEFAULT_GRAPH_LABELS if label in available_labels]
    default_relations = [rel for rel in DEFAULT_GRAPH_RELATIONS if rel in available_relations]

    c1, c2 = st.columns(2)
    with c1:
        selected_labels = st.multiselect("显示类", available_labels, default=default_labels or available_labels)
    with c2:
        selected_relations = st.multiselect("显示关系", available_relations, default=default_relations or available_relations)

    q1, q2, q3, q4 = st.columns([2, 1, 1, 1])
    with q1:
        option_labels = [
            f"{item['label']}｜{item['node_id']}｜{item['primary_label']}"
            for item in select_options
        ]
        default_option_index = next(
            (idx for idx, item in enumerate(select_options) if item["node_id"] == "PANEL-A-001"),
            0,
        )
        selected_option_label = st.selectbox(
            "选择查询对象",
            option_labels,
            index=default_option_index if option_labels else 0,
        )
    with q2:
        graph_depth = st.selectbox("查询深度", [1, 2], index=1)
    with q3:
        graph_limit = st.number_input("查询上限", min_value=10, max_value=100, value=80, step=10)
    with q4:
        node_label_property = st.selectbox(
            "节点标签属性",
            ["label", "node_id", "class", "status", "progress", "object_key"],
            index=0,
        )

    selected_object = select_options[option_labels.index(selected_option_label)] if option_labels else {}
    selected_node_id = selected_object.get("node_id", "PANEL-A-001")
    graph_nodes, graph_edges = query_graph_by_label(
        version_id,
        selected_node_id,
        selected_labels,
        selected_relations,
        graph_depth,
        int(graph_limit),
    )

    visible_node_ids = {node["id"] for node in graph_nodes}
    visible_edges = [
        edge for edge in graph_edges
        if edge["source"] in visible_node_ids and edge["target"] in visible_node_ids
    ]

    st.markdown("### 图谱结果")
    if graph_nodes:
        components.html(
            render_neo4j_style_graph(
                graph_nodes,
                visible_edges,
                selected_node_id,
                node_label_property,
            ),
            height=700,
            scrolling=False,
        )
    else:
        st.info("没有查询到匹配的节点，请调整查询对象、类或关系筛选。")

    selected_detail = node_detail(version_id, selected_node_id)
    selected_props = compact_props(selected_detail.get("props", {}))
    selected_labels = selected_detail.get("labels", [])
    if any(label in selected_labels for label in ["Image", "ProcessDocument", "DigitalModel"]):
        st.markdown("### 对象操作")
        if "Image" in selected_labels and selected_props.get("bucket") and selected_props.get("object_key"):
            try:
                st.image(
                    read_minio_object(selected_props["bucket"], selected_props["object_key"]),
                    caption=selected_props.get("object_key"),
                )
            except Exception as exc:
                st.warning(f"MinIO 图片读取失败：{exc}")
        if "ProcessDocument" in selected_labels and selected_props.get("bucket") and selected_props.get("object_key"):
            try:
                doc_bytes = read_minio_object(selected_props["bucket"], selected_props["object_key"])
                st.download_button(
                    "下载工艺文档",
                    doc_bytes,
                    file_name=str(selected_props["object_key"]).split("/")[-1],
                    mime=selected_props.get("content_type") or "application/octet-stream",
                )
            except Exception as exc:
                st.warning(f"MinIO 文档读取失败：{exc}")
        if "DigitalModel" in selected_labels:
            st.caption("数模对象指针")
            st.code(selected_props.get("storage_url") or f"{selected_props.get('bucket','')}/{selected_props.get('object_key','')}")


with tab_task:
    st.subheader("孔组任务数据管理")
    tasks = task_options()
    if not tasks:
        st.warning("没有查询到 Task 节点，请先运行 demo 生成实例图。")
    else:
        task_ids = [row["task_id"] for row in tasks]
        default_task = task_ids.index("T-HG-001") if "T-HG-001" in task_ids else 0
        task_id = st.selectbox("选择孔组任务", task_ids, index=default_task)
        ctx = task_context(task_id)
        holes = holes_for_task(task_id)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("任务进度", f"{ctx.get('progress', 0)}%")
        m2.metric("任务状态", ctx.get("task_status") or "-")
        m3.metric("设备状态", ctx.get("equipment_status") or "-")
        m4.metric("孔数量", ctx.get("hole_count") or len(holes))

        st.markdown("### 图谱链路")
        chain_rows = [
            {"关系": "TaskGroup contains Task", "source": ctx.get("task_group_id"), "target": ctx.get("task_id")},
            {"关系": "TaskGroup operatesOn PanelInstance", "source": ctx.get("task_group_id"), "target": ctx.get("panel_id")},
            {"关系": "Task operatesOn HoleGroup", "source": ctx.get("task_id"), "target": ctx.get("group_id")},
            {"关系": "Task allocatedTo Equipment", "source": ctx.get("task_id"), "target": ctx.get("equipment_id")},
            {"关系": "HoleGroup requiresProcess Process", "source": ctx.get("group_id"), "target": ctx.get("process_id")},
            {"关系": "HoleGroup hasAttachment ProcessDocument", "source": ctx.get("group_id"), "target": ctx.get("doc_id")},
            {"关系": "PanelInstance hasModel DigitalModel", "source": ctx.get("panel_id"), "target": ctx.get("model_id")},
        ]
        st.dataframe(pd.DataFrame(chain_rows), hide_index=True, use_container_width=True)

        st.markdown("### 孔组包含的孔")
        st.dataframe(pd.DataFrame(holes), hide_index=True, use_container_width=True)

        doc_col, img_col, model_col = st.columns(3)
        with doc_col:
            st.markdown("#### 工艺文档")
            if ctx.get("doc_bucket") and ctx.get("doc_object_key"):
                st.write(f"`{ctx['doc_bucket']}/{ctx['doc_object_key']}`")
                st.caption(f"{ctx.get('doc_content_type') or ''} | {ctx.get('doc_size_bytes') or 0} bytes")
                try:
                    doc_bytes = read_minio_object(ctx["doc_bucket"], ctx["doc_object_key"])
                    st.download_button(
                        "下载工艺文档",
                        doc_bytes,
                        file_name=str(ctx["doc_object_key"]).split("/")[-1],
                        mime=ctx.get("doc_content_type") or "application/octet-stream",
                    )
                except Exception as exc:
                    st.warning(f"MinIO 文档读取失败：{exc}")
            else:
                st.info("该孔组未关联工艺文档。")

        with img_col:
            st.markdown("#### 孔照片")
            img = next((row for row in holes if row.get("image_bucket") and row.get("image_object_key")), None)
            if img:
                st.write(f"`{img['image_bucket']}/{img['image_object_key']}`")
                try:
                    st.image(read_minio_object(img["image_bucket"], img["image_object_key"]), caption=img["hole_id"])
                except Exception as exc:
                    st.warning(f"MinIO 图片读取失败：{exc}")
            else:
                st.info("该孔组内孔未关联图片。")

        with model_col:
            st.markdown("#### 壁板数模")
            if ctx.get("model_bucket") and ctx.get("model_object_key"):
                st.write(f"`{ctx['model_bucket']}/{ctx['model_object_key']}`")
                st.caption(f"{ctx.get('model_content_type') or ''} | {ctx.get('model_size_bytes') or 0} bytes")
            else:
                st.info("该壁板未关联数模。")

        st.markdown("### SQLyog 现场演示语句")
        st.code(
            """UPDATE tasks SET progress=35, status='RUNNING' WHERE taskID='T-HG-001';
UPDATE equipment_catalog SET status='BUSY' WHERE equipment_id='E-DRILL-02';

INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, progress, status, parentTaskID, taskType, target_id)
VALUES('T-DEMO-LIVE','TK-DEMO-LIVE','PROD-DEMO-A','2026-05-24','2026-05-24',5,'PLANNED','TG-PANEL-001','Task','HG-A-001');

DELETE FROM tasks WHERE taskID='T-DEMO-LIVE';""",
            language="sql",
        )
        st.markdown("### 最新同步事件")
        st.dataframe(pd.DataFrame(latest_outbox(task_id)), hide_index=True, use_container_width=True)

with tab_validate:
    st.subheader("校验与实例图统计")
    check = validation_rows(version_id)
    if check:
        row = check[0]
        st.write("缺少类映射：", [x for x in row.get("missing_class_mappings", []) if x])
        st.write("缺少关系映射：", [x for x in row.get("missing_relation_mappings", []) if x])
        st.write("缺少 Domain/Range：", [x for x in row.get("missing_domain_range", []) if x])
    st.markdown("### 实例图统计")
    st.dataframe(pd.DataFrame(graph_stats()), hide_index=True, use_container_width=True)
