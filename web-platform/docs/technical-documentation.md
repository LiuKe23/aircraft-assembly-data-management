# 活动翼面装配中心端数据管理系统技术文档

## 1. 系统定位

本系统是面向活动翼面装配和智能感知装备集成场景的中心端数据管理平台原型。系统重点不在机器人控制、路径规划执行或边缘端实时调度，而在中心端完成多源数据管理、语义建模、图谱查询和追溯分析。

当前平台采用前后端分离架构：

- 前端：Vue 3、TypeScript、Vite、Element Plus、ECharts。
- 后端：FastAPI。
- 结构化业务数据：MySQL，当前使用 `data_integration_demo`。
- 语义图谱与本体：Neo4j。
- 文件对象：MinIO，用于存放图片、工艺文档、数模、本体文件等对象资源。

系统当前已经实现的核心能力包括：

- 从 `ame.holeschedule` 抽取真实来源数据。
- 将来源数据转换为中心端业务数据。
- 基于本体和映射规则自动生成 Neo4j 实例图。
- 对任务、任务域、孔、设备、工艺、工艺参数、文件资源进行图谱查询和追溯。
- 支持 MySQL 任务进度、设备状态向 Neo4j 的同步演示。
- 支持装配过程数据展示，包括工艺参数表和过程采样波动曲线。

## 2. 系统边界

当前系统可以作为“数据集成中心平台”的工程化原型，用于展示中心端数据管理、语义建模、图谱追溯和对象资源管理。

当前系统尚未完整实现以下能力：

- 不直接接入真实异构设备协议，例如 Modbus、OPC UA、MQTT、TCP 设备采集接口。
- 不实现统一通信协议适配层。
- 不实现完整 RBAC 登录、token、接口级权限、数据级权限控制。
- 不实现多部门数据订阅、审批、分发、推送。
- 不实现机器人实时控制、路径规划执行、边缘端调度下发。
- 不实现完整数字孪生实时仿真。

因此，汇报时建议将系统定位为：

> 面向智能感知装备装配场景的中心端数据集成与语义追溯原型平台。

## 3. 总体架构

```text
ame 源库
  holeschedule / drillprocess / hole_normalmodify / holesmeas
        |
        v
FastAPI 数据转换服务
        |
        v
MySQL data_integration_demo（中心端结构化业务数据）
        |
        v
映射规则读取器  <----  Neo4j 本体图（OntologyClass / OntologyRelation）
        |
        v
Neo4j 实例图（Product / Task / TaskDomain / HoleFeature / Equipment / Process / Attachment）
        |
        v
Vue 图谱查询与追溯分析

MinIO 对象存储（图片 / 工艺文档 / 数模 / 本体文件）
        |
        v
MySQL 文件指针（object_bindings / minio_objects）
        |
        v
Neo4j Attachment 节点与 hasAttachment 关系
```

系统中三类存储的分工如下：

| 存储 | 作用 | 当前用途 |
| --- | --- | --- |
| MySQL | 业务主库 | 保存产品、任务、任务域、孔、设备、工艺参数、对象指针、同步事件、过程采样 |
| Neo4j | 语义关系库 | 保存本体、映射规则、实例节点、实例关系、追溯链路 |
| MinIO | 对象存储 | 保存数模、工艺文档、图片、本体文件等大对象 |

系统不是把 MySQL 表简单翻译成 Neo4j 节点，而是通过本体和映射规则决定：

- 哪些数据对象具有业务语义。
- 哪些字段作为对象标识。
- 哪些字段作为节点属性。
- 哪些业务对象之间形成图谱关系。
- 哪些文件对象作为附件被业务对象引用。

## 4. 前端模块

前端平台包含五个主要模块：

| 模块 | 作用 |
| --- | --- |
| 系统管理 | 展示系统运行状态、用户权限、访问控制和操作日志。当前是展示型壳子，不是完整权限后端。 |
| 数据资源管理 | 展示 MySQL、Neo4j、MinIO 状态；执行生成实例图、同步一次 MySQL 事件、任务/设备状态同步演示。 |
| 本体与图谱建模 | 管理本体版本、本体结构视图、类、关系、映射规则、入图校验。 |
| 图谱查询与追溯分析 | 通过 Neo4j 查询对象、任务、设备、工艺文档、图片、数模等关系链。 |
| 装配数据展示 | 展示工艺参数、孔特征、刀具、工装和过程采样曲线。 |

## 5. 当前核心本体

当前本体采用任务域视角组织装配数据。

### 5.1 核心类

| 本体类 | 语义 |
| --- | --- |
| Product | 产品或产品批次对象，例如一个进入制孔工位的壁板批次 |
| Task | 对产品执行的整体加工任务 |
| TaskDomain | 任务域，即产品上被分配给某台设备的一片加工区域 |
| HoleFeature | 孔特征，表示任务域内的单个孔 |
| Equipment | 制孔设备或智能感知装备 |
| Process | 工艺过程，例如机器人制孔工艺 |
| ProcessPrameter | 工艺参数对象，记录孔径、压脚压力、锪窝转速、锪窝进给等参数 |
| Attachment | 文件附件父类 |
| DigitalModel | 数模文件，是 Attachment 的子类 |
| ProcessDocument | 工艺文档，是 Attachment 的子类 |
| Image | 图片对象，是 Attachment 的子类 |
| OntologyFile | 本体文件，是 Attachment 的子类 |

### 5.2 核心关系

| 关系 | Domain -> Range | 语义 |
| --- | --- | --- |
| operatesOn | Task -> Product | 任务作用于产品 |
| belongsTo | TaskDomain -> Task | 任务域属于一个任务 |
| allocatedTo | TaskDomain -> Equipment | 一个任务域分配给一台设备 |
| requiresProcess | TaskDomain -> Process | 任务域需要某个工艺过程 |
| contains | TaskDomain -> HoleFeature | 任务域包含若干孔 |
| hasProcessPram | TaskDomain -> ProcessPrameter | 任务域关联一组工艺参数 |
| hasAttachment | Product / TaskDomain / HoleFeature -> Attachment | 业务对象关联文件资源 |
| subClassOf | DigitalModel / ProcessDocument / Image / OntologyFile -> Attachment | 文件对象继承关系 |

