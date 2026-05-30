# Demo过程说明

## 不是硬编码的部分
- CSV基础链路来自 `D:\Projects\data\product.csv/task.csv/route.csv/process.csv/equipment.csv/param.csv`，通过表连接生成产品-任务-工艺-设备-参数结果。
- 孔位结果来自 `加工数据文件.xml` 中的 `<Node Name="点.35834" Index="113">`，坐标、法向、循环代码、修正节点均从 XML 读取。
- 工艺参数来自 `工艺参数文件.xml`，先读取孔位自身的 `process` 字段，再查询同名 Process 节点。
- 材料和紧固件来自 `工艺映射文件.xml`，同样按孔位 process 关联。
- 参考孔来自 `加工数据文件.xml` 中同名 `ModifyNode` 的 `MeasureHoleID`。
- SQL表结构来自真实 `.sql` 文件的 `CREATE TABLE`，只保留表名、字段和可解析 INSERT 数量。

## 固定展示入口
- 本 demo 固定选择目标孔位 `点.35834`，这是展示样例入口，不是把结果值写死；如果换目标孔位，只需改 `TARGET_HOLE_NAME`。

## 关键解析流程
1. 读取 CSV，原样写入 SQLite 表：products/tasks/routes/processes/equipment/params。
2. 解析 XML 孔位节点，写入 holes；解析修正节点，写入 hole_corrections。
3. 解析 XML 工艺参数与材料映射，写入 xml_process_params/xml_process_mapping。
4. 扫描 SQL 中的目标表结构，写入 sql_table_catalog。
5. 扫描点云、缺陷图、CATPart、SQL、PPTX/DOCX 等对象文件，写入 object_catalog。
6. 依据本体关系和真实数据行生成 graph_nodes/graph_edges。
7. 执行查询，生成报告和四张结果图。
8. 建立实际查询索引，写入 index_catalog，便于说明孔位追溯、工艺参数关联、图谱遍历使用了哪些索引。

## 入库统计
- data_type_inventory: 10
- equipment: 3
- graph_edges: 27
- graph_nodes: 27
- hole_corrections: 3
- holes: 1
- index_catalog: 13
- object_catalog: 8
- ontology_relations: 9
- params: 6
- point_info: 1
- processes: 3
- products: 2
- routes: 6
- sql_table_catalog: 19
- tasks: 2
- xml_process_mapping: 3
- xml_process_params: 3

## 关系查询SQL
```sql
SELECT p.productID, p.productName, t.taskID, t.taskCode, r.stepNo,
       pr.processID, pr.processName, e.equipmentID, e.equipmentName, e.station,
       group_concat(pa.paramName || '=' || pa.paramValue || pa.unit, '; ') AS params
FROM products p
JOIN tasks t ON t.productID = p.productID
JOIN routes r ON r.taskID = t.taskID
JOIN processes pr ON pr.processID = r.processID
JOIN equipment e ON e.equipmentID = pr.equipmentID
LEFT JOIN params pa ON pa.processID = pr.processID
WHERE p.productID = 'P001'
GROUP BY p.productID, t.taskID, r.stepNo, pr.processID, e.equipmentID
ORDER BY CAST(r.stepNo AS INTEGER);
```

## 关系查询结果
- P001 -> T001 -> PROC-DOT -> E-DOT-01，参数：Vel=800mm/min; Press=0.3MPa
- P001 -> T001 -> PROC-DRILL -> E-DRILL-01，参数：RotVel=9000rpm; FastVel=15000mm/min; Deep=0.55mm
- P001 -> T001 -> PROC-MEAS -> E-MEAS-01，参数：Accuracy=±0.01mm

## 孔位追溯结果
- 目标孔位：点.35834 / Index 113
- 坐标：24168.237, -10702.010, 2382.016
- 法向：0.0021,0.0634,-0.9980
- 工艺：Process2 / Drill1
- 参数：孔径10，转速2500，进给600，压脚压力20
- 材料/紧固件：CFRTP A1 / YSA731-05-04EE
- 修正参考孔：点.35814,点.35835

## 实际建立的索引
- idx_holes_name：holes(hole_name)，用于从目标孔位编号定位孔位记录。
- idx_holes_process：holes(process)，用于按工艺反查孔位。
- idx_corrections_modify：hole_corrections(modify_name, measure_hole_id)，用于从修正节点定位参考孔。
- idx_xml_params_process：xml_process_params(process)，用于从孔位工艺定位孔径、转速、进给、压脚压力。
- idx_xml_mapping_process：xml_process_mapping(process)，用于从孔位工艺定位材料、叠层、紧固件。
- idx_tasks_product / idx_routes_task / idx_processes_equipment / idx_params_process：用于产品-任务-工艺-设备-参数链路查询。
- idx_graph_edges_source_relation / idx_graph_edges_target_relation：用于图谱多跳查询和反向追溯。

## 数据库打开方式
- SQLite已验证可打开：`python -c "import sqlite3; sqlite3.connect('real_demo_output/demo_integrated.db').execute('select count(*) from graph_nodes').fetchone()"`。
- 若要用本地 MySQL，执行：`mysql -uroot -p < real_demo_output/mysql_import.sql`。