from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from app.services.legacy.data_access import jsonable, mysql_rows, run_cypher


FORBIDDEN_SQL_FRAGMENTS = (";", "--", "/*", "*/", "\x00")


@dataclass(frozen=True)
class MappingBundle:
    class_mappings: list[dict[str, Any]]
    relation_mappings: list[dict[str, Any]]


def safe_graph_name(value: Any) -> str:
    name = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
        raise ValueError(f"非法图谱名称：{value}")
    return name


def sql_alias(expression: str, fallback: str) -> str:
    text = str(expression or "").strip()
    if not text:
        return fallback
    match = re.search(r"\s+AS\s+`?([A-Za-z_][A-Za-z0-9_]*)`?\s*$", text, flags=re.IGNORECASE)
    if match:
        return match.group(1)
    if "." in text and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*", text):
        return text.rsplit(".", 1)[1]
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text):
        return text
    return fallback


def mapping_fields(raw: Any) -> list[str]:
    return [item.strip() for item in str(raw or "").split(",") if item.strip()]


def _sql_fragment(value: Any, field_name: str, *, required: bool = False) -> str:
    text = str(value or "").strip()
    if required and not text:
        raise ValueError(f"{field_name} 不能为空")
    if any(token in text for token in FORBIDDEN_SQL_FRAGMENTS):
        raise ValueError(f"{field_name} 包含不允许的 SQL 片段")
    return text


def _sql_source(value: Any) -> str:
    source = _sql_fragment(value, "source_table", required=True)
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?", source):
        raise ValueError(f"source_table 必须是表名或 数据库.表名：{value}")
    return source


def _sql_alias(value: Any) -> str:
    alias = str(value or "s").strip()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", alias):
        raise ValueError(f"source_alias 必须是合法别名：{value}")
    return alias


def select_expression(expression: str, alias: str) -> str:
    if re.search(r"\s+AS\s+`?[A-Za-z_][A-Za-z0-9_]*`?\s*$", expression, flags=re.IGNORECASE):
        return expression
    return f"{expression} AS `{alias}`"


def graph_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    return jsonable(value)


def select_sql_for_class(mapping: dict[str, Any]) -> tuple[str, list[str]]:
    prop_fields = mapping_fields(mapping.get("property_fields_json"))
    id_field = _sql_fragment(mapping.get("id_field"), "id_field", required=True)
    label_field = _sql_fragment(mapping.get("label_field"), "label_field", required=True)
    select_parts = [
        f"{id_field} AS node_id",
        f"{label_field} AS node_label",
    ]
    prop_aliases: list[str] = []
    for index, field in enumerate(prop_fields, start=1):
        field = _sql_fragment(field, f"property_fields_json[{index}]", required=True)
        alias = sql_alias(field, f"prop_{index}")
        prop_aliases.append(alias)
        select_parts.append(select_expression(field, alias))

    source_table = _sql_source(mapping.get("source_table"))
    source_alias = _sql_alias(mapping.get("source_alias"))
    join_clause = _sql_fragment(mapping.get("join_clause"), "join_clause")
    where_clause = _sql_fragment(mapping.get("where_clause"), "where_clause")
    sql = f"SELECT {', '.join(select_parts)} FROM {source_table} {source_alias}"
    if join_clause:
        sql += f" {join_clause}"
    if where_clause:
        sql += f" WHERE {where_clause}"
    return sql, prop_aliases


def select_sql_for_relation(mapping: dict[str, Any]) -> tuple[str, list[str]]:
    prop_fields = mapping_fields(mapping.get("property_fields_json"))
    from_field = _sql_fragment(mapping.get("from_field"), "from_field", required=True)
    to_field = _sql_fragment(mapping.get("to_field"), "to_field", required=True)
    select_parts = [
        f"{from_field} AS source_id",
        f"{to_field} AS target_id",
    ]
    prop_aliases: list[str] = []
    for index, field in enumerate(prop_fields, start=1):
        field = _sql_fragment(field, f"property_fields_json[{index}]", required=True)
        alias = sql_alias(field, f"rel_prop_{index}")
        prop_aliases.append(alias)
        select_parts.append(select_expression(field, alias))

    source_table = _sql_source(mapping.get("source_table"))
    source_alias = _sql_alias(mapping.get("source_alias"))
    join_clause = _sql_fragment(mapping.get("join_clause"), "join_clause")
    where_clause = _sql_fragment(mapping.get("where_clause"), "where_clause")
    sql = f"SELECT {', '.join(select_parts)} FROM {source_table} {source_alias}"
    if join_clause:
        sql += f" {join_clause}"
    if where_clause:
        sql += f" WHERE {where_clause}"
    return sql, prop_aliases


