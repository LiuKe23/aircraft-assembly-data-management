# 活动翼面装配数据管理平台技术文档

## 1. 当前目标

平台面向飞机装配工艺规划的数据集成。当前阶段不接真实设备协议，不建设采集前端，由本地模拟采集器生成确定的 JSON-LD 事件文档和附件，通过 FastAPI 写入三库：

```text
模拟采集器
  -> FastAPI JSON-LD 事件采集接口
  -> MySQL 业务事实与跨库索引
  -> MinIO 文件内容
  -> sync_outbox 增量事件
  -> Neo4j 活动本体版本实例投影
```

MySQL 和 MinIO 保存可追溯事实，Neo4j 按本体组织可重建的语义视图。平台不从 Neo4j 反向覆盖 MySQL。

## 2. 系统组成

| 组件 | 地址 | 职责 |
| --- | --- | --- |
| Vue 3 + Vite | `http://127.0.0.1:5173` | 资源、映射、本体版本、图查询与追溯 |
| FastAPI | `http://127.0.0.1:8010` | 数据校验、路由、事务、同步和查询 API |
| MySQL | `localhost:3306` | 结构化业务事实、批次、文件指针、Outbox |
| MinIO | `localhost:9000` | 数模、工艺文档、质量图片等文件内容 |
| Neo4j 4.4 | `bolt://localhost:7693` | 本体、映射和按版本隔离的实例图 |

Docker 数据目录统一位于 `D:\huifu\ 根目录\aircraft-assembly-docker-data`。旧 Streamlit Demo 不属于本 Web 平台，不参与当前启动和数据链路。

## 3. 数据契约与路由

正式模拟采集器使用 JSON-LD 事件文档；旧 `/api/ingest/batches` 仍兼容普通 JSON：

- 无附件时，事件文档使用 `application/ld+json`；普通 JSON 兼容入口使用 `application/json`。
- 事件文档有附件时使用 `multipart/form-data`：`document` 字段放 JSON-LD 文本，文件字段名与事件的 `fileField` 相同，文件以二进制传输。
- 事件上下文由 `GET /api/ingest/events/context` 提供。服务端只接受本地 DMO-V4 上下文和已登记事件类型，用 PyLD 展开语义标识，再转换为内部 Pydantic 模型和现有写入路由。

事件文档根节点的 `@id` 标识整次提交，`@graph` 中每个节点是一条事实或变化事件，具有自己的 `@id`、事件 `@type`、时间、来源、对象关系和直接属性。根 `@id` 不是业务批次号。旧 JSON-LD 批次清单和对应解析器已移除；普通 JSON 批次入口仍保留。新增本体类不会自动获得 MySQL 写入能力，仍须登记事件类型、字段校验和写入映射。

基础装配采集类别及其 MySQL 落点：

| record_type | MySQL 事实 | Outbox 实体 |
| --- | --- | --- |
| `task_status` | `task`、`product`、`task_domain` | `Task` |
| `equipment_status` | `equipment` | `Equipment` |
| `hole_quality` | `hole`、`hole_measurement` | `HoleFeature` |
| `equipment_process_sample` | `equipment_process_samples` | `ProcessSampleSummary` |

DMO-V4 还接收十类规划记录：`assembly_object`、`assembly_object_relation`、`process_operation`、`operation_target`、`operation_dependency`、`operation_resource`、`process_parameter_set`、`resource_capability`、`resource_status_snapshot` 和 `extracted_fact`。它们由 `ingest_service.py::_write_planning_record()` 写入版本化规划表；未审核的 `extracted_fact` 只存 MySQL，确认后才生成图投影事件。

附件路由：

1. 文件先上传到 MinIO 的 `.staging/{batch_id}/`。
2. MySQL 事务写入 `minio_objects` 和 `object_bindings`。
3. 提交成功后将对象复制到正式 `bucket/object_key` 并删除暂存对象。
4. 为附件归属生成 `AttachmentBinding` Outbox 事件。
5. MySQL 失败时补偿删除 MinIO 暂存和已创建的正式对象。

