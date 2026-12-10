# 开源项目集成与代码复用设计报告

审查日期：2026-11-26。对象：NVIDIA Auto Ontology、EvoOntology，以及当前飞机装配数据集成平台工作副本。

## 结论先行

**建议保留现有三库存储和 DMO 版本管理，复用开源项目的候选数据模型、引用检查和配对评价算法；不要整套移植它们的存储与发布系统。**

- 当前真正采用的上游代码是 EvoOntology 的五种语义记录模型，以及经修改的记录引用检查。NVIDIA 目前没有代码被复制或导入，只参考了其设计。
- EvoOntology 适合补充“候选知识如何留证据、比较、审核”的流程；不是现成的飞机装配 OWL 建模器，也不自带本平台三库适配。
- NVIDIA 适合从数据库元数据中发现术语、字段及潜在连接，不能把外键候选直接当成装配领域关系。整套服务依赖 PostgreSQL/pgvector 和独立的 Python 环境，不宜装进当前后端。
- 当前候选功能已经能调用本地模型、校验、归档和审核；**尚未接入 Parent/Candidate 业务配对评价，也不会把批准的候选自动发布为正式本体或生成实例图。**
- 当前模型输出的 IRI、属性端点和证据指针受输入事实生成的 JSON Schema 常量约束，主要是整理输入已显式表达的语义。它还不是能从未知字段或原始工程文件中自由发现新概念的通用 Builder。

本报告只新增文档，不改变正式本体、采集契约、数据库、容器或模型服务，不提交、不推送。

## 审查依据与验证等级

实际工作副本为 `D:\huifu\ 根目录\New project 3`；不是环境中残留的 F 盘路径。当前已有未提交实现，以下结论以工作副本为准，不仅依据最后一次 Git 提交。

| 项目 | 主审固定提交 | 2026-11-26 核查到的默认分支 HEAD | 范围 |
| --- | --- | --- | --- |
| NVIDIA/auto-ontology | `c96048c4aefd7a9355647fec2c2518b1d436a536`，包版本 1.3.0 | `2aec7013a4d6ef75b29237703f24a53dcc5fd929`，main | 主审与平台来源声明一致的固定版；另检查新增会话语义模块和依赖变化，不声称完成最新全仓运行验收 |
| ruc-datalab/EvoOntology | `4c33f9b39a77fdc49391dddaabb299e4de8212f8`，包版本 1.1.0 | `607879b7d8668582c9bd0b3193ea15d5496c2d25`，master | 核对固定版，并检查最新差异；模型、评价门和演化会话源码未变，MCP 工具 schema 等已变 |

上游源码下载到 Windows 临时目录审查，没有放入业务源码目录，也没有安装两个完整项目。固定版与 HEAD 分别相差 112 和 10 次提交，不能用项目名代替具体版本。[NVIDIA 提交差异][N-diff]、[EvoOntology 提交差异][E-diff]。

验证标记：

- **已实现**：当前平台存在调用链，可由文件和测试记录定位。
- **实测可调用**：本次实际导入或执行过，但不等于已接入平台业务。
- **静态可适配**：核对了源码与依赖，尚未完成适配联测。
- **待验证**：没有对应运行结果，不能写成已经实现。

## A. 技术架构对比

| 维度 | NVIDIA Auto Ontology | EvoOntology | 当前飞机装配平台 |
| --- | --- | --- | --- |
| 核心问题 | 数据目录、业务术语与物理字段如何连接，支持检索和数据代理查询 | 数据代理的语义知识如何建立、选择性读取、评价和演化 | 装配对象、工程资料、设备信息如何集成、关联及可靠查询 |
| 主要输入 | 数据库 schema、字段注释、采样、键、查询历史；最新 HEAD 另增加会话内容 | 工作负载、来源数据探索与执行轨迹，由宿主 Agent/Skill 组织 | 正式 JSON-LD 对象文档；候选通道另接收 JSON-LD、规划查询目标及父版本 |
| 核心模型 | Catalog 表/列；Term、ColumnAttribute、SqlAttribute 及连接关系 | Term、Mapping、Relation、Constraint、Evidence | 候选 `OntologyProposal`；正式类/关系/映射；装配业务实例 |
| 自动构建实现位置 | `semantic/compile.py` 统筹编译，多模块调用模型及数据库 | `build-ontology`、`evolve-ontology` Skills 驱动探索；Python 核心提供存储、工具和控制流程 | `semantic_document.py` 提取显式观察，`semantic_llm.py` 组织候选 |
| 持久化 | PostgreSQL 应用表和 pgvector；不是默认写入 Neo4j 的 OWL 图 | 文件工作区、五类 JSON 文件、版本目录、`active.json` | MySQL 事实/候选/审核，MinIO 文件/候选归档，Neo4j 本体元数据和实例投影 |
| 验证含义 | 字段分配清洗、键值比对、SQL 探测、人工认证等 | 记录结构与交叉引用校验、任务表现的配对评价 | Pydantic、证据定位与支持性检查、RDF 序列化、SHACL、父版本差异 |
| 正式版本权威 | 自身目录和语义层状态，不是本平台 DMO 生命周期 | 自身版本目录及活动指针 | Neo4j `OntologyVersion` 与平台现有激活门禁 |
| 部署边界 | 后端、采集服务、前端、PG；MCP 是单独项目 | 可作为 Python 包或宿主插件/MCP；核心无数据库服务依赖 | FastAPI + 本地模型适配器 + 现有三库 |

推荐整合边界：

