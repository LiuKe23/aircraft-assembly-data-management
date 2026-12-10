# 本地模型候选本体：生成、验证与审核

本功能只维护候选，不发布正式本体，也不向正式实例图写数据。人工 APPROVED
表示候选已审核，不表示 DMO-V4 已被修改、替换或激活。当前没有新增前端页面。

## 运行边界

- 复用已有 `http://127.0.0.1:17843` 的 llama.cpp 服务，模型 `qwen3:4b`。
- 模型文件仍在 `D:\DesktopSecretaryModels`，平台不下载、重启或关闭这个服务。
- 模型调用使用 `httpx`，关闭环境代理，只允许配置的回环 HTTP 地址，不使用其他应用的凭据，不回退外部 API。
- 默认温度 0、每片最多输出 1000 token、每次 HTTP 请求超时 600 秒。先执行真实 JSON Schema 能力检查。
- 输入为最多 128 个节点、1 MiB 的内联上下文 JSON-LD；每个任务最多 128 条类型化观察。每片最多 6 条观察，并使用服务的 `/tokenize` 核查保守的 2900 token 提示预算。不静默截断。
- 输入仅为节点与文件元数据。不读取 PDF、STEP、Excel 字节，不解析几何、不接 STAG/OPC UA，不进行业务实例对齐。

## 配置及启动

配置模板在 `backend/.env.example`，可以在本机 `.env` 覆盖：

```dotenv
SEMANTIC_WORKER_ENABLED=true
SEMANTIC_LLM_BASE_URL=http://127.0.0.1:17843/v1
SEMANTIC_LLM_MODEL=qwen3:4b
SEMANTIC_LLM_TIMEOUT_SECONDS=600
SEMANTIC_ARCHIVE_BUCKET=aero-ontology-candidates
```

在项目目录打开终端，执行：

```powershell
cd "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8011
```

若 8011 已有本次后端，不重复启动。若端口被其他程序占用，另选端口并同步修改脚本的
`--base-url`。Swagger 地址为 `http://127.0.0.1:8011/docs`。新迁移 012 只新增三张候选表及迁移登记。
启动沿用原平台的既有检查，不调用本体 prepare、regenerate、activate 或采集接口。

## 完整真实模型演示

```powershell
cd "D:\huifu\ 根目录\New project 3"
python web-platform/tools/simulate_semantic.py --base-url http://127.0.0.1:8011 --decision APPROVED --output web-platform/experiments/semantic-candidates/approved-run.json
python web-platform/tools/simulate_semantic.py --base-url http://127.0.0.1:8011 --decision REJECTED --output web-platform/experiments/semantic-candidates/rejected-run.json
```

脚本构造零件、工序、设备的合成输入，从父本体读取精确类型 IRI，不通过名称自动合并类型。
示例用明确的新关系 targetsPart 演示候选新增；不将它自动等同于父本体中范围不同的 operatesOn。
程序提交任务、轮询、取回全部归档并验证 SHA-256，然后演示审核及重复审核被拒绝。
它还对本机配置所指向的 MySQL 业务表和 Neo4j 全图计算前后摘要。业务数据变化或模型失败会令脚本非零退出。
不能据此证明真实飞机工程知识正确；示例审核人只是软件流程测试，并非真实工程师认证。

生成耗时受当前 CPU、本地模型服务共享负载和输入片数影响。脚本轮询总时限默认 900 秒，
可用 `--timeout` 调整。轮询超时不取消后台任务，也不重复提交；应先查看原任务状态。

## API 与结果

| 方法与路径 | 输入或结果 |
| --- | --- |
| `POST /api/semantic/jobs` | `document`、`goal`、`parent_version_id`（默认 DMO-V4）；返回 202、job_id |
| `GET /api/semantic/jobs/{job_id}` | 状态、完整输入、父版本快照、模型配置、提示词版本、每次调用原文、错误、候选编号 |
| `POST /api/semantic/jobs/{job_id}/retry` | 只允许 FAILED，创建新任务和新编号，不覆盖原失败证据 |
| `GET /api/semantic/candidates/{candidate_id}` | 候选、证据、差异、验证、归档定位和审核记录 |
| `POST /api/semantic/candidates/{candidate_id}/review` | `decision` 为 APPROVED/REJECTED，`reviewer`、`confirm:true`；拒绝须有 reason |
| `GET /api/semantic/candidates/{candidate_id}/artifacts/{kind}` | kind 为 jsonld、owl、report、shapes，读取 MinIO 并核对归档哈希 |

