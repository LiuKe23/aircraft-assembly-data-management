# 数据平台项目结构与数据资产完整清单

> 清点范围：`D:\huifu\ 根目录\New project 3\web-platform`
>
> 清点时间：2026-08-24
>
> 数据来源：当前仓库文件、正在运行的 Docker 容器、实时 MySQL/MinIO/Neo4j 查询。
>
> 安全说明：本文只记录配置项名称，不记录 `.env` 中的密码和访问密钥。

## 1. 一句话看懂项目

这个 Web 平台的正式数据链路是：

```text
simulate_ingest.py 模拟采集
  -> FastAPI 校验和分类路由
  -> MySQL 保存业务事实、文件指针和 sync_outbox
  -> MinIO 保存数模、图片、文档等文件内容
  -> Outbox 增量同步
  -> Neo4j 按活动本体 DMO-V4 组织语义投影
  -> Vue 页面查询资源、本体、映射、图谱和一致性
```

三库不是平级主库：

- MySQL 是业务事实主库。
- MinIO 是文件内容主库。
- Neo4j 是按本体组织的可重建语义投影库。

## 2. 顶层文件夹

```text
web-platform/
├─ backend/          FastAPI 后端、数据链路和测试
├─ frontend/         Vue 3 前端
├─ tools/            模拟采集、状态检查和迁移工具
├─ docs/             启动、架构、分类、迁移和面试文档
├─ db_snapshots/     v0.2 历史三库快照及恢复材料
├─ .codex/           Codex 工作流说明
├─ .gitignore        忽略依赖、缓存、日志和本地环境文件
└─ README.md         项目总入口和快速启动说明
```

### 2.1 哪些是正式运行代码

正式运行主干：

- `backend/app/api/`
- `backend/app/core/`
- `backend/app/db/`
- `backend/app/models/`
- `backend/app/services/`
- `frontend/src/`
- `tools/simulate_ingest.py`
- `tools/check_stack.py`
- `tools/release_dmo_v3.py`

辅助或历史材料：

- `db_snapshots/`：旧版本快照，不是运行时数据库。
- `.codex/`：Codex 工作说明，不参与应用启动。

## 3. 后端目录和文件

### 3.1 `backend/` 根目录

| 文件或目录 | 作用 |
| --- | --- |
| `.env` | 本机真实连接配置，包含已有凭据；不应提交，也不应把内容写入文档 |
| `.env.example` | 可提交的配置模板，列出 MySQL、Neo4j、MinIO、Outbox 和一致性检查参数 |
| `requirements.txt` | FastAPI、Uvicorn、Pydantic、MySQL、Neo4j、MinIO、multipart 运行依赖 |
| `requirements-dev.txt` | 在运行依赖上增加 pytest 和 httpx |
| `pytest.ini` | pytest 配置和 integration 测试标记 |
| `app/` | 后端正式应用包 |
| `tests/` | 契约、API、映射、投影、稳定性和三库集成测试 |
| `logs/` | 后端日志统一输出目录；运行日志被 Git 忽略，仅保留目录占位文件 |

项目当前不使用仓库内 `.venv/`，后端由当前 Python 环境运行。`.gitignore` 仍忽略该路径，避免以后误提交本机虚拟环境。`logs/` 中的运行日志和 `.env` 同样不会进入版本库。

### 3.2 `backend/app/`

| 文件或目录 | 作用 |
| --- | --- |
| `__init__.py` | 将 `app` 标记为 Python 包，无业务逻辑 |
| `main.py` | FastAPI 入口；注册路由、CORS、迁移、暂存恢复和 Neo4j 约束检查 |
| `api/` | HTTP 路由层，只负责参数接收和调用服务 |
| `core/` | 环境配置 |
| `db/` | MySQL 迁移和 Neo4j 约束/索引 |
| `models/` | Pydantic 数据契约 |
| `services/` | 采集、路由、同步、本体、映射、投影、查询等核心逻辑 |
| `__pycache__/` | Python 缓存，生成目录，不属于源码 |

