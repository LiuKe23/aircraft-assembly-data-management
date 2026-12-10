from __future__ import annotations

import hashlib
import json
import uuid
from typing import Any

import mysql.connector

from app.db.graph_schema import ensure_graph_schema
from app.services.legacy.data_access import jsonable, mysql_config, mysql_rows, neo4j_session, run_cypher
from app.services.mapping_executor import (
    graph_value,
    load_mapping_bundle,
    safe_graph_name,
    select_sql_for_class,
    select_sql_for_relation,
    validate_class_mapping,
    validate_relation_mapping,
)
from app.services.ontology_version_service import resolve_version


def _mapping_inventory(version_id: str) -> dict[str, list[str]]:
    class_rows = run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
        WHERE coalesce(c.active,true)=true AND coalesce(c.deleted,false)=false
        OPTIONAL MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping {active:true})
        WHERE m IS NULL OR coalesce(m.deleted,false)=false
        RETURN c.name AS name, m.class_name AS mapped
        ORDER BY c.name
        """,
        version_id=version_id,
    )
    relation_rows = run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
        WHERE coalesce(r.active,true)=true AND coalesce(r.deleted,false)=false
        OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
        OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
        OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(m:RelationMapping {active:true})
        WHERE m IS NULL OR coalesce(m.deleted,false)=false
        RETURN r.rule_id AS rule_id, d.name AS domain, g.name AS range,
               m.relation_rule_id AS mapped
        ORDER BY r.rule_id
        """,
        version_id=version_id,
    )
    return {
        "missing_class_mappings": [str(row["name"]) for row in class_rows if not row.get("mapped")],
        "missing_relation_mappings": [str(row["rule_id"]) for row in relation_rows if not row.get("mapped")],
        "missing_domain_range": [
            str(row["rule_id"])
            for row in relation_rows
            if not row.get("domain") or not row.get("range")
        ],
    }


def _mapping_fingerprint(version_id: str, class_mappings: list[dict], relation_mappings: list[dict]) -> str:
    payload = {
        "version_id": version_id,
        "class_mappings": class_mappings,
        "relation_mappings": relation_mappings,
    }
    encoded = json.dumps(payload, ensure_ascii=True, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _public_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in snapshot.items()
        if key not in {"class_snapshots", "relation_snapshots"}
    }


