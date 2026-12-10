from fastapi import APIRouter

from app.services.outbox_service import sync_mysql_once as run_sync_mysql_once
from app.services.sync_service import update_task_equipment_status_demo as run_update_task_equipment_status_demo

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.post("/mysql-once")
def sync_mysql_once(payload: dict | None = None):
    return run_sync_mysql_once(confirm=bool((payload or {}).get("confirm")))


@router.post("/task-equipment-demo")
def update_task_equipment_status_demo(payload: dict | None = None):
    return run_update_task_equipment_status_demo(confirm=bool((payload or {}).get("confirm")))