### 3.3 `backend/app/api/`

| 文件 | 作用 | 主要 API |
| --- | --- | --- |
| `__init__.py` | API 包标记 | 无 |
| `routes_system.py` | 系统和三库状态 | `GET /api/system/status` |
| `routes_assembly.py` | 装配数据只读展示接口 | `GET /api/assembly/dashboard` |
| `routes_resources.py` | 资源统计、同步记录、一致性 | `/api/resources/*` |
| `routes_ingest.py` | 批次采集、批次查询、恢复和重新投影 | `/api/ingest/batches*` |
| `routes_sync.py` | 领取一次 Outbox、演示状态更新 | `/api/sync/*` |
| `routes_ontology.py` | 本体版本、类、关系的增删改查与激活 | `/api/ontology/*` |
| `routes_mappings.py` | 类映射、关系映射、单项校验和聚合预检 | `/api/mappings/*` |
| `routes_graph.py` | 图查询、节点详情、原子重建和投影状态 | `/api/graph/*` |
| `routes_trace.py` | 产品/任务追溯和图片读取 | `/api/trace/*` |

### 3.4 `backend/app/core/`

| 文件 | 作用 |
| --- | --- |
| `__init__.py` | 包标记 |
| `config.py` | 从环境变量和 `.env` 读取配置；`ONTOLOGY_VERSION_ID` 只作首次初始化后备值 |

`config.py` 管理的配置项：

- MySQL：主机、端口、用户、密码、数据库名。
- Neo4j：Bolt URI、用户、密码、数据库名。
- MinIO：Endpoint、Access Key、Secret Key、是否启用 TLS。
- Outbox：租约秒数、最大重试次数。
- 采集恢复：暂存超时时间。
- 一致性检查：单次扫描上限。

### 3.5 `backend/app/models/`

| 文件 | 作用 |
| --- | --- |
| `__init__.py` | 包标记 |
| `ingest.py` | Pydantic 采集契约和确认型写操作契约 |

`ingest.py` 中的模型：

| 模型 | 作用 |
| --- | --- |
| `BusinessKey` | 产品、任务、任务域、孔和设备等业务归属 |
| `TaskStatusPayload` | 任务状态数据 |
| `EquipmentStatusPayload` | 设备状态数据 |
| `HoleQualityPayload` | 孔质量与测量结果 |
| `ProcessSamplePayload` | 设备过程采样 |
| `IngestRecord` | 统一结构化记录，校验 record type 与 business key |
| `IngestAttachment` | 附件元数据和 MinIO 位置，禁止使用保留的 staging key |
| `IngestManifest` | 整批数据契约，校验记录、附件和 file field 唯一性 |
| `ConfirmedBatchAction` | 恢复、重投影等危险操作的 `confirm` 请求体 |

### 3.6 `backend/app/db/`

| 文件或目录 | 作用 |
| --- | --- |
| `__init__.py` | 包标记 |
| `graph_schema.py` | 创建和检查 Neo4j 的唯一约束与查询索引 |
| `migrations/` | 版本化 MySQL 迁移框架 |

### 3.7 MySQL 迁移文件

| 文件 | 作用 |
| --- | --- |
| `migrations/__init__.py` | 建立 `schema_migrations`、按版本顺序执行未应用迁移、查询迁移状态 |
| `migrations/__main__.py` | 支持 `python -m app.db.migrations` 命令 |
| `migrations/versions/__init__.py` | 迁移版本包标记 |
| `v001_ingest_pipeline.py` | 建立采集批次、业务事实、文件指针、绑定和 Outbox 基础表 |
| `v002_pipeline_stability.py` | 增加 schema version、manifest 摘要、MinIO staging 状态、Outbox 租约/退避字段、索引和基础外键 |
| `v003_outbox_operations.py` | 增加同步延迟、批次状态索引以及批次到文件/绑定/Outbox 的外键 |
| `v004_minio_location_uniqueness.py` | 增加 MinIO 位置哈希与唯一约束，阻止重复对象地址 |
| `v005_legacy_outbox_backfill.py` | 给历史 Outbox 回填 record ID、batch ID 和 event key |
| `v006_legacy_object_batch_backfill.py` | 给历史文件指针和绑定回填 batch ID |
| `v007_guard_legacy_outbox_triggers.py` | 重建任务/设备触发器，并允许正式采集事务用会话变量避免重复生成 Outbox |
| `v008_process_master.py` | 建立 `process`、`process_parameters`、`hole_normal_correction`，回填 `PROC-DRILL`，增加工艺外键与索引 |
| `v009_assembly_read_model.py` | 将装配数据展示所需目录、过程扩展字段、分层参数、刀具和工装表纳入版本化迁移；只建立结构和元数据，不生成过程采样 |

