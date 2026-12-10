# 本地启动与运维指南

本文档说明如何在 Windows 本机打开、验证和关闭活动翼面装配中心端数据管理系统。当前运行方式为：

- MySQL 8.0：Docker 容器 `aircraft-mysql-local`
- Neo4j 4.4：Docker 容器 `aircraft-neo4j-local`
- MinIO：Docker 容器 `aircraft-minio-local`
- FastAPI：本机 Python 进程，端口 `8010`
- Vue/Vite：本机 Node.js 进程，端口 `5173`
- 业务数据：由 `simulate_ingest.py` 模拟生成，不使用本机 MySQL 服务

## 1. 目录与端口

### 1.1 项目目录

```text
D:\huifu\ 根目录\New project 3
└─ web-platform
   ├─ backend       FastAPI 后端
   ├─ frontend      Vue 前端
   ├─ tools         状态检查和模拟采集器
   └─ docs          项目文档
```

### 1.2 Docker 数据目录

三个数据库使用 D 盘 bind mount，不使用 Docker 隐式数据卷：

```text
D:\huifu\ 根目录\aircraft-assembly-docker-data\mysql
D:\huifu\ 根目录\aircraft-assembly-docker-data\neo4j\data
D:\huifu\ 根目录\aircraft-assembly-docker-data\neo4j\logs
D:\huifu\ 根目录\aircraft-assembly-docker-data\neo4j\import
D:\huifu\ 根目录\aircraft-assembly-docker-data\neo4j\plugins
D:\huifu\ 根目录\aircraft-assembly-docker-data\minio
```

Docker 镜像层由 Docker Desktop 的 WSL 虚拟磁盘管理。数据库实际内容使用上面的 D 盘目录。

### 1.3 服务端口

| 服务 | 地址 | 作用 |
| --- | --- | --- |
| Vue | `http://127.0.0.1:5173` | 项目主界面 |
| FastAPI | `http://127.0.0.1:8010` | 后端 API |
| Swagger | `http://127.0.0.1:8010/docs` | API 调试页面 |
| MySQL | `localhost:3306` | 结构化业务事实主库 |
| Neo4j Browser | `http://127.0.0.1:7474` | 图数据库管理界面 |
| Neo4j Bolt | `bolt://localhost:7693` | 后端图数据库连接 |
| MinIO API | `http://127.0.0.1:9000` | 对象存储 API |
| MinIO Console | `http://127.0.0.1:9001` | 对象存储管理界面 |

## 2. 日常打开项目

每次开机后按本节顺序操作。首次安装请先阅读第 6 节。

### 2.1 启动 Docker 数据库

1. 打开 Docker Desktop。
2. 等待 Docker Desktop 显示 Engine running。
3. 打开 PowerShell，执行：

```powershell
  docker start aircraft-mysql-local aircraft-neo4j-local aircraft-minio-local
docker ps --filter "name=aircraft-"
```

三个容器均应显示 `Up`。它们已经配置 `restart unless-stopped`，Docker Desktop 正常重启时通常会自动恢复；显式执行 `docker start` 可以确认状态。

### 2.2 启动 FastAPI 后端

打开一个新的 PowerShell 窗口：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m app.db.migrations
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

看到下面的提示表示后端启动成功：

```text
Uvicorn running on http://127.0.0.1:8010
```

后端窗口需要保持打开。启动时会检查 MySQL 迁移、恢复过期采集批次，并确认 Neo4j 索引和约束。

前台启动时，Uvicorn 日志直接显示在当前终端。需要重定向或后台启动时，标准输出和错误日志统一写入 `D:\huifu\ 根目录\New project 3\web-platform\backend\logs\`，不要再在 `backend/` 根目录生成日志文件。

### 2.3 启动 Vue 前端

再打开一个 PowerShell 窗口：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\frontend"
npm run dev
```

看到 Vite 输出 `http://127.0.0.1:5173` 后保持窗口打开。

### 2.4 打开页面

在浏览器访问：

```text
http://127.0.0.1:5173
```

需要查看或调试接口时访问：

```text
http://127.0.0.1:8010/docs
```

需要在编辑器中打开源码时：

```powershell
code "D:\huifu\ 根目录\New project 3"
```

## 3. 验证系统状态