### 5.3 为什么使用 Attachment 父类

对象文件不再用多种关系表达，例如 `hasModel`、`usesOntology`、`hasImage` 等，而是统一使用 `hasAttachment`。文件类型通过节点标签表达：

```cypher
(:Product)-[:hasAttachment]->(:Attachment:DigitalModel)
(:TaskDomain)-[:hasAttachment]->(:Attachment:ProcessDocument)
(:HoleFeature)-[:hasAttachment]->(:Attachment:Image)
```

这样做的好处是：

- 关系简化：所有文件资源统一走 `hasAttachment`。
- 语义保留：文件节点仍然有 `DigitalModel`、`ProcessDocument`、`Image` 等细分类标签。
- 存储位置解耦：文件属于什么业务语义，不由 bucket 决定，而由对象绑定关系和节点标签决定。
- 查询统一：所有附件可用 `hasAttachment` 查询，细分类型可通过标签过滤。

## 6. MySQL 业务表设计

当前 MySQL 只保留中心端数据管理需要的业务表，不再保留无用的图谱边表。图谱关系应存在 Neo4j 中，而不是重复存在 MySQL 的 `graph_edges` 类表中。

### 6.1 核心业务表

| 表 | 作用 |
| --- | --- |
| product | 产品批次信息 |
| task | 任务信息 |
| task_domain | 任务域信息，包含任务域、任务、设备、工艺之间的外键字段 |
| hole | 孔特征信息 |
| hole_measurement | 孔测量结果 |
| hole_normal_correction | 孔法向修正结果 |
| equipment | 设备信息与状态 |
| process | 工艺过程信息 |
| process_parameters | 工艺参数 |
| process_layer_parameters | 分层工艺参数 |
| minio_objects | MinIO 对象元数据和指针 |
| object_bindings | 业务对象与文件对象的绑定关系 |
| sync_outbox | MySQL 到 Neo4j 同步事件表 |
| equipment_process_samples | 过程采样数据 |
| data_collection_catalog | 装配数据采集项目录 |
| tools | 刀具信息 |
| fixtures | 工装信息 |

### 6.2 task_domain 表为什么保留 equipment_id

当前语义中，一个任务域对应一个设备：

```text
TaskDomain -[:allocatedTo]-> Equipment
```

因此 `resource_bindings` 单独表已被简化，设备分配结果直接作为 `task_domain.equipment_id` 保存。入图时由映射规则把它转换为 Neo4j 关系：

```cypher
(:TaskDomain {node_id: domain_id})-[:allocatedTo]->(:Equipment {node_id: equipment_id})
```

### 6.3 object_bindings 表为什么不存 relation_name

文件绑定表保存的是业务事实，而不是图谱建模结果。

当前字段含义：

| 字段 | 作用 |
| --- | --- |
| business_object_id | 被绑定的业务对象 ID |
| business_object_kind | 业务对象类型，例如 product_batch、task_domain、hole |
| file_object_id | MinIO 文件对象 ID |
| file_usage | 文件用途，例如 geometry_model、process_document、quality_image |

它不保存 `hasAttachment`、`DigitalModel`、`Image` 这类图谱建模字段。原因是：

- MySQL 负责记录业务对象和文件指针。
- Neo4j 本体负责解释“这些指针应该成为哪些语义节点和关系”。
- 如果 MySQL 中直接出现 `relation_name=hasAttachment`，就变成数据库绑架本体，不利于本体版本变化。

## 7. 自动生成实例图流程

### 7.1 入口

前端位置：

```text
数据资源管理 -> 生成实例图
```

前端请求：

```http
POST /api/graph/generate-instance
{
  "confirm": true
}
```

后端入口：

```text
web-platform/backend/app/api/routes_graph.py
web-platform/backend/app/services/sync_service.py
generate_next_panel_instance()
```

### 7.2 自动生成图谱的完整流程

```text
1. Vue 前端
   POST /api/graph/generate-instance，携带 confirm=true

2. FastAPI
   查询下一条未生成的 ame.holeschedule 来源

3. ame 源库
   返回 fixtureID / SortieCode / TaskId / HoleID 统计
   同时补充 drillprocess / holesmeas / hole_normalmodify 数据

4. MySQL data_integration_demo
   写入 product / task / task_domain / hole
   写入 process_parameters / hole_measurement / hole_normal_correction
   写入 object_bindings 文件对象绑定

5. Neo4j
   清理旧实例图中同类业务节点
   读取本体类、关系和映射规则
   按 MySQL 当前业务数据生成 Product / Task / TaskDomain / HoleFeature / Equipment 等节点
   生成 operatesOn / belongsTo / allocatedTo / contains / hasAttachment 等关系

6. MinIO
   文件仍保存在 MinIO，Neo4j 只保存对象指针

7. Vue 前端
   展示生成步骤、节点数、关系数和追溯图谱
```

### 7.3 来源数据如何选择

系统从 `ame.holeschedule` 按以下维度聚合来源：

```sql
GROUP BY fixtureID, SortieCode, TaskId
```

每组来源形成一个候选项：

| 来源字段 | 含义 |
| --- | --- |
| fixtureID | 工装号 |
| SortieCode | 产品批次 |
| TaskId | 来源任务代号 |
| HoleID | 孔号 |
| COUNT(DISTINCT HoleID) | 该组来源包含的孔数量 |
| MIN(HoleID), MAX(HoleID) | 孔号范围 |

系统选择下一条未生成的来源。判断标准是：

```text
对应 domain_id 是否已经存在于 task_domain 表。
```

### 7.4 来源数据如何变成中心端业务数据

以来源数据：

```text
fixtureID = 2
SortieCode = 10123LE
TaskId = 1
hole_count = 110
```

生成的中心端业务对象为：