### 3.8 `backend/app/services/`

| 文件 | 作用 |
| --- | --- |
| `__init__.py` | 服务包标记 |
| `ingest_service.py` | 正式数据入口核心：预校验、幂等、MinIO staging、MySQL 事务、分类路由、Outbox、补偿、恢复和三库节点/关系逐项一致性检查 |
| `outbox_service.py` | Outbox 抢占、租约、指数退避、死信、Neo4j 幂等事件和增量投影 |
| `mapping_executor.py` | 读取类/关系映射、生成受限 SQL、校验映射并执行通用增量投影 |
| `mapping_service.py` | 类映射和关系映射的查询、保存、删除、预览 SQL 与保存前校验 |
| `projection_service.py` | 全量映射预检、映射指纹、MySQL 一致性快照、Neo4j 原子重建、投影审计和激活就绪检查 |
| `ontology_version_service.py` | 要求 Neo4j 中恰好一个 ACTIVE 版本，并统一解析默认版本 |
| `ontology_release_service.py` | 从旧版本准备 DMO-V3，修复 Process、ProcessParameter、HoleFeature 和文件关系映射 |
| `ontology_service.py` | 本体版本、类、关系的发布、修订、软删除、完成、放弃和受保护激活 |
| `graph_service.py` | 查询活动版本实例图、图筛选、显示标签和节点详情 |
| `trace_service.py` | 以 `product_id` 或 `task_id` 为中心的语义追溯、MySQL 过程事实补全和 MinIO 图片读取 |
| `resource_service.py` | MySQL/Neo4j 资源数量、文件目录和 Outbox 最近事件 |
| `system_service.py` | 真实检查 MySQL、MinIO、Neo4j 和迁移状态；用户/权限/操作日志仍使用模拟数据 |
| `sync_service.py` | 对 Outbox 同步、图重建和任务/设备状态演示写操作做统一封装 |
| `assembly_data_service.py` | 装配数据只读展示服务；表结构由 `v009` 迁移维护，不生成演示数据 |
| `mock_data.py` | 系统管理页的模拟用户、权限、日志以及未进入正式图查询的旧示例常量 |
| `legacy/__init__.py` | 兼容服务包标记 |
| `legacy/data_access.py` | 当前仍共用的 MySQL、Neo4j、MinIO 连接和 JSON 转换工具；目录名为 legacy，但连接层仍在使用 |

#### `assembly_data_service.py` 的特殊说明

该服务现在只读 `v009` 创建的目录、过程采样、工艺参数、刀具、工装和孔扩展字段。打开装配数据页不会建表、补列、播种演示数据，也不会绕过模拟采集器直接写 MySQL。

### 3.9 `backend/tests/`

| 文件 | 作用 |
| --- | --- |
| `conftest.py` | pytest 公共配置，加入后端和项目工具路径 |
| `test_ingest_contract.py` | manifest、业务键、文件映射、时间等 Pydantic 契约测试 |
| `test_ingest_api.py` | multipart 采集 API 和错误返回测试 |
| `test_mapping_executor.py` | SQL 生成、增量过滤、映射安全和通用投影测试 |
| `test_projection_service.py` | 映射预检失败保图、原子重建和版本解析测试 |
| `test_stability_helpers.py` | MinIO 部分上传补偿、租约/恢复等稳定性辅助测试 |
| `test_pipeline_integration.py` | 真实 Docker 三库的迁移、DMO-V3、采集、幂等、同步和一致性闭环测试 |

