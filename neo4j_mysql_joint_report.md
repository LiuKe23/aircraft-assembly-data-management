# Neo4j + MySQL 联合索引Demo结果

## 1. 存储分工

- Neo4j 存关系：`DemoEntity` 节点与关系边，来自 `graph_nodes` / `graph_edges`。
- MySQL 存明细：产品、任务、路线、工艺、设备、参数、孔位、工艺参数、材料映射、修正参考孔等业务数据。
- 联合方式：先用 Neo4j 图索引找到关系路径和节点 ID，再用这些 ID 到 MySQL 查明细字段。

## 2. Neo4j导入过程

导入脚本：

- `generate_neo4j_import.py`：从 `demo_integrated.db` 生成 Cypher 文件。
- `import_neo4j_http.py`：通过 Neo4j HTTP API 用 UTF-8 导入，避免中文孔位乱码。

Neo4j 导入结果：

- 节点数：27
- 关系数：27
- 关系类型：
  - `allocatedTo`: 3
  - `constrainedBy`: 1
  - `hasModel`: 8
  - `operatesOn`: 2
  - `precedes_task`: 4
  - `requiresProcess`: 3
  - `requiresResource`: 6

## 3. Neo4j图索引

```cypher
CREATE INDEX ON :DemoEntity(node_id);
CREATE INDEX ON :DemoEntity(node_type);
CREATE INDEX ON :DemoEntity(source);
```

实际查询 `CALL db.indexes()` 可见：

- `INDEX ON :DemoEntity(node_id)`：用于按产品、任务、工艺、孔位 ID 定位节点。
- `INDEX ON :DemoEntity(node_type)`：用于按节点类型筛选，如 Product、Task、Process、Equipment、Feature/Hole。
- `INDEX ON :DemoEntity(source)`：用于按数据来源追踪节点来自哪个文件。

Neo4j 3.5 Community 不支持关系属性索引；关系查询依赖节点索引 + 关系类型遍历，例如 `operatesOn`、`requiresProcess`、`allocatedTo`、`constrainedBy`。

## 4. Neo4j关系查询SQL/Cypher

```cypher
MATCH (p:DemoEntity {node_id:'P001'})<-[:operatesOn]-(t:DemoEntity)
MATCH (t)-[tp:requiresProcess|precedes_task]->(proc:DemoEntity)-[:allocatedTo]->(eq:DemoEntity)
RETURN
  p.node_id AS product_id,
  t.node_id AS task_id,
  type(tp) AS task_process_relation,
  proc.node_id AS process_id,
  eq.node_id AS equipment_id
ORDER BY process_id;
```

查询结果：

| product_id | task_id | relation | process_id | equipment_id |
|---|---|---|---|---|
| P001 | T001 | requiresProcess | PROC-DOT | E-DOT-01 |
| P001 | T001 | precedes_task | PROC-DRILL | E-DRILL-01 |
| P001 | T001 | precedes_task | PROC-MEAS | E-MEAS-01 |

含义：

- `P001 -> T001 -> PROC-DOT -> E-DOT-01` 表示产品 `P001/BigPanel-1` 的任务 `T001/TK-1031-A` 中，第一个工艺步骤是 `PROC-DOT/DottingStep`，由设备 `E-DOT-01/DotRobot` 执行。
- 后续 `PROC-DRILL` 和 `PROC-MEAS` 是同一任务的后续工艺步骤，对应制孔设备和测量设备。

## 5. MySQL明细查询

Neo4j 给出节点 ID 后，MySQL 按 ID 查业务明细。

```sql
SELECT
  pr.processID,
  pr.processName,
  e.equipmentID,
  e.equipmentName,
  e.type,
  e.station,
  GROUP_CONCAT(CONCAT(pa.paramName, '=', pa.paramValue, pa.unit)
               ORDER BY pa.paramID SEPARATOR '; ') AS params
FROM processes pr
JOIN equipment e ON e.equipmentID = pr.equipmentID
LEFT JOIN params pa ON pa.processID = pr.processID
WHERE pr.processID IN ('PROC-DOT', 'PROC-DRILL', 'PROC-MEAS')
GROUP BY pr.processID, pr.processName, e.equipmentID, e.equipmentName, e.type, e.station
ORDER BY pr.processID;
```

结果：