`record_id` 是结构化记录幂等键，`event_key` 是 Outbox 幂等键，`(bucket, object_key)` 是 MinIO 位置唯一键。

## 4. MySQL 业务模型

正式采集链路的迁移由 `schema_migrations` 管理，应用启动时按 001 到 009 顺序执行；采集、同步和全量投影过程不建表、删列或改表。`v009_assembly_read_model.py` 负责装配数据展示页所需的目录表、过程扩展字段、分层参数、刀具和工装结构。

`assembly_data_service.py` 现在是只读展示服务，不再创建表、增加字段、播种演示数据或直接插入过程采样。正式写入仍只有模拟器调用 `/api/ingest/batches`。

主要表：

| 分类 | 表 |
| --- | --- |
| 批次与幂等 | `ingest_batches`、`ingest_records` |
| 产品任务 | `product`、`task`、`task_domain` |
| 工艺 | `process`、`process_parameters` |
| 设备与过程 | `equipment`、`equipment_process_samples` |
| 孔与质量 | `hole`、`hole_measurement`、`hole_normal_correction` |
| 文件索引 | `minio_objects`、`object_bindings` |
| 增量同步 | `sync_outbox` |

V10 `planning_integration` 在不覆盖旧业务行的前提下增加：`assembly_objects`、`assembly_object_relations`、`process_operations`、`operation_targets`、`operation_dependencies`、`operation_resource_bindings`、`source_identities`、`engineering_assets`、`engineering_asset_versions`、`asset_version_applicability`、`process_parameter_sets`、`operation_parameter_bindings`、`resource_capabilities`、`resource_status_snapshots`、`extracted_facts`、`planning_snapshots` 和 `planning_snapshot_items`。

`008_process_master` 建立工艺主表：

```text
process_id       主键
process_code     唯一业务编码
process_name     工艺名称
description      工艺说明
status           状态
source           来源
created_at       创建时间
updated_at       更新时间
```

`task_domain.process_id` 和 `process_parameters.process_id` 外键指向 `process.process_id`。模拟链路默认使用 `PROC-DRILL`。

## 5. 本体版本与映射

### 5.1 版本状态

本体版本状态为：

```text
REVISING -> INACTIVE -> ACTIVE
```

- Neo4j 中必须恰好存在一个 `ACTIVE` 版本。
- API 显式传入 `version_id` 时操作该版本；未传入时统一解析当前活动版本。
- `ONTOLOGY_VERSION_ID` 只用于首次初始化，不再决定运行时查询和同步目标。
- 发布新版本只复制本体和映射，不自动启用。
- 启用版本必须携带 `confirm=true`。

### 5.2 DMO-V3

DMO-V3 基于 DMO-V1 发布，主要修正：

- `HoleFeature` 只读取当前 `hole` 表真实字段。
- `Process` 映射到版本化迁移建立的 `process` 主表。
- `ProcessPrameter` 更正为 `ProcessParameter`。
- `hasProcessPram` 更正为 `hasProcessParameter`。
- 文件关系映射联接业务主体表，只生成两端都存在的语义关系；历史附件节点仍保留为文件资源。

发布工具：

```powershell
python web-platform\tools\release_dmo_v3.py --confirm
```

该工具可重复运行，不会自动激活版本。

### 5.3 DMO-V4 面向工艺规划的扩展

V4 从 V3 发布，新增装配对象、零件、装配体、连接特征、工艺操作、工程资料版本、参数集、已确认事实、资源状态快照和规划快照语义类，并配置多对象操作、工序依赖、资源需求、文件适用对象、来源事实和快照使用版本/资源状态的关系。V3 节点和映射不被修改。