## 4. 前端目录和文件

### 4.1 `frontend/` 根目录

| 文件或目录 | 作用 |
| --- | --- |
| `.env.example` | Vite API 代理目标模板，默认转发到 `127.0.0.1:8010` |
| `index.html` | Vite HTML 入口 |
| `package.json` | Vue 3、Element Plus、ECharts、Vue Router 和 Vite 依赖及命令 |
| `package-lock.json` | npm 精确依赖锁定文件 |
| `tsconfig.json` | TypeScript 和 Vue 类型检查配置 |
| `vite.config.ts` | Vite 插件、5173 端口和 `/api` 反向代理 |
| `src/` | 前端源码 |
| `frontend_5173.log` | 历史 Vite 运行日志，运行产物 |
| `node_modules/` | npm 下载的第三方依赖，不是项目源码 |
| `dist/` | `npm run build` 生成的静态站点，不是手工源码 |

### 4.2 `frontend/src/` 基础文件

| 文件 | 作用 |
| --- | --- |
| `main.ts` | 创建 Vue 应用，注册路由和 Element Plus |
| `App.vue` | 应用根组件 |
| `router/index.ts` | 定义系统、资源、本体、装配数据和追溯五个页面路由 |
| `layouts/ShellLayout.vue` | 左侧导航、页头和页面容器 |
| `styles/industrial.css` | 整个平台的工业风格、表格、面板和响应式样式 |

### 4.3 `frontend/src/api/`

| 文件 | 作用 |
| --- | --- |
| `http.ts` | `fetch` 的 GET/POST/PUT/PATCH/DELETE 通用封装和后端错误解析 |
| `system.ts` | 系统状态接口 |
| `resources.ts` | 资源统计、批次、一致性、投影状态、图重建和 Outbox 同步接口 |
| `ontology.ts` | 本体版本、类、关系、映射、校验、修订和激活接口 |
| `graph.ts` | 图查询、标签/关系选项和节点详情接口 |
| `trace.ts` | 产品/任务追溯和图片地址接口 |
| `assembly.ts` | 装配数据只读展示接口 |

### 4.4 `frontend/src/components/`

| 文件 | 作用 |
| --- | --- |
| `IndustrialPanel.vue` | 页面信息区块容器 |
| `IndustrialCard.vue` | 数量和状态指标卡 |
| `StatusTag.vue` | ONLINE、FAILED、ACTIVE 等状态标签 |
| `GraphViewer.vue` | 基于 ECharts 的 Neo4j 风格交互图，支持节点点击、缩放和关系显示 |

### 4.5 `frontend/src/views/`

| 文件 | 页面和作用 | 当前真实性 |
| --- | --- | --- |
| `SystemManagement.vue` | 三库状态、用户、访问策略和操作日志 | 三库状态真实；用户、权限、日志为 `mock_data.py` 模拟 |
| `ResourceManagement.vue` | 活动版本、映射预检、投影、批次、文件、Outbox 和三库一致性 | 接真实后端；重建和同步是确认型写操作 |
| `OntologyModeling.vue` | 本体版本修订、类/关系编辑、映射配置、映射校验和激活 | 接真实 Neo4j 与后端服务 |
| `AssemblyData.vue` | 设备过程量图表、工艺参数、刀具、工装和孔特征展示 | 兼容演示模块，可能触发运行时建表和播种 |
| `GraphTrace.vue` | 图谱筛选、多跳查询、节点详情、任务域追溯和图片预览 | 接真实 Neo4j、MySQL 和 MinIO |

## 5. 工具目录