```text
正式 JSON-LD → 原采集服务 → MySQL / MinIO → Outbox → 正式 Neo4j 投影
                    不由模型直接修改

候选 JSON-LD / 经授权的 schema 快照
  → 来源事实和证据
  → 现有本地模型适配器
  → NVIDIA 候选发现模块〔后续适配〕
  → 平台 OntologyProposal
  → Evo 记录引用检查 + 平台 RDF/SHACL/领域检查
  → Parent/Candidate 配对评价〔后续新增〕
  → 人工审核
  → 平台原有修订、预检、重建、激活〔后续受控桥接〕
```

两条通道必须保持隔离。构建候选不代表可以新增任意 MySQL 表、执行模型生成 SQL，或放宽正式输入白名单。

## B. 核心源代码及依赖边界

下表中的上游路径都相对各自仓库根目录；平台路径相对 `web-platform/`。源代码入口链接使用上述固定提交，不使用会漂移的 main/master 链接。

### B.1 NVIDIA：Builder、语义编译与关系发现

| 真实源文件与符号 | 实际作用 | 依赖与复用判断 |
| --- | --- | --- |
| `auto_ontology/catalog/extract.py`：`create_dataframe()`、`extract_tabular_db_data()` | 从 connector 取得表、列、视图、键等目录信息，检查列清单完整性 | 使用 pandas、normalize/table_filter；可适配为只读元数据入口，不是 JSON-LD/PDF 解析器 |
| `auto_ontology/connectors/base.py`、`connectors/mysql.py`：`MySQLDatabase` | 来源库连接与元数据/查询接口 | MySQL 是被读取的来源，不会替代它的 PG 应用存储；需只读权限、超时及表白名单 |
| `auto_ontology/catalog/model/schema.py`：`Schema` | 组织表/列节点、生成目录 ID 和内部连接 | 数据目录结构，不是 RDF/OWL 领域本体 |
| `auto_ontology/semantic/compile.py`：`run_semantic_compilation()` | 编译总入口，依次处理术语、嵌入、术语族、语义外键、SQL 属性和描述 | 带持久化副作用，调用多个 DAL/VDB 模块；不适合直接塞入候选 worker [N1] |
| `auto_ontology/semantic/pipeline.py`：`compile_semantic_layer()` | 并行遍历表、按顺序提交结果 | 直接依赖 `dal.datasources`、`process_table()` 等，不是纯函数 |
| `auto_ontology/semantic/visit_enter.py`：`calculate_columns_profiling()`、`process_table()`、`commit_terms()` | 采样/剖析、调用候选推断并落地术语 | 数据源、持久层、嵌入器耦合；需要拆出输入快照与候选返回值 |
| `auto_ontology/semantic/models.py`：`RawTableTermsResult`、`ColumnAttributeSpec`、`PotentialFkSuggestion`、`FkAndPkResult` | 模型结构化输入输出 DTO | 仅就该文件，Pydantic/标准库边界较小；本次直接导入实测成功 [N2] |
| `auto_ontology/semantic/term_extractor.py`：`extract_term()`、`_sanitize_result()` | 从候选列提出术语、显示名和分配结果，清洗无效字段 | 依赖 LangChain、模型客户端及 domain/deterministic；需要替换模型调用并保留来源证据 |
| `auto_ontology/semantic/fk_suggester.py`：`suggest_potential_foreign_keys()` | 提出潜在外键及键/表特征 | 结果是候选，不是已确认的领域关系；需物理列校验和人工/业务核对 |
| `auto_ontology/semantic/semantic_fk.py`：`resolve_semantic_fks()`、`_resolve_via_vdb()`、`_confirm_by_values()`、`_join_returns_rows()` | 向量召回、模型选择、值包含及实际连接探测 | 强依赖 DAL、向量库和 connector，不能直接无状态调用；缺值或禁止探测时存在未确认选择 [N3] |
| `auto_ontology/semantic/fk_values.py`：`containment()`、`contains()`、`is_value_search_ambiguous()` | 比较采样值覆盖、过滤短值/名称偶合 | 算法较独立，但正常导入触发 `utils/__init__.py` 的重依赖；本次实测失败，见验证记录 |
| `auto_ontology/utils/llm_invoke.py`：`get_llm_client()`、`invoke_with_structured_output()` | 模型接入、重试、结构化输出等 | 不是本地 Qwen 专用客户端；有 provider 配置与回退逻辑，不能直接继承默认外部端点 |
| `auto_ontology/server/terms/router.py`：`update_term()`、`update_column_attribute()` | 修改术语/属性及认证标志 | 与 owner 权限、DAL、嵌入刷新关联；不能只复制一个布尔字段就宣称实现工程认证 [N4] |
| `auto_ontology/dal/schema.py`、`dal/session.py`、`infra/postgres.py`、`vdb/postgres.py` | 应用数据库结构、会话和向量存储 | 是整套应用的 PG 耦合边界，不建议改写成 MySQL 以强行嵌入 |
| `mcp/auto_ontology_mcp/tools.py`：`ToolSpec`、`CURATED` | 将 OpenAPI 中指定路由暴露为工具 | 单独发行包，依靠 Auto Ontology HTTP 后端，不会自动理解本平台接口 [N5] |

这里的“Builder”实际分布在目录提取、字段剖析、术语提案和连接确认模块中，不存在一个可直接替换成“飞机本体自动构建器”的通用入口。`extract_term()` 输出术语和字段分配，不输出完整 DMO OWL 类体系；其结果需要再次建模。

