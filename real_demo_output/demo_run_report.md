# 真实数据集成Demo运行结果

## 数据来源
- 项目文档依据：`F:\demo\群机技术方案 V5.0.docx`、`F:\demo\本体.txt`
- 真实数据目录：`D:\Projects\data`
- 演示库：使用 SQLite 作为最小集成库，结果图中映射到 Neo4j / InfluxDB / MySQL / MinIO。
- 过程说明：`demo_process_log.md` 记录每类结果的解析来源、查询 SQL 和运行链路。
- MySQL兜底：`mysql_import.sql` 可导入本地 MySQL 8.0。

## 入库统计
- `data_type_inventory`: 10 条
- `equipment`: 3 条
- `graph_edges`: 27 条
- `graph_nodes`: 27 条
- `hole_corrections`: 3 条
- `holes`: 1 条
- `index_catalog`: 13 条
- `object_catalog`: 8 条
- `ontology_relations`: 9 条
- `params`: 6 条
- `point_info`: 1 条
- `processes`: 3 条
- `products`: 2 条
- `routes`: 6 条
- `sql_table_catalog`: 19 条
- `tasks`: 2 条
- `xml_process_mapping`: 3 条
- `xml_process_params`: 3 条

## 数据类型清单结果
- 已生成 `data_type_inventory.csv`，覆盖加工前、加工中、加工后、辅助数据、对象数据、图谱关系。
- 加工中高频实测序列未在小型 CSV/XML 中出现；demo 使用 SQL 表结构 `axisinfo` 证明电流、力矩、功率等字段可承载，并在报告中明确标注为表结构映射，不伪造实测曲线。

## 关系查询结果
- 对应真实文件：`product.csv`、`task.csv`、`route.csv`、`process.csv`、`equipment.csv`、`param.csv`。
- `P001 -> T001 -> PROC-DOT -> E-DOT-01`；参数：Vel=800mm/min; Press=0.3MPa
- `P001 -> T001 -> PROC-DRILL -> E-DRILL-01`；参数：RotVel=9000rpm; FastVel=15000mm/min; Deep=0.55mm
- `P001 -> T001 -> PROC-MEAS -> E-MEAS-01`；参数：Accuracy=±0.01mm

## 孔位追溯结果
- 孔位：`点.35834` / Index `113`
- 坐标：X=24168.237，Y=-10702.010，Z=2382.016
- 法向：0.0021,0.0634,-0.9980
- 工艺：Process2，循环代码：Drill1
- 参数：孔径 10，转轴转速 2500，进给速度 600，压脚压力 20
- 材料/紧固件：CFRTP A1，叠层 2，紧固件 YSA731-05-04EE
- 修正工艺：2孔修正1，参考孔：点.35814,点.35835

## SQL结构可用性
- `axisinfo` from `ame_hdym1.sql`: 30 个字段，INSERT样例 0 条
- `drillprocess` from `ame_hdym1.sql`: 19 个字段，INSERT样例 0 条
- `footpressinfo` from `ame_hdym1.sql`: 12 个字段，INSERT样例 0 条
- `holediameas` from `ame_hdym1.sql`: 8 个字段，INSERT样例 0 条
- `holeschedule` from `ame_hdym1.sql`: 9 个字段，INSERT样例 0 条
- `holesmeas` from `ame_hdym1.sql`: 7 个字段，INSERT样例 0 条
- `loginfo` from `ame_hdym1.sql`: 7 个字段，INSERT样例 0 条
- `posinfo` from `ame_hdym1.sql`: 16 个字段，INSERT样例 0 条
- `statusinfo` from `ame_hdym1.sql`: 22 个字段，INSERT样例 0 条
- `axisinfo` from `amezmj1.sql`: 30 个字段，INSERT样例 0 条
- `bindata` from `amezmj1.sql`: 4 个字段，INSERT样例 7 条
- `drillprocess` from `amezmj1.sql`: 31 个字段，INSERT样例 17 条
- `footpressinfo` from `amezmj1.sql`: 13 个字段，INSERT样例 0 条
- `holediameas` from `amezmj1.sql`: 8 个字段，INSERT样例 1 条
- `holeschedule` from `amezmj1.sql`: 9 个字段，INSERT样例 210064 条
- `holesmeas` from `amezmj1.sql`: 7 个字段，INSERT样例 0 条
- `loginfo` from `amezmj1.sql`: 7 个字段，INSERT样例 7439 条
- `posinfo` from `amezmj1.sql`: 16 个字段，INSERT样例 0 条
- `statusinfo` from `amezmj1.sql`: 23 个字段，INSERT样例 0 条

## 对象数据
- `点云结果.txt`：.txt，897926555 bytes，映射：MinIO对象存储
- `缺陷图片.png`：.png，324283 bytes，映射：MinIO对象存储
- `活动翼面机器人数据表.docx`：.docx，67685 bytes，映射：MinIO对象存储
- `XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx`：.pptx，23266151 bytes，映射：MinIO对象存储
- `CATPart模型文件集合`：.CATPart，244874680 bytes，映射：MinIO对象存储；文件数 700
- `ame_hdym1.sql`：.sql，25965 bytes，映射：关系库备份/导入源
- `ame_hdym.sql`：.sql，50813664 bytes，映射：关系库备份/导入源
- `amezmj1.sql`：.sql，175434147 bytes，映射：关系库备份/导入源

## 说明
- `缺陷图片.png` 仅作为质量事件对象附件，不解释为自动检测结论。
- `点云结果.txt` 文件较大，demo 只记录路径、大小和抽样信息，不全量载入。
- SQL 中部分中文注释存在编码问题，因此保留可识别字段名、表名和样例行数量。
- 目标孔位固定为展示入口，但坐标、参数、修正孔等结果均从真实文件解析和查询得到。