from fastapi import APIRouter, HTTPException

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
from app.services.ontology_version_service import active_version, resolve_version
from app.services.ontology_v4_release_service import prepare_dmo_v4

router = APIRouter(prefix="/api/ontology", tags=["ontology"])


@router.get("/versions")
def get_versions():
    return versions()


@router.get("/active-version")
def get_active_version():
    try:
        return active_version()
    except Exception as exc:
        raise HTTPException(status_code=409, detail={"ok": False, "message": str(exc)}) from exc


@router.post("/dmo-v4/prepare")
def post_prepare_dmo_v4(payload: dict | None = None):
    body = payload or {}
    return prepare_dmo_v4(confirm=bool(body.get("confirm")))


@router.get("/classes")
def get_classes(version_id: str | None = None):
    return classes(resolve_version(version_id))


@router.get("/relations")
def get_relations(version_id: str | None = None):
    return relations(resolve_version(version_id))


@router.get("/validation")
def get_validation(version_id: str | None = None):
    return validation(resolve_version(version_id))


@router.post("/versions")
def post_version(payload: dict):
    return publish_version(
        resolve_version(payload.get("source_version")),
        payload.get("version_id") or "",
        payload.get("description") or "",
    )


@router.post("/versions/{version_id}/activate")
def post_activate_version(version_id: str, payload: dict | None = None):
    return activate_version(version_id, confirm=bool((payload or {}).get("confirm")))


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
        resolve_version(payload.get("version_id")),
        payload.get("name") or "",
        payload.get("label") or "",
        payload.get("comment") or "",
    )


@router.patch("/classes/{name}/active")
def patch_class_active(name: str, payload: dict):
    return set_class_active(resolve_version(payload.get("version_id")), name, bool(payload.get("active")))


@router.put("/classes/{name}")
def put_class(name: str, payload: dict):
    return update_class(
        resolve_version(payload.get("version_id")),
        name,
        payload.get("label") or "",
        payload.get("comment") or "",
        payload.get("active") if "active" in payload else None,
    )


@router.delete("/classes/{name}")
def delete_class(name: str, version_id: str | None = None):
    return soft_delete_class(resolve_version(version_id), name)


@router.post("/relations")
def post_relation(payload: dict):
    return add_relation(
        resolve_version(payload.get("version_id")),
        payload.get("rule_id") or "",
        payload.get("name") or "",
        payload.get("label") or "",
        payload.get("domain") or "",
        payload.get("range") or "",
        payload.get("comment") or "",
    )


@router.patch("/relations/{rule_id}/active")
def patch_relation_active(rule_id: str, payload: dict):
    return set_relation_active(resolve_version(payload.get("version_id")), rule_id, bool(payload.get("active")))


@router.put("/relations/{rule_id}")
def put_relation(rule_id: str, payload: dict):
    return update_relation(
        resolve_version(payload.get("version_id")),
        rule_id,
        payload.get("name") or "",
        payload.get("label") or "",
        payload.get("domain") or "",
        payload.get("range") or "",
        payload.get("comment") or "",
        payload.get("active") if "active" in payload else None,
    )


@router.delete("/relations/{rule_id}")
def delete_relation(rule_id: str, version_id: str | None = None):
    return soft_delete_relation(resolve_version(version_id), rule_id)
