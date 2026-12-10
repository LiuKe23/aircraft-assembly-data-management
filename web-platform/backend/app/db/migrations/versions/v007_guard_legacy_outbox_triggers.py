from __future__ import annotations


TRIGGERS = {
    "trg_tasks_ai_sync": """
        CREATE TRIGGER trg_tasks_ai_sync AFTER INSERT ON task FOR EACH ROW
        BEGIN
          IF COALESCE(@skip_sync_outbox, 0)=0 THEN
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task', NEW.taskID, 'INSERT',
              JSON_OBJECT(
                'taskID', NEW.taskID, 'taskCode', NEW.taskCode,
                'productID', NEW.productID, 'planStart', NEW.planStart,
                'planEnd', NEW.planEnd, 'progress', NEW.progress,
                'status', NEW.status, 'parentTaskID', NEW.parentTaskID,
                'taskType', NEW.taskType,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            );
          END IF;
        END
    """,
    "trg_tasks_au_sync": """
        CREATE TRIGGER trg_tasks_au_sync AFTER UPDATE ON task FOR EACH ROW
        BEGIN
          IF COALESCE(@skip_sync_outbox, 0)=0 THEN
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task', NEW.taskID, 'UPDATE',
              JSON_OBJECT(
                'taskID', NEW.taskID, 'taskCode', NEW.taskCode,
                'productID', NEW.productID, 'planStart', NEW.planStart,
                'planEnd', NEW.planEnd, 'progress', NEW.progress,
                'status', NEW.status, 'parentTaskID', NEW.parentTaskID,
                'taskType', NEW.taskType,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            );
          END IF;
        END
    """,
    "trg_tasks_bd_sync": """
        CREATE TRIGGER trg_tasks_bd_sync BEFORE DELETE ON task FOR EACH ROW
        BEGIN
          IF COALESCE(@skip_sync_outbox, 0)=0 THEN
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task', OLD.taskID, 'DELETE',
              JSON_OBJECT(
                'taskID', OLD.taskID, 'taskCode', OLD.taskCode,
                'productID', OLD.productID, 'progress', OLD.progress,
                'status', OLD.status, 'parentTaskID', OLD.parentTaskID,
                'taskType', OLD.taskType,
                'deleted_at', DATE_FORMAT(NOW(3), '%Y-%m-%d %H:%i:%s.%f')
              )
            );
          END IF;
        END
    """,
    "trg_equipment_au_sync": """
        CREATE TRIGGER trg_equipment_au_sync AFTER UPDATE ON equipment FOR EACH ROW
        BEGIN
          IF COALESCE(@skip_sync_outbox, 0)=0 THEN
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Equipment', NEW.equipment_id, 'UPDATE',
              JSON_OBJECT(
                'equipment_id', NEW.equipment_id,
                'equipment_name', NEW.equipment_name,
                'status', NEW.status, 'capability', NEW.capability,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            );
          END IF;
        END
    """,
}


def upgrade(cursor) -> None:
    for name, statement in TRIGGERS.items():
        cursor.execute(f"DROP TRIGGER IF EXISTS `{name}`")
        cursor.execute(statement)