实际人机认证接口包括 `PATCH /api/terms/{term_id}` 与 `PATCH /api/terms/{term_id}/column-attributes/{attr_id}`；前者模型含 `name_certified`、`description_certified`，后者含 `certified`。它们表示应用内人工确认，不证明 OWL 逻辑一致或工艺方案适用。主应用统一挂载 API 前缀，不能把 router 局部路径直接当成完整 URL。

**最新 HEAD 补充：** 新增 `auto_ontology/conversations/semantic/`，含 `pipeline.py::populate_conversation_graph()`、`extract.py::extract_graph()`、`verify.py::verify_edges()` / `verify_node_citations()`、`relate.py::candidate_pairs()` / `relate_nodes()` 及 `derive.py::derive_edges()`。这条链面向会话片段及其引用，不是上述固定版的关系库编译链，也不是已完成的飞机 PDF 解析。可作为未来文本证据候选的代码来源，**本次只静态检查，未运行，不纳入最小集成承诺**。[N-new]

### B.2 EvoOntology：构建、验证、版本与演化

| 真实源文件与符号 | 实际作用 | 复用判断 |
| --- | --- | --- |
| `plugins/evoontology-codex/skills/build-ontology/SKILL.md` | 指导宿主 Agent 读取工作负载、探索来源、建立有证据的语义层 | 是工作流提示与操作协议，不是独立 Python 模型推理服务 |
| `plugins/evoontology-codex/skills/evolve-ontology/SKILL.md` | 诊断问题、提出补丁、配对评价和迭代 | 依赖宿主 Agent 的执行能力；不能把安装 Skill 等同于 FastAPI 已支持自动演化 |
| `evoontology/ontology/models.py`：`Term`、`Mapping`、`Relation`、`Constraint`、`Evidence` | 五类冻结 dataclass 与 `from_dict()` | 当前平台已复制使用；字段仍需平台强校验 [E1] |
| `evoontology/ontology/store.py`：`SemanticStore.load_version()` / `save_version()` / `publish()` / `set_active()` | 文件版本读写和活动指针 | 可用于隔离的导出工作区；不能接管 DMO 活动版本 [E2] |
| `evoontology/validate.py`：`validate()` | 检查版本文件、JSON、记录引用和可加载性 | 当前仅适配其中的引用检查；不等于 RDF/OWL/SHACL 验证 [E3] |
| `evoontology/runtime/runtime.py`：`SemanticLayer.load()` / `manifest()` / `browse()` / `resolve()` / `execute()` | 选择性浏览术语、解析到映射/证据 | 可从平台版本导出后只读复用；中文检索质量待验证 |
| `evoontology/runtime/mcp_server.py`：`SemanticMCPServer.dispatch()` / `run()` | stdio JSON-RPC/MCP 工具入口 | 源码实际同时暴露 `TOOLS + OPERATIONS`，不是只有只读工具 [E4] |
| `evoontology/runtime/tools.py`、`runtime/ops.py` | 工具 schema、确定性构建/演化/校验等操作分派 | 部分操作写文件、版本或执行流程；平台必须另设允许列表 |
| `evoontology/evolution/adapter.py`：`EvolutionAdapter.evaluate()`、`normalize_result()` | 对外部评价器约定返回格式 | 接口可直接沿用，具体飞机装配查询评价器需要自行实现 |
| `evoontology/evaluation/evaluation.py`：`EvaluationGate.decide_gt()` / `decide_judge()` / `anonymize()` / `decode()` | 聚合配对结果、匿名化及恢复标签 | 本次上游测试通过；当前平台尚未调用 [E5] |
| `evoontology/evolution/session.py`：`EvolutionSession` | 冻结父版本、预算、记录轮次/评价、决定发布 | 流程记录可借鉴或隔离使用，`accept()` 不应直接接入平台 [E6] |
| `evoontology/trigger/trigger.py`：`EvolutionTrigger.check()` | 按轨迹数/时间判断是否该发起演化 | 只是触发提示，不是模型调度器，也不是业务 Outbox 消费器 |
| `evoontology/trajectory/trajectory.py`、`workflow.py`：`ProjectWorkflow` | 记录工具执行轨迹、组织项目工作负载 | 轨迹不是原始业务事件；其原生有界 SQLite 查询不能替代本平台 MySQL 查询服务 |

## C. 与现有系统的模块映射

### C.1 已经发生的真实复用

当前调用链为：

```text
routes_semantic.py::post_job()
  → semantic_jobs.py::create_job()                    保存输入、父快照和配置
  → semantic_document.py::inspect_document()          展开 IRI、提取事实和证据
  → semantic_llm.py::LocalOntologyLLM.generate()      真实调用本地模型
  → semantic_validation.py::validate_candidate()
      → vendor/evoontology/reference_validation.py::validate_records()
          → vendor/evoontology/models.py 五类 from_dict()
      → RDFLib / pySHACL                              平台自己的验证
  → semantic_jobs.py::run_job()                       MinIO 归档、保存候选
  → semantic_jobs.py::review_candidate()              审核，不发布
```

`backend/app/vendor/evoontology/NOTICE.md` 已记录来源提交、许可证和修改范围。与下载固定源码对比：`models.py` 和 `LICENSE` 仅多一个末尾空行，内容未改；不是逐字节完全相同。`reference_validation.py` 则是实质适配，不是原封不动的上游 `validate()`。