def active_class_mappings(version_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
        WHERE coalesce(c.active,true)=true AND coalesce(c.deleted,false)=false
        MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping {active:true})
        WHERE coalesce(m.deleted,false)=false
          AND m.source_table IS NOT NULL AND m.source_table <> ''
          AND m.id_field IS NOT NULL AND m.id_field <> ''
          AND m.label_field IS NOT NULL AND m.label_field <> ''
        RETURN c.name AS class_name,
               m.source_table AS source_table,
               m.source_alias AS source_alias,
               m.id_field AS id_field,
               m.label_field AS label_field,
               m.join_clause AS join_clause,
               m.where_clause AS where_clause,
               m.property_fields_json AS property_fields_json,
               m.event_entity_types AS event_entity_types,
               m.event_filter_field AS event_filter_field
        ORDER BY c.name
        """,
        version_id=version_id,
    )


def active_relation_mappings(version_id: str) -> list[dict[str, Any]]:
    return run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
        WHERE coalesce(r.active,true)=true AND coalesce(r.deleted,false)=false
        MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        MATCH (r)-[:RANGE]->(g:OntologyClass)
        MATCH (r)-[:HAS_RELATION_MAPPING]->(m:RelationMapping {active:true})
        WHERE coalesce(m.deleted,false)=false
          AND m.source_table IS NOT NULL AND m.source_table <> ''
          AND m.from_field IS NOT NULL AND m.from_field <> ''
          AND m.to_field IS NOT NULL AND m.to_field <> ''
        RETURN r.rule_id AS rule_id,
               r.name AS relation_name,
               d.name AS domain,
               g.name AS range,
               m.source_table AS source_table,
               m.source_alias AS source_alias,
               m.join_clause AS join_clause,
               m.where_clause AS where_clause,
               m.from_field AS from_field,
               m.to_field AS to_field,
               m.property_fields_json AS property_fields_json,
               m.event_entity_types AS event_entity_types,
               m.event_filter_field AS event_filter_field
        ORDER BY r.rule_id
        """,
        version_id=version_id,
    )


def load_mapping_bundle(version_id: str) -> MappingBundle:
    return MappingBundle(
        class_mappings=active_class_mappings(version_id),
        relation_mappings=active_relation_mappings(version_id),
    )


def event_entity_types(raw: Any) -> set[str]:
    if isinstance(raw, (list, tuple, set)):
        values = raw
    else:
        values = str(raw or "").split(",")
    return {str(item).strip() for item in values if str(item).strip()}


def _simple_sql_field(value: Any, field_name: str) -> str:
    field = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)?", field):
        raise ValueError(f"{field_name} 必须是字段名或 别名.字段名：{value}")
    return field


def _event_filter_expression(configured: Any, fallback: Any) -> str:
    if str(configured or "").strip():
        return _simple_sql_field(configured, "event_filter_field")
    return _sql_fragment(fallback, "事件默认过滤表达式", required=True)


def _field_signature(value: Any) -> str:
    return re.sub(r"[`\s]+", "", str(value or "")).lower()


def class_event_filter(mapping: dict[str, Any], entity_type: str) -> str | None:
    configured = event_entity_types(mapping.get("event_entity_types"))
    if not configured or entity_type not in configured:
        return None
    return _event_filter_expression(mapping.get("event_filter_field"), mapping.get("id_field"))


def relation_event_filter(mapping: dict[str, Any], entity_type: str) -> str | None:
    configured = event_entity_types(mapping.get("event_entity_types"))
    if not configured or entity_type not in configured:
        return None

    field = mapping.get("event_filter_field")
    if not field and len(configured) == 1 and entity_type == mapping.get("domain"):
        field = mapping.get("from_field")
    if not field and len(configured) == 1 and entity_type == mapping.get("range"):
        field = mapping.get("to_field")
    if not field:
        raise ValueError(
            f"关系映射 {mapping.get('rule_id')} 已匹配事件 {entity_type}，但未配置 event_filter_field"
        )
    return _event_filter_expression(mapping.get("event_filter_field"), field)


