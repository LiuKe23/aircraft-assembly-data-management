from pathlib import Path
import re
import sqlite3


ROOT = Path(__file__).resolve().parent
DB = ROOT / "real_demo_output" / "demo_integrated.db"
OUT = ROOT / "real_demo_output" / "neo4j_import_graph.cypher"


def esc(value: object) -> str:
    if value is None:
        return ""
    return str(value).replace("\\", "\\\\").replace("'", "\\'")


def rel_type(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", value or "RELATED_TO")
    if not cleaned:
        cleaned = "RELATED_TO"
    return cleaned


def main() -> None:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    nodes = conn.execute("SELECT * FROM graph_nodes ORDER BY node_id").fetchall()
    edges = conn.execute("SELECT * FROM graph_edges ORDER BY source_node, relation, target_node").fetchall()

    lines = [
        "// Generated from demo_integrated.db graph_nodes / graph_edges",
        "MATCH (n:DemoEntity) DETACH DELETE n;",
        "CREATE INDEX ON :DemoEntity(node_id);",
        "CREATE INDEX ON :DemoEntity(node_type);",
        "CREATE INDEX ON :DemoEntity(source);",
        "",
    ]

    for row in nodes:
        lines.append(
            "MERGE (n:DemoEntity {node_id: '%s'}) "
            "SET n.node_type = '%s', n.label = '%s', n.source = '%s';"
            % (esc(row["node_id"]), esc(row["node_type"]), esc(row["label"]), esc(row["source"]))
        )

    lines.append("")
    for row in edges:
        rt = rel_type(row["relation"])
        lines.append(
            "MATCH (a:DemoEntity {node_id: '%s'}), (b:DemoEntity {node_id: '%s'}) "
            "MERGE (a)-[r:`%s`]->(b) "
            "SET r.relation = '%s', r.source = '%s';"
            % (
                esc(row["source_node"]),
                esc(row["target_node"]),
                rt,
                esc(row["relation"]),
                esc(row["source"]),
            )
        )

    lines += [
        "",
        "// Summary queries",
        "MATCH (n:DemoEntity) RETURN count(n) AS node_count;",
        "MATCH ()-[r]->() RETURN type(r) AS relation_type, count(r) AS edge_count ORDER BY relation_type;",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    conn.close()
    print(OUT)
    print(f"nodes={len(nodes)} edges={len(edges)}")


if __name__ == "__main__":
    main()
