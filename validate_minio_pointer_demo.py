from neo4j import GraphDatabase
from minio import Minio


driver = GraphDatabase.driver("neo4j://localhost:7693", auth=("neo4j", "123456"))
queries = {
    "node_counts": """
        MATCH (n:DemoEntity)
        RETURN n.node_type AS type, count(n) AS count
        ORDER BY type
    """,
    "edge_counts": """
        MATCH ()-[r]->()
        WHERE r.source='neo4j_mapping_graph'
        RETURN type(r) AS type, count(r) AS count
        ORDER BY type
    """,
    "old_hardcoded": """
        MATCH ()-[r]->()
        WHERE r.source='neo4j_ontology_graph'
        RETURN count(r) AS count
    """,
    "hole_context": """
        MATCH (hole:DemoEntity {node_id:'HOLE-A-001'})
        OPTIONAL MATCH (hole)-[:requiresProcess]->(proc:DemoEntity)
        OPTIONAL MATCH (hole)-[:hasAttachment]->(img:ObjectResource {node_type:'Image'})
        OPTIONAL MATCH (panel:DemoEntity)-[:hasFeature]->(hole)
        OPTIONAL MATCH (panel)-[:hasAttachment]->(doc:ObjectResource {node_type:'ProcessDocument'})
        OPTIONAL MATCH (panel)-[:hasModel]->(model:ObjectResource)
        RETURN hole.node_id AS hole, proc.node_id AS process,
               panel.node_id AS panel,
               img.bucket AS img_bucket, img.object_key AS img_key, img.size_bytes AS img_size,
               doc.bucket AS doc_bucket, doc.object_key AS doc_key, doc.size_bytes AS doc_size,
               model.bucket AS model_bucket, model.object_key AS model_key, model.size_bytes AS model_size
    """,
}

with driver.session(database="neo4j") as session:
    for name, query in queries.items():
        print(f"## {name}")
        for record in session.run(query):
            print(dict(record))
driver.close()

client = Minio("localhost:9000", access_key="minio", secret_key="12345678", secure=False)
obj = client.get_object("aero-images", "quality/defect-sample.png")
try:
    data = obj.read(64)
    print("## minio_image_prefix_bytes", len(data), data[:8])
finally:
    obj.close()
    obj.release_conn()