def relation_anchor_side(mapping: dict[str, Any], filter_field: str) -> str | None:
    signature = _field_signature(filter_field)
    if signature == _field_signature(mapping.get("from_field")):
        return "source"
    if signature == _field_signature(mapping.get("to_field")):
        return "target"
    return None


def _append_event_filter(sql: str, mapping: dict[str, Any], field: str) -> str:
    where_clause = str(mapping.get("where_clause") or "").strip()
    if not where_clause:
        return f"{sql} WHERE ({field}=%s)"
    suffix = f" WHERE {where_clause}"
    if not sql.endswith(suffix):
        raise ValueError("无法为映射 SQL 附加事件过滤条件")
    return f"{sql[:-len(suffix)]} WHERE ({where_clause}) AND ({field}=%s)"


def validate_class_mapping(mapping: dict[str, Any], sample_limit: int = 5) -> dict[str, Any]:
    class_name = safe_graph_name(mapping.get("class_name"))
    sql, prop_aliases = select_sql_for_class(mapping)
    limit = max(1, min(int(sample_limit), 20))
    rows = mysql_rows(f"{sql} LIMIT {limit}")
    configured_types = event_entity_types(mapping.get("event_entity_types"))
    event_type = sorted(configured_types)[0] if configured_types else None
    filter_field = class_event_filter(mapping, event_type) if event_type else None
    delete_supported = None
    warnings: list[str] = []
    if filter_field:
        mysql_rows(
            f"EXPLAIN {_append_event_filter(sql, mapping, filter_field)}",
            ("__mapping_validation__",),
        )
        delete_supported = _field_signature(filter_field) == _field_signature(mapping.get("id_field"))
        if not delete_supported:
            warnings.append("事件过滤字段与 ID 字段不同，DELETE 事件不能自动删除节点。")
    else:
        warnings.append("未配置增量事件类型；该映射只参与全量图生成。")
    if not rows:
        warnings.append("查询可执行，但当前没有读取到样例行。")
    return {
        "ok": True,
        "kind": "class",
        "preview_sql": sql,
        "sample_rows": len(rows),
        "columns": list(rows[0].keys()) if rows else ["node_id", "node_label", *prop_aliases],
        "event_type": event_type,
        "event_filter": filter_field,
        "delete_supported": delete_supported,
        "warnings": warnings,
    }


def validate_relation_mapping(mapping: dict[str, Any], sample_limit: int = 5) -> dict[str, Any]:
    if mapping.get("source_table") == "ontology_inheritance":
        return {
            "ok": True,
            "kind": "relation",
            "preview_sql": "",
            "sample_rows": 0,
            "columns": [],
            "event_type": None,
            "event_filter": None,
            "reconcile_anchor": None,
            "warnings": ["本体继承关系不读取 MySQL，也不参与 Outbox 增量投影。"],
        }
    safe_graph_name(mapping.get("relation_name"))
    sql, prop_aliases = select_sql_for_relation(mapping)
    limit = max(1, min(int(sample_limit), 20))
    rows = mysql_rows(f"{sql} LIMIT {limit}")
    configured_types = event_entity_types(mapping.get("event_entity_types"))
    event_type = sorted(configured_types)[0] if configured_types else None
    filter_field = relation_event_filter(mapping, event_type) if event_type else None
    anchor = None
    warnings: list[str] = []
    if filter_field:
        mysql_rows(
            f"EXPLAIN {_append_event_filter(sql, mapping, filter_field)}",
            ("__mapping_validation__",),
        )
        anchor = relation_anchor_side(mapping, filter_field)
        if not anchor:
            warnings.append("事件过滤字段不是 source/target 字段，旧关系无法自动对账清理。")
    else:
        warnings.append("未配置增量事件类型；该映射只参与全量图生成。")
    if not rows:
        warnings.append("查询可执行，但当前没有读取到样例行。")
    return {
        "ok": True,
        "kind": "relation",
        "preview_sql": sql,
        "sample_rows": len(rows),
        "columns": ["source_id", "target_id", *prop_aliases] if not rows else list(rows[0].keys()),
        "event_type": event_type,
        "event_filter": filter_field,
        "reconcile_anchor": anchor,
        "warnings": warnings,
    }