采集契约保留 `schema_version="1.0"` 的既有批次兼容性；V2 增加规划数据来源身份和不可变资产版本字段；V3 用 DMO-V4 JSON-LD 上下文表达语义。V2/V3 每条记录必须携带来源系统、来源记录、来源版本和可选位置；附件增加资产 ID、不可变版本 ID/版本号、适用对象和来源。未知字段、类型和属性 IRI 均在写库前拒绝。

文件仍通过 multipart 的真实二进制上传。对象先暂存到 MinIO，业务事实、文件指针、工程资产版本、适用对象、来源身份和 Outbox 在一个 MySQL 事务提交；失败时执行 MinIO 补偿。相同资产版本 ID/版本号及相同 SHA-256 可复用，内容不同则冲突。参数集同样按业务编号+版本号和内容哈希执行不可变检查。

`extracted_facts` 的 `PENDING` 数据只保存在 MySQL。审核事务把状态更新为 `CONFIRMED` 并写 Outbox；拒绝时保存拒绝原因但不投影。V4 映射只选择 `CONFIRMED` 事实，所以候选内容不会提前污染正式图谱。

规划工作台的资源刷新目前使用确定性的模拟适配器。成功/失败尝试都写成带 `observed_at`、`expires_at`、`fetch_status` 的历史快照；失败不会覆盖当前成功状态。以后接真实设备状态源时，可替换该适配器边界，不改变 API 和存储契约。

规划快照只冻结工艺人员选择的依据，不生成或优化方案。事务校验对象范围内候选事实已审核、文件版本适用、操作必需参数齐全、所需资源快照成功且未过期；写入 DMO-V4 版本、映射指纹及每个数据项的 JSON 副本。快照不提供更新接口，修订需创建新快照。

准备并检查 V4：

```powershell
python web-platform\tools\release_dmo_v4.py --confirm
```

在 `activation_readiness.ok` 为 `true` 后显式激活：

```powershell
python web-platform\tools\release_dmo_v4.py --confirm --activate
```

主要 API：`GET /api/planning/objects`、`GET /api/planning/objects/{object_id}/context`、`GET /api/planning/facts`、`POST /api/planning/facts/{fact_id}/review`、`POST /api/planning/resources/{equipment_id}/refresh`、`GET /api/planning/resources/{equipment_id}/status`、`POST /api/planning/snapshots`、`GET /api/planning/snapshots/{snapshot_id}` 和 `GET /api/planning/provenance/{entity_kind}/{entity_id}`。

### 5.4 映射驱动投影

类映射配置：

- `source_table`、`source_alias`
- `id_field`、`label_field`
- `join_clause`、`where_clause`
- `property_fields_json`
- `event_entity_types`、`event_filter_field`

关系映射配置：

- 本体 `domain`、`range` 和关系名
- `source_table`、`join_clause`、`where_clause`
- `from_field`、`to_field`
- 关系属性字段和增量事件字段

未配置 `event_entity_types` 的映射只参加全量投影。配置事件类型后，Outbox 执行器按 `entity_id` 查询受影响行，无需为每个新增本体类增加 Python 分支。

## 6. 稳定全量投影

全量投影入口：

```http
POST /api/graph/regenerate
Content-Type: application/json

{
  "confirm": true,
  "version_id": "DMO-V3"
}
```

执行分为两个阶段。

### 6.1 MySQL 预检

在 `REPEATABLE READ` 只读一致性快照中：

1. 检查每个活动本体类和关系是否有活动映射。
2. 生成并执行全部映射 SQL。
3. 验证节点标识、冲突属性和关系端点。
4. 对相同文件指针产生的相同节点或关系去重。
5. 计算映射指纹、预计节点数和关系数。

任一映射失败时返回：

```json
{
  "executed": false,
  "phase": "preflight",
  "previous_graph_preserved": true,
  "errors": []
}
```

### 6.2 Neo4j 原子提交

预检通过后在一个 Neo4j 写事务内：

1. 只删除目标 `ontology_version_id` 的 `DemoEntity`。
2. 按类映射写入节点和属性。
3. 按关系映射写入关系和属性。
4. 将 `GraphProjectionRun` 标记为 `SUCCEEDED`。
5. 提交事务。

