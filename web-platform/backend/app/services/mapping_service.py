from __future__ import annotations

from app.services.legacy.data_access import run_cypher, safe_call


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
        source_table=values.get("source_table", ""),
        source_alias=values.get("source_alias", "s"),
        id_field=values.get("id_field", ""),
        label_field=values.get("label_field", ""),
        join_clause=values.get("join_clause", ""),
        where_clause=values.get("where_clause", ""),
        property_fields_json=values.get("property_fields_json", ""),
        active=bool(values.get("active")),
    )
    return {"ok": True, "message": "已保存类映射。", "preview_sql": preview_class_sql(values)}


def save_relation_mapping(version_id: str, rule_id: str, values: dict) -> dict:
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
        source_table=values.get("source_table", ""),
        source_alias=values.get("source_alias", "s"),
        join_clause=values.get("join_clause", ""),
        where_clause=values.get("where_clause", ""),
        from_field=values.get("from_field", ""),
        to_field=values.get("to_field", ""),
        property_fields_json=values.get("property_fields_json", ""),
        active=bool(values.get("active")),
    )
    return {"ok": True, "message": "已保存关系映射。", "preview_sql": preview_relation_sql(values)}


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