| 文件 | 作用 | 日常是否使用 |
| --- | --- | --- |
| `tools/check_stack.py` | 检查 MySQL、Neo4j、MinIO、FastAPI 和 Vue 是否可达 | 是 |
| `tools/simulate_ingest.py` | 唯一正式模拟采集器；生成确定 manifest 和附件，通过 API 提交 | 是 |
| `tools/release_dmo_v3.py` | 显式确认后准备和校验 DMO-V3 | 首次部署或重建本体库时 |

## 6. 文档目录

| 文件 | 作用 |
| --- | --- |
| `docs/local-startup-guide.md` | Docker、后端、前端的启动、停止、首次安装和排错 |
| `docs/technical-documentation.md` | 正式数据链路、三库分工、映射、投影、Outbox、一致性和 API |
| `docs/data-classification-method.md` | 数据类别、record type、附件 usage、业务归属和路由方法 |
| `docs/bytedance-data-platform-interview-guide.md` | 围绕本项目的数据平台面试介绍、问答和规模化演进 |
| `docs/project-structure-and-data-assets.md` | 本文：项目文件、MySQL 表、MinIO Bucket、Neo4j 图和容器清单 |

结论：**项目已经有技术文档。** 日常打开看 `local-startup-guide.md`，理解架构看 `technical-documentation.md`，找文件和数据库对象看本文。

## 7. `db_snapshots/v0.2_demo/`

这是历史 v0.2 演示状态的可恢复材料，不是当前 Docker 数据目录。

### 7.1 快照控制文件

| 文件 | 作用 |
| --- | --- |
| `.gitattributes` | 规定快照文件的 Git 属性 |
| `restore.md` | 旧快照的导出内容和恢复步骤；其中旧机器路径仅作历史记录 |
| `mysql_data_integration_demo.sql` | MySQL v0.2 结构和数据导出 |
| `neo4j_demo_graph.cypher` | Neo4j v0.2 本体、映射和实例图导出 |
| `minio_manifest.json` | MinIO 对象元数据清单 |
| `minio_objects_index.json` | `bucket/object_key` 到本地镜像文件的索引 |
| `export_neo4j_snapshot.py` | 导出 Neo4j 快照 |
| `export_minio_manifest.py` | 导出 MinIO 元数据清单 |
| `export_minio_objects.py` | 下载并镜像 MinIO 对象内容 |
| `restore_minio_objects.py` | 将镜像对象恢复到 MinIO |

### 7.2 快照对象文件

| 文件 | 类型和用途 |
| --- | --- |
| `minio_objects/aero-docs/067d...pptx` | 历史机器人制孔评审方案 |
| `minio_objects/aero-docs/307d...工艺参数文件.xml` | 历史工艺参数 XML |
| `minio_objects/aero-docs/9987...process_params.xml` | 历史过程参数 XML |
| `minio_objects/aero-docs/a97b...加工数据文件.xml` | 历史加工数据 XML |
| `minio_objects/aero-docs/d5b8...task.xml` | 历史任务 XML |
| `minio_objects/aero-docs/f4b2...工艺映射文件.xml` | 历史工艺映射 XML |
| `minio_objects/aero-geometry/42f1...product_geometry.xml` | 产品几何 XML |
| `minio_objects/aero-geometry/88e4...holes.xml` | 孔特征 XML |
| `minio_objects/aero-geometry/f4e1...qianyuan203.stp` | STEP 数模 |
| `minio_objects/aero-images/01a6...defect-sample.png` | 缺陷质量图片 |
| `minio_objects/aero-ontology/057a...owl` | 历史本体文件 |
| `minio_objects/aero-ontology/b5cd...owl` | 数据管理 Demo 本体 v1 |

文件名前的短哈希用于避免同名文件冲突。

## 8. Codex 工作文件

### 8.1 `.codex/skills/`

| 文件 | 作用 |
| --- | --- |
| `openspec-explore/SKILL.md` | 探索问题和需求，不直接实施 |
| `openspec-propose/SKILL.md` | 创建变更提案 |
| `openspec-update-change/SKILL.md` | 更新已有变更规格 |
| `openspec-apply-change/SKILL.md` | 按规格实施代码变更 |
| `openspec-sync-specs/SKILL.md` | 同步变更规格到主规格 |
| `openspec-archive-change/SKILL.md` | 完成后归档变更 |