任何写入失败都会回滚整个事务。DMO-V1、DMO-V3 等不同版本的实例节点通过 `(node_id, ontology_version_id)` 唯一约束隔离。

`GraphProjectionRun` 保存运行 ID、版本、映射指纹、状态、节点数、关系数、失败阶段和时间。映射修改后指纹变化，旧投影不能用于版本激活。

## 7. Outbox 增量同步

`POST /api/sync/mysql-once` 使用以下状态机：

```text
PENDING / FAILED
  -> PROCESSING（租约）
  -> SYNCED
  -> FAILED（指数退避）
  -> DEAD（达到最大重试次数）
```

同步器在领取事件前解析唯一活动本体版本，并加载该版本映射。Neo4j 使用 `OutboxEvent.event_id` 防止重复应用；节点和关系记录 `last_outbox_event_id`，旧事件不能覆盖较新状态。

版本激活前要求 `PENDING`、`PROCESSING`、`FAILED`、`DEAD` 全部为 0，避免切换时产生目标版本歧义。

## 8. 一致性检查

`GET /api/resources/consistency-check` 逐项检查：

- MySQL Outbox 各状态数量。
- `object_bindings` 是否存在无 `minio_objects` 指针。
- `(bucket, object_key)` 是否重复。
- MinIO 正式对象是否存在、大小是否一致。
- 是否残留 `.staging/` 对象。
- MySQL 已接收实体是否存在于活动本体版本。
- 已同步事件是否存在 Neo4j `OutboxEvent` 标记。
- 按当前全部类映射逐项比较预期和实际节点 ID。
- 按当前全部关系映射逐项比较 `(source_id, relation, target_id)` 三元组，并报告缺失或多余关系。

只有待处理、失败和跨库缺失项全部为 0 时，`ok=true`。

## 9. 主要 API

| API | 作用 |
| --- | --- |
| `POST /api/ingest/events` | 接收 JSON-LD 事件文档，可附带 multipart 文件 |
| `GET /api/ingest/events/context` | 获取事件文档允许使用的本地上下文 |
| `POST /api/ingest/batches` | 接收 manifest 和附件 |
| `GET /api/ingest/batches` | 查看最近采集批次 |
| `GET /api/ontology/active-version` | 获取唯一活动版本 |
| `GET /api/mappings/preflight` | 聚合验证全部映射 |
| `POST /api/graph/regenerate` | 原子重建目标版本实例图 |
| `GET /api/graph/projection-status` | 查看最近投影运行 |
| `POST /api/sync/mysql-once` | 增量消费 Outbox |
| `GET /api/resources/consistency-check` | 三库逐项一致性检查 |
| `GET /api/trace/products` | 列出活动本体中的产品/零件 |
| `GET /api/trace/product/{product_id}` | 查询一个产品的完整装配对象 |

旧 `/api/graph/generation-candidates` 和 `/api/graph/generate-instance` 已退出主项目，不再依赖外部 `ame` 数据库。

## 10. 启动和验证

```powershell
docker start aircraft-mysql-local aircraft-neo4j-local aircraft-minio-local

Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m app.db.migrations
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010

Set-Location "D:\huifu\ 根目录\New project 3\web-platform\frontend"
npm run dev
```

提交模拟批次：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id INGEST-DEMO-001 `
  --records 3 `
  --with-files `
  --sync-after-submit `
  --verify
```

验证命令：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
pytest -m "not integration"
$env:RUN_PIPELINE_INTEGRATION="1"
pytest -m integration

Set-Location "D:\huifu\ 根目录\New project 3\web-platform\frontend"
npm run build
```

验收标准：映射预检通过，投影运行状态为 `SUCCEEDED`，活动版本为 DMO-V3，Outbox 非健康状态和 MinIO/Neo4j 缺失项全部为 0。
