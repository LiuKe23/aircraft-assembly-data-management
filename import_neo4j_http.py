from __future__ import annotations

import base64
import json
import re
import sqlite3
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DB = ROOT / "real_demo_output" / "demo_integrated.db"
NEO4J_URL = "http://localhost:7474/db/data/transaction/commit"
AUTH = ("neo4j", "123456")


def rel_type(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", value or "RELATED_TO") or "RELATED_TO"


def cypher(statements: list[dict]) -> dict:
    data = json.dumps({"statements": statements}, ensure_ascii=False).encode("utf-8")
    token = base64.b64encode(f"{AUTH[0]}:{AUTH[1]}".encode()).decode()
    req = urllib.request.Request(
        NEO4J_URL,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8", "Authorization": f"Basic {token}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = resp.read().decode("utf-8")
    result = json.loads(body)
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result


def main() -> None:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    nodes = [dict(r) for r in conn.execute("SELECT * FROM graph_nodes ORDER BY node_id")]
    edges = [dict(r) for r in conn.execute("SELECT * FROM graph_edges ORDER BY source_node, relation, target_node")]

    cypher([{"statement": "MATCH (n:DemoEntity) DETACH DELETE n"}])
    for statement in [
        "CREATE INDEX ON :DemoEntity(node_id)",
        "CREATE INDEX ON :DemoEntity(node_type)",
        "CREATE INDEX ON :DemoEntity(source)",
    ]:
        try:
            cypher([{"statement": statement}])
        except RuntimeError:
            pass

    for node in nodes:
        cypher(
            [
                {
                    "statement": (
                        "MERGE (n:DemoEntity {node_id: $node_id}) "
                        "SET n.node_type=$node_type, n.label=$label, n.source=$source"
                    ),
                    "parameters": node,
                }
            ]
        )

    for edge in edges:
        cypher(
            [
                {
                    "statement": (
                        f"MATCH (a:DemoEntity {{node_id: $source_node}}), "
                        f"(b:DemoEntity {{node_id: $target_node}}) "
                        f"MERGE (a)-[r:`{rel_type(edge['relation'])}`]->(b) "
                        "SET r.relation=$relation, r.source=$source"
                    ),
                    "parameters": edge,
                }
            ]
        )

    summary = cypher(
        [
            {"statement": "MATCH (n:DemoEntity) RETURN count(n) AS node_count"},
            {"statement": "MATCH ()-[r]->() RETURN type(r) AS relation_type, count(r) AS edge_count ORDER BY relation_type"},
            {
                "statement": (
                    "MATCH (proc:DemoEntity)-[:constrainedBy]->(h:DemoEntity) "
                    "OPTIONAL MATCH (h)-[:requiresProcess]->(corr:DemoEntity) "
                    "RETURN proc.node_id AS xml_process_id, h.node_id AS hole_id, h.label AS hole_label, corr.node_id AS correction_id"
                )
            },
        ]
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    conn.close()


if __name__ == "__main__":
    main()
