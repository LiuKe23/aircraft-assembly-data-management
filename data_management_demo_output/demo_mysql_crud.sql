-- SQLyog 演示：MySQL 是业务主库，Neo4j 由后台 worker 实时同步
USE data_integration_demo;

-- 1. 修改设备状态：Neo4j 的 Equipment.status 应实时变化
SELECT equipment_id, equipment_name, status, updated_at
FROM equipment_catalog
WHERE equipment_id='E-DRILL-02';

UPDATE equipment_catalog
SET status='BUSY'
WHERE equipment_id='E-DRILL-02';

UPDATE equipment_catalog
SET status='IDLE'
WHERE equipment_id='E-DRILL-02';

-- 2. 修改任务进度：Neo4j 的 Task.progress/status 应实时变化
SELECT taskID, taskCode, productID, parentTaskID, taskType, target_id, progress, status, updated_at
FROM tasks
WHERE taskID='T-HG-001';

UPDATE tasks
SET progress=35, status='RUNNING'
WHERE taskID='T-HG-001';

SELECT event_id, entity_type, entity_id, operation, payload_json, sync_status, latency_ms
FROM sync_outbox
ORDER BY event_id DESC
LIMIT 10;

-- 3. 增加孔组任务：Neo4j 出现 T-DEMO-LIVE 节点
INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, factStart, factEnd,
                  progress, status, parentTaskID, taskType, target_id)
VALUES('T-DEMO-LIVE', 'TK-DEMO-LIVE', 'PROD-DEMO-A', '2026-05-24', '2026-05-24',
       NULL, NULL, 5, 'PLANNED', 'TG-PANEL-001', 'Task', 'HG-A-001');

-- 4. 修改新任务：Neo4j 节点属性同步变化
UPDATE tasks
SET progress=80, status='RUNNING'
WHERE taskID='T-DEMO-LIVE';

-- 5. 删除任务：Neo4j 物理删除该临时任务节点，展示“减少任务节点”
DELETE FROM tasks
WHERE taskID='T-DEMO-LIVE';
