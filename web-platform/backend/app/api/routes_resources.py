from fastapi import APIRouter

from app.services.resource_service import summary, sync_events

router = APIRouter(prefix="/api/resources", tags=["resources"])


@router.get("/summary")
def get_summary():
    return summary()


@router.get("/sync-events")
def get_sync_events(limit: int = 30):
    return sync_events(limit)
