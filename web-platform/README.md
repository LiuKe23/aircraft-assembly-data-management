# 活动翼面装配中心端数据管理系统 Web 平台

这是独立于现有 Streamlit Demo 的前后端分离原型平台。

## 文档入口

- [本地启动与运维指南](docs/local-startup-guide.md)：首次安装、日常启动、Docker 三库、D 盘数据目录、模拟采集、停止和排错。
- [当前数据分类与路由方法](docs/data-classification-method.md)：结构化记录、附件语义、业务归属、三库路由和 Neo4j 投影。
- [系统技术文档](docs/technical-documentation.md)：总体架构、三库分工、本体映射、数据同步和前后端接口。
- [项目结构与数据资产清单](docs/project-structure-and-data-assets.md)：逐项说明目录、源码文件、MySQL 表、MinIO Bucket、Neo4j 图对象和 Docker 容器。
- [代码审查范围与已知问题](docs/code-review-notes.md)：本审查包的范围、验证边界及当前待修复项。

当前数据库运行方式为 Docker MySQL、Docker Neo4j 4.4 和 Docker MinIO，业务数据统一保存在 `D:\huifu\ 根目录\aircraft-assembly-docker-data`。完整启动流程以《本地启动与运维指南》为准。

## 快速启动

先打开 Docker Desktop，再执行：

```powershell
docker start aircraft-mysql-local aircraft-neo4j-local aircraft-minio-local
```

## 后端

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
Copy-Item .env.example .env
python -m pip install -r requirements.txt
python -m app.db.migrations
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

首次运行时修改 `.env` 中的 MySQL、Neo4j 和 MinIO 密码。应用启动也会检查并应用尚未执行的版本化迁移。

## 前端

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\frontend"
npm install
npm run dev
```

访问：

```text
http://127.0.0.1:5173/
```

## 数据链路

先检查本地服务：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
python web-platform\tools\check_stack.py --require-apps
```

提交带附件的模拟批次并同步 Neo4j：

```powershell
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id INGEST-DEMO-001 `
  --records 3 `
  --with-files `
  --sync-after-submit `
  --verify
```

发布并校验 DMO-V3（首次部署或重建本体库时执行）：

```powershell
python web-platform\tools\release_dmo_v3.py --confirm
```

DMO-V3 会先保持为修订/非活动版本。通过映射预检并完成全量投影后，才允许在本体版本管理页显式启用。

- `GET /api/ingest/batches`：查看最近批次。
- `GET /api/ingest/batches/{batch_id}`：查看批次记录。
- `GET /api/trace/products`：按活动本体列出可追溯产品。
- `GET /api/trace/product/{product_id}`：按产品/零件编号查询任务、任务域、孔、设备、工艺、参数、附件和最新采样。
- `GET /api/resources/consistency-check?batch_id=...`：逐项检查 MySQL 指针、MinIO 对象和 Neo4j 投影。
- `POST /api/ingest/batches/{batch_id}/recover`：确认后清理失败批次遗留对象。
- `POST /api/ingest/batches/{batch_id}/reproject`：确认后重新排队该批次的图投影事件。
- `GET /api/ontology/active-version`：查看后端统一使用的活动本体版本。
- `GET /api/mappings/preflight?version_id=DMO-V3`：执行全部类/关系映射预检。
- `POST /api/graph/regenerate`：携带 `{"confirm":true,"version_id":"DMO-V3"}` 原子重建目标版本实例图。
- `GET /api/graph/projection-status?version_id=DMO-V3`：查看最近一次投影运行记录。

Neo4j 增量投影由当前本体版本的类映射和关系映射驱动。映射编辑器中的 `增量事件类型` 用于显式匹配 `sync_outbox.entity_type`，`事件过滤字段` 用于按 `entity_id` 精确查询 MySQL 受影响行；未配置增量事件类型的旧映射只参与全量图生成。映射可在保存前执行只读预检，检查源表查询和增量过滤 SQL；保存时会再次预检。新增本体类时，只要来源事实已入 MySQL、同事务生成 Outbox 事件，并配置相应类/关系映射，就不需要为该类增加 Python 投影分支。关系投影会记录映射规则归属，并在 source 或 target 事件锚点可确定时清理已经失效的旧边。

## DMO-V4 工艺规划数据链路

V10 迁移新增装配对象层级、多对象操作、来源身份、不可变文件/参数版本、候选事实审核、资源能力/状态快照和规划依据快照表。DMO-V3 保留为回退版本；V4 先预检并原子重建，只有投影指纹新鲜且 Outbox 状态健康时才允许显式激活：

```powershell
python web-platform\tools\release_dmo_v4.py --confirm
```

检查输出中的 `activation_readiness.ok` 为 `true` 后，显式执行激活：

```powershell
python web-platform\tools\release_dmo_v4.py --confirm --activate
```

提交固定的 V2 工艺规划模拟数据（先完成 V4 激活）：

```powershell
$batchId = "INGEST-PLAN-" + (Get-Date -Format "yyyyMMdd-HHmmss")
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id $batchId `
  --planning `
  --sync-after-submit `
  --verify