def _projection_snapshot(version_id: str) -> dict[str, Any]:
    resolved = resolve_version(version_id)
    bundle = load_mapping_bundle(resolved)
    inventory = _mapping_inventory(resolved)
    errors: list[dict[str, Any]] = []
    class_results: list[dict[str, Any]] = []
    relation_results: list[dict[str, Any]] = []
    class_snapshots: list[dict[str, Any]] = []
    relation_snapshots: list[dict[str, Any]] = []
    node_ids: set[str] = set()
    edge_ids: set[tuple[str, str, str]] = set()

    for class_name in inventory["missing_class_mappings"]:
        errors.append({"kind": "class", "mapping": class_name, "error": "缺少启用的类映射"})
    for rule_id in inventory["missing_relation_mappings"]:
        errors.append({"kind": "relation", "mapping": rule_id, "error": "缺少启用的关系映射"})
    for rule_id in inventory["missing_domain_range"]:
        errors.append({"kind": "relation", "mapping": rule_id, "error": "缺少 Domain 或 Range"})

    conn = mysql.connector.connect(**mysql_config())
    try:
        conn.start_transaction(
            consistent_snapshot=True,
            isolation_level="REPEATABLE READ",
            readonly=True,
        )
        cursor = conn.cursor(dictionary=True)
        for mapping in bundle.class_mappings:
            class_name = str(mapping.get("class_name") or "")
            try:
                safe_graph_name(class_name)
                incremental_validation = validate_class_mapping(mapping)
                sql, prop_aliases = select_sql_for_class(mapping)
                cursor.execute(sql)
                source_rows = cursor.fetchall()
                rows_by_id: dict[str, dict[str, Any]] = {}
                for row_index, row in enumerate(source_rows, start=1):
                    raw_id = row.get("node_id")
                    if raw_id is None or not str(raw_id).strip():
                        raise ValueError(f"第 {row_index} 行 node_id 为空")
                    node_id = str(raw_id)
                    projected_row = {
                        "node_id": node_id,
                        "label": str(row.get("node_label") or node_id),
                        "props": {
                            alias: graph_value(row.get(alias))
                            for alias in prop_aliases
                            if row.get(alias) is not None
                        },
                    }
                    existing = rows_by_id.get(node_id)
                    if existing is not None and existing != projected_row:
                        raise ValueError(f"类 {class_name} 的 node_id {node_id} 对应冲突属性")
                    rows_by_id[node_id] = projected_row
                    node_ids.add(node_id)
                rows = list(rows_by_id.values())
                class_snapshots.append({"mapping": mapping, "rows": rows})
                class_results.append(
                    {
                        "mapping": class_name,
                        "ok": True,
                        "rows": len(rows),
                        "preview_sql": sql,
                        "incremental_validation": incremental_validation,
                    }
                )
            except Exception as exc:
                errors.append({"kind": "class", "mapping": class_name, "error": str(exc)})
                class_results.append({"mapping": class_name, "ok": False, "rows": 0, "error": str(exc)})

        for mapping in bundle.relation_mappings:
            rule_id = str(mapping.get("rule_id") or "")
            if mapping.get("source_table") == "ontology_inheritance":
                relation_results.append(
                    {
                        "mapping": rule_id,
                        "relation": mapping.get("relation_name"),
                        "ok": True,
                        "rows": 0,
                        "skipped": "ontology_inheritance",
                    }
                )
                continue
            try:
                relation_name = safe_graph_name(mapping.get("relation_name"))
                safe_graph_name(mapping.get("domain"))
                safe_graph_name(mapping.get("range"))
                incremental_validation = validate_relation_mapping(mapping)
                sql, prop_aliases = select_sql_for_relation(mapping)
                cursor.execute(sql)
                source_rows = cursor.fetchall()
                rows_by_edge: dict[tuple[str, str, str], dict[str, Any]] = {}
                for row_index, row in enumerate(source_rows, start=1):
                    source_id = str(row.get("source_id") or "").strip()
                    target_id = str(row.get("target_id") or "").strip()
                    if not source_id or not target_id:
                        raise ValueError(f"第 {row_index} 行关系端点为空")
                    edge_id = (source_id, relation_name, target_id)
                    projected_row = {
                        "source_id": source_id,
                        "target_id": target_id,
                        "props": {
                            alias: graph_value(row.get(alias))
                            for alias in prop_aliases
                            if row.get(alias) is not None
                        },
                    }
                    existing = rows_by_edge.get(edge_id)
                    if existing is not None and existing != projected_row:
                        raise ValueError(
                            f"关系 {rule_id} 的端点 {source_id}->{target_id} 对应冲突属性"
                        )
                    rows_by_edge[edge_id] = projected_row
                    edge_ids.add(edge_id)
                rows = list(rows_by_edge.values())
                relation_snapshots.append({"mapping": mapping, "rows": rows})
                relation_results.append(
                    {
                        "mapping": rule_id,
                        "relation": relation_name,
                        "ok": True,
                        "rows": len(rows),
                        "preview_sql": sql,
                        "incremental_validation": incremental_validation,
                    }
                )
            except Exception as exc:
                errors.append({"kind": "relation", "mapping": rule_id, "error": str(exc)})
                relation_results.append({"mapping": rule_id, "ok": False, "rows": 0, "error": str(exc)})
        conn.rollback()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    if not any(error["kind"] == "class" for error in errors):
        for relation_snapshot in relation_snapshots:
            mapping = relation_snapshot["mapping"]
            for row in relation_snapshot["rows"]:
                missing = [
                    node_id
                    for node_id in (row["source_id"], row["target_id"])
                    if node_id not in node_ids
                ]
                if missing:
                    errors.append(
                        {
                            "kind": "relation",
                            "mapping": mapping.get("rule_id"),
                            "error": f"关系端点未由类映射生成：{', '.join(missing)}",
                        }
                    )

    fingerprint = _mapping_fingerprint(resolved, bundle.class_mappings, bundle.relation_mappings)
    return {
        "ok": not errors,
        "version_id": resolved,
        "mapping_fingerprint": fingerprint,
        "class_mappings": class_results,
        "relation_mappings": relation_results,
        "class_mapping_count": len(bundle.class_mappings),
        "relation_mapping_count": len(bundle.relation_mappings),
        "source_rows": sum(item.get("rows", 0) for item in class_results + relation_results),
        "nodes": len(node_ids),
        "edges": len(edge_ids),
        "errors": errors,
        "class_snapshots": class_snapshots,
        "relation_snapshots": relation_snapshots,
    }