def _project_class_mapping(
    tx,
    event: dict[str, Any],
    version_id: str,
    mapping: dict[str, Any],
    filter_field: str,
) -> int:
    class_name = safe_graph_name(mapping["class_name"])
    event_id = str(event["entity_id"])
    if str(event.get("operation") or "").upper() == "DELETE":
        id_field = _simple_sql_field(mapping.get("id_field"), "id_field")
        if _field_signature(filter_field) != _field_signature(id_field):
            raise ValueError(
                f"类映射 {class_name} 的 DELETE 事件要求 event_filter_field 与 id_field 相同"
            )
        record = tx.run(
            f"""
            MATCH (n:DemoEntity:`{class_name}` {{node_id:$node_id, ontology_version_id:$version_id}})
            WITH collect(n) AS nodes
            FOREACH (item IN nodes | DETACH DELETE item)
            RETURN size(nodes) AS projected
            """,
            node_id=event_id,
            version_id=version_id,
        ).single()
        return int(record["projected"] if record else 0)

    sql, prop_aliases = select_sql_for_class(mapping)
    rows = mysql_rows(_append_event_filter(sql, mapping, filter_field), (event_id,))
    projected = 0
    for row in rows:
        node_id = row.get("node_id")
        if node_id is None or str(node_id) == "":
            continue
        props = {alias: graph_value(row.get(alias)) for alias in prop_aliases}
        record = tx.run(
            f"""
            MERGE (n:DemoEntity {{node_id:$node_id, ontology_version_id:$version_id}})
            SET n:`{class_name}`
            WITH n, CASE
              WHEN $event_time IS NULL THEN coalesce(n.last_outbox_event_id,0)<$event_id
              WHEN n.last_event_time IS NULL THEN coalesce(n.last_outbox_event_id,0)<$event_id
              WHEN datetime($event_time)>datetime(n.last_event_time) THEN true
              WHEN datetime($event_time)=datetime(n.last_event_time) THEN coalesce(n.last_outbox_event_id,0)<$event_id
              ELSE false END AS current
            SET n += CASE WHEN current THEN $props ELSE {{}} END,
                n.label=CASE WHEN current THEN $label ELSE n.label END,
                n.mapping_version_id=CASE WHEN current THEN $version_id ELSE n.mapping_version_id END,
                n.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE n.last_outbox_event_id END,
                n.last_event_time=CASE WHEN current THEN $event_time ELSE n.last_event_time END,
                n.updated_at=CASE WHEN current THEN toString(datetime()) ELSE n.updated_at END
            RETURN CASE WHEN current THEN 1 ELSE 0 END AS projected
            """,
            node_id=str(node_id),
            version_id=version_id,
            event_id=int(event["event_id"]),
            event_time=event.get("projection_event_time"),
            label=str(row.get("node_label") or node_id),
            props=props,
        ).single()
        projected += int(record["projected"] if record else 0)
    return projected


