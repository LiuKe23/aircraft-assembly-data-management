# 飞机装配数据管理与质量追溯

## 项目介绍

这个演示项目用于追溯飞机装配任务涉及的设备、孔位和工艺参数。Neo4j 保存对象之间的关系，MySQL 保存业务明细。查询时先沿图谱找到关联对象，再用对象 ID 调取对应记录。

![本体关系模型与图谱映射](ppt_demo_images/03_本体关系模型与图谱映射.png)

## 跟着一次查询读项目

无需启动数据库即可阅读[联合查询报告](neo4j_mysql_joint_report.md)。对照下面两份查询文件，可以追踪 ID 怎样从图谱传到明细表。

| 步骤 | 文件 | 重点 |
| --- | --- | --- |
| 查关系 | [Cypher 查询](neo4j_mysql_joint_demo.cypher) | 看路径中包含哪些实体，记录节点 ID |
| 取明细 | [SQL 查询](mysql_joint_detail_queries.sql) | 对照关联字段，定位任务、设备与参数 |
| 看同步表现 | [同步测试报告](data_management_demo_output/sync_benchmark_report.md) | 结合测试条件阅读同步结果 |

## 从数据到图谱

1. [数据管理演示](run_data_management_demo.py)展示数据集成过程。[输出目录](data_management_demo_output/)提供本体文件、查询示例和测试记录。
2. [生成脚本](generate_neo4j_import.py)读取本地 `demo_integrated.db`，生成 Cypher 导入文件。
3. [导入脚本](import_neo4j_http.py)通过 HTTP 写入 Neo4j。运行前请核对本地文件路径、连接配置和目标数据库，使用独立演示环境。

进一步阅读可从[新增制孔机器人](extend_new_drill_robot_neo4j.py)入手，对照 [MySQL 扩展脚本](new_drill_robot_extension.sql)查看两端如何描述新增设备。

[返回项目主页](https://github.com/LiuKe23) · [继续阅读装配序列规划](https://github.com/LiuKe23/knowledge-improve)
