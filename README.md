# 飞机装配多源异构数据集成平台

Vue 3 + FastAPI 数据管理原型，使用 MySQL 管理业务事实、MinIO 保存文件、Neo4j 组织本体投影。

- [平台说明与启动方法](web-platform/README.md)
- [统一 JSON-LD 输入契约](web-platform/docs/jsonld-event-ingest-contract.md)
- [审查范围与已知问题](web-platform/docs/code-review-notes.md)

本分支用于代码审查；本次提交与建 PR 操作不自动合并、不执行数据库写入，也不恢复模型实验。
PR 的变更范围为独立 Web 平台及本文档；原有旧平台文件不作修改。
历史数据库快照、大型工程附件、论文、实验运行记录及真实凭据不在本次变更中。
