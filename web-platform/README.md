# 活动翼面装配中心端数据管理系统 Web 平台

这是独立于现有 Streamlit Demo 的前后端分离原型平台。

## 后端

```powershell
cd web-platform\backend
conda run -n dgl python -m pip install -r requirements.txt
conda run -n dgl python -m uvicorn app.main:app --host 127.0.0.1 --port 8010
```

## 前端

```powershell
cd web-platform\frontend
npm install
npm run dev
```

访问：

```text
http://127.0.0.1:5173/
```

## 当前边界

- 独立 Web 平台复用现有 Python 数据管理能力，不修改现有 Streamlit Demo。
- 不修改 MySQL、Neo4j、MinIO 的结构和现有逻辑。
- 本体、映射、资源、图谱查询、任务追溯等接口已接入真实后端服务。
- “同步一次 MySQL 事件”和“生成实例图”是受保护写操作：前端二次确认后会向后端发送 `confirm=true`，后端再调用现有数据管理逻辑执行；未确认时不会误执行。