**重要限制：** 当前 `semantic_validation.py` 把数据属性临时转换为 Evo `Mapping(column=属性IRI)`，把对象属性转换为 `Relation(relation_type="association")`，主要借此检查端点和证据引用。该中间表示没有保留完整的物理字段映射或领域关系语义，不能直接成为未来正式发布格式；权威候选仍是 `proposal_json` 和 RDF 归档。

### C.2 平台核心文件、存储和 API

| 平台文件/结构 | 已实现职责 | 开源整合位置 |
| --- | --- | --- |
| `backend/app/models/semantic.py`：`SemanticJobRequest`、`OntologyProposal`、`CandidateReview` | 候选请求/输出/审核契约 | 作为两个上游的统一返回目标，不暴露上游数据结构给正式采集器 |
| `backend/app/services/semantic_document.py`：`inspect_document()`、`pointer()` | 本地上下文、节点、引用和 JSON Pointer 证据 | 提供来源事实；不是自动识别任意文件内容 |
| `backend/app/services/semantic_llm.py`：`LocalOntologyLLM` | 本地模型单任务生成、结构化输出、片段留档 | 适配上游提案模块时优先复用，不另建外部模型客户端 |
| `backend/app/services/semantic_validation.py`：`parent_snapshot()`、`validate_candidate()` | 父版本快照、证据支持性、差异、RDF/SHACL 和 Evo 引用检查 | 保留为统一验证入口；需补完整的属性/层级版本差异 |
| `backend/app/services/semantic_jobs.py` | MySQL 持久任务、重试、归档、审核 | 扩展阶段信息，不替换为上游文件任务队列 |
| `backend/app/db/migrations/versions/v012_semantic_candidates.py` | `semantic_jobs`、`ontology_candidates`、`ontology_candidate_reviews` | 保存候选过程，不是第二套正式本体版本表 |
| `backend/app/services/ontology_service.py`：`publish_version()`、`complete_revision()`、`activate_version()` | 复制修订版、完成修订、显式激活 | 未来发布桥接唯一允许使用的现有生命周期 |
| `backend/app/services/ontology_version_service.py` | 唯一活动版本解析 | 不接受上游 `active.json` 成为第二权威 |
| `backend/app/services/mapping_executor.py`：`MappingBundle`、`select_sql_for_class()`、`select_sql_for_relation()` | 执行已配置的源到图映射 | 上游 Mapping 先转成提案，经审核后才进入这里 |
| `backend/app/services/projection_service.py`：`mapping_preflight()`、`regenerate_graph()`、`activation_readiness()` | 快照预检、原子重建、映射指纹和 Outbox 门禁 | 不以候选评分替代它们 |
| `backend/app/services/jsonld_object_ingest_service.py`：`parse_jsonld_object_document()`、`_TYPES` | 正式对象输入的固定类别、属性和引用校验 | 新候选类不会自动变成合法采集类别，目前对象契约登记七种节点 |
| `backend/app/services/outbox_service.py` | 正式业务事实增量投影 | 构建/审核候选不产生正式业务 Outbox |

关键数据库字段：任务的 `parent_version_id`、`parent_fingerprint`、`request_json`、`calls_json`；候选的 `content_sha256`、`proposal_json`、`evidence_json`、`diff_json`、`validation_json`、`artifacts_json`；审核的 `decision`、`reviewer`、`reason`。正式版本及类/关系/映射仍存放于 Neo4j `OntologyVersion`、`OntologyClass`、`OntologyRelation`、`ClassMapping`、`RelationMapping`。

当前可用接口均来自 `backend/app/api/routes_semantic.py`：

| 方法与完整路径 | 实现函数 | 当前行为 |
| --- | --- | --- |
| `POST /api/semantic/jobs` | `post_job()` → `create_job()` | 202，提交独立候选任务 |
| `GET /api/semantic/jobs/{job_id}` | `get_job()` | 查看任务与失败信息 |
| `POST /api/semantic/jobs/{job_id}/retry` | `retry_job()` | 为失败任务创建新任务，不覆盖旧证据 |
| `GET /api/semantic/candidates/{candidate_id}` | `get_candidate()` | 返回候选、证据、差异和验证 |
| `POST /api/semantic/candidates/{candidate_id}/review` | `review_candidate()` | 显式批准/拒绝；批准不激活 |
| `GET /api/semantic/candidates/{candidate_id}/artifacts/{kind}` | `get_artifact()` → `artifact_bytes()` | 读取 JSON-LD、OWL、SHACL 或报告，核对校验值 |

`reviewer` 当前是请求提供的审核人字符串，不是已接入真实登录的身份凭证；现有测试验证的是审核流程，而非权限系统或工程师专业认证。

正式生命周期另有 `POST /api/ontology/versions`、`POST /api/ontology/versions/{version_id}/complete`、`POST /api/graph/regenerate`、`POST /api/ontology/versions/{version_id}/activate`。这些接口存在，**候选服务尚未自动调用它们**。

## D. 需要新增的适配器与接口定义

以下名称均为**拟议接口，尚未创建文件或注册 API**，不与上文已经存在的实现混淆。先采用进程内 Python 边界，暂无新增微服务的必要。

