// Neo4j: graph relationship query
// Product -> Task -> Process -> Equipment
MATCH (p:DemoEntity {node_id:'P001'})<-[:operatesOn]-(t:DemoEntity)
MATCH (t)-[tp:requiresProcess|precedes_task]->(proc:DemoEntity)-[:allocatedTo]->(eq:DemoEntity)
RETURN
  p.node_id AS product_id,
  p.label AS product_label,
  t.node_id AS task_id,
  t.label AS task_label,
  type(tp) AS task_process_relation,
  proc.node_id AS process_id,
  proc.label AS process_label,
  eq.node_id AS equipment_id,
  eq.label AS equipment_label
ORDER BY process_id;

// Neo4j: hole trace graph query
MATCH (proc:DemoEntity {node_id:'Process2'})-[:constrainedBy]->(h:DemoEntity {node_id:'点.35834'})
OPTIONAL MATCH (h)-[:requiresProcess]->(corr:DemoEntity)
RETURN
  proc.node_id AS xml_process_id,
  h.node_id AS hole_id,
  h.label AS hole_label,
  corr.node_id AS correction_id;

// Neo4j: graph indexes
CALL db.indexes();