在第三个 PowerShell 窗口执行：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
python web-platform\tools\check_stack.py --require-apps
```

MySQL、Neo4j、MinIO、FastAPI 和 Vue 五项都应显示 `"ok": true`。也可以打开前端“数据资源管理”页面查看三库状态、最近采集批次和一致性结果。

## 4. 生成并导入模拟数据

模拟采集器通过 FastAPI 提交数据，不直接写数据库。正式入口使用 JSON-LD 事件文档和 DMO-V4 本地上下文；带文件时外层使用 multipart，`document` 放 JSON-LD 文本，附件以二进制上传。旧 `/api/ingest/batches` 普通 JSON manifest 仍作为兼容入口。

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
$batchId = "INGEST-DEMO-" + (Get-Date -Format "yyyyMMdd-HHmmss")
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id $batchId `
  --records 3 `
  --with-files `
  --sync-after-submit `
  --verify
```

成功结果应满足：

```text
ok = true
minio_written > 0
outbox_events > 0
failed = 0
dead = 0
```

数据路由结果：

- 任务、设备、孔质量和过程采样写入 MySQL。
- 图片、文档和数模附件写入 MinIO。
- MySQL 保存 `minio_objects` 和 `object_bindings` 文件指针。
- `sync_outbox` 增量事件同步为 Neo4j 语义节点与关系。
- `--verify` 会继续检查批次状态、逐项一致性和 `product_id` 产品中心追溯结果。

重复提交相同根 `@id` 和相同内容时会返回幂等结果，不重复写入。需要生成新提交时应使用新的提交编号。

### 提交规划数据

先确认 DMO-V4 已激活。模拟器会生成规划对象、操作、参数、设备状态、候选事实、数模和工艺文档，并默认以 JSON-LD 事件文档表达：

```powershell
$batchId = "INGEST-JSONLD-" + (Get-Date -Format "yyyyMMdd-HHmmss")
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id $batchId `
  --planning `
  --sync-after-submit `
  --verify
```

模拟器会自动采用 multipart，因为规划数据包含二进制附件。上下文由 `GET /api/ingest/events/context` 提供。旧 JSON-LD 批次清单不再支持；需要验证普通 JSON 兼容入口时使用 `--legacy-batch-api`。

## 5. 查询与一致性检查

### 5.1 查看采集批次

```text
GET http://127.0.0.1:8010/api/ingest/batches
GET http://127.0.0.1:8010/api/ingest/batches/{batch_id}
```

### 5.2 检查三库一致性

```text
GET http://127.0.0.1:8010/api/resources/consistency-check
GET http://127.0.0.1:8010/api/resources/consistency-check?batch_id={batch_id}
GET http://127.0.0.1:8010/api/trace/products
GET http://127.0.0.1:8010/api/trace/product/{product_id}
```

正常情况下应满足：

- `ok=true`
- outbox 的 `pending/processing/failed/dead` 均为 0
- MinIO `missing/mismatched/staging_objects` 均为空
- Neo4j `missing_entities/missing_event_markers` 均为空

### 5.3 验证映射驱动的增量投影

在“本体与图谱建模”中进入一个修订版本，新增类或关系映射时同时配置：

- `增量事件类型`：与 `sync_outbox.entity_type` 一致，可填写多个逗号分隔值。
- `事件过滤字段`：MySQL 查询中用于与事件 `entity_id` 比较的字段，例如 `r.report_id`。

来源事实必须先写入 MySQL，并在同一事务中生成 Outbox 事件。执行 `POST /api/sync/mysql-once` 后，返回结果中的 `projection` 会列出匹配的类映射、关系映射以及实际生成的节点和关系数量。Neo4j 中的 `OutboxEvent` 同时保存 `projection_mode`、`mapped_nodes` 和 `mapped_relationships`，用于验证该事件是由核心兼容投影、映射投影或二者共同完成。

### 5.4 发布和重建 DMO-V3

首次部署 DMO-V3 时执行：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
python web-platform\tools\release_dmo_v3.py --confirm
```

然后在“数据资源管理”页面选择 DMO-V3。只有映射预检通过时，“重建本体实例图”按钮才可用。重建成功后，在“本体与图谱建模”页面显式启用 DMO-V3。平台会检查最近投影指纹和 Outbox 状态，不满足条件时拒绝启用。