| 拟议适配器 | 输入 → 输出 | 复用内容及必须补充的约束 |
| --- | --- | --- |
| `CatalogDiscoveryAdapter.propose(schema_snapshot, goal)` | 经授权的表/列/键/有限样本快照 → `OntologyProposal` + 字段映射建议 + 原始证据 | 改造 NVIDIA `extract_term()` / `suggest_potential_foreign_keys()`；模型调用注入现有 `LocalOntologyLLM` 的能力，不运行整套编译落库 |
| `EvoRecordAdapter.export(proposal, source_bindings)` | 候选及来源绑定 → 五类 Evo records + 保真 sidecar | 增补当前临时转换，保留属性 IRI、关系 IRI、数据类型、单位和证据；缺物理来源时不伪造表列 |
| `SemanticVersionView.export(version_id, fingerprint)` | 平台正式/候选版本 → 只读 Evo 版本工作区 | 复用 `SemanticLayer.load(..., version=...)`，明确版本参数，不读取另一个活动指针 |
| `AssemblyEvaluationAdapter.evaluate(subject, cases=None, output_hint=None)` | 父/候选版本与冻结用例 → `metrics`、`cases`、`artifact_paths`、来源摘要 | 遵守真实 `EvolutionAdapter` 签名，自己执行装配查询和评分 |
| `CandidateReleaseBridge.prepare(candidate_id, new_version_id, expected_parent_fingerprint)` | 已审核、已评价候选 → 平台修订版与迁移/映射变更清单 | 未来才开发；不调用 Evo `accept()` / `publish()`；无映射时只能建修订版，不能发布为空壳正式图 |

接口返回约定示例，仅作为后续适配设计：

```python
# 拟议：该类当前不存在；evaluate 的参数遵守上游真实 Protocol。
class AssemblyEvaluationAdapter:
    def evaluate(self, subject, cases=None, output_hint=None):
        return {
            "metrics": {"passed": 0, "total": 0},
            "cases": [],  # 每项必须有稳定 id、score、status 和结果证据
            "artifact_paths": [],
            "provenance": {"version": subject, "dataset_fingerprint": "..."},
        }
```

此示例不是有效评价结果，空用例不能通过平台发布门禁。最小方案不需要新增公共 API；将来若增加“运行配对评价”和“准备修订版本”接口，应单独设计、测试后再公布路径。

## E. 数据结构转换与三层适配

### E.1 先区分三个层次

1. **业务实例层**：`PART-01`、某设备状态、某 PDF 工程版本，是当前 JSON-LD 输入及三库存储的对象。
2. **领域模式层**：Part 类、某数据属性、某对象属性、适用约束，是候选本体及 DMO 的概念定义。
3. **来源与映射层**：哪个源系统/表/列/JSON Pointer 支持一个定义，以及如何查询，是 NVIDIA 目录和 Evo Mapping/Evidence 擅长处理的内容。

有一个 `PART-01` 实例，不等于应创建名为 `PART-01` 的本体类；某字段经常出现，也不等于该类所有实例都必须填写它。

| 上游结构 | 转换到平台 | 不能直接等同的部分 |
| --- | --- | --- |
| NVIDIA `RawTermProposal.name/description/attributes` | 类或属性候选 + 字段分配证据 | 显示名不是持久 IRI；“一个 Term”可能是指标/维度，不一定是 OWL Class |
| NVIDIA 目录 ID、表列和语义 FK | 来源绑定提案、关系候选及连接条件 | 目录 UUID 不是零件编号；FK 成立也不证明“装配组成/工序依赖”成立 |
| Evo `Term(id,name,type,definition,scope,aliases)` | 按明确类型映射为类/属性候选；平台 IRI 保持稳定 | `type=metric/entity/...` 不是 `owl:Class/DatatypeProperty` 的一一对应 |
| Evo `Mapping(term_id,database_source,table,column,...)` | `source_bindings` 提案，审核后再配置平台映射 | `semantic_filter` 和聚合语义不能未经审查变成 SQL；JSON Pointer 不是物理 column |
| Evo `Relation(source,relation_type,target,connection_condition)` | 领域对象属性或层级候选 + 明确 relation IRI | 通用 `association` 丢失具体谓词；不能推断每个实例都存在这条边 |
| Evo `Constraint` | 受支持的 datatype/min/max 等转换为 SHACL；其余保留人工项 | 自然语言、触发词和严重等级不是可直接执行的 SHACL/OWL 规则 |
| Evo `Evidence(source,query,result,validation_method,timestamp)` | 来源快照、JSON Pointer、查询/参数/结果摘要、文件哈希和审核记录 | 只检查 Evidence ID 存在，不证明主张有证据支持 |

### E.2 Content Layer：保留语义内容，而非复制业务实例库

上游定义“四类节点家族、两类边家族”，其中语义边单独序列化为 `Relation`，所以代码有五种 record；两种说法并不矛盾。[E-schema]

飞机装配适配建议：Term 表示“零件、制孔操作、设备能力”等复用概念；Mapping 指向确切来源；Relation 保留具体领域谓词 IRI；Constraint 表示明确的使用边界；Evidence 指向真实输入或可复现查询。`PART-01` 以及它的工程文件仍留在现有事实库，不复制到 Evo Term 集合作为另一个实例图。

当前适配已经覆盖引用检查，但还没有完整保真的五类记录双向转换，特别是物理映射、具体关系 IRI、工程单位和约束版本，均需补充。

### E.3 Schema Layer：记录格式与 OWL 定义分开管理

Evo 的 Schema Layer 约束语义层的对象结构、字段及允许关系类别；不是本平台 MySQL schema，也不能直接当 DMO OWL。上游 schema 定义的通用关系类别包括 association、hierarchy、composition、equivalence、derivation，应与具体领域谓词分开保存。

