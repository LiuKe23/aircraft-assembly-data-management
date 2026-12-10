from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request
from pydantic import ValidationError
from starlette.datastructures import UploadFile
from starlette.responses import JSONResponse

from app.models.ingest import ConfirmedBatchAction, IngestManifest
from app.services.ingest_service import (
    IngestConflict,
    get_batch,
    get_submission,
    ingest_batch,
    list_batches,
    recover_batch,
    reproject_batch,
)
from app.services.jsonld_event_ingest_service import (
    EVENT_DOCUMENT_TYPE,
    parse_jsonld_event_document,
)
from app.services.jsonld_object_ingest_service import OBJECT_JSONLD_CONTEXT, parse_jsonld_object_document


router = APIRouter(prefix="/api/ingest", tags=["ingest"])


@router.get("/events/context")
def get_event_context():
    return JSONResponse(OBJECT_JSONLD_CONTEXT, media_type="application/ld+json")


@router.post("/events")
async def post_ingest_events(request: Request):
    content_type = request.headers.get("content-type", "").lower()
    file_payloads: dict[str, dict] = {}
    try:
        if content_type.startswith("application/ld+json"):
            document = await request.json()
        elif content_type.startswith("multipart/form-data"):
            form = await request.form()
            parts = form.getlist("document")
            if len(parts) != 1 or not isinstance(parts[0], str):
                raise ValueError("multipart field 'document' is required and must contain JSON-LD text")
            try:
                document = json.loads(parts[0])
            except ValueError as exc:
                raise ValueError("multipart field 'document' must contain valid JSON-LD") from exc
            for field_name, value in form.multi_items():
                if field_name == "document" or not isinstance(value, UploadFile):
                    continue
                if field_name in file_payloads:
                    raise ValueError(f"Duplicate upload file_field: {field_name}")
                file_payloads[field_name] = {
                    "filename": value.filename,
                    "content_type": value.content_type or "application/octet-stream",
                    "content": await value.read(),
                }
        else:
            raise ValueError("Content-Type must be application/ld+json or multipart/form-data")
        if isinstance(document, dict) and document.get("@type") in (EVENT_DOCUMENT_TYPE, [EVENT_DOCUMENT_TYPE]):
            payload, submission_iri = parse_jsonld_event_document(document)
        else:
            payload, submission_iri = parse_jsonld_object_document(document)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={"ok": False, "message": "Invalid JSON-LD document", "errors": exc.errors(include_context=False)},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc

    try:
        result = ingest_batch(payload, file_payloads, submission_iri=submission_iri)
        batch = result.get("batch") or {}
        return {
            "ok": result.get("ok", True),
            "idempotent": result.get("idempotent", False),
            "submission_id": submission_iri,
            "status": result.get("status") or batch.get("status") or "COMMITTED",
            "accepted": result.get("accepted", batch.get("accepted", 0)),
            "rejected": result.get("rejected", batch.get("rejected", 0)),
            "mysql_written": result.get("mysql_written", batch.get("mysql_written", 0)),
            "minio_written": result.get("minio_written", batch.get("minio_written", 0)),
            "outbox_events": result.get("outbox_events", batch.get("outbox_events", 0)),
            "staging_cleanup_errors": result.get("staging_cleanup_errors", []),
        }
    except IngestConflict as exc:
        raise HTTPException(status_code=409, detail={"ok": False, "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail={"ok": False, "message": str(exc)}) from exc


@router.get("/submissions/status")
def get_ingest_submission(submission_iri: str):
    result = get_submission(submission_iri)
    if not result:
        raise HTTPException(status_code=404, detail=f"Ingest submission not found: {submission_iri}")
    batch = result["batch"]
    return {
        "submission_id": submission_iri,
        "status": batch["status"],
        "accepted": batch["accepted"],
        "rejected": batch["rejected"],
        "mysql_written": batch["mysql_written"],
        "minio_written": batch["minio_written"],
        "outbox_events": batch["outbox_events"],
        "error_message": batch.get("error_message"),
        "records": result["records"],
    }


def _parse_manifest(data):
    if isinstance(data, dict) and (
        "@context" in data or "@graph" in data or data.get("schema_version") == "3.0"
    ):
        raise ValueError(
            "Legacy JSON-LD batch manifests are no longer accepted; use POST /api/ingest/events."
        )
    return IngestManifest.model_validate(data)


@router.post("/batches")
async def post_ingest_batch(request: Request):
    content_type = request.headers.get("content-type", "").lower()
    file_payloads: dict[str, dict] = {}
    try:
        if content_type.startswith("application/ld+json"):
            raise ValueError(
                "Legacy JSON-LD batch manifests are no longer accepted; use POST /api/ingest/events."
            )
        elif content_type.startswith("application/json"):
            payload = _parse_manifest(await request.json())
        elif content_type.startswith("multipart/form-data"):
            form = await request.form()
            manifest_value = form.get("manifest")
            if not isinstance(manifest_value, str):
                raise ValueError("multipart field 'manifest' is required")
            try:
                manifest_data = json.loads(manifest_value)
            except ValueError as exc:
                raise ValueError("multipart field 'manifest' must contain valid JSON") from exc
            payload = _parse_manifest(manifest_data)
            for field_name, value in form.multi_items():
                if not isinstance(value, UploadFile):
                    continue
                key = field_name if field_name != "files" else value.filename
                if not key:
                    continue
                if key in file_payloads:
                    raise ValueError(f"Duplicate upload file_field: {key}")
                file_payloads[key] = {
                    "filename": value.filename,
                    "content_type": value.content_type or "application/octet-stream",
                    "content": await value.read(),
                }
        else:
            raise ValueError(
                "Content-Type must be application/json or multipart/form-data"
            )
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={"ok": False, "message": "Invalid ingest manifest", "errors": exc.errors()},
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc

    try:
        return ingest_batch(payload, file_payloads)
    except IngestConflict as exc:
        raise HTTPException(status_code=409, detail={"ok": False, "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"ok": False, "message": str(exc)}) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail={"ok": False, "message": str(exc)}) from exc


@router.get("/batches")
def get_ingest_batches(limit: int = 30):
    return list_batches(limit)


@router.get("/batches/{batch_id}")
def get_ingest_batch(batch_id: str):
    result = get_batch(batch_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Ingest batch not found: {batch_id}")
    return result


@router.post("/batches/{batch_id}/recover")
def post_recover_ingest_batch(batch_id: str, payload: ConfirmedBatchAction):
    return recover_batch(batch_id, confirm=payload.confirm)


@router.post("/batches/{batch_id}/reproject")
def post_reproject_ingest_batch(batch_id: str, payload: ConfirmedBatchAction):
    try:
        return reproject_batch(batch_id, confirm=payload.confirm)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"ok": False, "message": str(exc)}) from exc
