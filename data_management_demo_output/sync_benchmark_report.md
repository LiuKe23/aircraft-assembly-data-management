# 数据管理 Demo 运行结果

- 运行时间：2026-05-27T09:39:50.945+08:00
- 同步方案：MySQL Trigger + sync_outbox + Python Worker + Neo4j HTTP API。
- MinIO：使用 `aero-docs`、`aero-geometry`、`aero-images`、`aero-ontology` 四类桶保存对象指针。
- 本体版本：`DMO-V1`，节点和边均写入 `ontology_version_id`。

## 1. MySQL -> Neo4j 孔组任务进度同步

- 已同步事件数：107，失败事件数：0。
- 延迟指标：平均 31.59 ms，P95 41 ms，最大 52 ms。
- T-HG-001 MySQL：progress=65，status=RUNNING。
- T-HG-001 Neo4j：`{'taskID': 'T-HG-001', 'progress': 65, 'status': 'RUNNING', 'mysql_sync_version': 2828}`。
- E-DRILL-02 MySQL：status=IDLE。
- E-DRILL-02 Neo4j：`{'status': 'IDLE', 'updated_at': '2026-05-27 09:39:46.000000', 'mysql_sync_version': 2829}`。

## 2. CRUD 同步效果

- INSERT：新增 `T-DEMO-INSERT` 后，Neo4j 自动 MERGE 任务节点。
- UPDATE：更新 `progress/status` 后，Neo4j 同步节点属性。
- EQUIPMENT UPDATE：更新 `equipment_catalog.status` 后，Neo4j 同步设备状态。
- DELETE：删除临时任务后，Neo4j 物理删除对应任务节点，展示“减少任务节点”的同步效果。
- SQLyog 演示脚本：`data_management_demo_output/demo_mysql_crud.sql`。
- Neo4j 查询脚本：`data_management_demo_output/demo_neo4j_queries.cypher`。

## 3. 本体 + 映射规则自动生成实例图

- 映射驱动加载：类映射 13 条，关系映射 12 条，节点 14 个，候选边 14 条。
- 本体先定义 `ProductInstance/PanelInstance/HoleGroup/HoleFeature/TaskGroup/Task` 和关系，字段映射只负责把 MySQL 字段投影成这些语义对象。
- 生成器不再写业务 domain/range 分支，只读取 Neo4j 中字段级 `ClassMapping` 和 `RelationMapping`。
- Neo4j 图谱统计：`{'panels': 1, 'hole_groups': 1, 'holes': 3}`。
- 分配到 `E-DRILL-02` 的模板任务数：`{'allocated_tasks': 1}`。
- 从产品根节点 5 跳可达节点数：`{'reachable_nodes': 10}`。

## 4. 用到的关键索引和映射

- MySQL：`idx_sync_pending(sync_status,event_id)` 支撑同步器按事件顺序读取。
- MySQL：`idx_feature_owner(owner_instance_id)` 支撑 `HoleGroup -[:contains]-> HoleFeature` 的字段匹配。
- MySQL：`idx_binding_process_equipment(process_id,equipment_id)` 支撑资源绑定视图。
- Neo4j：`OntologyClass - HAS_CLASS_MAPPING -> ClassMapping` 描述类从哪个 MySQL 表、哪个字段来。
- Neo4j：`OntologyRelation - HAS_RELATION_MAPPING -> RelationMapping` 描述关系从哪个 MySQL 表、join、source/target 字段来。
- Neo4j：`:DemoEntity(node_id)` 和 `:Task(node_id)` 支撑实例节点定位。

## 5. 汇报口径

- 本体定义类和关系，映射规则定义数据从哪里来、字段怎么对应。
- Python 生成器只做通用加载，不写具体业务关系分支。
- MySQL 视图负责复杂匹配，Neo4j 存本体图、映射图和实例图。
- MinIO 负责大对象文件，Neo4j 实例图只保存对象指针；对象语义由 `object_semantic_bindings.semantic_class` 和本体关系决定，不由 bucket 决定。
- 128 块壁板是同一模板机制的规模扩展，本 demo 用 1 块壁板、1 个孔组、3 个孔保持可读。