| 中心端对象 | 生成规则 | 示例 |
| --- | --- | --- |
| Product | product_id = SortieCode | 10123LE |
| Task | task_id = TASK-{Product} | TASK-10123LE |
| TaskDomain | domain_id = DOMAIN-{source_id} | DOMAIN-007 |
| Equipment | 从空闲设备中选择 | E-DRILL-03 |
| Process | 默认读取 process 表第一条 | PROC-DRILL |
| HoleFeature | 从该来源下取 3 个 HoleID | 9844、9846、9847 |
| ProcessPrameter | 从 drillprocess 抽取工艺参数 | PRAM-007 |
| Attachment | 通过 object_bindings 绑定文件对象 | 数模、工艺文档、图片 |

### 7.5 写入 MySQL 的数据

点击一次“生成实例图”后，会写入或更新：

| 表 | 写入内容 |
| --- | --- |
| product | 产品批次、工装号、材料/装配属性 |
| task | 产品对应任务 |
| task_domain | 任务域、所属任务、分配设备、工艺、孔数量 |
| hole | 孔特征 |
| hole_measurement | 孔径、窝深等测量结果 |
| hole_normal_correction | 孔法向理论值和实际修正值 |
| process_parameters | 工艺参数，例如孔径、压脚压力、锪窝转速、锪窝进给 |
| object_bindings | 产品、任务域、孔与 MinIO 文件对象的绑定 |

### 7.6 生成 Neo4j 实例图

MySQL 业务数据写入后，系统再执行入图逻辑。当前生成的典型关系如下：

```cypher
(:Task)-[:operatesOn]->(:Product)
(:TaskDomain)-[:belongsTo]->(:Task)
(:TaskDomain)-[:allocatedTo]->(:Equipment)
(:TaskDomain)-[:requiresProcess]->(:Process)
(:TaskDomain)-[:contains]->(:HoleFeature)
(:TaskDomain)-[:hasProcessPram]->(:ProcessPrameter)
(:Product)-[:hasAttachment]->(:Attachment:DigitalModel)
(:TaskDomain)-[:hasAttachment]->(:Attachment:ProcessDocument)
(:HoleFeature)-[:hasAttachment]->(:Attachment:Image)
```

## 8. 本体与代码分离机制

### 8.1 传统写死逻辑的问题

如果代码中直接写：

```python
if domain == "TaskDomain" and range == "Equipment":
    create_allocated_to_edge()
```

那么每新增一个本体关系，都需要修改 Python 代码。

这样的问题是：

- 本体变了，代码必须改。
- 业务专家在前端改本体没有意义，因为后端仍按旧代码执行。
- 关系生成逻辑无法版本化。
- 代码会越来越像一堆业务分支。

### 8.2 当前系统的分离方式

当前系统把三件事拆开：

| 层次 | 存储位置 | 作用 |
| --- | --- | --- |
| 本体层 | Neo4j | 定义有什么类、有什么关系、Domain/Range 是什么 |
| 映射层 | Neo4j | 定义类/关系从 MySQL 哪张表、哪些字段生成 |
| 实例层 | MySQL + Neo4j | MySQL 存业务数据，Neo4j 存按本体解释后的实例图 |

代码只做通用执行器：

```text
读取本体关系
读取映射规则
按映射规则查 MySQL
按本体关系写 Neo4j
```

代码不应该知道“任务域一定要分配设备”这种具体业务关系。它只需要知道：

- 这是一个 active 的 OntologyRelation。
- 它的关系名是什么。
- Domain 是哪个类。
- Range 是哪个类。
- 对应的 RelationMapping 从哪里取 source_id 和 target_id。

### 8.3 类映射

类映射决定一个本体类如何从 MySQL 生成节点。

示例：

| 本体类 | 源表 | ID 字段 | Label 字段 | 属性字段 |
| --- | --- | --- | --- | --- |
| Product | product | product_id | product_label | product_batch、fixture_id、material_profile |
| TaskDomain | task_domain | domain_id | domain_name | domain_code、hole_count |
| HoleFeature | hole | domain_id + hole_id | hole_id | diameter_mm、x、y、z |
| Equipment | equipment | equipment_id | equipment_name | status、capability |
| ProcessPrameter | process_parameters | param_id | param_id | nominal_diameter、press_force、countersink_speed、countersink_feed |

类映射生成节点，例如：

```cypher
MERGE (:DemoEntity:Product {node_id: product_id})
MERGE (:DemoEntity:TaskDomain {node_id: domain_id})
MERGE (:DemoEntity:HoleFeature {node_id: domain_id + ":" + hole_id})
```

### 8.4 关系映射

关系映射决定一个本体关系如何从 MySQL 生成边。

示例：

| 本体关系 | 源表 | source 字段 | target 字段 |
| --- | --- | --- | --- |
| Task operatesOn Product | task | taskID | target_id |
| TaskDomain belongsTo Task | task_domain | domain_id | task_id |
| TaskDomain allocatedTo Equipment | task_domain | domain_id | equipment_id |
| TaskDomain requiresProcess Process | task_domain | domain_id | process_id |
| TaskDomain contains HoleFeature | hole | domain_id | domain_id + ":" + hole_id |
| TaskDomain hasProcessPram ProcessPrameter | process_parameters | domain_id | param_id |
| Product hasAttachment Attachment | object_bindings | business_object_id | file_object_id |

代码并不关心 `allocatedTo` 或 `belongsTo` 的业务含义，只负责：

```text
从 RelationMapping 中读取关系名、源表、source 字段、target 字段；
查询 MySQL 得到 source_id / target_id；
在 Neo4j 中匹配对应节点；
用关系名动态创建边。
```

### 8.5 本体修改后为什么可以不改代码

假设新增关系：

```text
TaskDomain -[:inspectedBy]-> Equipment
```

只需要在本体视图中新增：

```text
OntologyRelation.name = inspectedBy
Domain = TaskDomain
Range = Equipment
```

再新增对应关系映射：

```text
source_table = task_domain
from_field = domain_id
to_field = inspection_equipment_id
```

只要 MySQL 中有对应字段或视图，通用生成器就能按规则生成：

```cypher
(:TaskDomain)-[:inspectedBy]->(:Equipment)
```

不需要在 Python 中增加一个 `if inspectedBy` 分支。

这就是“本体与代码分离”的核心。