```

V2 的候选事实先以 `PENDING` 保存于 MySQL，不创建图节点；人工确认后才生成 Outbox 并进入 DMO-V4。`/planning` 工作台可以浏览对象、操作、文件/参数版本和来源事实，刷新模拟资源状态，并创建不可覆盖的规划依据快照。快照会拒绝未审核事实、未包含的必需参数、缺少/过期的设备状态以及不适用的文件版本。

模拟器默认使用 JSON-LD 事件文档；规划数据也走同一入口，不需要切换旧 JSON-LD 批次格式。无附件时直接提交 JSON-LD，有附件时自动使用 multipart：

```powershell
$batchId = "INGEST-JSONLD-" + (Get-Date -Format "yyyyMMdd-HHmmss")
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id $batchId `
  --planning `
  --sync-after-submit `
  --verify
```

`GET /api/ingest/events/context` 返回新对象格式的 DMO-V4 本地上下文；旧事件模拟器自带上下文。旧 `POST /api/ingest/batches` 仍接收普通 JSON；旧 JSON-LD 批次清单已移除。

新增规划 API 见 Swagger `/docs`，前缀为 `/api/planning`；主要能力包括对象上下文、事实审核、设备状态刷新、快照创建/读取和来源追溯。

## 测试

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m pip install -r requirements-dev.txt
pytest -m "not integration"
```

普通单元测试已与真实 Docker 三库隔离。三库集成测试默认跳过；确认测试环境可写后设置 `RUN_PIPELINE_INTEGRATION=1` 再运行 `pytest -m integration`。

## 当前边界

- 独立 Web 平台复用现有 Python 数据管理能力，不修改现有 Streamlit Demo。
- MySQL 结构由 `schema_migrations` 记录的版本化迁移维护，Neo4j 索引和约束在服务启动及同步前检查。
- 本体、映射、资源、图谱查询、任务追溯等接口已接入真实后端服务。
- “同步一次 MySQL 事件”“重建本体实例图”和“启用本体版本”都是受保护写操作，未携带 `confirm=true` 时后端不会执行。
- 全量重建只删除并替换目标 `ontology_version_id` 的实例节点；预检或 Neo4j 事务失败时保留原图，其他本体版本不受影响。
- `ONTOLOGY_VERSION_ID` 只用于首次初始化；运行时查询、Outbox 和一致性检查统一读取 Neo4j 中唯一的 `ACTIVE` 版本。

## JSON-LD 对象输入

正式入口 `POST /api/ingest/events` 接收 JSON-LD 对象文档：根 `@id` 标记整份提交，`@graph` 中直接描述产品结构、工序、设备状态和文件版本，不再要求调用方包装成事件。只处理契约登记的类型，不自动接收任意本体类。

- 无附件：使用 `Content-Type: application/ld+json`。
- 有附件：使用 `multipart/form-data`；`document` 字段放 JSON-LD 文本，PDF、STEP 文件部分的字段名与文件版本节点中的 `fileField` 相同。文件以二进制传输，不做 Base64。
- 相同根 `@id` 与相同内容重试会返回原结果；相同根 `@id` 但内容不同会返回 HTTP 409。
- `GET /api/ingest/events/context` 返回该入口允许使用的本地上下文；`GET /api/ingest/submissions/status?submission_iri=...` 查询提交状态；一致性检查可用 `GET /api/resources/consistency-check?submission_iri=...`。
- MySQL 的 `ingest_records` 保留事件标识、类型、事件时间、来源、语义关系和规范化内容；MinIO 保存文件；Outbox 异步更新 Neo4j。Neo4j 不为每条事件新增 `OutboxEvent` 节点，只更新业务对象/关系及其最新事件时间，既支持重复投影，也阻止较早事件覆盖较新状态。已有历史 `OutboxEvent` 节点不删除。

命令行模拟器仍用该入口兼容的旧事件格式，示例：

```powershell
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id SIM-EVENT-DEMO-001 `
  --records 3 `
  --with-files `
  --sync-after-submit `
  --verify
```

旧 `POST /api/ingest/batches` 普通 JSON manifest 与相应查询和恢复接口继续保留为兼容方式。模拟器可用 `--legacy-batch-api` 选择该入口；旧 JSON-LD 批次清单不再接受。

完整上下文、节点字段和四类输入示例见 [飞机装配数据统一 JSON-LD 输入契约](docs/jsonld-event-ingest-contract.md)。

## 第二章验证实验

论文实验原始数据、工程文件和历史数据库快照保留在本地，不包含在本次源码审查包中。实验结果不能直接视为已确认的飞机装配工程事实。

只读规划查询补充 `GET /api/planning/operations/{operation_id}/context`、`GET /api/planning/resources/{equipment_id}/context`；文件版本接口支持 `version_code` 与 `object_id` 精确筛选。对象上下文增加 `descendants`，用于跨层级查询。既有参数和默认行为保留。

## 本地 LLM 候选本体功能

新增独立的候选生成、证据校验、RDF/OWL 与 SHACL 验证、人工审核 API。
复用已有本地 Qwen3 服务，不修改 DMO-V4，不向正式图或业务 Outbox 写入。
启动和完整演示见 [本地候选本体操作说明](docs/local-ontology-candidates.md)。