这些文件只指导 Codex 工作，不会被 FastAPI、Vue 或 Docker 加载。

## 9. 当前 MySQL 数据库

数据库名：`data_integration_demo`。当前实际存在 **16 张表**。

### 9.1 表清单

| 表 | 当前行数 | 主要用途 | 主键或幂等键 |
| --- | ---: | --- | --- |
| `schema_migrations` | 8 | 记录 001-008 已应用迁移 | `version` |
| `ingest_batches` | 6 | 批次状态、schema version、manifest 摘要、写入统计和补偿状态 | `batch_id` |
| `ingest_records` | 47 | 每条结构化记录或附件记录的幂等和路由结果 | `record_id` |
| `product` | 5 | 产品批次、名称、夹具和材料信息 | `product_id` |
| `task` | 5 | 任务编码、产品、进度、状态和父任务 | `taskID` |
| `task_domain` | 5 | 产品、任务、工艺、设备和孔集合的业务连接点 | `domain_id` |
| `process` | 1 | 工艺主数据，当前有 `PROC-DRILL` | `process_id`；`process_code` 唯一 |
| `process_parameters` | 0 | 任务域和工艺对应的加工参数 | `param_id` |
| `equipment` | 1 | 设备主数据、能力和最新状态 | `equipment_id` |
| `equipment_process_samples` | 11 | 设备过程采样明细和工艺参数引用 | `sample_id`；`record_id` 唯一 |
| `hole` | 11 | 任务域下的孔特征和坐标 | `(domain_id, hole_id)` 组合主键 |
| `hole_measurement` | 11 | 孔径、锪窝深度、质量结果和测量时间 | `measurement_id` |
| `hole_normal_correction` | 0 | 理论/实际孔法向和修正结果 | `correction_id` |
| `minio_objects` | 33 | MinIO 对象元数据、位置、SHA-256、大小和 staging 状态 | `object_id`；位置唯一 |
| `object_bindings` | 53 | 文件对象与产品、孔、工艺等业务对象的跨库绑定 | `binding_id` |
| `sync_outbox` | 47 | MySQL 到 Neo4j 的增量事件、租约、重试、死信和同步延迟 | `event_id`；`event_key` 唯一 |

行数是 2026-08-24 的本地快照，运行新批次后会变化。

### 9.2 关键索引

| 查询目的 | 索引 |
| --- | --- |
| 按批次和状态找采集记录 | `ingest_records(batch_id,status)` |
| 并发领取可用 Outbox | `sync_outbox(sync_status,available_at,lease_expires_at,event_id)` |
| 按批次检查 Outbox | `sync_outbox(batch_id,sync_status,event_id)` |
| Outbox 业务事件幂等 | `sync_outbox(event_key)` 唯一 |
| 按设备查时间序列 | `equipment_process_samples(equipment_id,sample_time)` |
| 按任务域查时间序列 | `equipment_process_samples(domain_id,sample_time)` |
| 过程记录幂等 | `equipment_process_samples(record_id)` 唯一 |
| 文件位置唯一 | `minio_objects(bucket,object_key)` 和 `location_hash` 唯一 |
| 按业务对象找附件 | `object_bindings(business_object_id,business_object_kind)` |
| 按批次找文件和绑定 | `minio_objects(batch_id,object_status)`、`object_bindings(batch_id)` |
| 工艺编码唯一 | `process(process_code)` 唯一 |
| 任务域关联查询 | `task_domain(product_id/task_id/process_id/equipment_id)` 各索引 |

### 9.3 外键