### 8.6 关键代码：从 Neo4j 读取本体与映射规则

本体与映射规则不是写在前端页面里，也不是散落在 Python 的 `if/else` 分支里，而是存成 Neo4j 的本体图节点：

```cypher
(:OntologyVersion)-[:HAS_CLASS]->(:OntologyClass)
(:OntologyVersion)-[:HAS_RELATION]->(:OntologyRelation)
(:OntologyClass)-[:HAS_CLASS_MAPPING]->(:ClassMapping)
(:OntologyRelation)-[:HAS_RELATION_MAPPING]->(:RelationMapping)
```

后端读取类映射的关键代码在 `web-platform/backend/app/services/mapping_service.py`：

```python
def class_mappings(version_id: str) -> list[dict]:
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
            WHERE coalesce(c.deleted,false)=false
            OPTIONAL MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping)
            RETURN c.name AS class_name,
                   m.source_table AS source_table,
                   m.source_alias AS source_alias,
                   m.id_field AS id_field,
                   m.label_field AS label_field,
                   m.join_clause AS join_clause,
                   m.where_clause AS where_clause,
                   m.property_fields_json AS property_fields_json,
                   coalesce(m.active,false) AS active
            ORDER BY c.name
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )
```

关系映射读取逻辑同样从 Neo4j 本体图中取 `Domain / Range / RelationMapping`：

```python
def relation_mappings(version_id: str) -> list[dict]:
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
            WHERE coalesce(r.deleted,false)=false
            OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
            OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
            OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(m:RelationMapping)
            RETURN r.rule_id AS rule_id, r.name AS relation_name, d.name AS domain, g.name AS range,
                   m.source_table AS source_table,
                   m.source_alias AS source_alias,
                   m.join_clause AS join_clause,
                   m.where_clause AS where_clause,
                   m.from_field AS from_field,
                   m.to_field AS to_field,
                   m.property_fields_json AS property_fields_json,
                   coalesce(m.active,false) AS active
            ORDER BY r.rule_id
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )
```

这段代码说明了本体版本化的关键点：前端选择 `DMO-V1 / DMO-V2` 时，后端不是切换一套 Python 文件，而是按 `version_id` 读取那一版本体类、关系和映射规则。

### 8.7 关键代码：映射规则如何变成数据库查询

映射规则的作用不是把 MySQL 表原样搬进 Neo4j，而是告诉系统：

- 这个本体类从哪张业务表来。
- 哪个字段作为图节点 ID。
- 哪个字段作为节点名称。
- 哪些字段作为业务属性。
- 这个本体关系从哪张表取 source / target。

类映射 SQL 预览代码：

```python
def preview_class_sql(row: dict) -> str:
    fields = [row.get("id_field") or "", row.get("label_field") or ""]
    for field in (row.get("property_fields_json") or "").split(","):
        if field.strip():
            fields.append(field.strip())
    sql = f"SELECT {', '.join(fields)} FROM {row.get('source_table')} {row.get('source_alias') or 's'}"
    if row.get("join_clause"):
        sql += f" {row['join_clause']}"
    if row.get("where_clause"):
        sql += f" WHERE {row['where_clause']}"
    return sql
```

关系映射 SQL 预览代码：

```python
def preview_relation_sql(row: dict) -> str:
    fields = [f"{row.get('from_field')} AS source_id", f"{row.get('to_field')} AS target_id"]
    for field in (row.get("property_fields_json") or "").split(","):
        if field.strip():
            fields.append(field.strip())
    sql = f"SELECT {', '.join(fields)} FROM {row.get('source_table')} {row.get('source_alias') or 's'}"
    if row.get("join_clause"):
        sql += f" {row['join_clause']}"
    if row.get("where_clause"):
        sql += f" WHERE {row['where_clause']}"
    return sql
```

因此，映射规则不是黑盒表名，而是字段级规则。老师可以看到一条关系到底由哪个 `source_table`、哪个 `from_field`、哪个 `to_field` 生成。

### 8.8 关键代码：当前工程版实例图生成器

当前系统的“生成实例图”入口在 `web-platform/backend/app/services/sync_service.py`：

```python
def generate_next_panel_instance(confirm: bool = False) -> dict:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改图谱，需要确认后执行。"}

    def _operation() -> dict:
        _ensure_generation_schema()
        source = _pick_next_source()

        business = _insert_business_rows_from_source(source)
        try:
            graph_result = _import_business_graph_to_neo4j()
        except Exception:
            _cleanup_business_rows(business)
            raise
```

这段代码体现完整流程：

```text
ame.holeschedule 来源数据
  -> 写入 data_integration_demo 中心端业务表
  -> 调用 _import_business_graph_to_neo4j()
  -> Neo4j 生成 Product / Task / TaskDomain / HoleFeature / Equipment / Attachment 等实例图
```

当前工程版为了保证汇报演示稳定，核心主链路仍保留显式加载器。下面是 `Task -> Product` 的入图片段：

```python
for row in mysql_rows("SELECT taskID, taskCode, progress, status, updated_at, target_id FROM task WHERE taskType='Task'"):
    run_cypher(
        """
        MERGE (t:DemoEntity:Task {node_id:$node_id})
        SET t.label=$label,
            t.progress=$progress,
            t.status=$status,
            t.updated_at=coalesce(toString($updated_at), toString(datetime())),
            t.ontology_version_id='DMO-V1'
        WITH t
        MATCH (p:DemoEntity:Product {node_id:$product_id})
        MERGE (t)-[:operatesOn {ontology_version_id:'DMO-V1'}]->(p)
        """,
        node_id=row["taskID"],
        label=row["taskCode"] or row["taskID"],
        progress=row["progress"],
        status=row["status"],
        updated_at=row["updated_at"],
        product_id=row["target_id"],
    )
```

`TaskDomain` 的入图会同时生成任务归属、工艺需求和设备分配关系：