平台应继续用 `OntologyProposal` 检查 API 形状，用 RDFLib 表达 OWL，用 SHACL 检查支持的实例约束。新增飞机领域属性时需明确值类型、单位、适用对象及来源。当前 `pyshacl.validate(..., inference="none", do_owl_imports=False)` 不是完整 OWL 推理一致性检查，不能宣称已经调用通用推理机。

### E.4 Tool Layer：只读语义工具，不开放发布权

可以导出指定版本，复用 `browse_semantics` 和 `resolve_semantics` 两个运行时工具。这里的 resolve 是“术语解析到定义、映射、证据”，**不是根据文件 ID 找 MinIO 地址的物理对象 Resolver**。

直接启动上游 MCP 会同时暴露确定性操作集合，不止这两个读取工具。平台适配器须固定工作区与版本、限制可见来源、禁用任意 workspace 路径和写版本操作。中文术语和别名的召回效果需要真实用例测试，不因函数可运行就视为达标。

### E.5 IRI、图与正式映射的落地规则

- 对已存在的概念按完整 IRI 复用；名称相似只提示可能重复，不自动合并。平台历史命名空间存在 `http://example.org/data-management-demo#` 和 `http://example.org/aircraft-assembly#`，必须显式保留/映射，不能用字符串替换整图。
- RDF 的 `rdf:type`、`rdfs:subClassOf`、数据属性/对象属性应转换成平台受支持的类、关系及附属定义，不把任意 RDF 三元组直接当 Neo4j 业务边。
- 正式 Neo4j 实例使用 `node_id + ontology_version_id`；候选 OWL IRI 标识的是定义，不能替换实例编号。
- 资产 ID、工程版本、适用范围与 MinIO `bucket/object_key` 分属不同层次。模型不得编造文件地址，归档和业务文件继续由原服务处理。
- 新类若对应新业务事实，还需数据库迁移、正式输入校验、全量映射、增量事件匹配和查询支持。**配置一个类并不能自动产生所有这些能力。**

## F. 部署与依赖

| 方案 | 额外运行时/数据库 | 当前结论 |
| --- | --- | --- |
| 当前 Evo 子集 + 现有候选服务 | 无新增数据库、无新增容器；使用原三库与本地模型 | 已实现，维持现状 |
| Evo 核心包、只读运行时或评价门 | Python >=3.10；核心 `dependencies=[]`；工作区导出需要文件空间 | 可放同一后端或隔离进程；须固定提交，不同时保留两套漂移的 record 定义 |
| Evo 完整宿主插件 | Codex/Claude Code 等宿主、工作区和工具权限 | 适合开发/研究辅助，不等于平台后台的可控服务；不建议生产流程直接依赖交互宿主 |
| NVIDIA 少量 DTO/算法 | DTO 的 Pydantic；算法可能有包初始化连带依赖 | DTO 导入成功；算法应经许可证允许的小范围抽取/解耦后测试，不装全量栈来解一个 import |
| NVIDIA 整套旁路服务 | Python >=3.12,<3.14；PostgreSQL/pgvector、模型/嵌入端点；后端和采集服务，前端按需 | 与本平台 Python 3.10 环境隔离；适合以后数据目录扩大后的可选集成，非当前最小方案 |
| NVIDIA MCP | 独立包 `auto-ontology-mcp`，Python >=3.11；FastMCP/httpx/Pydantic/dotenv，仍需可访问的后端 | 本平台 Python 3.10 不满足该包声明；接入它不会免除 NV 后端部署成本 |

NVIDIA 固定版声明 FastAPI `>=0.141.1`、Uvicorn `>=0.52.4`；当前平台分别锁定 `0.136.3`、`0.48.0`，同一环境全量安装存在明确冲突。其重型 connector、LangChain、PG/向量依赖也不是当前后端运行所需。[N-deps]

`docker-compose.yml` 确认 PG 镜像为 `pgvector/pgvector:pg17`；后端端口 3001、采集服务 3002；另含前端、管理和迁移服务。MCP 是否监听 HTTP 取决于运行方式，不能将其假定为启动主 compose 就自动可用。

本地 Qwen 服务当前适配 `/v1/chat/completions`、结构化 JSON Schema，并调用 `/tokenize` 控制上下文。NVIDIA 可配置模型端点，但整套流程还使用嵌入等角色；不能认为一个 Qwen 聊天端点就满足所有模型要求。适配时必须显式指向本地端点、禁止外部回退、固定并发及超时，并测试每个所需接口；不得借用机器上其他工具的 API 凭据。

成本判断为定性设计，不提供虚构的内存、费用或吞吐量：Evo 子集和评价门成本最低；NVIDIA 抽取需支付解耦和维护补丁成本；整套 NV 服务增加数据库、迁移、索引、端点及升级维护负担。当前项目没有必须新建 PG/pgvector 的业务理由。

## G. 许可证与版权合规

| 来源 | 核对结果 | 接入时应做什么 |
| --- | --- | --- |
| EvoOntology 根 `LICENSE` | MIT，Copyright (c) 2026 Meiduo Chong | 复制或分发实质代码时保留版权与完整许可；继续记录上游提交和修改说明 |
| 当前 `backend/app/vendor/evoontology/` | 已有 `LICENSE`、`NOTICE.md`；模型与原文仅末尾空行不同；校验器注明适配 | 维持声明；未来换成包依赖或扩大复制范围时更新清单，不把适配代码写成完全自主原创 |
| NVIDIA 根 `LICENSE` 及文件 SPDX | Apache-2.0 | 复制代码时保留许可及适用版权/通知，显著标记改动；分发若涉及 NOTICE 材料按许可处理 |
| NVIDIA `OPEN_SOURCE_NOTICE`、`THIRD_PARTY_NOTICES.md`、`CONTAINER_THIRD_PARTY_NOTICES.md` | 根仓库包含第三方和容器依赖通知 | 复制单文件与分发整镜像的合规范围不同，按实际引入内容保留相应通知；不能只放一份 Apache 许可就忽略依赖 |
| 模型及工程资料 | 不由以上代码许可证自动授权 | 模型许可、工程资料授权和来源共享边界需独立核查；本报告不替代其授权或法律审查 |

