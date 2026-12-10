from __future__ import annotations

from typing import Callable

import mysql.connector

from app.services.legacy.data_access import mysql_config


def _run_write_operation(operation_name: str, fn: Callable[[], dict]) -> dict:
    try:
        return fn()
    except Exception as exc:
        return {
            "executed": False,
            "operation": operation_name,
            "error": str(exc),
            "message": f"{operation_name}执行失败：{exc}",
        }


def sync_mysql_once(confirm: bool = False) -> dict:
    from app.services.outbox_service import sync_mysql_once as sync_outbox_once

    return sync_outbox_once(confirm=confirm)


def regenerate_graph(confirm: bool = False, version_id: str | None = None) -> dict:
    from app.services.projection_service import regenerate_graph as regenerate_projection

    return regenerate_projection(confirm=confirm, version_id=version_id)


def update_task_equipment_status_demo(confirm: bool = False) -> dict:
    if confirm is not True:
        return {"executed": False, "message": "该操作会修改 MySQL 任务进度和设备状态，需要确认后执行。"}

    def _operation() -> dict:
        conn = mysql.connector.connect(**mysql_config())
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT taskID, progress, status
                FROM task
                WHERE taskType='MAIN' OR taskType IS NULL
                ORDER BY taskID
                LIMIT 1
                """
            )
            task = cursor.fetchone()
            if not task:
                raise RuntimeError("没有可更新的任务，请先运行模拟采集器提交数据。")

            old_progress = int(task.get("progress") or 0)
            new_progress = 0 if old_progress >= 100 else min(old_progress + 25, 100)
            new_task_status = "DONE" if new_progress >= 100 else "RUNNING"
            cursor.execute(
                """
                UPDATE task
                SET progress=%s, status=%s, updated_at=NOW()
                WHERE taskID=%s AND (taskType='MAIN' OR taskType IS NULL)
                """,
                (new_progress, new_task_status, task["taskID"]),
            )

            cursor.execute(
                """
                SELECT equipment_id, status
                FROM equipment
                ORDER BY equipment_id
                LIMIT 1
                """
            )
            equipment = cursor.fetchone()
            if not equipment:
                raise RuntimeError("没有可更新的设备，请先运行模拟采集器提交数据。")
            next_equipment_status = "BUSY" if equipment.get("status") != "BUSY" else "IDLE"
            cursor.execute(
                """
                UPDATE equipment
                SET status=%s, updated_at=NOW()
                WHERE equipment_id=%s
                """,
                (next_equipment_status, equipment["equipment_id"]),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

        from app.services.outbox_service import sync_mysql_once as sync_outbox_once

        sync_result = sync_outbox_once(confirm=True)
        return {
            "executed": True,
            "message": (
                f"已更新 MySQL：任务 {task['taskID']} 进度 {old_progress}->{new_progress}，"
                f"设备 {equipment['equipment_id']} 状态 {equipment.get('status')}->{next_equipment_status}；"
                f"并同步 {sync_result.get('synced', 0)} 条事件到 Neo4j。"
            ),
            "task_id": task["taskID"],
            "progress_before": old_progress,
            "progress_after": new_progress,
            "task_status": new_task_status,
            "equipment_id": equipment["equipment_id"],
            "equipment_status_before": equipment.get("status"),
            "equipment_status_after": next_equipment_status,
            "sync": sync_result,
        }

    return _run_write_operation("演示同步任务进度和设备状态", _operation)
