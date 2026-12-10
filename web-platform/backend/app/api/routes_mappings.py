from fastapi import APIRouter, HTTPException

from app.services.mapping_service import (
    class_mappings,
    delete_class_mapping,
    delete_relation_mapping,
    relation_mappings,
    save_class_mapping,
    save_relation_mapping,
    validate_class_mapping_values,
    validate_relation_mapping_values,
)
from app.services.ontology_version_service import resolve_version
from app.services.projection_service import mapping_preflight

router = APIRouter(prefix="/api/mappings", tags=["mappings"])


@router.get("/classes")
def get_class_mappings(version_id: str | None = None):
    return class_mappings(resolve_version(version_id))


@router.get("/relations")
def get_relation_mappings(version_id: str | None = None):
    return relation_mappings(resolve_version(version_id))


@router.get("/preflight")
def get_mapping_preflight(version_id: str | None = None):
    return mapping_preflight(version_id)


@router.put("/classes/{class_name}")
def put_class_mapping(class_name: str, payload: dict):
    try:
        return save_class_mapping(resolve_version(payload.get("version_id")), class_name, payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc


@router.post("/classes/{class_name}/validate")
def validate_class_mapping(class_name: str, payload: dict):
    try:
        version_id = resolve_version(payload.get("version_id"))
        return validate_class_mapping_values(version_id, class_name, payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc


@router.put("/relations/{rule_id}")
def put_relation_mapping(rule_id: str, payload: dict):
    try:
        return save_relation_mapping(resolve_version(payload.get("version_id")), rule_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc


@router.post("/relations/{rule_id}/validate")
def validate_relation_mapping(rule_id: str, payload: dict):
    try:
        version_id = resolve_version(payload.get("version_id"))
        return validate_relation_mapping_values(version_id, rule_id, payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc


@router.delete("/classes/{class_name}")
def remove_class_mapping(class_name: str, version_id: str | None = None):
    return delete_class_mapping(resolve_version(version_id), class_name)


@router.delete("/relations/{rule_id}")
def remove_relation_mapping(rule_id: str, version_id: str | None = None):
    return delete_relation_mapping(resolve_version(version_id), rule_id)