```python
for row in mysql_rows("SELECT domain_id, domain_name, domain_code, task_id, process_id, equipment_id, hole_count FROM task_domain"):
    run_cypher(
        """
        MERGE (d:DemoEntity:TaskDomain {node_id:$node_id})
        SET d.label=$label,
            d.domain_code=$domain_code,
            d.hole_count=$hole_count,
            d.ontology_version_id='DMO-V1'
        WITH d
        MATCH (t:DemoEntity:Task {node_id:$task_id})
        MATCH (p:DemoEntity:Process {node_id:$process_id})
        MERGE (d)-[:belongsTo {ontology_version_id:'DMO-V1'}]->(t)
        MERGE (d)-[:requiresProcess {ontology_version_id:'DMO-V1'}]->(p)
        WITH d
        OPTIONAL MATCH (e:DemoEntity:Equipment {node_id:$equipment_id})
        FOREACH (_ IN CASE WHEN e IS NULL THEN [] ELSE [1] END |
          MERGE (d)-[:allocatedTo {ontology_version_id:'DMO-V1'}]->(e)
        )
        """,
        node_id=row["domain_id"],
        label=row["domain_name"],
        domain_code=row["domain_code"],
        hole_count=row["hole_count"],
        task_id=row["task_id"],
        process_id=row["process_id"],
        equipment_id=row["equipment_id"],
    )
```

孔特征与任务域的关系也是有向的：

```python
for row in mysql_rows("SELECT hole_id, domain_id, diameter_mm, x, y, z FROM hole"):
    run_cypher(
        """
        MERGE (h:DemoEntity:HoleFeature {node_id:$node_id})
        SET h.label=$label,
            h.hole_id=$hole_id,
            h.diameter_mm=$diameter_mm,
            h.x=$x,
            h.y=$y,
            h.z=$z,
            h.ontology_version_id='DMO-V1'
        WITH h
        MATCH (d:DemoEntity:TaskDomain {node_id:$domain_id})
        MERGE (d)-[:contains {ontology_version_id:'DMO-V1'}]->(h)
        """,
        node_id=f"{row['domain_id']}:{row['hole_id']}",
        label=f"Hole {row['hole_id']}",
        domain_id=row["domain_id"],
    )
```

这一版代码的分离程度可以概括为：

| 内容 | 当前做法 | 是否已经从代码分离 |
| --- | --- | --- |
| 本体类、关系、Domain/Range | 存 Neo4j 本体图 | 是 |
| 本体版本 | `OntologyVersion.version_id` | 是 |
| 类映射、关系映射 | 存 Neo4j 映射图 | 是 |
| 映射规则展示和校验 | 读取 Neo4j 映射图 | 是 |
| 汇报主链路实例入图执行 | `_import_business_graph_to_neo4j()` 显式加载 | 部分分离 |

也就是说，当前 demo 已经实现了“本体结构、映射配置、实例数据”的分层管理；为了现场稳定，实例入图主链路仍有工程化显式加载器。后续如果要做到完全本体驱动，只需要把 `_import_business_graph_to_neo4j()` 替换成通用 Mapping Executor：

```text
读取 active ClassMapping
  -> 按 id_field / label_field / property_fields_json 生成节点

读取 active RelationMapping
  -> 按 from_field / to_field 找 source / target
  -> 按 OntologyRelation.name 动态创建关系
```

这时新增本体类或关系，只需要新增映射规则，不需要改 Python 入图代码。

### 8.9 关键代码：MinIO 对象语义与存储位置解耦

对象资源不是通过 bucket 名称决定语义，而是通过 `file_usage` 决定本体细分类：

```python
def _merge_object_resource(row: dict) -> None:
    labels = {
        "geometry_model": "DigitalModel",
        "process_document": "ProcessDocument",
        "quality_image": "Image",
        "ontology_file": "OntologyFile",
    }
    label = labels.get(row["file_usage"], "Attachment")
    run_cypher(
        f"""
        MERGE (o:DemoEntity:ObjectResource:Attachment:{label} {{node_id:$node_id}})
        SET o.label=$label,
            o.file_usage=$file_usage,
            o.bucket=$bucket,
            o.object_key=$object_key,
            o.content_type=$content_type,
            o.size_bytes=$size_bytes,
            o.storage_url=$storage_url,
            o.ontology_version_id='DMO-V1'
        """,
        node_id=row["file_object_id"],
        label=row["object_key"],
        file_usage=row["file_usage"],
        bucket=row["bucket"],
        object_key=row["object_key"],
        content_type=row["content_type"],
        size_bytes=row["size_bytes"],
        storage_url=row["storage_url"],
    )
```

随后统一用 `hasAttachment` 建立业务对象到文件对象的关系：

```python
object_rows = mysql_rows(
    """
    SELECT b.business_object_id, b.business_object_kind, b.file_usage, b.file_object_id, o.*
    FROM object_bindings b
    JOIN minio_objects o ON o.object_id=b.file_object_id
    """
)
for row in object_rows:
    _merge_object_resource(row)
    run_cypher(
        """
        MATCH (owner:DemoEntity {node_id:$owner_id})
        MATCH (obj:DemoEntity:Attachment {node_id:$object_id})
        MERGE (owner)-[:hasAttachment {ontology_version_id:'DMO-V1'}]->(obj)
        """,
        owner_id=row["business_object_id"],
        object_id=row["file_object_id"],
    )
```

因此：

- `bucket` 只表达“文件存在哪里”。
- `file_usage` 表达“文件在业务上是什么用途”。
- `Attachment:DigitalModel`、`Attachment:ProcessDocument`、`Attachment:Image` 表达本体细分类。
- 图谱查询时可以统一查 `hasAttachment`，也可以按细分类筛选数模、文档或图片。

## 9. 文件资源与 MinIO 机制

系统不解析 MinIO 文件内容，也不把文件内容塞进 MySQL 或 Neo4j。

当前机制是：

```text
MinIO 保存真实文件
MySQL minio_objects 保存文件对象指针
MySQL object_bindings 保存业务对象与文件对象的绑定
Neo4j 生成 Attachment 节点和 hasAttachment 关系
前端按图谱关系查看文件指针或预览图片
```

示例：

```text
Product 10123LE
  -[:hasAttachment]->
DigitalModel OBJ-GEOM-001
  bucket = aero-geometry
  object_key = qianyuan203.stp
```