提交示意（完整上下文与节点参考演示脚本）：

```json
{
  "document": {
    "@context": {"@vocab": "http://example.org/aircraft-assembly#"},
    "@id": "urn:semantic:submission-001",
    "@graph": [
      {"@id": "urn:part:PART-01", "@type": "Part", "diameterMm": 6.25}
    ]
  },
  "goal": "整理离线制孔工艺规划所需的概念与属性",
  "parent_version_id": "DMO-V4"
}
```

这里的 JSON-LD 是独立发现输入，允许观察正式采集白名单之外的概念与字段；不等于这些字段
已经获得业务落库权限。模型只能提出被输入证据支持的主张，不能生成 SQL、DDL 或自动修改工具。

## 验证如何分层

1. JSON-LD：只允许内联上下文，禁止远程加载；展开类型、属性和节点引用，拒绝未声明引用及重复身份。
2. Pydantic：校验模型输出的类、属性、关系、层级和约束结构。
3. 证据：回查 JSON Pointer，核对指针对应的原始类型、属性数据类型或关系两端，不只检查“指针存在”。
4. EvoOntology：将候选转换为上游五类记录，通过原始模型及适配的跨记录引用检查；不调用上游版本发布逻辑。
5. RDF/OWL 与 SHACL：生成 Turtle OWL、JSON-LD 及 SHACL shapes，回读语法并验证源数据。
6. 差异与人工审核：标出新增、精确 IRI 复用、标签修改、Domain/Range 冲突和疑似同名概念。不同 IRI 不自动合并。

经常出现的字段不被自动设为必填；没有显式证据的基数、层级或工程规则会被拒绝。
父本体的数据属性尚未独立版本化，所以报告明确保留“不能完整判断属性复用”的限制。
候选遗漏某类不表示删除原本体中的该类。模型置信度不代表经统计校准的正确概率。

任务状态为 PENDING → RUNNING → SUCCEEDED/FAILED；候选状态为 INVALID 或
PENDING_REVIEW → APPROVED/REJECTED。无效候选仍保留证据与报告，但不能审核通过。
审核需父版本指纹仍一致；父版本变化后重新提交任务以再次比较、验证。
当前不提供审核结果原地修改、不发布新版本，也不宣称完成自动本体演化。

## 持久化与恢复

- MySQL：`semantic_jobs`、`ontology_candidates`、`ontology_candidate_reviews`。
- Neo4j：仅只读查询父本体及映射；不创建版本、类、关系或实例。
- MinIO：独立 bucket 的 `candidates/{candidate_id}/`，不登记到业务 `minio_objects/object_bindings`，不产生 Outbox。
- 后台线程使用 MySQL advisory lock，跨后端进程只允许一个语义 worker。锁持有到模型调用、归档和提交结束。
- worker 中断后，新锁持有者把未完成 RUNNING 任务标 FAILED，要求显式重试。PENDING 任务继续处理。
- 显式重试可调用 retry API，或给演示脚本传 `--retry-job 原任务编号`；会保留旧任务，重新生成新候选。
- 文件归档失败时清理本候选上传对象，不创建待审核候选；清理异常记录在任务调用日志中。
- 提交确认丢失或数据库不可达时不贸然删除可能已引用的归档，保留归档意图以便核查。
- 日志在 `backend/logs/`，不写入凭据；该平台仍是本机原型，未增加真实登录、RBAC 或工程授权认证。

## 开源来源

EvoOntology MIT 子集与适配说明在 `backend/app/vendor/evoontology/NOTICE.md`。
NVIDIA Auto Ontology 仅作流程设计参考，没有复制代码、安装其服务或引入 PostgreSQL。
第三方模型与运行程序继续由原应用管理。