| processID | processName | equipmentID | equipmentName | station | params |
|---|---|---|---|---|---|
| PROC-DOT | DottingStep | E-DOT-01 | DotRobot | ST-A | Vel=800mm/min; Press=0.3MPa |
| PROC-DRILL | DrillingStep | E-DRILL-01 | DrillUnit | ST-B | RotVel=9000rpm; FastVel=15000mm/min; Deep=0.55mm |
| PROC-MEAS | HolesMeasStep | E-MEAS-01 | OpticalGauge | ST-C | Accuracy=±0.01mm |

## 6. 孔位追溯联合查询

Neo4j 先查孔位关系：

```cypher
MATCH (proc:DemoEntity {node_id:'Process2'})-[:constrainedBy]->(h:DemoEntity {node_id:'点.35834'})
OPTIONAL MATCH (h)-[:requiresProcess]->(corr:DemoEntity)
RETURN
  proc.node_id AS xml_process_id,
  h.node_id AS hole_id,
  h.label AS hole_label,
  corr.node_id AS correction_id;
```

结果：

| xml_process_id | hole_id | hole_label | correction_id |
|---|---|---|---|
| Process2 | 点.35834 | 点.35834 Index 113 | 2孔修正1 |

MySQL 再查孔位明细：

```sql
SELECT
  h.hole_name,
  h.hole_index,
  h.task,
  h.process,
  h.cycle_code,
  h.x, h.y, h.z,
  CONCAT(h.nx, ',', h.ny, ',', h.nz) AS normal_vector,
  xp.`孔径`, xp.`转轴转速`, xp.`进给速度`, xp.`压脚压力`,
  xm.`紧固件编号`, xm.`叠层层数`, xm.`材料类型`,
  h.modify_node,
  hc.measure_hole_id
FROM holes h
LEFT JOIN xml_process_params xp ON xp.process = h.process
LEFT JOIN xml_process_mapping xm ON xm.process = h.process
LEFT JOIN hole_corrections hc
  ON hc.modify_name = h.modify_node
 AND hc.measure_hole_id <> ''
WHERE h.hole_name = '点.35834';
```

结果：

| 项 | 值 |
|---|---|
| 孔位 | 点.35834 / Index 113 |
| 工艺 | Process2 / Drill1 |
| 坐标 | 24168.237, -10702.010, 2382.016 |
| 法向 | 0.0021,0.0634,-0.9980 |
| 孔径 | 10 |
| 转轴转速 | 2500 |
| 进给速度 | 600 |
| 压脚压力 | 20 |
| 紧固件编号 | YSA731-05-04EE |
| 叠层层数 | 2 |
| 材料类型 | CFRTP A1 |
| 修正节点 | 2孔修正1 |
| 修正参考孔 | 点.35814,点.35835 |

## 7. MySQL实际索引

MySQL 中已经实际建立：

- `idx_holes_name`: `holes(hole_name(128))`
- `idx_holes_process`: `holes(process(128))`
- `idx_corrections_modify`: `hole_corrections(modify_name(128), measure_hole_id(128))`
- `idx_xml_params_process`: `xml_process_params(process(128))`
- `idx_xml_mapping_process`: `xml_process_mapping(process(128))`
- `idx_tasks_product`: `tasks(productID(128))`
- `idx_routes_task`: `routes(taskID(128), stepNo(32))`
- `idx_routes_process`: `routes(processID(128))`
- `idx_processes_equipment`: `processes(processID(128), equipmentID(128))`
- `idx_params_process`: `params(processID(128))`
- `idx_graph_nodes_id`: `graph_nodes(node_id(128))`
- `idx_graph_edges_source_relation`: `graph_edges(source_node(128), relation(128))`
- `idx_graph_edges_target_relation`: `graph_edges(target_node(128), relation(128))`

MySQL 导入脚本为了通用性把列建为 `TEXT`，所以 MySQL 索引采用前缀长度，例如 `hole_name(128)`。

## 8. 联合索引过程一句话

Neo4j 用 `DemoEntity(node_id)` 快速定位关系节点并通过关系类型完成多跳遍历；MySQL 用 `processID`、`hole_name`、`process`、`modify_name` 等 BTree 前缀索引快速取明细。Neo4j 负责“关系怎么走”，MySQL 负责“每个节点/孔位/工艺的详细数据是什么”。