```text
TaskDomain DOMAIN-007
  -[:hasAttachment]->
ProcessDocument OBJ-PROCESS-DOC-MACHINING
  bucket = aero-docs
  object_key = process/加工数据文件.xml
```

```text
HoleFeature DOMAIN-007:9844
  -[:hasAttachment]->
Image OBJ-IMG-001
  bucket = aero-images
  object_key = quality/defect-sample.png
```

## 10. MySQL 到 Neo4j 同步机制

系统提供两个按钮：

### 10.1 同步一次 MySQL 事件

这是通用同步器。

它不主动修改业务数据，只读取 `sync_outbox` 中已有事件，然后同步到 Neo4j。

```text
MySQL 业务表变化
  -> sync_outbox 记录事件
  -> 点击“同步一次 MySQL 事件”
  -> 读取待同步事件
  -> 更新 Neo4j 节点属性
```

如果 `sync_outbox` 没有待同步事件，会同步 0 条。

### 10.2 演示任务/设备状态同步

这是现场演示按钮。

它会先主动制造一组 MySQL 变化：

- 更新一个任务的进度。
- 更新一台设备的状态。
- 写入或触发 `sync_outbox`。
- 再调用同步逻辑写入 Neo4j。

适合现场演示：

```text
MySQL task.progress 改变
MySQL equipment.status 改变
Neo4j Task / Equipment 节点属性同步变化
```

## 11. 装配数据展示机制

装配数据展示模块用于展示中心端已经接收和管理的采集数据。

当前包括：

- 数据采集覆盖清单。
- 基座坐标系与目标位置波动。
- 关节坐标波动。
- 主轴信息波动。
- 压脚信息波动。
- 加工工艺参数。
- 分层工艺参数。
- 刀具信息。
- 工装信息。
- 孔特征信息。

重要逻辑：

- 进入页面只读取已有 MySQL 数据。
- 点击“刷新数据”才会追加新的过程采样数据。
- 刷新接口会向 `equipment_process_samples` 增加新的时间序列采样。

当前数据分流是硬编码版本：

```text
生成器输出 JSON-like record
record.data_form = timeseries
record.target_store = MySQL
record.target_table = equipment_process_samples
后端路由器校验 target_table 是否允许
写入 MySQL
```

这是一版工程演示，不是完整的本体驱动分流。

## 12. 前后端接口

### 12.1 数据资源管理

| 接口 | 作用 |
| --- | --- |
| `GET /api/resources/summary` | 数据源状态、文件资源、节点关系统计 |
| `GET /api/resources/sync-events` | 同步事件记录 |
| `GET /api/graph/generation-candidates` | 待生成来源数据 |
| `POST /api/graph/generate-instance` | 生成下一组实例图 |
| `POST /api/sync/mysql-once` | 同步一次 MySQL outbox 事件 |
| `POST /api/sync/task-equipment-demo` | 演示任务进度和设备状态同步 |

### 12.2 本体与图谱建模

| 接口 | 作用 |
| --- | --- |
| `GET /api/ontology/versions` | 本体版本列表 |
| `GET /api/ontology/classes` | 本体类 |
| `GET /api/ontology/relations` | 本体关系 |
| `GET /api/ontology/validation` | 入图校验 |
| `GET /api/mappings/classes` | 类映射规则 |
| `GET /api/mappings/relations` | 关系映射规则 |

### 12.3 图谱查询与追溯

| 接口 | 作用 |
| --- | --- |
| `GET /api/graph/options` | 查询对象下拉列表 |
| `GET /api/graph/labels` | 图谱类筛选 |
| `GET /api/graph/relations` | 图谱关系筛选 |
| `POST /api/graph/query` | 局部子图查询 |
| `GET /api/graph/node/{node_id}` | 节点详情 |
| `GET /api/trace/tasks` | 可追溯任务列表 |
| `GET /api/trace/task/{task_id}` | 任务域追溯详情 |

### 12.4 装配数据展示

| 接口 | 作用 |
| --- | --- |
| `GET /api/assembly/dashboard` | 读取装配数据展示页面数据 |
| `POST /api/assembly/refresh-samples` | 追加过程采样数据并刷新页面 |

## 13. 演示流程建议

### 13.1 展示数据资源

1. 打开“数据资源管理”。
2. 说明 MySQL、Neo4j、MinIO 的分工。
3. 展示 `ame.holeschedule 来源数据与中心端语义对象映射` 表。
4. 说明 `fixtureID / SortieCode / TaskId / HoleID` 如何映射为 `Product / Task / TaskDomain / HoleFeature`。

### 13.2 自动生成实例图

1. 点击“生成实例图”。
2. 弹窗确认。
3. 观察步骤表：
   - 读取批次数据。
   - 写入 MySQL 中心端业务表。
   - 按本体语义入图。
   - 生成 Neo4j 实例图。
4. 切换到“图谱查询与追溯分析”。
5. 查询刚生成的 Product 或 TaskDomain。
6. 展示任务、任务域、设备、孔、工艺参数、文件附件之间的关系。

### 13.3 展示本体与代码分离

1. 打开“本体与图谱建模”。
2. 展示本体结构图。
3. 说明类和关系保存在 Neo4j 本体图中。
4. 展示映射规则。
5. 说明代码只读取本体和映射，不写死业务关系。

### 13.4 展示同步机制

1. 点击“演示任务/设备状态同步”。
2. 说明系统先修改 MySQL 任务进度和设备状态。
3. 再通过 `sync_outbox` 同步到 Neo4j。
4. 在图谱查询中查看 Task / Equipment 节点属性。

### 13.5 展示装配数据

1. 打开“装配数据展示”。
2. 展示主轴、压脚、坐标等过程曲线。
3. 点击“刷新数据”。
4. 说明只有点击刷新按钮才追加新的过程采样。

## 14. 当前不足与后续扩展

当前 demo 已能支撑中心端数据管理、自动入图、图谱查询和追溯分析。但若要达到完整项目规格，还需要继续扩展：

