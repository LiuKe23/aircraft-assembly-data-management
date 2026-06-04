from fastapi import APIRouter

from app.core.config import settings
from app.services.mapping_service import (
    class_mappings,
    delete_class_mapping,
    delete_relation_mapping,
    relation_mappings,
    save_class_mapping,
    save_relation_mapping,
)

router = APIRouter(prefix="/api/mappings", tags=["mappings"])


@router.get("/classes")
def get_class_mappings(version_id: str = settings.ontology_version_id):
    return class_mappings(version_id)


@router.get("/relations")
def get_relation_mappings(version_id: str = settings.ontology_version_id):
    return relation_mappings(version_id)


@router.put("/classes/{class_name}")
def put_class_mapping(class_name: str, payload: dict):
    return save_class_mapping(payload.get("version_id") or settings.ontology_version_id, class_name, payload)


@router.put("/relations/{rule_id}")
def put_relation_mapping(rule_id: str, payload: dict):
    return save_relation_mapping(payload.get("version_id") or settings.ontology_version_id, rule_id, payload)


@router.delete("/classes/{class_name}")
def remove_class_mapping(class_name: str, version_id: str = settings.ontology_version_id):
    return delete_class_mapping(version_id, class_name)


@router.delete("/relations/{rule_id}")
def remove_relation_mapping(rule_id: str, version_id: str = settings.ontology_version_id):
    return delete_relation_mapping(version_id, rule_id)
