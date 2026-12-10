# 代码审查范围与已知问题

## 审查范围

本分支从 main 创建，带入当前独立 Web 平台的源码快照，主要包括：

- Vue 3 页面、API 客户端与构建配置。
- FastAPI 采集、对象关联、文件访问、审核及本体版本接口。
- JSON-LD 对象输入、兼容 JSON 批次、MySQL/MinIO 写入和 Outbox 投影。
- 版本化迁移、增量租约与重试、原子全量投影和一致性检查。
- 本地 LLM 候选通道及独立审核，不包含正式本体自动发布。
- 单元测试、模拟器、栈检查及必要技术文档。

不包含旧平台文件变更、论文、原始实验产物、数据库快照、大型工程附件、运行日志或真实 .env。
原工作副本及其未提交改动保持不动；本分支的配置示例使用占位符。
模板默认关闭模型后台任务，需要使用候选功能时自行明确启用。

## 已知问题：新对象式输入的附件关联

2026-12-04 的合成上传检查中，JSON-LD 接收了 12 条规范化记录，普通 JSON 接收了 1 条设备档案，
两个附件回读 SHA-256 一致，17 条 Outbox 同步完成，重复提交均幂等。

但增量附件处理会为 assembly_object 和 process_operation 建立 hasAttachment；
活动 DMO-V4 的全量附件关系映射仍只覆盖 task_domain、hole、product_batch。
该样例因此出现两条增量存在、全量期望未包含的附件关联，一致性检查未通过。
审查时重点比较 outbox_service._project_attachment、映射读取与 projection_service 的全量期望。

## 已知问题：产品追溯的标签与路径

新对象产品节点存在于图中，但标签为 DemoEntity/AssemblyObject，object_type 为 PRODUCT。
旧 product_trace 首先匹配 Product 标签，因此新产品的旧追溯接口可能返回 404。
planning 对象上下文可以读取本次产品、零件、操作和文件适用信息。
需要统一本体投影、标签及新旧对象结构的查询路径，不能只用节点 ID 存在判定查询兼容。

## 验证边界

上述结果只来自一组小规模合成上传样例，不是工业性能或真实工程语义的证明。
本分支不删除图边来消除差异，不改变活动本体版本，不声称完整闭环已经全部通过。
本地模型候选接口也不等于已经完成能力问题驱动构建、配对评价和持续演化实验。
论文 E1 仍暂停；本次仅执行隔离单元测试和前端静态构建，不调用模型、不运行真实数据库集成测试。

## 本地验证

本审查副本的实测结果：后端 `94 passed, 1 deselected`；前端 `vue-tsc && vite build` 成功。
前端仍有包体积超过 500 kB 及第三方 PURE 注释提示，未在本次打包中重构。
两个 vendored 上游文件保留原始 EOF 空行，不为消除格式提示修改上游源码或许可证。

```powershell
cd web-platform/backend
python -m pip install -r requirements-dev.txt
python -m pytest -q -m "not integration"
```

```powershell
cd web-platform/frontend
npm ci
npm run build
```

完整运行需要自行配置三库与本体初始数据；历史初始化快照未纳入本次审查分支。