| 待扩展能力 | 当前状态 | 后续建议 |
| --- | --- | --- |
| 异构设备接口 | 未真实接入 | 增加 OPC UA / MQTT / TCP / HTTP 适配服务 |
| 统一通信协议 | 未实现 | 建立设备数据接入标准模型 |
| 权限控制 | 展示型壳子 | 增加登录、角色、token、接口权限 |
| 部门数据分发 | 未实现 | 增加订阅规则、分发规则、部门视图 |
| 点云展示 | 只支持对象指针 | 增加点云预览或点云元数据管理 |
| 本体驱动数据分流 | 当前是硬编码分流 | 后续可增加 DataItemOntology / StoragePolicyOntology |
| 数据质量规则 | 未完整实现 | 增加校验规则、异常标记、数据质量评分 |

## 15. 一句话总结

当前系统的关键机制是：

> MySQL 保存中心端业务数据，MinIO 保存大对象文件，Neo4j 保存本体、映射和实例关系；后端生成器通过读取 Neo4j 中的本体和映射规则，把 MySQL 中的产品、任务、任务域、孔、设备、工艺参数和文件指针自动组织成可查询、可追溯的语义图谱，从而实现“本体与代码分离”的数据集成管控原型。

## 16. 关键代码逐段导读

本章面向不熟悉 Python、MySQL、Neo4j 的读者，用“这段代码在业务上做什么”的方式解释核心实现。

### 16.1 自动生成实例图的总入口

代码位置：

`web-platform/backend/app/services/sync_service.py`

关键函数：

`generate_next_panel_instance(confirm=True)`

这就是前端“生成实例图”按钮最终调用的后端入口。它做四件事：

1. 从 `ame.holeschedule` 选择下一条还没有生成过的来源数据。
2. 把来源数据转换成中心端 MySQL 业务表。
3. 把 MySQL 业务表转换成 Neo4j 语义实例图。
4. 把每一步结果返回给前端展示。

可以把它理解成：

```python
def generate_next_panel_instance(confirm=False):
    # 防误操作：没有 confirm=true 就不真正写数据库。
    if confirm is not True:
        return "需要确认后执行"

    # 1. 从 ame.holeschedule 选下一条来源。
    source = _pick_next_source()

    # 2. 写入中心端 MySQL 业务表。
    business = _insert_business_rows_from_source(source)

    # 3. 根据 MySQL 当前业务数据重建 Neo4j 实例图。
    graph_result = _import_business_graph_to_neo4j()

    # 4. 返回产品、任务、任务域、孔、设备、节点数、关系数。
    return result
```

这里的关键不是“凭空造数据”，而是从 `ame.holeschedule` 读取真实来源，再生成中心端业务对象。

### 16.2 来源数据如何选择

关键函数：

`_holeschedule_sources(limit=100)`

这段 SQL 的作用是从 `ame.holeschedule` 中按 `fixtureID + SortieCode + TaskId` 聚合出一条“可生成的任务域来源”。

```sql
SELECT fixtureID,
       SortieCode,
       TaskId,
       COUNT(DISTINCT HoleID) AS hole_count,
       MIN(HoleID) AS first_hole_id,
       MAX(HoleID) AS last_hole_id
FROM ame.holeschedule
WHERE fixtureID IS NOT NULL
  AND SortieCode IS NOT NULL
  AND TaskId IS NOT NULL
  AND HoleID IS NOT NULL
GROUP BY fixtureID, SortieCode, TaskId
HAVING COUNT(DISTINCT HoleID) >= 3
```

业务解释：

| 来源字段 | 业务含义 | 转换后的语义对象 |
| --- | --- | --- |
| `SortieCode` | 产品批次或工件标识 | `Product` |
| `TaskId` | 来源任务编号 | `Task` / `TaskDomain` 的生成依据 |
| `HoleID` | 孔编号 | `HoleFeature` |
| `fixtureID` | 工装号 | `Product.fixture_id` |

前端每点击一次“生成实例图”，系统都会找下一条尚未生成的来源。判断依据是中心端 `task_domain` 表里是否已经存在对应 `domain_id`。

### 16.3 来源数据如何写入中心端 MySQL

关键函数：

`_insert_business_rows_from_source(source)`

这一步把 `ame` 源库转换成 `data_integration_demo` 中心端业务库。

写入结果包括：

| MySQL 表 | 写入内容 | 说明 |
| --- | --- | --- |
| `product` | 产品或批次 | 由 `SortieCode` 生成 |
| `task` | 整体任务 | 一个产品对应一个整体任务 |
| `task_domain` | 任务域 | 产品上被划分给设备的区域 |
| `hole` | 孔特征 | 当前演示取 3 个孔形成一个任务域 |
| `hole_measurement` | 孔测量结果 | 来自测量表，支撑质量追溯 |
| `hole_normal_correction` | 法向修正 | 来自法向修正表 |
| `process_parameters` | 工艺参数 | 孔径、压脚压力、转速、进给等 |
| `object_bindings` | 文件绑定 | 业务对象到 MinIO 文件对象的指针 |

伪代码如下：

```python
def _insert_business_rows_from_source(source):
    # 读取源库中的工艺材料信息。
    material_profile = read_from_ame_drillprocess(source.TaskId)

    # 写 product：产品批次对象。
    insert product(product_id, product_batch, fixture_id, material_profile)

    # 写 task：整体加工任务。
    insert task(taskID, target_id=product_id, progress, status)

    # 写 task_domain：任务域，也就是某个区域/孔组。
    insert task_domain(domain_id, task_id, process_id, equipment_id)

    # 写 process_parameters：该任务域使用的一组工艺参数。
    insert process_parameters(domain_id, diameter, pressure, speed, feed)

    # 写 hole：取来源中的 3 个孔作为当前任务域内的孔特征。
    insert hole(hole_id, domain_id, diameter, x, y, z)

    # 写 object_bindings：只保存业务对象和文件对象之间的绑定。
    insert object_bindings(product -> geometry model)
    insert object_bindings(task_domain -> process document)
    insert object_bindings(hole -> quality image)
```

这里没有把 Neo4j 关系写进 MySQL。MySQL 只保存中心端业务事实；语义关系在 Neo4j 中表达。

