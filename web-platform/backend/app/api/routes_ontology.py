from fastapi import APIRouter

from app.core.config import settings
from app.services.ontology_service import (
    add_class,
    add_relation,
    activate_version,
    classes,
    complete_revision,
    discard_revision,
    publish_version,
    relations,
    set_class_active,
    set_relation_active,
    soft_delete_class,
    soft_delete_relation,
    update_class,
    update_relation,
    validation,
    versions,
)

router = APIRouter(prefix="/api/ontology", tags=["ontology"])


@router.get("/versions")
def get_versions():
    return versions()


@router.get("/classes")
def get_classes(version_id: str = settings.ontology_version_id):
    return classes(version_id)


@router.get("/relations")
def get_relations(version_id: str = settings.ontology_version_id):
    return relations(version_id)


@router.get("/validation")
def get_validation(version_id: str = settings.ontology_version_id):
    return validation(version_id)


@router.post("/versions")
def post_version(payload: dict):
    return publish_version(
        payload.get("source_version") or settings.ontology_version_id,
        payload.get("version_id") or "",
        payload.get("description") or "",
    )


@router.post("/versions/{version_id}/activate")
def post_activate_version(version_id: str):
    return activate_version(version_id)


@router.post("/versions/{version_id}/complete")
def post_complete_revision(version_id: str):
    return complete_revision(version_id)


@router.delete("/versions/{version_id}/revision")
def delete_revision(version_id: str):
    return discard_revision(version_id)


@router.post("/versions/{version_id}/discard")
def post_discard_revision(version_id: str):
    return discard_revision(version_id)


@router.post("/classes")
def post_class(payload: dict):
    return add_class(
        payload.get("version_id") or settings.ontology_version_id,
        payload.get("name") or "",
        payload.get("label") or "",
        payload.get("comment") or "",
    )


@router.patch("/classes/{name}/active")
def patch_class_active(name: str, payload: dict):
    return set_class_active(payload.get("version_id") or settings.ontology_version_id, name, bool(payload.get("active")))


@router.put("/classes/{name}")
def put_class(name: str, payload: dict):
    return update_class(
        payload.get("version_id") or settings.ontology_version_id,
        name,
        payload.get("label") or "",
        payload.get("comment") or "",
        payload.get("active") if "active" in payload else None,
    )


@router.delete("/classes/{name}")
def delete_class(name: str, version_id: str = settings.ontology_version_id):
    return soft_delete_class(version_id, name)


@router.post("/relations")
def post_relation(payload: dict):
    return add_relation(
        payload.get("version_id") or settings.ontology_version_id,
        payload.get("rule_id") or "",
        payload.get("name") or "",
        payload.get("label") or "",
        payload.get("domain") or "",
        payload.get("range") or "",
        payload.get("comment") or "",
    )


@router.patch("/relations/{rule_id}/active")
def patch_relation_active(rule_id: str, payload: dict):
    return set_relation_active(payload.get("version_id") or settings.ontology_version_id, rule_id, bool(payload.get("active")))


@router.put("/relations/{rule_id}")
def put_relation(rule_id: str, payload: dict):
    return update_relation(
        payload.get("version_id") or settings.ontology_version_id,
        rule_id,
        payload.get("name") or "",
        payload.get("label") or "",
        payload.get("domain") or "",
        payload.get("range") or "",
        payload.get("comment") or "",
        payload.get("active") if "active" in payload else None,
    )


@router.delete("/relations/{rule_id}")
def delete_relation(rule_id: str, version_id: str = settings.ontology_version_id):
    return soft_delete_relation(version_id, rule_id)
