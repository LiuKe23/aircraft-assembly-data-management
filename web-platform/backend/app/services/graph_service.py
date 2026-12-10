from __future__ import annotations

from typing import Any

from app.services.legacy.data_access import run_cypher, safe_call
from app.services.mock_data import MOCK_GRAPH_EDGES, MOCK_GRAPH_NODES
from app.services.ontology_version_service import resolve_version


GRAPH_LABELS = [
    "Product", "TaskDomain", "HoleFeature", "Task",
    "Process", "ProcessParameter", "ProcessPrameter", "Equipment", "DigitalModel", "ProcessDocument", "Image", "OntologyFile", "Attachment",
]
GRAPH_RELATIONS = [
    "contains", "belongsTo", "operatesOn", "allocatedTo",
    "requiresProcess", "hasProcessParameter", "hasProcessPram", "hasAttachment",
]


def looks_garbled(value: str) -> bool:
    if not value:
        return False
    markers = ("??", "Ã", "Â", "ä", "å", "æ", "ç", "è", "é", "툽", "늴", "\ufffd")
    if any(marker in value for marker in markers):
        return True
    return any(0x80 <= ord(char) <= 0xFF for char in value)


def display_label(node_id: str, label: str | None, labels: list[str] | None = None) -> str:
    clean = (label or "").strip()
    if clean and not looks_garbled(clean):
        return clean
    labels = labels or []
    if "TaskDomain" in labels and node_id.startswith("DOMAIN-"):
        return f"Task Domain {node_id.removeprefix('DOMAIN-')}"
    if "Product" in labels:
        return f"Batch {node_id}"
    if "Process" in labels and node_id == "PROC-DRILL":
        return "Drilling Process"
    if "ProcessDocument" in labels:
        return clean if clean and "/" in clean and not looks_garbled(clean) else f"Process Document {node_id}"
    return node_id


def graph_display_label(node_id: str, label: str | None, labels: list[str] | None = None) -> str:
    full = display_label(node_id, label, labels)
    labels = labels or []
    if any(item in labels for item in ("ProcessDocument", "Image", "DigitalModel", "OntologyFile")):
        return full.rsplit("/", 1)[-1]
    if "ProcessParameter" in labels or "ProcessPrameter" in labels:
        return node_id
    if "TaskDomain" in labels and node_id.startswith("DOMAIN-"):
        return f"Domain {node_id.removeprefix('DOMAIN-')}"
    return full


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


def rows_to_graph(rows: list[dict[str, Any]]) -> dict:
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in rows:
        for node in row.get("nodes", []) or []:
            node_id = node.get("id")
            if node_id:
                labels = node.get("labels", [])
                props = compact_props(node.get("props", {}))
                nodes[node_id] = {
                    "id": node_id,
                    "label": display_label(node_id, props.get("label"), labels),
                    "displayLabel": graph_display_label(node_id, props.get("label"), labels),
                    "class": graph_label(labels),
                    "parentClass": "Attachment" if "Attachment" in labels and graph_label(labels) != "Attachment" else "",
                    "props": props,
                }
        for edge in row.get("edges", []) or []:
            source = edge.get("source")
            target = edge.get("target")
            rel_type = edge.get("type")
            if source and target and rel_type:
                edges[(source, rel_type, target)] = {"source": source, "target": target, "relation": rel_type}
    visible_node_ids = set(nodes.keys())
    visible_edges = [
        edge for edge in edges.values()
        if edge["source"] in visible_node_ids and edge["target"] in visible_node_ids
    ]
    return {"nodes": list(nodes.values()), "edges": visible_edges}


def query_graph(payload: dict) -> dict:
    node_id = payload.get("nodeId") or ""
    depth = int(payload.get("depth") or 2)
    limit = int(payload.get("limit") or 80)
    labels = payload.get("labels") or GRAPH_LABELS
    relations = payload.get("relations") or GRAPH_RELATIONS
    version_id = resolve_version(payload.get("version_id"))
    return safe_call(
        lambda: rows_to_graph(
            run_cypher(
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
                      {{source: startNode(rel).node_id, target: endNode(rel).node_id, type: type(rel), props: properties(rel)}}] AS edges
                RETURN nodes, edges
                """,
                version_id=version_id,
                q=node_id,
                labels=labels,
                relations=relations,
                limit=limit,
            )
        ),
        lambda exc: {"nodes": MOCK_GRAPH_NODES, "edges": MOCK_GRAPH_EDGES, "mockReason": str(exc)},
    )


def node_detail(node_id: str, version_id: str | None = None) -> dict:
    resolved = resolve_version(version_id)
    rows = safe_call(
        lambda: run_cypher(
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
                     other_labels: labels(m)
                   }) AS relations
            """,
            version_id=resolved,
            node_id=node_id,
        ),
        lambda exc: [],
    )
    return rows[0] if rows else {}


def graph_options(version_id: str | None = None) -> list[dict]:
    resolved = resolve_version(version_id)
    rows = safe_call(
        lambda: run_cypher(
            """
            MATCH (n:DemoEntity {ontology_version_id:$version_id})
            RETURN n.node_id AS node_id,
                   coalesce(n.label, n.node_id) AS label,
                   labels(n) AS labels
            ORDER BY label, node_id
            """,
            version_id=resolved,
        ),
        lambda exc: [],
    )
    for row in rows:
        row["label"] = display_label(row.get("node_id", ""), row.get("label"), row.get("labels", []))
    return rows


def available_labels(version_id: str | None = None) -> list[str]:
    resolved = resolve_version(version_id)
    rows = safe_call(
        lambda: run_cypher(
            """
            MATCH (n:DemoEntity {ontology_version_id:$version_id})
            UNWIND labels(n) AS label
            WITH DISTINCT label
            WHERE label IN $allowed
            RETURN label
            ORDER BY label
            """,
            version_id=resolved,
            allowed=GRAPH_LABELS,
        ),
        lambda exc: [],
    )
    found = [row["label"] for row in rows]
    return found or GRAPH_LABELS


def available_relations(version_id: str | None = None) -> list[str]:
    resolved = resolve_version(version_id)
    rows = safe_call(
        lambda: run_cypher(
            """
            MATCH (:DemoEntity {ontology_version_id:$version_id})-[r]->(:DemoEntity {ontology_version_id:$version_id})
            WITH DISTINCT type(r) AS rel
            WHERE rel IN $allowed
            RETURN rel
            ORDER BY rel
            """,
            version_id=resolved,
            allowed=GRAPH_RELATIONS,
        ),
        lambda exc: [],
    )
    found = [row["rel"] for row in rows]
    return found or GRAPH_RELATIONS