def _project_relation_mapping(
    tx,
    event: dict[str, Any],
    version_id: str,
    mapping: dict[str, Any],
    filter_field: str,
) -> tuple[int, int]:
    relation_name = safe_graph_name(mapping["relation_name"])
    domain = safe_graph_name(mapping["domain"])
    range_name = safe_graph_name(mapping["range"])
    rule_id = str(mapping["rule_id"])
    sql, prop_aliases = select_sql_for_relation(mapping)
    rows = mysql_rows(
        _append_event_filter(sql, mapping, filter_field),
        (str(event["entity_id"]),),
    )
    valid_rows = []
    current_pairs: list[list[str]] = []
    for row in rows:
        source_id = row.get("source_id")
        target_id = row.get("target_id")
        if source_id is None or target_id is None or str(source_id) == "" or str(target_id) == "":
            continue
        valid_rows.append(row)
        current_pairs.append([str(source_id), str(target_id)])

    reconciled = 0
    anchor = relation_anchor_side(mapping, filter_field)
    if anchor:
        anchor_condition = "src.node_id=$anchor_id" if anchor == "source" else "dst.node_id=$anchor_id"
        record = tx.run(
            f"""
            MATCH (src:DemoEntity:`{domain}`)-[rel:`{relation_name}` {{ontology_version_id:$version_id}}]->(dst:DemoEntity:`{range_name}`)
            WHERE {anchor_condition}
              AND (rel.mapping_rule_id IS NULL OR rel.mapping_rule_id=$rule_id)
              AND CASE
                WHEN $event_time IS NULL THEN coalesce(rel.last_outbox_event_id,0)<$event_id
                WHEN rel.last_event_time IS NULL THEN coalesce(rel.last_outbox_event_id,0)<$event_id
                WHEN datetime(rel.last_event_time)<datetime($event_time) THEN true
                WHEN datetime(rel.last_event_time)=datetime($event_time)
                  THEN coalesce(rel.last_outbox_event_id,0)<$event_id
                ELSE false END
              AND NOT ([src.node_id, dst.node_id] IN $current_pairs)
            WITH collect(rel) AS stale
            FOREACH (item IN stale | DELETE item)
            RETURN size(stale) AS reconciled
            """,
            anchor_id=str(event["entity_id"]),
            version_id=version_id,
            rule_id=rule_id,
            event_id=int(event["event_id"]),
            event_time=event.get("projection_event_time"),
            current_pairs=current_pairs,
        ).single()
        reconciled = int(record["reconciled"] if record else 0)
    elif str(event.get("operation") or "").upper() == "DELETE":
        raise ValueError(
            f"关系映射 {rule_id} 的 DELETE 事件无法确定 source/target 对账锚点"
        )

    projected = 0
    for row in valid_rows:
        source_id = row["source_id"]
        target_id = row["target_id"]
        props = {alias: graph_value(row.get(alias)) for alias in prop_aliases}
        record = tx.run(
            f"""
            MATCH (src:DemoEntity {{node_id:$source_id, ontology_version_id:$version_id}})
            MATCH (dst:DemoEntity {{node_id:$target_id, ontology_version_id:$version_id}})
            MERGE (src)-[rel:`{relation_name}` {{ontology_version_id:$version_id}}]->(dst)
            WITH rel, CASE
              WHEN $event_time IS NULL THEN coalesce(rel.last_outbox_event_id,0)<$event_id
              WHEN rel.last_event_time IS NULL THEN coalesce(rel.last_outbox_event_id,0)<$event_id
              WHEN datetime($event_time)>datetime(rel.last_event_time) THEN true
              WHEN datetime($event_time)=datetime(rel.last_event_time) THEN coalesce(rel.last_outbox_event_id,0)<$event_id
              ELSE false END AS current
            SET rel += CASE WHEN current THEN $props ELSE {{}} END,
                rel.mapping_version_id=CASE WHEN current THEN $version_id ELSE rel.mapping_version_id END,
                rel.mapping_rule_id=CASE WHEN current THEN $rule_id ELSE rel.mapping_rule_id END,
                rel.last_outbox_event_id=CASE WHEN current THEN $event_id ELSE rel.last_outbox_event_id END,
                rel.last_event_time=CASE WHEN current THEN $event_time ELSE rel.last_event_time END,
                rel.updated_at=CASE WHEN current THEN toString(datetime()) ELSE rel.updated_at END
            RETURN CASE WHEN current THEN 1 ELSE 0 END AS projected
            """,
            source_id=str(source_id),
            target_id=str(target_id),
            version_id=version_id,
            rule_id=rule_id,
            event_id=int(event["event_id"]),
            event_time=event.get("projection_event_time"),
            props=props,
        ).single()
        projected += int(record["projected"] if record else 0)
    return projected, reconciled


def project_event_from_mappings(
    tx,
    event: dict[str, Any],
    version_id: str,
    bundle: MappingBundle,
) -> dict[str, int]:
    entity_type = str(event["entity_type"])
    result = {
        "matched_class_mappings": 0,
        "matched_relation_mappings": 0,
        "projected_nodes": 0,
        "projected_relationships": 0,
        "reconciled_relationships": 0,
    }
    for mapping in bundle.class_mappings:
        filter_field = class_event_filter(mapping, entity_type)
        if not filter_field:
            continue
        result["matched_class_mappings"] += 1
        result["projected_nodes"] += _project_class_mapping(
            tx, event, version_id, mapping, filter_field
        )

    for mapping in bundle.relation_mappings:
        if mapping.get("source_table") == "ontology_inheritance":
            continue
        filter_field = relation_event_filter(mapping, entity_type)
        if not filter_field:
            continue
        result["matched_relation_mappings"] += 1
        projected, reconciled = _project_relation_mapping(tx, event, version_id, mapping, filter_field)
        result["projected_relationships"] += projected
        result["reconciled_relationships"] += reconciled
    return result