MIT 与 Apache-2.0 允许满足条件的修改和复用，不要求本项目因此新增数据库或开放业务数据；也不构成任意第三方资料可用的证明。[E-license]、[N-license]、[N-notices]。

## H. 推荐的最小可行集成

### H.1 模块级复用清单

| 分类 | 具体模块 | 决定 |
| --- | --- | --- |
| 已直接复用 | Evo `ontology/models.py` | 保留，避免重新设计同类记录模型 |
| 已修改复用 | Evo `validate.py` 引用检查 → 平台 `reference_validation.py` | 保留，但不能把它当语义正确性证明 |
| 可直接调用、未接入 | Evo `EvaluationGate`、`normalize_result()`；NV `semantic/models.py` | 优先接评价门；DTO 是否引入取决于元数据发现是否真正需要 |
| 修改后复用 | Evo `SemanticLayer` + 指定版本导出；NV `extract_term()`、`fk_suggester`、值比对函数 | 保留算法/清洗规则，替换存储、模型和权限边界；新适配必须逐模块测试 |
| 只借鉴或后期隔离 | Evo `EvolutionSession.accept()` / `SemanticStore.publish()`，NV 整体编译/认证服务 | 不直接接管平台发布；完整 NV 仅作为未来独立旁路选项 |
| 必须自研的领域部分 | 同装配对象的来源标识映射、能力/工序适用性、工程版本和单位约束、规划查询评价、正式变更桥接 | 上游没有提供本项目可直接运行的飞机装配实现 |

### H.2 先完成哪一个增量

**下一小步只接 Evo 的配对评价，不再另写一套评价聚合器。**

1. 固定父版本和候选内容哈希，冻结同一份数据/文件引用快照与验证用例，不读取“当前活动版本”作为漂移的评价目标。
2. 新增 `AssemblyEvaluationAdapter`，至少评价：零件的 PDF/数模归属、工序作用对象、设备能力和状态有效性、来源证据是否可定位。真值由人工核实，不能让生成模型自己编答案。
3. 父/候选使用相同用例、相同数据和查询策略，记录版本、映射指纹、用例 ID、参数、查询/结果和错误。评价接口既不能悄悄更新正式图，也不能假装候选已具备尚未实现的字段映射。
4. 直接复用 `EvaluationGate` 聚合结果；先通过引用、SHACL、工程版本及关键用例不回退的硬门禁，再讨论平均分提升。候选没有改进则保留父版本。
5. 人工批准仍仅审核候选。需要发布时另行授权，走平台修订版本、映射预检、原子重建和显式激活；不自动调用 Evo `accept()`。

**NVIDIA 的第一笔实际代码复用**可选为少量字段候选/值比对：先在隔离模块中保留来源与许可证，解除 `utils` 包初始化依赖，接入已有本地模型与证据格式；通过固定快照测试后再决定是否需要整个数据目录服务。不得把复制提案 Prompt 冒充复用了整套 Builder。

### H.3 Parent/Candidate 配对机制如何接 DMO

上游 `EvolutionAdapter.evaluate(subject, cases=None, output_hint=None)` 只规定外部评价协议；`EvaluationGate` 不运行查询也不产生答案。`decide_gt()` 仅比较平均分是否严格增加，单独调用时并不检查两边长度相等、用例对齐、有限数值及关键用例回退。`EvolutionSession._publication_gate()` 另外检查配对 case ID、有限数值和显式 `unacceptable_regressions=false`，但仍依赖评价器提供可信结果。

`decide_judge()` 要求候选获胜数多于父版本且候选无 critical error；`anonymize()` / `decode()` 提供匿名标签帮助，不保证 Judge 的工程判断正确。对已有确定真值的装配查询优先使用真值比较，不能仅由同一个生成模型自评放行。[E5]、[E6]

`EvolutionSession.accept()` 的真实副作用是：validate → 评价门 → `SemanticStore.publish()` → 更新 `active.json` → 推进检查点。因此直接调用会出现“文件活动版本”和“Neo4j DMO 活动版本”两个权威。最小方案只使用它的评价算法/记录思想，不接这条发布路径。

现有 `activation_readiness()` 只能核对映射预检、成功投影指纹和 Outbox 状态；尚未核对配对评价结果。未来桥接要增加候选哈希/评价哈希绑定与完整定义转换，并处理以下缺口：

- 现有父快照没有独立版本化的数据属性模型，属性复用/变更比较不完整；不能据此宣称无损 OWL 演进。
- 现有类/关系 CRUD 不构成全面的“仅允许修改非活动版本”保护；发布前需要统一写保护和变更审计。
- 当前审核在 MySQL 事务外读取 Neo4j 父指纹，不是跨库原子检查；正式发布需要再次核对，并限制并发修改，不能沿用一次旧审核结果。
- 父版本图虽保留，但旧图不会自动得到全部新业务投影；保留版本不等于已经具备任意历史时点的数据回滚。