| 子表字段 | 父表字段 | 作用 |
| --- | --- | --- |
| `ingest_records.batch_id` | `ingest_batches.batch_id` | 记录属于批次 |
| `minio_objects.batch_id` | `ingest_batches.batch_id` | 文件指针来源批次 |
| `object_bindings.batch_id` | `ingest_batches.batch_id` | 文件绑定来源批次 |
| `object_bindings.file_object_id` | `minio_objects.object_id` | 绑定必须指向文件指针 |
| `sync_outbox.batch_id` | `ingest_batches.batch_id` | 同步事件来源批次 |
| `task_domain.process_id` | `process.process_id` | 任务域使用合法工艺 |
| `process_parameters.domain_id` | `task_domain.domain_id` | 工艺参数属于任务域 |
| `process_parameters.process_id` | `process.process_id` | 工艺参数属于工艺主数据 |

## 10. 当前 MinIO

MinIO 不是关系数据库，没有“表”，使用 Bucket 和 Object Key。

| Bucket | 对象数 | 当前字节数 | 内容 |
| --- | ---: | ---: | --- |
| `aero-docs` | 13 | 23,269,234 | 工艺文档、任务文件、参数 XML、PPTX |
| `aero-geometry` | 10 | 30,105,967 | STEP 数模、产品几何和孔特征 XML |
| `aero-images` | 8 | 324,493 | 质量图片和缺陷样本 |
| `aero-ontology` | 2 | 60,674 | OWL 本体文件 |
| **合计** | **33** | **53,760,368** | 约 51.3 MiB |

对象内容在 MinIO，以下索引在 MySQL：

- `minio_objects`：对象地址、类型、大小、ETag、SHA-256 和状态。
- `object_bindings`：对象与业务对象之间的归属关系。

## 11. 当前 Neo4j

Neo4j 也没有“表”，使用节点标签、属性、关系类型、约束和索引。

### 11.1 本体版本

| 版本 | 状态 | 实例节点 | 实例关系 | 说明 |
| --- | --- | ---: | ---: | --- |
| DMO-V1 | INACTIVE | 123 | 128 | 历史图，保留用于回退和迁移追溯 |
| DMO-V2 | INACTIVE | 0 | 0 | 中间版本，无实例投影 |
| DMO-V3 | ACTIVE | 56 | 51 | 当前查询、增量同步和一致性检查目标 |

数据库中 `DemoEntity` 总数为 179，是 DMO-V1 和 DMO-V3 的合计；前端资源统计只看活动 DMO-V3，因此显示 56。

### 11.2 控制面标签

| 标签 | 作用 |
| --- | --- |
| `OntologyVersion` | 本体版本及 ACTIVE/INACTIVE/REVISING 状态 |
| `OntologyClass` | 某版本的本体类定义 |
| `OntologyRelation` | 某版本的本体关系定义 |
| `ClassMapping` | MySQL 数据到本体节点的类映射 |
| `RelationMapping` | MySQL 数据到本体关系的关系映射 |
| `GraphProjectionRun` | 全量投影审计、映射指纹、数量和失败阶段 |
| `OutboxEvent` | 已应用 MySQL Outbox 事件的幂等标记 |

### 11.3 实例面标签

所有活动实例都有 `DemoEntity`，同时带一个领域类标签。DMO-V3 当前类包括：

- `Product`
- `Task`
- `TaskDomain`
- `Equipment`
- `Process`
- `ProcessParameter`
- `HoleFeature`
- `Attachment`
- `DigitalModel`
- `ProcessDocument`
- `Image`
- `OntologyFile`

全库统计仍能看到历史 DMO-V1 的 `ProcessPrameter` 和 `hasProcessPram` 拼写，这是保留历史版本的结果，不是 DMO-V3 当前定义。

### 11.4 主要关系

控制面关系：

- `HAS_CLASS`
- `HAS_RELATION`
- `DOMAIN`
- `RANGE`
- `HAS_CLASS_MAPPING`
- `HAS_RELATION_MAPPING`
- `HAS_PROJECTION_RUN`

实例面关系：

- `contains`
- `operatesOn`
- `belongsTo`
- `allocatedTo`
- `requiresProcess`
- `hasModel`
- `hasAttachment`
- `hasProcessParameter`

### 11.5 主要约束和索引