### 5.5 运行测试

普通测试不会连接或修改 Docker 三库：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m pytest -m "not integration" -q
```

只有准备好可写的独立测试数据后，才运行三库集成测试：

```powershell
$env:RUN_PIPELINE_INTEGRATION = "1"
python -m pytest -m integration -q
```

### 5.6 发布 DMO-V4 并体验规划数据工作台

先确保 Docker 三库和 FastAPI 已启动，再准备并重建 DMO-V4。此步骤保留 DMO-V3，不会自动激活 V4：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
python web-platform\tools\release_dmo_v4.py --confirm
```

查看结果中的 `activation_readiness.ok`。仅为 `true` 时显式激活：

```powershell
python web-platform\tools\release_dmo_v4.py --confirm --activate
```

激活后提交一批规划模拟数据：

```powershell
$batchId = "INGEST-PLAN-" + (Get-Date -Format "yyyyMMdd-HHmmss")
python web-platform\tools\simulate_ingest.py `
  --base-url http://127.0.0.1:8010 `
  --submission-id $batchId `
  --planning `
  --sync-after-submit
```

打开 `http://127.0.0.1:5173/planning`，选择装配对象后可查看多对象操作、数模/工艺文档版本、参数、候选事实和设备状态。候选事实必须人工确认后才进入 Neo4j；资源状态刷新使用确定性的本地模拟适配器。确认快照前，先审核当前对象层级内的待确认事实，并选择操作要求的参数版本和新鲜资源状态。快照创建后不可覆盖。

新增接口位于 `/api/planning`，可以通过 `http://127.0.0.1:8010/docs` 查看契约。V10 迁移会在 FastAPI 启动时自动应用，也可在启动前运行 `python -m app.db.migrations`。

## 6. 首次安装或重新创建环境

只有新电脑、Docker 容器被删除或依赖目录丢失时才需要执行本节。

### 6.1 基础软件

确认已经安装 Docker Desktop、Python 3.10、Node.js、npm 和 Git：

```powershell
docker version
python --version
node --version
npm --version
git --version
```

### 6.2 停用本机 MySQL 服务

项目使用 Docker MySQL 的 `3306`，本机 `MySQL80` 不参与运行。以管理员身份打开 PowerShell：

```powershell
Stop-Service MySQL80 -Force
Set-Service MySQL80 -StartupType Manual
```

如果系统没有 `MySQL80` 服务，可忽略该步骤。

### 6.3 创建 D 盘数据目录

```powershell
$base = "D:\huifu\ 根目录\aircraft-assembly-docker-data"
New-Item -ItemType Directory -Force -Path `
  "$base\mysql", `
  "$base\neo4j\data", `
  "$base\neo4j\logs", `
  "$base\neo4j\import", `
  "$base\neo4j\plugins", `
  "$base\minio"
```

### 6.4 准备本地配置

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

编辑 `.env`，保证以下端口不变，并设置自己的密码：

```dotenv
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=data_integration_demo
NEO4J_URI=bolt://localhost:7693
NEO4J_USER=neo4j
MINIO_ENDPOINT=localhost:9000
MINIO_SECURE=false
```

Neo4j 初始密码至少 8 位。`.env` 是本机配置，不应提交到 Git。

### 6.5 创建三个 Docker 容器

下面命令中的密码必须与 `backend/.env` 一致：

```powershell
$mysqlPassword = Read-Host "MySQL root password"
$neo4jPassword = Read-Host "Neo4j password (at least 8 characters)"
$minioUser = Read-Host "MinIO access key"
$minioPassword = Read-Host "MinIO secret key (at least 8 characters)"

docker pull mysql:8.0
docker pull neo4j:4.4
docker pull minio/minio:latest

docker run -d --name aircraft-mysql-local `
  --restart unless-stopped `
  -p 3306:3306 `
  -e "MYSQL_ROOT_PASSWORD=$mysqlPassword" `
  -e "MYSQL_DATABASE=data_integration_demo" `
  --mount "type=bind,source=D:/huifu/ 根目录/aircraft-assembly-docker-data/mysql,target=/var/lib/mysql" `
  mysql:8.0 `
  --character-set-server=utf8mb4 `
  --collation-server=utf8mb4_0900_ai_ci

docker run -d --name aircraft-neo4j-local `
  --restart unless-stopped `
  -p 7474:7474 `
  -p 7693:7687 `
  -e "NEO4J_AUTH=neo4j/$neo4jPassword" `
  --mount "type=bind,source=D:/huifu/ 根目录/aircraft-assembly-docker-data/neo4j/data,target=/data" `
  --mount "type=bind,source=D:/huifu/ 根目录/aircraft-assembly-docker-data/neo4j/logs,target=/logs" `
  --mount "type=bind,source=D:/huifu/ 根目录/aircraft-assembly-docker-data/neo4j/import,target=/var/lib/neo4j/import" `
  --mount "type=bind,source=D:/huifu/ 根目录/aircraft-assembly-docker-data/neo4j/plugins,target=/plugins" `
  neo4j:4.4

