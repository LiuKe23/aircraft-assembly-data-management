// Neo4j Browser 演示：查看 MySQL 同步后的设备状态
MATCH (e:Equipment {node_id:'E-DRILL-02'})
RETURN e.node_id AS equipment_id,
       e.status AS status,
       e.updated_at AS updated_at,
       e.mysql_sync_version AS mysql_sync_version;

// 查看 MySQL 同步后的孔组任务进度
MATCH (t:Task {node_id:'T-HG-001'})
RETURN t.node_id AS taskID,
       t.progress AS progress,
       t.status AS status,
       t.updated_at AS updated_at,
       t.mysql_sync_version AS mysql_sync_version;

// 查看被删除任务：返回 0 表示 Neo4j 任务节点已减少
MATCH (t:Task {node_id:'T-DEMO-LIVE'})
RETURN count(t) AS remaining_task_nodes;

// 模板自动长图谱：产品 -> 壁板 -> 孔组 -> 孔
MATCH path=(p:ProductInstance {node_id:'PROD-DEMO-A'})
  -[:hasComponent]->(panel:PanelInstance)
  -[:hasHoleGroup]->(group:HoleGroup)
  -[:contains]->(hole:HoleFeature)
RETURN path
LIMIT 10;

// 孔组任务视角：任务组作用壁板，孔组任务作用孔组，并分配设备
MATCH path=(tg:TaskGroup)-[:contains]->(task:Task)-[:operatesOn]->(group:HoleGroup)
OPTIONAL MATCH (tg)-[:operatesOn]->(panel:PanelInstance)
OPTIONAL MATCH (task)-[:allocatedTo]->(eq:Equipment)
OPTIONAL MATCH (group)-[:requiresProcess]->(proc:Process)
RETURN path,
       panel.node_id AS panel,
       eq.node_id AS equipment,
       eq.status AS equipment_status,
       proc.node_id AS process
LIMIT 10;

// 孔组对应的工艺文档、孔照片和壁板数模对象指针
MATCH (task:Task {node_id:'T-HG-001'})-[:operatesOn]->(group:HoleGroup)
OPTIONAL MATCH (group)-[:hasAttachment]->(doc:ProcessDocument)
OPTIONAL MATCH (group)-[:contains]->(hole:HoleFeature)-[:hasAttachment]->(img:Image)
OPTIONAL MATCH (panel:PanelInstance)-[:hasHoleGroup]->(group)
OPTIONAL MATCH (panel)-[:hasModel]->(model:DigitalModel)
RETURN task.node_id AS task,
       group.node_id AS hole_group,
       doc.storage_url AS process_doc,
       img.storage_url AS hole_image,
       model.storage_url AS panel_model;

// 本体版本追溯：实例图谱使用 DMO-V1，OWL 文件在 aero-ontology 新建对象中
MATCH (p:ProductInstance {node_id:'PROD-DEMO-A'})-[:usesOntology]->(onto:OntologyFile)
RETURN p.node_id AS product,
       onto.storage_url AS ontology_file,
       onto.size_bytes AS ontology_size,
       onto.ontology_version_id AS ontology_version;

// 查询 MinIO 对象指针
MATCH (n:DemoEntity)-[:hasModel|hasAttachment|usesOntology]->(obj:ObjectResource)
RETURN n.node_id AS owner,
       labels(obj) AS object_labels,
       obj.storage_url AS minio_pointer,
       obj.source AS local_source
LIMIT 20;
