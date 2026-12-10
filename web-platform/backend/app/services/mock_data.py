SYSTEM_USERS = [
    {"username": "admin", "role": "系统管理员", "modules": "全部模块", "status": "启用"},
    {"username": "planner", "role": "工艺建模人员", "modules": "本体建模 / 映射规则 / 入图校验", "status": "启用"},
    {"username": "inspector", "role": "质量追溯人员", "modules": "图谱查询 / 文件资源 / 追溯分析", "status": "启用"},
]

ACCESS_POLICIES = [
    {"resource": "OntologyVersion", "action": "发布 / 启用", "role": "系统管理员", "control": "角色校验"},
    {"resource": "MappingRule", "action": "编辑 / 校验", "role": "工艺建模人员", "control": "版本约束"},
    {"resource": "ObjectResource", "action": "查看 / 下载", "role": "质量追溯人员", "control": "文件指针授权"},
]

OPERATION_LOGS = [
    {"time": "2026-06-02 16:30:20", "user": "planner", "action": "发布本体版本", "target": "DMO-V1", "result": "成功"},
    {"time": "2026-06-02 16:42:11", "user": "admin", "action": "生成实例图", "target": "data_integration_demo", "result": "成功"},
    {"time": "2026-06-02 17:10:32", "user": "inspector", "action": "查询任务域追溯", "target": "TASK-SRC-003", "result": "成功"},
]

MOCK_GRAPH_NODES = [
    {"id": "PANEL-SRC-003", "label": "批次10123L", "class": "Product", "status": None, "progress": None},
    {"id": "DOMAIN-SRC-003", "label": "任务域来源003", "class": "TaskDomain", "status": None, "progress": None},
    {"id": "TASK-SRC-003", "label": "任务来源003", "class": "Task", "status": "PLANNED", "progress": 0},
    {"id": "E-DRILL-02", "label": "移动制孔机器人", "class": "Equipment", "status": "IDLE", "progress": None},
]

MOCK_GRAPH_EDGES = [
    {"source": "TASK-SRC-003", "target": "PANEL-SRC-003", "relation": "operatesOn"},
    {"source": "DOMAIN-SRC-003", "target": "TASK-SRC-003", "relation": "belongsTo"},
    {"source": "DOMAIN-SRC-003", "target": "E-DRILL-02", "relation": "allocatedTo"},
]