| 对象 | 约束或索引 |
| --- | --- |
| `DemoEntity` | `(node_id, ontology_version_id)` 唯一 |
| `OntologyVersion` | `version_id` 唯一 |
| `OntologyClass` | `(version_id, name)` 唯一 |
| `OntologyRelation` | `(version_id, rule_id)` 唯一 |
| `ClassMapping` | `(version_id, class_name)` 唯一 |
| `RelationMapping` | `(version_id, relation_rule_id)` 唯一 |
| `OutboxEvent` | `event_id` 唯一 |
| `GraphProjectionRun` | `run_id` 唯一；`(version_id,status)` 查询索引 |
| `Task`、`Equipment`、`Attachment` | `(node_id,ontology_version_id)` 常用查询索引 |

## 12. Docker 容器和本机进程

### 12.1 当前正式运行容器

| 容器 | 镜像 | 主机端口 | F 盘持久化目录 | 作用 |
| --- | --- | --- | --- | --- |
| `aircraft-mysql-local` | `mysql:8.0` | `3306 -> 3306` | `D:\huifu\ 根目录\aircraft-assembly-docker-data\mysql -> /var/lib/mysql` | 业务事实主库 |
| `aircraft-neo4j-local` | `neo4j:4.4` | `7474 -> 7474`、`7693 -> 7687` | `D:\huifu\ 根目录\aircraft-assembly-docker-data\neo4j` 下的 data/logs/plugins/import | 本体和语义投影 |
| `aircraft-minio-local` | `minio/minio:latest` | `9000-9001 -> 9000-9001` | `D:\huifu\ 根目录\aircraft-assembly-docker-data\minio -> /data` | 文件对象存储 |

### 12.2 不在 Docker 中的进程

| 进程 | 启动方式 | 地址 |
| --- | --- | --- |
| FastAPI | 本机 Python/Uvicorn | `http://127.0.0.1:8010` |
| Vue/Vite | 本机 Node.js/npm | `http://127.0.0.1:5173` |

当前没有 Redis、InfluxDB、Kafka 或 Flink 容器。它们只属于以后扩展候选，不是当前依赖。

### 12.3 已停止的历史或其他项目容器

| 容器 | 状态 | 是否属于当前平台 |
| --- | --- | --- |
| `migrated-neo4j-04` | Exited | 否，历史迁移源容器 |
| `migrated-neo4j-06` | Exited | 否，历史迁移源容器 |
| `migrated-minio` | Exited | 否，历史迁移源容器 |
| `llfc-mysql` | Exited | 否，其他项目 |
| `llfc-redis` | Exited | 否，其他项目 |

日常只启动：

```powershell
docker start aircraft-mysql-local aircraft-neo4j-local aircraft-minio-local
```

## 13. 现在应该看哪份文档

| 你的问题 | 看哪份文档 |
| --- | --- |
| 项目怎么启动、怎么关闭、地址是什么 | `docs/local-startup-guide.md` |
| 数据怎么从模拟器进入三库 | `docs/technical-documentation.md` |
| 数据如何分类和决定落哪个库 | `docs/data-classification-method.md` |
| 每个目录、文件、表、Bucket、图标签和容器是什么 | `docs/project-structure-and-data-assets.md` |
| 如何围绕项目准备数据平台面试 | `docs/bytedance-data-platform-interview-guide.md` |

## 14. 当前最需要处理的结构问题

1. 将真实设备/OPC UA 采集适配为调用正式 `/api/ingest/batches` 入口。
2. 把产品中心查询扩展为按零件版本和工艺方案筛选的只读工作台。
3. 将 `legacy/data_access.py` 重命名为正式连接层，避免“文件名说是 legacy、实际主链路仍依赖”的误导。
4. 把系统管理页的模拟用户、权限和日志明确标识为演示，或接入真实认证与审计后端。
5. 清理仓库中的运行日志，只保留日志目录约定，不保留具体日志文件。

这五项中，第 1 和第 2 项最重要，因为它们直接影响“数据库结构只由迁移维护”和“模拟采集器是唯一正式数据入口”这两个架构原则。