以上是未来集成前的工程工作，不在本次报告中修改代码。

## 本次实际核查与待验证清单

| 核查项 | 本次观察 | 能证明与不能证明 |
| --- | --- | --- |
| 固定源码与 HEAD | GitHub API、zip 源码和 AST/导入检查；Evo 模型/评价/会话在两个提交间一致 | 路径与签名可定位；不代表最新全仓功能已运行 |
| 当前 Evo 子集来源 | 比对模型/许可，差异仅末尾空行；引用检查有明确修改 | 确认真实复用范围，不是整个 Evo 集成 |
| Evo 固定版测试 | `test_evaluation.py`、`test_validate.py`、`test_runtime.py`、`test_evolution_session.py`、`test_mcp_server.py`：**64 passed** | 隔离临时工作区的上游软件测试，不是本平台配对联测 |
| NV DTO 实测 | Python 3.10.9 从固定源码导入 `RawTableTermsResult`，校验一个术语/字段分配成功 | 单文件在该解释器可执行；不改变上游整包要求 Python >=3.12 的事实 |
| NV 值比对模块导入 | 正常导入 `fk_values` → `utils/__init__.py` → `embedding.py`，缺少 `openai`，失败 | 证明当前不能零适配导入；未为通过测试而安装完整依赖或伪造模块 |
| 平台回归 | 后端 `python -m pytest -q -m "not integration"`：**94 passed, 1 deselected** | 单元/API 回归通过；本次没有重跑会写三库或调用模型的集成测试 |
| 既有真实候选记录 | `experiments/semantic-candidates/` 保留真实模型生成、批准/拒绝、归档和失败记录 | 是前次执行证据，不是本次新实验；脚本审核不是工艺师专业认证 |

仍待验证：NVIDIA 完整安装及本地模型兼容、关系发现的业务准确率、Evo 平台只读 MCP 联调、中文召回、飞机装配配对评价、候选到正式 DMO 的保真转换和发布。当前没有“自动本体发布、正式实例图自动生成、持续自主演化已经完成”的证据。

配套核查记录见 `../experiments/ontology-reuse-audit/audit-2026-11-26.json`。当前候选使用说明及先前真实记录见 `local-ontology-candidates.md` 和 `../experiments/semantic-candidates/README.md`。

## 固定源码索引

以下链接作为上述目录、函数和判断的可复核依据；同一路径未另注 HEAD 时均属于主审固定提交。

- [N1：NVIDIA 编译入口][N1]、[N2：模型 DTO][N2]、[N3：语义外键确认][N3]、[N4：术语与认证路由][N4]、[N5：MCP 工具允许列表][N5]。
- [NVIDIA 元数据提取][N-catalog]、[术语提取][N-term]、[值比对][N-values]、[包初始化][N-init]、[依赖][N-deps]、[MCP 独立包][N-mcp-deps]、[Compose][N-compose]。
- [E1：Evo 记录模型][E1]、[E2：文件版本存储][E2]、[E3：引用验证][E3]、[E4：MCP 分派][E4]、[E5：配对评价门][E5]、[E6：演化会话][E6]。
- [Evo 语义记录 schema][E-schema]、[Builder Skill][E-builder]、[Evolver Skill][E-evolver]、[评价适配协议][E-adapter]、[核心包依赖][E-deps]。

[N1]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/semantic/compile.py
[N2]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/semantic/models.py
[N3]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/semantic/semantic_fk.py
[N4]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/server/terms/router.py
[N5]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/mcp/auto_ontology_mcp/tools.py
[N-catalog]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/catalog/extract.py
[N-term]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/semantic/term_extractor.py
[N-values]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/semantic/fk_values.py
[N-init]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/auto_ontology/utils/__init__.py
[N-deps]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/pyproject.toml
[N-mcp-deps]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/mcp/pyproject.toml
[N-compose]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/docker-compose.yml
[N-new]: https://github.com/NVIDIA/auto-ontology/tree/2aec7013a4d6ef75b29237703f24a53dcc5fd929/auto_ontology/conversations/semantic
[N-diff]: https://github.com/NVIDIA/auto-ontology/compare/c96048c4aefd7a9355647fec2c2518b1d436a536...2aec7013a4d6ef75b29237703f24a53dcc5fd929
[N-license]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/LICENSE
[N-notices]: https://github.com/NVIDIA/auto-ontology/blob/c96048c4aefd7a9355647fec2c2518b1d436a536/THIRD_PARTY_NOTICES.md
[E1]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/ontology/models.py
[E2]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/ontology/store.py
[E3]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/validate.py
[E4]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/runtime/mcp_server.py
[E5]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/evaluation/evaluation.py
[E6]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/evolution/session.py
[E-schema]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/plugins/evoontology-codex/skills/build-ontology/references/ontology-schema.md
[E-builder]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/plugins/evoontology-codex/skills/build-ontology/SKILL.md
[E-evolver]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/plugins/evoontology-codex/skills/evolve-ontology/SKILL.md
[E-adapter]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/evoontology/evolution/adapter.py
[E-deps]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/pyproject.toml
[E-diff]: https://github.com/ruc-datalab/EvoOntology/compare/4c33f9b39a77fdc49391dddaabb299e4de8212f8...607879b7d8668582c9bd0b3193ea15d5496c2d25
[E-license]: https://github.com/ruc-datalab/EvoOntology/blob/4c33f9b39a77fdc49391dddaabb299e4de8212f8/LICENSE
