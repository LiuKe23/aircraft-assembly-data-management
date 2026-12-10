from __future__ import annotations

import re

from app.services.legacy.data_access import run_cypher, safe_call
from app.services.mapping_executor import (
    event_entity_types,
    safe_graph_name,
    validate_class_mapping as execute_class_mapping_validation,
    validate_relation_mapping as execute_relation_mapping_validation,
)


def _incremental_fields(values: dict) -> tuple[str, str]:
    event_types = event_entity_types(values.get("event_entity_types"))
    for event_type in event_types:
        safe_graph_name(event_type)
    filter_field = str(values.get("event_filter_field") or "").strip()
    if filter_field and not re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?",
        filter_field,
    ):
        raise ValueError("event_filter_field 必须是字段名或 别名.字段名")
    return ",".join(sorted(event_types)), filter_field


def _class_context(version_id: str, class_name: str) -> dict:
    rows = run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass {name:$class_name})
        WHERE coalesce(c.deleted,false)=false
        RETURN c.name AS class_name
        """,
        version_id=version_id,
        class_name=class_name,
    )
    if not rows:
        raise ValueError(f"本体版本 {version_id} 中不存在类 {class_name}")
    return rows[0]


def _relation_context(version_id: str, rule_id: str) -> dict:
    rows = run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation {rule_id:$rule_id})
        WHERE coalesce(r.deleted,false)=false
        MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        MATCH (r)-[:RANGE]->(g:OntologyClass)
        RETURN r.rule_id AS rule_id, r.name AS relation_name,
               d.name AS domain, g.name AS range
        """,
        version_id=version_id,
        rule_id=rule_id,
    )
    if not rows:
        raise ValueError(f"本体版本 {version_id} 中不存在完整关系 {rule_id}")
    return rows[0]


def validate_class_mapping_values(version_id: str, class_name: str, values: dict) -> dict:
    _class_context(version_id, class_name)
    incremental_event_types, incremental_filter_field = _incremental_fields(values)
    mapping = {
        **values,
        "class_name": class_name,
        "event_entity_types": incremental_event_types,
        "event_filter_field": incremental_filter_field,
    }
    return execute_class_mapping_validation(mapping)


def validate_relation_mapping_values(version_id: str, rule_id: str, values: dict) -> dict:
    context = _relation_context(version_id, rule_id)
    incremental_event_types, incremental_filter_field = _incremental_fields(values)
    mapping = {
        **values,
        **context,
        "event_entity_types": incremental_event_types,
        "event_filter_field": incremental_filter_field,
    }
    return execute_relation_mapping_validation(mapping)


def class_mappings(version_id: str) -> list[dict]:
    return safe_call(
        lambda: run_cypher(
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
                   m.event_entity_types AS event_entity_types,
                   m.event_filter_field AS event_filter_field,
                   coalesce(m.active,false) AS active
            ORDER BY c.name
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )


def relation_mappings(version_id: str) -> list[dict]:
    return safe_call(
        lambda: run_cypher(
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
                   m.event_entity_types AS event_entity_types,
                   m.event_filter_field AS event_filter_field,
                   coalesce(m.active,false) AS active
            ORDER BY r.rule_id
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )


def preview_class_sql(row: dict) -> str:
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


def preview_relation_sql(row: dict) -> str:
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


def save_class_mapping(version_id: str, class_name: str, values: dict) -> dict:
    incremental_event_types, incremental_filter_field = _incremental_fields(values)
    validation = validate_class_mapping_values(version_id, class_name, values)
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
            m.event_entity_types=$event_entity_types,
            m.event_filter_field=$event_filter_field,
            m.active=$active,
            m.deleted=false,
            m.updated_at=datetime()
        REMOVE m.source_name, m.node_type_field
        MERGE (c)-[:HAS_CLASS_MAPPING]->(m)
        """,
        version_id=version_id,
        class_name=class_name,
        source_table=values.get("source_table", ""),
        source_alias=values.get("source_alias", "s"),
        id_field=values.get("id_field", ""),
        label_field=values.get("label_field", ""),
        join_clause=values.get("join_clause", ""),
        where_clause=values.get("where_clause", ""),
        property_fields_json=values.get("property_fields_json", ""),
        event_entity_types=incremental_event_types,
        event_filter_field=incremental_filter_field,
        active=bool(values.get("active")),
    )
    return {
        "ok": True,
        "message": "类映射预检通过并已保存。",
        "preview_sql": validation["preview_sql"],
        "validation": validation,
    }


def save_relation_mapping(version_id: str, rule_id: str, values: dict) -> dict:
    incremental_event_types, incremental_filter_field = _incremental_fields(values)
    validation = validate_relation_mapping_values(version_id, rule_id, values)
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
            m.event_entity_types=$event_entity_types,
            m.event_filter_field=$event_filter_field,
            m.active=$active,
            m.deleted=false,
            m.updated_at=datetime()
        REMOVE m.source_name
        MERGE (r)-[:HAS_RELATION_MAPPING]->(m)
        """,
        version_id=version_id,
        rule_id=rule_id,
        source_table=values.get("source_table", ""),
        source_alias=values.get("source_alias", "s"),
        join_clause=values.get("join_clause", ""),
        where_clause=values.get("where_clause", ""),
        from_field=values.get("from_field", ""),
        to_field=values.get("to_field", ""),
        property_fields_json=values.get("property_fields_json", ""),
        event_entity_types=incremental_event_types,
        event_filter_field=incremental_filter_field,
        active=bool(values.get("active")),
    )
    return {
        "ok": True,
        "message": "关系映射预检通过并已保存。",
        "preview_sql": validation["preview_sql"],
        "validation": validation,
    }


def delete_class_mapping(version_id: str, class_name: str) -> dict:
    run_cypher(
        """
        MATCH (m:ClassMapping {version_id:$version_id, class_name:$class_name})
        DETACH DELETE m
        """,
        version_id=version_id,
        class_name=class_name,
    )
    return {"ok": True, "message": f"已物理删除类映射 {class_name}。"}


def delete_relation_mapping(version_id: str, rule_id: str) -> dict:
    run_cypher(
        """
        MATCH (m:RelationMapping {version_id:$version_id, relation_rule_id:$rule_id})
        DETACH DELETE m
        """,
        version_id=version_id,
        rule_id=rule_id,
    )
    return {"ok": True, "message": f"已物理删除关系映射 {rule_id}。"}