def mapping_preflight(version_id: str | None = None) -> dict[str, Any]:
    try:
        return _public_snapshot(_projection_snapshot(resolve_version(version_id)))
    except Exception as exc:
        return {
            "ok": False,
            "version_id": str(version_id or ""),
            "class_mappings": [],
            "relation_mappings": [],
            "errors": [{"kind": "system", "mapping": None, "error": str(exc)}],
        }


def projection_expectations(version_id: str | None = None) -> dict[str, Any]:
    snapshot = _projection_snapshot(resolve_version(version_id))
    if not snapshot["ok"]:
        return {
            "ok": False,
            "version_id": snapshot["version_id"],
            "errors": snapshot["errors"],
            "nodes": [],
            "relationships": [],
        }
    node_ids = {
        str(row["node_id"])
        for item in snapshot["class_snapshots"]
        for row in item["rows"]
    }
    relationships = {
        (
            str(row["source_id"]),
            str(item["mapping"]["relation_name"]),
            str(row["target_id"]),
        )
        for item in snapshot["relation_snapshots"]
        for row in item["rows"]
    }
    return {
        "ok": True,
        "version_id": snapshot["version_id"],
        "mapping_fingerprint": snapshot["mapping_fingerprint"],
        "nodes": sorted(node_ids),
        "relationships": [
            {"source_id": source_id, "relation": relation, "target_id": target_id}
            for source_id, relation, target_id in sorted(relationships)
        ],
    }


