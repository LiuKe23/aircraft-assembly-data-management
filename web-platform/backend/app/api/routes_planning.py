from fastapi import APIRouter, HTTPException

from app.models.planning import FactReviewRequest, PlanningSnapshotCreate, ResourceRefreshRequest
from app.services.planning_service import (
    asset_versions,
    create_snapshot,
    get_snapshot,
    list_facts,
    list_objects,
    object_context,
    operation_context,
    resource_context,
    provenance,
    refresh_resource,
    resource_status,
    review_fact,
)

router = APIRouter(prefix="/api/planning", tags=["planning"])


@router.get("/objects")
def get_objects(product_id: str | None = None, object_type: str | None = None):
    return list_objects(product_id, object_type)


@router.get("/objects/{object_id}/context")
def get_object_context(object_id: str):
    result = object_context(object_id)
    if result is None:
        raise HTTPException(status_code=404, detail={"ok": False, "message": f"Assembly object not found: {object_id}"})
    return result


@router.get("/assets/{asset_id}/versions")
def get_asset_versions(asset_id: str, version_code: str | None = None, object_id: str | None = None):
    return asset_versions(asset_id, version_code=version_code, object_id=object_id)


@router.get("/operations/{operation_id}/context")
def get_operation_context(operation_id: str):
    result = operation_context(operation_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Process operation not found")
    return result


@router.get("/resources/{equipment_id}/context")
def get_resource_context(equipment_id: str):
    result = resource_context(equipment_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Equipment not found")
    return result


@router.get("/facts")
def get_facts(object_id: str | None = None, status: str | None = "PENDING"):
    try:
        return list_facts(object_id, status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc


@router.post("/facts/{fact_id}/review")
def post_fact_review(fact_id: str, payload: FactReviewRequest):
    try:
        result = review_fact(fact_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail={"ok": False, "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail={"ok": False, "message": str(exc)}) from exc
    return result


@router.post("/resources/{equipment_id}/refresh")
def post_resource_refresh(equipment_id: str, payload: ResourceRefreshRequest):
    try:
        return refresh_resource(equipment_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail={"ok": False, "message": str(exc)}) from exc


@router.get("/resources/{equipment_id}/status")
def get_resource_status(equipment_id: str):
    return resource_status(equipment_id)


@router.post("/snapshots")
def post_snapshot(payload: PlanningSnapshotCreate):
    try:
        return create_snapshot(payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail={"ok": False, "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail={"ok": False, "message": str(exc)}) from exc


@router.get("/snapshots/{snapshot_id}")
def get_planning_snapshot(snapshot_id: str):
    result = get_snapshot(snapshot_id)
    if result is None:
        raise HTTPException(status_code=404, detail={"ok": False, "message": f"Planning snapshot not found: {snapshot_id}"})
    return result


@router.get("/provenance/{entity_kind}/{entity_id}")
def get_provenance(entity_kind: str, entity_id: str):
    return provenance(entity_kind, entity_id)
