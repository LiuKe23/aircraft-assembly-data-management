from fastapi import APIRouter

from app.services.ingest_service import consistency_check
from app.services.resource_service import summary, sync_events

router = APIRouter(prefix="/api/resources", tags=["resources"])


@router.get("/summary")
def get_summary():
    return summary()


@router.get("/sync-events")
def get_sync_events(limit: int = 30):
    return sync_events(limit)


@router.get("/consistency-check")
def get_consistency_check(batch_id: str | None = None, submission_iri: str | None = None):
    return consistency_check(batch_id=batch_id, submission_iri=submission_iri)
