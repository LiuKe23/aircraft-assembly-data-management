from __future__ import annotations

import json
import os
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from neo4j import GraphDatabase


OUT = Path(__file__).with_name("neo4j_demo_graph.cypher")
URI = os.getenv("DEMO_NEO4J_URI", "bolt://localhost:7693")
USER = os.getenv("DEMO_NEO4J_USER", "neo4j")
PASSWORD = os.getenv("DEMO_NEO4J_PASSWORD", "123456")

LABELS = {
    "DemoEntity",
    "ObjectResource",
    "Product",
    "Task",
    "TaskDomain",
    "HoleFeature",
    "Equipment",
    "Process",
    "ProcessPrameter",
    "DigitalModel",
    "ProcessDocument",
    "Image",
    "OntologyFile",
    "OntologyVersion",
    "OntologyClass",
    "OntologyRelation",
    "ClassMapping",
    "RelationMapping",
    "Document",
}


def cypher_string(value: object) -> str:
    return json.dumps(str(value), ensure_ascii=False)


def cypher_value(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, float):
        return repr(value)
    if isinstance(value, Decimal):
        return str(float(value))
    if isinstance(value, (datetime, date, time)):
        return cypher_string(value.isoformat())
    if hasattr(value, "iso_format"):
        return cypher_string(value.iso_format())
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(cypher_value(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ", ".join(f"`{key}`: {cypher_value(val)}" for key, val in value.items()) + "}"
    return cypher_string(value)


def prop_map(props: dict) -> str:
    return "{" + ", ".join(f"`{key}`: {cypher_value(props[key])}" for key in sorted(props)) + "}"


def label_expr(labels: list[str]) -> str:
    return ":" + ":".join(f"`{label}`" for label in labels if label)


def main() -> None:
    with GraphDatabase.driver(URI, auth=(USER, PASSWORD)) as driver:
        with driver.session() as session:
            nodes = session.run(
                """
                MATCH (n)
                WHERE any(label IN labels(n) WHERE label IN $labels)
                RETURN id(n) AS eid, labels(n) AS labels, properties(n) AS props
                ORDER BY eid
                """,
                labels=sorted(LABELS),
            ).data()
            node_ids = [row["eid"] for row in nodes]
            rels = (
                session.run(
                    """
                    MATCH (a)-[r]->(b)
                    WHERE id(a) IN $node_ids AND id(b) IN $node_ids
                    RETURN id(a) AS source, id(b) AS target,
                           type(r) AS type, properties(r) AS props
                    ORDER BY source, type, target
                    """,
                    node_ids=node_ids,
                ).data()
                if node_ids
                else []
            )

    lines = [
        "// Neo4j demo graph snapshot for web-platform v0.2",
        "// Restore into a clean demo database, or let the first statement clear exported labels.",
        "MATCH (n) WHERE any(label IN labels(n) WHERE label IN "
        + cypher_value(sorted(LABELS))
        + ") DETACH DELETE n;",
        "",
    ]

    for idx, row in enumerate(nodes):
        props = dict(row["props"])
        props["_snapshot_id"] = row["eid"]
        lines.append(f"CREATE (n{idx}{label_expr(row['labels'])} {prop_map(props)});")

    lines.append("")
    for row in rels:
        lines.append(
            "MATCH (a {`_snapshot_id`: "
            + cypher_string(row["source"])
            + "}), (b {`_snapshot_id`: "
            + cypher_string(row["target"])
            + "}) CREATE (a)-[:`"
            + row["type"]
            + "` "
            + prop_map(row["props"])
            + "]->(b);"
        )

    lines.extend(["", "MATCH (n) REMOVE n.`_snapshot_id`;", f"// Nodes: {len(nodes)}, Relationships: {len(rels)}"])
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT}; nodes={len(nodes)} relationships={len(rels)}")


if __name__ == "__main__":
    main()