docker run -d --name aircraft-minio-local `
  --restart unless-stopped `
  -p 9000:9000 `
  -p 9001:9001 `
  -e "MINIO_ROOT_USER=$minioUser" `
  -e "MINIO_ROOT_PASSWORD=$minioPassword" `
  --mount "type=bind,source=D:/huifu/ 根目录/aircraft-assembly-docker-data/minio,target=/data" `
  minio/minio:latest server /data --console-address :9001
```

检查容器：

```powershell
docker ps --filter "name=aircraft-"
```

### 6.6 安装项目依赖

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m pip install -r requirements.txt
python -m app.db.migrations

Set-Location "D:\huifu\ 根目录\New project 3\web-platform\frontend"
npm install
```

随后返回第 2 节启动后端和前端。

## 7. 停止与重新启动

在后端和前端 PowerShell 窗口中分别按 `Ctrl+C`。停止数据库容器：

```powershell
docker stop aircraft-mysql-local aircraft-neo4j-local aircraft-minio-local
```

重新启动数据库容器：

```powershell
docker restart aircraft-mysql-local aircraft-neo4j-local aircraft-minio-local
```

停止容器不会删除 D 盘数据。不要使用 `docker rm` 或删除 `D:\huifu\ 根目录\aircraft-assembly-docker-data`，除非已经确认要销毁数据库数据。

## 8. 常见故障

### 8.1 `ModuleNotFoundError: No module named 'app'`

启动目录不对。必须先进入后端目录：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3\web-platform\backend"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

### 8.2 找不到 `simulate_ingest.py`

必须从项目根目录运行：

```powershell
Set-Location "D:\huifu\ 根目录\New project 3"
python web-platform\tools\simulate_ingest.py --help
```

### 8.3 `3306` 端口被占用

```powershell
Get-NetTCPConnection -LocalPort 3306 -State Listen
Get-Service MySQL80 -ErrorAction SilentlyContinue
```

如果 `MySQL80` 正在运行，以管理员权限停止它，再启动 `aircraft-mysql-local`。

### 8.4 Docker 容器启动后退出

```powershell
docker ps -a --filter "name=aircraft-"
docker logs --tail 100 aircraft-mysql-local
docker logs --tail 100 aircraft-neo4j-local
docker logs --tail 100 aircraft-minio-local
```

常见原因包括端口冲突、`.env` 密码与容器密码不一致，以及 Neo4j 初始密码不足 8 位。

### 8.5 前端能打开但接口失败

```powershell
Invoke-WebRequest http://127.0.0.1:8010 -UseBasicParsing
```

前端默认把 `/api` 代理到 `http://127.0.0.1:8010`。如需改端口，修改 `frontend/.env` 中的 `VITE_API_PROXY_TARGET` 后重启 Vite。

### 8.6 验证数据确实在 D 盘

```powershell
docker inspect aircraft-mysql-local --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}'
docker inspect aircraft-neo4j-local --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}'
docker inspect aircraft-minio-local --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}'
```

输出中的 `Source` 都应以 `D:/huifu/ 根目录/aircraft-assembly-docker-data` 开头。

## 9. 推荐操作顺序

```text
打开 Docker Desktop
  -> 启动三个 aircraft-* 容器
  -> 启动 FastAPI 8010
  -> 启动 Vue 5173
  -> 运行 check_stack.py
  -> 浏览器打开 5173
  -> 需要新数据时运行 simulate_ingest.py
```