def _start_run(run_id: str, version_id: str) -> None:
    run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        CREATE (r:GraphProjectionRun {
          run_id:$run_id, version_id:$version_id, status:'RUNNING',
          started_at:datetime()
        })
        MERGE (v)-[:HAS_PROJECTION_RUN]->(r)
        """,
        run_id=run_id,
        version_id=version_id,
    )


def _fail_run(run_id: str, phase: str, errors: list[dict[str, Any]]) -> None:
    run_cypher(
        """
        MATCH (r:GraphProjectionRun {run_id:$run_id})
        SET r.status='FAILED', r.error_phase=$phase, r.error_json=$error_json,
            r.completed_at=datetime()
        """,
        run_id=run_id,
        phase=phase,
        error_json=json.dumps(errors, ensure_ascii=False, default=str),
    )


def _write_projection(tx, snapshot: dict[str, Any], run_id: str) -> dict[str, int]:
    version_id = snapshot["version_id"]
    tx.run(
        """
        MATCH (n:DemoEntity {ontology_version_id:$version_id})
        DETACH DELETE n
        """,
        version_id=version_id,
    ).consume()
    for item in snapshot["class_snapshots"]:
        mapping = item["mapping"]
        class_name = safe_graph_name(mapping["class_name"])
        tx.run(
            f"""
            UNWIND $rows AS row
            MERGE (n:DemoEntity {{node_id:row.node_id, ontology_version_id:$version_id}})
            SET n:`{class_name}`,
                n.label=row.label,
                n.mapping_version_id=$version_id,
                n.projection_run_id=$run_id,
                n.updated_at=toString(datetime()),
                n += row.props
            """,
            rows=item["rows"],
            version_id=version_id,
            run_id=run_id,
        ).consume()
    for item in snapshot["relation_snapshots"]:
        mapping = item["mapping"]
        relation_name = safe_graph_name(mapping["relation_name"])
        tx.run(
            f"""
            UNWIND $rows AS row
            MATCH (src:DemoEntity {{node_id:row.source_id, ontology_version_id:$version_id}})
            MATCH (dst:DemoEntity {{node_id:row.target_id, ontology_version_id:$version_id}})
            MERGE (src)-[rel:`{relation_name}` {{ontology_version_id:$version_id}}]->(dst)
            SET rel.mapping_rule_id=$rule_id,
                rel.projection_run_id=$run_id,
                rel.updated_at=toString(datetime()),
                rel += row.props
            """,
            rows=item["rows"],
            version_id=version_id,
            rule_id=str(mapping["rule_id"]),
            run_id=run_id,
        ).consume()
    tx.run(
        """
        MATCH (r:GraphProjectionRun {run_id:$run_id})
        SET r.status='SUCCEEDED', r.mapping_fingerprint=$mapping_fingerprint,
            r.nodes_loaded=$nodes, r.edges_loaded=$edges,
            r.completed_at=datetime()
        """,
        run_id=run_id,
        mapping_fingerprint=snapshot["mapping_fingerprint"],
        nodes=snapshot["nodes"],
        edges=snapshot["edges"],
    ).consume()
    return {"nodes_loaded": snapshot["nodes"], "edges_loaded": snapshot["edges"]}


def regenerate_graph(confirm: bool = False, version_id: str | None = None) -> dict[str, Any]:
    if confirm is not True:
        return {"executed": False, "message": "该操作会替换目标版本实例图，需要确认后执行。"}
    try:
        resolved = resolve_version(version_id)
    except Exception as exc:
        return {"executed": False, "phase": "version", "message": str(exc), "errors": [str(exc)]}
    run_id = uuid.uuid4().hex
    try:
        _start_run(run_id, resolved)
        snapshot = _projection_snapshot(resolved)
        if not snapshot["ok"]:
            _fail_run(run_id, "preflight", snapshot["errors"])
            return {
                "executed": False,
                "run_id": run_id,
                "version_id": resolved,
                "phase": "preflight",
                "message": "映射预检失败，未修改 Neo4j 实例图。",
                "errors": snapshot["errors"],
                "previous_graph_preserved": True,
                "preflight": _public_snapshot(snapshot),
            }
        schema = ensure_graph_schema()
        if not schema["ok"]:
            errors = [{"kind": "neo4j_schema", **item} for item in schema["errors"]]
            _fail_run(run_id, "schema", errors)
            return {
                "executed": False,
                "run_id": run_id,
                "version_id": resolved,
                "phase": "schema",
                "message": "Neo4j 约束或索引未就绪，未修改实例图。",
                "errors": errors,
                "previous_graph_preserved": True,
            }
        with neo4j_session() as session:
            result = session.execute_write(_write_projection, snapshot, run_id)
        return {
            "ok": True,
            "executed": True,
            "message": f"本体版本 {resolved} 的实例图已原子重建。",
            "run_id": run_id,
            "version_id": resolved,
            "mapping_fingerprint": snapshot["mapping_fingerprint"],
            **result,
            "class_mappings": snapshot["class_results"] if "class_results" in snapshot else snapshot["class_mappings"],
            "relation_mappings": snapshot["relation_results"] if "relation_results" in snapshot else snapshot["relation_mappings"],
        }
    except Exception as exc:
        errors = [{"kind": "neo4j", "mapping": None, "error": str(exc)}]
        try:
            _fail_run(run_id, "commit", errors)
        except Exception:
            pass
        return {
            "executed": False,
            "run_id": run_id,
            "version_id": resolved,
            "phase": "commit",
            "message": f"Neo4j 原子重建失败：{exc}",
            "errors": errors,
            "previous_graph_preserved": True,
        }


def latest_projection_run(version_id: str | None = None) -> dict[str, Any]:
    resolved = resolve_version(version_id)
    rows = run_cypher(
        """
        MATCH (r:GraphProjectionRun {version_id:$version_id})
        RETURN r.run_id AS run_id, r.version_id AS version_id, r.status AS status,
               r.mapping_fingerprint AS mapping_fingerprint,
               r.nodes_loaded AS nodes_loaded, r.edges_loaded AS edges_loaded,
               r.error_phase AS error_phase, r.error_json AS error_json,
               r.started_at AS started_at, r.completed_at AS completed_at
        ORDER BY r.started_at DESC
        LIMIT 1
        """,
        version_id=resolved,
    )
    return jsonable(rows[0]) if rows else {"version_id": resolved, "status": "NOT_BUILT"}


def activation_readiness(version_id: str) -> dict[str, Any]:
    preflight = mapping_preflight(version_id)
    latest = latest_projection_run(version_id)
    outbox = {
        status.lower(): int(
            mysql_rows("SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status=%s", (status,))[0]["n"]
        )
        for status in ("PENDING", "PROCESSING", "FAILED", "DEAD")
    }
    outbox_ok = sum(outbox.values()) == 0
    projection_ok = (
        latest.get("status") == "SUCCEEDED"
        and latest.get("mapping_fingerprint") == preflight.get("mapping_fingerprint")
    )
    errors = list(preflight.get("errors") or [])
    if not projection_ok:
        errors.append(
            {
                "kind": "projection",
                "mapping": None,
                "error": "目标版本没有与当前映射一致的成功全量投影",
            }
        )
    if not outbox_ok:
        errors.append({"kind": "outbox", "mapping": None, "error": f"Outbox 未清空：{outbox}"})
    return {
        "ok": bool(preflight.get("ok")) and projection_ok and outbox_ok,
        "version_id": version_id,
        "preflight": preflight,
        "projection": latest,
        "outbox": outbox,
        "errors": errors,
    }