### 16.4 MySQL 业务数据如何变成 Neo4j 实例图

关键函数：

`_import_business_graph_to_neo4j()`

这一步把中心端 MySQL 当前数据投影成 Neo4j 图谱。

核心节点：

```cypher
MERGE (p:DemoEntity:Product {node_id:$product_id})
MERGE (t:DemoEntity:Task {node_id:$task_id})
MERGE (d:DemoEntity:TaskDomain {node_id:$domain_id})
MERGE (h:DemoEntity:HoleFeature {node_id:$hole_id})
MERGE (e:DemoEntity:Equipment {node_id:$equipment_id})
MERGE (pp:DemoEntity:ProcessPrameter {node_id:$param_id})
MERGE (o:DemoEntity:Attachment:ProcessDocument {node_id:$object_id})
```

核心关系：

```cypher
(Task)-[:operatesOn]->(Product)
(TaskDomain)-[:belongsTo]->(Task)
(TaskDomain)-[:allocatedTo]->(Equipment)
(TaskDomain)-[:requiresProcess]->(Process)
(TaskDomain)-[:contains]->(HoleFeature)
(TaskDomain)-[:hasProcessPram]->(ProcessPrameter)
(BusinessObject)-[:hasAttachment]->(Attachment)
```

业务解释：

| 图谱关系 | 老师能看到什么 |
| --- | --- |
| `Task -> Product` | 这个任务加工哪个产品 |
| `TaskDomain -> Task` | 这个任务域属于哪个任务 |
| `TaskDomain -> Equipment` | 这个任务域分配给哪台设备 |
| `TaskDomain -> Process` | 这个任务域需要什么工艺 |
| `TaskDomain -> HoleFeature` | 这个任务域包含哪些孔 |
| `TaskDomain -> ProcessPrameter` | 这个任务域对应哪些工艺参数 |
| `HoleFeature -> Image` | 这个孔关联哪张质量图片 |

### 16.5 本体与代码分离到底分离在哪里

容易误解的一点是：不是说系统里一行业务代码都没有，而是把“业务语义定义”和“程序执行逻辑”分开。

分层如下：

| 层 | 存放位置 | 负责什么 |
| --- | --- | --- |
| 本体层 | Neo4j | 定义有哪些类、关系、Domain、Range |
| 映射层 | Neo4j | 定义类/关系如何从 MySQL 字段生成 |
| 数据层 | MySQL / MinIO | 保存业务数据和文件对象 |
| 执行层 | Python | 读取本体、映射和数据，执行生成动作 |

传统硬编码方式类似：

```python
if relation == "allocatedTo":
    # 程序员在代码里写死 TaskDomain 如何找到 Equipment。
    create_edge(task_domain, equipment)
```

当前系统的目标方式是：

```text
Neo4j 本体图中保存：
TaskDomain - allocatedTo -> Equipment

Neo4j 映射图中保存：
source_table = task_domain
from_field = domain_id
to_field = equipment_id

Python 只负责：
读取规则 -> 查询字段 -> 生成边
```

因此，老师问“本体有什么作用”时，可以这样回答：

> 本体不是只画一个展示图。它规定了中心端有哪些业务对象、对象之间允许形成什么关系；映射规则规定数据库字段如何落到这些对象和关系上。代码执行的是通用的数据读取和入图动作，语义由本体和映射决定。

### 16.6 为什么文件资源不用 bucket 表达语义

文件资源采用 `Attachment` 父类：

```text
Attachment
  ├─ DigitalModel
  ├─ ProcessDocument
  ├─ Image
  └─ OntologyFile
```

系统判断文件语义看的是 `file_usage`，不是看 bucket 名称。

例如：

| 字段 | 作用 |
| --- | --- |
| `bucket = aero-docs` | 说明文件存在哪里 |
| `object_key = process/加工数据文件.xml` | 说明文件路径 |
| `file_usage = process_document` | 说明它是工艺文档 |
| `Attachment:ProcessDocument` | Neo4j 中的业务语义类型 |

这样做的好处是：

- 文件从 `aero-docs` 迁移到其他 bucket 时，业务语义不变。
- 同一个 bucket 里也可以存不同用途的文件。
- 图谱查询时可以按 `ProcessDocument`、`Image`、`DigitalModel` 查，而不是按存储路径猜。

### 16.7 MySQL 到 Neo4j 同步怎么讲

同步分两类按钮：

| 按钮 | 做什么 | 适合演示什么 |
| --- | --- | --- |
| 同步一次 MySQL 事件 | 读取已经存在的 `sync_outbox`，同步到 Neo4j | 说明 outbox 同步机制 |
| 演示任务/设备状态同步 | 先制造任务进度和设备状态变化，再写 outbox，再同步 | 现场看进度和设备状态变化 |

同步逻辑的核心是：

```python
for event in sync_outbox:
    if event.entity_type == "Equipment":
        update Neo4j Equipment.status
    if event.entity_type == "Task":
        update Neo4j Task.progress and Task.status
```

它不是重新生成整张图，而是只更新任务进度、设备状态这类会变的属性。

### 16.8 明天汇报时的推荐表述

可以按这段话讲：

> 这个系统的核心是中心端数据管理。MySQL 保存结构化业务数据，MinIO 保存图片、工艺文档、数模等大对象，Neo4j 保存本体、映射规则和实例关系。点击“生成实例图”后，系统从源库 holeschedule 抽取下一条加工来源，转换成产品、任务、任务域、孔、工艺参数和文件指针，再按本体定义生成 Neo4j 语义图谱。这样查询一个任务域时，可以同时追溯到它属于哪个任务、加工哪个产品、分配哪台设备、包含哪些孔、使用什么工艺参数以及关联哪些文件资源。

如果老师追问“代码和本体分离了吗”，可以回答：

> 已经把本体类、关系、Domain/Range 和映射规则从代码中抽到 Neo4j 中进行版本化管理。代码不负责定义业务语义，而负责读取规则、执行数据转换和入图。当前为了演示稳定，核心入图链路保留了显式加载器；后续可进一步替换为完全通用的 Mapping Executor。
