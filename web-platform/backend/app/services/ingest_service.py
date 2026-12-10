from __future__ import annotations

import hashlib
import json
import socket
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from typing import Any
from urllib.parse import unquote, urlparse

import mysql.connector
from minio.commonconfig import CopySource
from minio.error import S3Error

from app.core.config import settings
from app.models.ingest import IngestManifest
from app.services.legacy.data_access import jsonable, minio_client, mysql_config, mysql_rows, run_cypher, safe_call
from app.services.ontology_version_service import resolve_version


class IngestConflict(RuntimeError):
    pass


@dataclass
class StagedObject:
    attachment: dict[str, Any]
    file_info: dict[str, Any]
    staging_key: str
    sha256: str
    etag: str | None = None
    final_created: bool = False
    reused: bool = False


def _json_dumps(value: Any) -> str:
    return json.dumps(jsonable(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _stored_json_matches(stored: Any, expected_json: str) -> bool:
    try:
        value = json.loads(stored) if isinstance(stored, (str, bytes, bytearray)) else stored
    except (TypeError, ValueError):
        return False
    return _json_dumps(value) == expected_json


def _manifest_data(manifest: IngestManifest | dict[str, Any]) -> dict[str, Any]:
    model = manifest if isinstance(manifest, IngestManifest) else IngestManifest.model_validate(manifest)
    payload = model.model_dump(mode="json", exclude_none=True)
    if payload.get("schema_version") != "4.0":
        record_internal_fields = {"input_iri", "input_type_iri", "ontology_version_id", "event_relations", "content_json"}
        attachment_internal_fields = record_internal_fields | {"event_time"}
        for item in payload["records"]:
            for field in record_internal_fields:
                item.pop(field, None)
        for item in payload["attachments"]:
            for field in attachment_internal_fields:
                item.pop(field, None)
    return payload


def _manifest_sha256(manifest: dict[str, Any]) -> str:
    return hashlib.sha256(_json_dumps(manifest).encode("utf-8")).hexdigest()


def _batch_manifest_sha256(manifest: dict[str, Any], files: dict[str, dict[str, Any]]) -> str:
    manifest_hash = _manifest_sha256(manifest)
    if manifest.get("schema_version") not in {"2.0", "3.0", "4.0"}:
        return manifest_hash
    file_hashes = {
        field: hashlib.sha256(item["content"]).hexdigest()
        for field, item in sorted(files.items())
    }
    payload = {"manifest_sha256": manifest_hash, "file_sha256": file_hashes}
    return hashlib.sha256(_json_dumps(payload).encode("utf-8")).hexdigest()


def _location_hash(bucket: str, object_key: str) -> str:
    value = f"{len(bucket)}:{bucket}{object_key}"
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _attachment_binding_id(object_id: str, record_id: str) -> str:
    digest = hashlib.sha256(f"{object_id}:{record_id}".encode("utf-8")).hexdigest()
    return f"BIND-{digest}"


def _as_decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(str(value))


def _event_time(value: Any) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    elif value:
        text = str(value)
        if text.endswith("Z"):
            text = f"{text[:-1]}+00:00"
        parsed = datetime.fromisoformat(text)
    else:
        parsed = datetime.now(timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).replace(tzinfo=None)


def minio_endpoint_available() -> bool:
    host_port = settings.minio_endpoint.rsplit(":", 1)
    host = host_port[0]
    port = int(host_port[1]) if len(host_port) == 2 and host_port[1].isdigit() else 9000
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def neo4j_endpoint_available() -> bool:
    parsed = urlparse(settings.neo4j_uri)
    host = parsed.hostname or "localhost"
    port = parsed.port or 7687
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def _validate_files(manifest: dict[str, Any], files: dict[str, dict[str, Any]]) -> None:
    expected = {attachment["file_field"] for attachment in manifest["attachments"]}
    received = set(files)
    missing = sorted(expected - received)
    unexpected = sorted(received - expected)
    if missing:
        raise ValueError(f"Missing upload files for file_field: {', '.join(missing)}")
    if unexpected:
        raise ValueError(f"Unexpected upload files: {', '.join(unexpected)}")
    for field in expected:
        content = files[field].get("content")
        if not isinstance(content, bytes) or not content:
            raise ValueError(f"Upload file {field} must contain bytes")
    if manifest.get("schema_version") == "4.0":
        by_field = {item["file_field"]: item for item in manifest["attachments"]}
        for field, attachment in by_field.items():
            actual_type = files[field].get("content_type")
            if actual_type and actual_type != "application/octet-stream" and actual_type != attachment["content_type"]:
                raise ValueError(
                    f"Upload content type for {field} does not match the attachment event"
                )


def _existing_batch(cursor, batch_id: str) -> dict[str, Any] | None:
    cursor.execute("SELECT * FROM ingest_batches WHERE batch_id=%s FOR UPDATE", (batch_id,))
    return cursor.fetchone()


def _prepare_batch(
    manifest: dict[str, Any], manifest_hash: str, submission_iri: str | None = None
) -> dict[str, Any] | None:
    batch_id = manifest["batch_id"]
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        existing = _existing_batch(cursor, batch_id)
        if existing and submission_iri and existing.get("submission_iri") not in {None, submission_iri}:
            raise IngestConflict("submission identifier collides with an existing ingestion")
        if existing and existing["status"] in {"COMMITTED", "ACCEPTED"}:
            stored_hash = existing.get("manifest_sha256")
            if stored_hash and stored_hash != manifest_hash:
                raise IngestConflict(f"batch_id {batch_id} already exists with a different manifest")
            conn.rollback()
            return existing
        if existing and existing["status"] == "STAGING":
            raise IngestConflict(f"batch_id {batch_id} is already being ingested")
        if existing:
            stored_hash = existing.get("manifest_sha256")
            if stored_hash and stored_hash != manifest_hash:
                raise IngestConflict(f"batch_id {batch_id} cannot be retried with a different manifest")
            cursor.execute(
                """
                UPDATE ingest_batches
                SET source=%s, schema_version=%s, manifest_sha256=%s, manifest_json=%s,
                    submission_iri=COALESCE(submission_iri,%s),
                    status='STAGING', accepted=0, rejected=0, mysql_written=0,
                    minio_written=0, outbox_events=0, error_message=NULL,
                    compensation_status=NULL, completed_at=NULL
                WHERE batch_id=%s
                """,
                (
                    manifest["source"], manifest["schema_version"], manifest_hash,
                    _json_dumps(manifest), submission_iri, batch_id,
                ),
            )
        else:
            cursor.execute(
                """
                INSERT INTO ingest_batches(
                  batch_id, source, schema_version, manifest_sha256, manifest_json, status, submission_iri
                ) VALUES(%s, %s, %s, %s, %s, 'STAGING', %s)
                """,
                (
                    batch_id, manifest["source"], manifest["schema_version"],
                    manifest_hash, _json_dumps(manifest), submission_iri,
                ),
            )
        _validate_database_uniqueness(cursor, manifest)
        conn.commit()
        return None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _validate_database_uniqueness(cursor, manifest: dict[str, Any]) -> None:
    record_ids = [record["record_id"] for record in manifest["records"]]
    record_ids.extend(attachment["record_id"] for attachment in manifest["attachments"])
    if record_ids:
        placeholders = ",".join(["%s"] * len(record_ids))
        cursor.execute(
            f"SELECT record_id, batch_id FROM ingest_records WHERE record_id IN ({placeholders})",
            tuple(record_ids),
        )
        conflicts = [row for row in cursor.fetchall() if row["batch_id"] != manifest["batch_id"]]
        if conflicts:
            raise IngestConflict(f"record_id already belongs to another batch: {conflicts[0]['record_id']}")
    for attachment in manifest["attachments"]:
        cursor.execute(
            """
            SELECT object_id FROM minio_objects
            WHERE object_id=%s OR (bucket=%s AND object_key=%s)
            LIMIT 1
            """,
            (attachment["object_id"], attachment["bucket"], attachment["object_key"]),
        )
        pointer = cursor.fetchone()
        if pointer and attachment.get("asset_version_id"):
            cursor.execute(
                "SELECT asset_id,version_code FROM engineering_asset_versions WHERE asset_version_id=%s",
                (attachment["asset_version_id"],),
            )
            version = cursor.fetchone()
            if version and version["asset_id"] == attachment.get("asset_id") and version["version_code"] == attachment.get("version_code"):
                continue
        if pointer:
            raise IngestConflict(
                f"MinIO pointer already exists for object_id/location: {attachment['object_id']}"
            )


_EVENT_REFERENCE_TABLES = {
    "product": ("product", "product_id"),
    "task": ("task", "taskID"),
    "task_domain": ("task_domain", "domain_id"),
    "equipment": ("equipment", "equipment_id"),
    "process": ("process", "process_id"),
    "assembly_object": ("assembly_objects", "object_id"),
    "process_operation": ("process_operations", "operation_id"),
    "parameter_set": ("process_parameter_sets", "parameter_set_id"),
    "engineering_asset_version": ("engineering_asset_versions", "asset_version_id"),
}


def _validate_jsonld_event_references(manifest: dict[str, Any]) -> None:
    if manifest.get("schema_version") != "4.0":
        return
    namespace = "urn:aircraft-assembly:ingest:entity:"
    local: dict[str, set[str]] = defaultdict(set)
    references: set[tuple[str, str]] = set()

    def collect_ref(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                collect_ref(item)
            return
        if not isinstance(value, str) or not value.startswith(namespace):
            return
        kind, separator, encoded_id = value[len(namespace):].partition(":")
        if separator and kind and encoded_id:
            references.add((kind, unquote(encoded_id)))

    for record in manifest["records"]:
        key = record.get("business_key") or {}
        for field, kind in (
            ("product_id", "product"), ("task_id", "task"), ("domain_id", "task_domain"),
            ("equipment_id", "equipment"), ("process_id", "process"),
        ):
            if key.get(field):
                local[kind].add(str(key[field]))
        if key.get("hole_id") and key.get("domain_id"):
            local["hole"].add(f"{key['domain_id']}:{key['hole_id']}")
        values = record.get("payload") or {}
        for field, kind in (
            ("object_id", "assembly_object"), ("operation_id", "process_operation"),
            ("parameter_set_id", "parameter_set"),
        ):
            if values.get(field):
                local[kind].add(str(values[field]))
        if record.get("record_type") in {
            "equipment_profile", "operation_resource", "resource_capability", "resource_status_snapshot"
        } and values.get("equipment_id"):
            local["equipment"].add(str(values["equipment_id"]))
        for value in (record.get("event_relations") or {}).values():
            collect_ref(value)

    for attachment in manifest["attachments"]:
        if attachment.get("asset_version_id"):
            local["engineering_asset_version"].add(str(attachment["asset_version_id"]))
        for value in (attachment.get("event_relations") or {}).values():
            collect_ref(value)

    missing_by_kind: dict[str, set[str]] = defaultdict(set)
    for kind, identifier in references:
        if identifier not in local[kind]:
            missing_by_kind[kind].add(identifier)

    missing: list[str] = []
    for kind, identifiers in missing_by_kind.items():
        if kind == "hole":
            for identifier in sorted(identifiers):
                if ":" not in identifier:
                    missing.append(f"hole:{identifier} (domain-qualified IRI required)")
                    continue
                domain_id, hole_id = identifier.split(":", 1)
                if not mysql_rows(
                    "SELECT 1 AS present FROM hole WHERE domain_id=%s AND hole_id=%s LIMIT 1",
                    (domain_id, hole_id),
                ):
                    missing.append(f"hole:{domain_id}:{hole_id}")
            continue
        table_column = _EVENT_REFERENCE_TABLES.get(kind)
        if not table_column:
            missing.extend(f"{kind}:{identifier}" for identifier in sorted(identifiers))
            continue
        table, column = table_column
        values = sorted(identifiers)
        for offset in range(0, len(values), 400):
            chunk = values[offset:offset + 400]
            placeholders = ",".join(["%s"] * len(chunk))
            rows = mysql_rows(
                f"SELECT `{column}` AS entity_id FROM `{table}` WHERE `{column}` IN ({placeholders})",
                tuple(chunk),
            )
            found = {str(row["entity_id"]) for row in rows}
            missing.extend(f"{kind}:{identifier}" for identifier in chunk if identifier not in found)
    if missing:
        raise ValueError(f"Unresolved JSON-LD object reference(s): {', '.join(sorted(missing)[:20])}")


def _order_records_for_write(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    assembly_objects = {
        str(record["payload"]["object_id"]): record
        for record in records
        if record.get("record_type") == "assembly_object"
    }
    depths: dict[str, int] = {}
    visiting: set[str] = set()

    def object_depth(object_id: str) -> int:
        if object_id in depths:
            return depths[object_id]
        if object_id in visiting:
            raise ValueError(f"Assembly object parent cycle detected at {object_id}")
        visiting.add(object_id)
        parent_id = assembly_objects[object_id]["payload"].get("parent_object_id")
        depth = object_depth(str(parent_id)) + 1 if parent_id and str(parent_id) in assembly_objects else 0
        visiting.remove(object_id)
        depths[object_id] = depth
        return depth

    rank = {
        "task_status": 0,
        "equipment_status": 0,
        "equipment_profile": 0,
        "hole_quality": 1,
        "equipment_process_sample": 2,
        "assembly_object": 10,
        "process_operation": 20,
        "assembly_object_relation": 30,
        "operation_target": 40,
        "operation_dependency": 40,
        "operation_resource": 50,
        "process_parameter_set": 50,
        "resource_capability": 50,
        "resource_status_snapshot": 50,
        "extracted_fact": 90,
    }

    def sort_key(record: dict[str, Any]) -> tuple[int, int, datetime, str]:
        kind = record["record_type"]
        depth = object_depth(str(record["payload"]["object_id"])) if kind == "assembly_object" else 0
        time = _event_time(record["event_time"]) if record.get("event_time") else datetime.min
        return rank.get(kind, 60), depth, time, record["record_id"]

    return sorted(records, key=sort_key)


def _object_exists(client, bucket: str, object_key: str) -> bool:
    try:
        client.stat_object(bucket, object_key)
        return True
    except S3Error as exc:
        if exc.code in {"NoSuchKey", "NoSuchObject", "NoSuchBucket", "NoSuchBucketPolicy"}:
            return False
        raise


def _stage_files(manifest: dict[str, Any], files: dict[str, dict[str, Any]]) -> list[StagedObject]:
    if not manifest["attachments"]:
        return []
    client = minio_client()
    staged: list[StagedObject] = []
    try:
        for attachment in manifest["attachments"]:
            bucket = attachment["bucket"]
            object_key = attachment["object_key"]
            file_info = files[attachment["file_field"]]
            content = file_info["content"]
            digest = hashlib.sha256(content).hexdigest()
            asset_version_id = attachment.get("asset_version_id")
            if asset_version_id:
                existing_versions = mysql_rows(
                    "SELECT asset_id, version_code, file_object_id, sha256 FROM engineering_asset_versions WHERE asset_version_id=%s",
                    (asset_version_id,),
                )
                if existing_versions:
                    existing = existing_versions[0]
                    if existing["asset_id"] != attachment.get("asset_id") or existing["version_code"] != attachment.get("version_code"):
                        raise IngestConflict(f"asset version {asset_version_id} is already bound to another business version")
                    if existing["sha256"] != digest:
                        raise IngestConflict(f"asset version {asset_version_id} already exists with different content")
                    staged.append(
                        StagedObject(
                            attachment=attachment,
                            file_info=file_info,
                            staging_key="",
                            sha256=digest,
                            reused=True,
                        )
                    )
                    continue
            if not client.bucket_exists(bucket):
                client.make_bucket(bucket)
            if _object_exists(client, bucket, object_key):
                raise IngestConflict(f"MinIO object already exists: {bucket}/{object_key}")
            staging_key = f".staging/{manifest['batch_id']}/{attachment['object_id']}"
            if _object_exists(client, bucket, staging_key):
                client.remove_object(bucket, staging_key)
            result = client.put_object(
                bucket,
                staging_key,
                BytesIO(content),
                length=len(content),
                content_type=attachment["content_type"],
            )
            staged.append(
                StagedObject(
                    attachment=attachment,
                    file_info=file_info,
                    staging_key=staging_key,
                    sha256=digest,
                    etag=getattr(result, "etag", None),
                )
            )
            stat = client.stat_object(bucket, staging_key)
            if int(stat.size) != len(content):
                raise RuntimeError(f"Staged object size mismatch: {bucket}/{staging_key}")
        return staged
    except Exception:
        _compensate_objects(staged, include_final=False)
        raise


def _promote_staged(staged: list[StagedObject]) -> None:
    client = minio_client()
    for item in staged:
        if item.reused:
            continue
        bucket = item.attachment["bucket"]
        object_key = item.attachment["object_key"]
        if _object_exists(client, bucket, object_key):
            raise IngestConflict(f"MinIO object appeared during ingest: {bucket}/{object_key}")
        result = client.copy_object(bucket, object_key, CopySource(bucket, item.staging_key))
        item.etag = getattr(result, "etag", None) or item.etag
        item.final_created = True
        stat = client.stat_object(bucket, object_key)
        if int(stat.size) != len(item.file_info["content"]):
            raise RuntimeError(f"Promoted object size mismatch: {bucket}/{object_key}")


def _remove_object(client, bucket: str, object_key: str) -> str | None:
    try:
        client.remove_object(bucket, object_key)
        return None
    except Exception as exc:
        return str(exc)


def _compensate_objects(staged: list[StagedObject], include_final: bool = True) -> list[dict[str, str]]:
    if not staged:
        return []
    client = minio_client()
    errors: list[dict[str, str]] = []
    for item in reversed(staged):
        if item.reused:
            continue
        bucket = item.attachment["bucket"]
        if include_final and item.final_created:
            error = _remove_object(client, bucket, item.attachment["object_key"])
            if error:
                errors.append({"bucket": bucket, "object_key": item.attachment["object_key"], "error": error})
        error = _remove_object(client, bucket, item.staging_key)
        if error:
            errors.append({"bucket": bucket, "object_key": item.staging_key, "error": error})
    return errors


def _cleanup_staging(batch_id: str, staged: list[StagedObject]) -> list[dict[str, str]]:
    errors = _compensate_objects(staged, include_final=False)
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor()
        if errors:
            cursor.execute(
                "UPDATE ingest_batches SET compensation_status='STAGING_CLEANUP_PENDING' WHERE batch_id=%s",
                (batch_id,),
            )
        else:
            cursor.execute("UPDATE minio_objects SET staging_object_key=NULL WHERE batch_id=%s", (batch_id,))
            cursor.execute(
                "UPDATE ingest_batches SET compensation_status='CLEAN' WHERE batch_id=%s",
                (batch_id,),
            )
        conn.commit()
    except Exception as exc:
        conn.rollback()
        errors.append({"batch_id": batch_id, "object_key": "metadata", "error": str(exc)})
    finally:
        conn.close()
    return errors


def _mark_batch_failed(batch_id: str, error: str, compensation_errors: list[dict[str, str]]) -> None:
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE ingest_batches
            SET status='FAILED', rejected=1, error_message=%s,
                compensation_status=%s, completed_at=NOW()
            WHERE batch_id=%s
            """,
            (
                error[:4000],
                "COMPENSATION_FAILED" if compensation_errors else "COMPENSATED",
                batch_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def ingest_batch(
    manifest: IngestManifest | dict[str, Any],
    files: dict[str, dict[str, Any]],
    *,
    submission_iri: str | None = None,
) -> dict[str, Any]:
    payload = _manifest_data(manifest)
    _validate_files(payload, files)
    ordered_records = _order_records_for_write(payload["records"])
    manifest_hash = _batch_manifest_sha256(payload, files)
    existing = _prepare_batch(payload, manifest_hash, submission_iri)
    if existing:
        result = get_batch(payload["batch_id"])
        return {
            "ok": True,
            "idempotent": True,
            **({"submission_id": submission_iri} if submission_iri else {}),
            **(result or {"batch": existing}),
        }

    staged: list[StagedObject] = []
    conn = None
    committed = False
    try:
        _validate_jsonld_event_references(payload)
        staged = _stage_files(payload, files)
        _promote_staged(staged)
        conn = mysql.connector.connect(**mysql_config())
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SET @skip_sync_outbox=1")
        stats = {"accepted": 0, "mysql_written": 0, "minio_written": 0, "outbox_events": 0}
        if payload.get("schema_version") in {"2.0", "3.0", "4.0"}:
            ordered_records = [record for record in ordered_records if record["record_type"] != "extracted_fact"]
        for record in ordered_records:
            routed = _route_record(cursor, payload["batch_id"], record)
            stats["accepted"] += 1
            stats["mysql_written"] += routed["mysql_written"]
            stats["outbox_events"] += routed["outbox_events"]
        staged_by_record = {item.attachment["record_id"]: item for item in staged}
        for attachment in payload["attachments"]:
            routed = _write_attachment_pointer(
                cursor, payload["batch_id"], attachment,
                staged_by_record[attachment["record_id"]],
            )
            stats["accepted"] += 1
            stats["mysql_written"] += routed["mysql_written"]
            stats["minio_written"] += routed["minio_written"]
            stats["outbox_events"] += routed["outbox_events"]
        if payload.get("schema_version") in {"2.0", "3.0", "4.0"}:
            for record in payload["records"]:
                if record["record_type"] != "extracted_fact":
                    continue
                routed = _route_record(cursor, payload["batch_id"], record)
                stats["accepted"] += 1
                stats["mysql_written"] += routed["mysql_written"]
                stats["outbox_events"] += routed["outbox_events"]
        cursor.execute(
            """
            UPDATE ingest_batches
            SET status='COMMITTED', accepted=%s, rejected=0, mysql_written=%s,
                minio_written=%s, outbox_events=%s, error_message=NULL, completed_at=NOW()
            WHERE batch_id=%s AND status='STAGING'
            """,
            (
                stats["accepted"], stats["mysql_written"], stats["minio_written"],
                stats["outbox_events"], payload["batch_id"],
            ),
        )
        if cursor.rowcount != 1:
            raise IngestConflict(f"batch_id {payload['batch_id']} left STAGING state during ingest")
        conn.commit()
        committed = True
        cleanup_errors = _cleanup_staging(payload["batch_id"], staged)
        return {
            "ok": True,
            "idempotent": False,
            "batch_id": payload["batch_id"],
            **({"submission_id": submission_iri} if submission_iri else {}),
            **stats,
            "staging_cleanup_errors": cleanup_errors,
        }
    except Exception as exc:
        if committed:
            raise
        if conn is not None:
            conn.rollback()
        compensation_errors = _compensate_objects(staged, include_final=True)
        _mark_batch_failed(payload["batch_id"], str(exc), compensation_errors)
        raise
    finally:
        if conn is not None:
            conn.close()


def _claim_record(cursor, batch_id: str, record: dict[str, Any], record_type: str | None = None) -> None:
    source_ref = record.get("source_ref")
    cursor.execute(
        """
        INSERT INTO ingest_records(
          record_id, batch_id, record_type, status, input_iri, input_type_iri,
          event_time, ontology_version_id, source_ref_json, relations_json, content_json
        ) VALUES(%s, %s, %s, 'RUNNING', %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            record["record_id"], batch_id, record_type or record.get("record_type", "attachment"),
            record.get("input_iri"), record.get("input_type_iri"),
            _event_time(record.get("event_time")) if record.get("event_time") else None,
            record.get("ontology_version_id"), _json_dumps(source_ref) if source_ref else None,
            _json_dumps(record.get("event_relations") or {}) if record.get("event_iri") or record.get("input_iri") else None,
            _json_dumps(record.get("payload") or record.get("content_json") or {}),
        ),
    )


def _finish_record(cursor, record_id: str, entity_type: str, entity_id: str) -> None:
    cursor.execute(
        """
        UPDATE ingest_records
        SET entity_type=%s, entity_id=%s, status='ACCEPTED', error_message=NULL
        WHERE record_id=%s
        """,
        (entity_type, entity_id, record_id),
    )


def _route_record(cursor, batch_id: str, record: dict[str, Any]) -> dict[str, int]:
    record_type = record["record_type"]
    record_id = record["record_id"]
    _claim_record(cursor, batch_id, record, record_type)
    if record_type == "task_status":
        entity_type, entity_id, event_payload = _write_task_status(cursor, record)
    elif record_type == "equipment_status":
        entity_type, entity_id, event_payload = _write_equipment_status(cursor, record)
    elif record_type == "hole_quality":
        entity_type, entity_id, event_payload = _write_hole_quality(cursor, record)
    elif record_type == "equipment_process_sample":
        entity_type, entity_id, event_payload = _write_process_sample(cursor, record)
    else:
        entity_type, entity_id, event_payload = _write_planning_record(cursor, batch_id, record)
    has_outbox = event_payload is not None
    extra_events = event_payload.pop("_extra_outbox", []) if has_outbox else []
    if has_outbox:
        event_payload.setdefault("event_time", record.get("event_time"))
        if record.get("input_iri"):
            event_payload.setdefault("input_iri", record["input_iri"])
        for extra in extra_events:
            extra["payload"].setdefault("event_time", record.get("event_time"))
            if record.get("input_iri"):
                extra["payload"].setdefault("input_iri", record["input_iri"])
            _insert_outbox(cursor, batch_id, record_id, extra["entity_type"], extra["entity_id"], "UPDATE", extra["payload"])
        _insert_outbox(cursor, batch_id, record_id, entity_type, entity_id, "UPDATE", event_payload)
    _finish_record(cursor, record_id, entity_type, entity_id)
    return {"mysql_written": 1, "outbox_events": int(has_outbox) + len(extra_events)}


def _insert_source_identity(cursor, batch_id: str, record: dict[str, Any], entity_type: str, entity_id: str) -> None:
    source_ref = record.get("source_ref")
    if not source_ref:
        return
    source_system = source_ref["source_system"]
    source_record_id = source_ref["source_record_id"]
    source_version = source_ref.get("source_version") or ""
    cursor.execute(
        """
        SELECT entity_kind, entity_id FROM source_identities
        WHERE source_system=%s AND source_record_id=%s AND source_version=%s
        FOR UPDATE
        """,
        (source_system, source_record_id, source_version),
    )
    existing = cursor.fetchone()
    if existing:
        if existing["entity_kind"] != entity_type or str(existing["entity_id"]) != str(entity_id):
            raise IngestConflict(
                f"source identity {source_system}/{source_record_id}@{source_version} is already bound to another entity"
            )
        return
    cursor.execute(
        """
        INSERT INTO source_identities(
          entity_kind, entity_id, source_system, source_record_id, source_version,
          source_locator, batch_id
        ) VALUES(%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            entity_type, str(entity_id), source_system, source_record_id,
            source_version, source_ref.get("source_locator"), batch_id,
        ),
    )


def _ensure_product(cursor, product_id: str) -> None:
    cursor.execute(
        """
        INSERT INTO product(product_id, product_batch, product_label)
        VALUES(%s, %s, %s)
        ON DUPLICATE KEY UPDATE product_id=VALUES(product_id)
        """,
        (product_id, product_id, product_id),
    )


def _write_planning_record(
    cursor, batch_id: str, record: dict[str, Any]
) -> tuple[str, str, dict[str, Any] | None]:
    kind = record["record_type"]
    payload = record["payload"]
    key = record["business_key"]
    product_id = key.get("product_id")
    if product_id:
        _ensure_product(cursor, product_id)
    entity_type: str
    entity_id: str
    source_entity_id: str | None = None
    event_payload: dict[str, Any] | None = None

    if kind == "equipment_profile":
        entity_id = payload["equipment_id"]
        entity_type = "Equipment"
        cursor.execute(
            "INSERT INTO equipment(equipment_id,equipment_name,status,capability) VALUES(%s,%s,'UNKNOWN','') "
            "ON DUPLICATE KEY UPDATE equipment_name=VALUES(equipment_name)",
            (entity_id, payload["equipment_name"]),
        )
        event_payload = {**payload, "profile_only": True}
    elif kind == "assembly_object":
        entity_id = payload["object_id"]
        entity_type = "AssemblyObject"
        cursor.execute(
            """
            INSERT INTO assembly_objects(
              object_id, product_id, object_code, object_name, object_type,
              parent_object_id, description, source_system
            ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE product_id=VALUES(product_id), object_code=VALUES(object_code),
              object_name=VALUES(object_name), object_type=VALUES(object_type),
              parent_object_id=VALUES(parent_object_id), description=VALUES(description),
              source_system=VALUES(source_system)
            """,
            (
                entity_id, product_id, payload["object_code"], payload["object_name"],
                payload["object_type"], payload.get("parent_object_id"), payload.get("description"),
                record["source_ref"]["source_system"],
            ),
        )
        event_payload = {"record_id": record["record_id"], **payload, "product_id": product_id}
    elif kind == "assembly_object_relation":
        entity_id = payload["source_object_id"]
        source_entity_id = payload["relation_id"]
        entity_type = "AssemblyObjectRelation"
        cursor.execute(
            """
            INSERT INTO assembly_object_relations(
              relation_id, source_object_id, target_object_id, relation_type, description
            ) VALUES(%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE description=VALUES(description)
            """,
            (payload["relation_id"], payload["source_object_id"], payload["target_object_id"], payload["relation_type"], payload.get("description")),
        )
        event_payload = {"record_id": record["record_id"], **payload}
    elif kind == "process_operation":
        entity_id = payload["operation_id"]
        entity_type = "ProcessOperation"
        cursor.execute(
            """
            INSERT INTO process_operations(
              operation_id, product_id, operation_code, operation_name, operation_type,
              sequence_no, description, source_system
            ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE operation_code=VALUES(operation_code), operation_name=VALUES(operation_name),
              operation_type=VALUES(operation_type), sequence_no=VALUES(sequence_no),
              description=VALUES(description), source_system=VALUES(source_system)
            """,
            (entity_id, product_id, payload["operation_code"], payload["operation_name"], payload["operation_type"], payload.get("sequence_no"), payload.get("description"), record["source_ref"]["source_system"]),
        )
        event_payload = {"record_id": record["record_id"], **payload, "product_id": product_id}
    elif kind == "operation_target":
        entity_id = payload["operation_id"]
        source_entity_id = payload["target_id"]
        entity_type = "OperationTarget"
        cursor.execute(
            """
            INSERT INTO operation_targets(target_id, operation_id, object_id, target_role)
            VALUES(%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE target_role=VALUES(target_role)
            """,
            (payload["target_id"], payload["operation_id"], payload["object_id"], payload["target_role"]),
        )
        event_payload = {"record_id": record["record_id"], **payload}
    elif kind == "operation_dependency":
        entity_id = payload["predecessor_operation_id"]
        source_entity_id = payload["dependency_id"]
        entity_type = "OperationDependency"
        cursor.execute(
            """
            INSERT INTO operation_dependencies(
              dependency_id, predecessor_operation_id, successor_operation_id, dependency_type
            ) VALUES(%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE dependency_type=VALUES(dependency_type)
            """,
            (payload["dependency_id"], payload["predecessor_operation_id"], payload["successor_operation_id"], payload["dependency_type"]),
        )
        event_payload = {"record_id": record["record_id"], **payload}
    elif kind == "operation_resource":
        entity_id = payload["operation_id"]
        source_entity_id = payload["binding_id"]
        entity_type = "OperationResource"
        cursor.execute(
            "INSERT INTO equipment(equipment_id,equipment_name,status,capability) VALUES(%s,%s,'UNKNOWN','') ON DUPLICATE KEY UPDATE equipment_name=VALUES(equipment_name)",
            (payload["equipment_id"], payload["equipment_name"]),
        )
        cursor.execute(
            """INSERT INTO operation_resource_bindings(binding_id,operation_id,equipment_id,requirement_json)
               VALUES(%s,%s,%s,%s) ON DUPLICATE KEY UPDATE requirement_json=VALUES(requirement_json)""",
            (payload["binding_id"], payload["operation_id"], payload["equipment_id"], _json_dumps(payload.get("requirement") or {})),
        )
        cursor.execute("SELECT equipment_name,status,capability FROM equipment WHERE equipment_id=%s", (payload["equipment_id"],))
        equipment = cursor.fetchone()
        event_payload = {
            "record_id": record["record_id"], **payload,
            "_extra_outbox": [{
                "entity_type": "Equipment", "entity_id": payload["equipment_id"],
                "payload": {"equipment_name": equipment["equipment_name"], "status": equipment["status"] or "UNKNOWN",
                            "capability": equipment["capability"], "profile_only": True},
            }],
        }
    elif kind == "process_parameter_set":
        entity_id = payload["parameter_set_id"]
        entity_type = "ParameterSet"
        values_json = _json_dumps(payload["values"])
        digest = hashlib.sha256(values_json.encode("utf-8")).hexdigest()
        cursor.execute(
            "SELECT parameter_set_id, sha256 FROM process_parameter_sets WHERE parameter_code=%s AND version_code=%s FOR UPDATE",
            (payload["parameter_code"], payload["version_code"]),
        )
        existing = cursor.fetchone()
        if existing:
            if existing["sha256"] != digest:
                raise IngestConflict("parameter code/version already exists with different content")
            entity_id = str(existing["parameter_set_id"])
        else:
            cursor.execute(
                """
                INSERT INTO process_parameter_sets(
                  parameter_set_id, parameter_code, version_code, values_json, sha256,
                  source_system, source_record_id
                ) VALUES(%s,%s,%s,%s,%s,%s,%s)
                """,
                (entity_id, payload["parameter_code"], payload["version_code"], values_json, digest, record["source_ref"]["source_system"], record["source_ref"]["source_record_id"]),
            )
        for operation_id in payload.get("operation_ids", []):
            binding_id = f"{operation_id}:{entity_id}"
            cursor.execute(
                "INSERT INTO operation_parameter_bindings(binding_id, operation_id, parameter_set_id) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE binding_id=VALUES(binding_id)",
                (binding_id, operation_id, entity_id),
            )
        event_payload = {"record_id": record["record_id"], **payload, "values": payload["values"], "sha256": digest}
    elif kind == "resource_capability":
        entity_id = payload["equipment_id"]
        entity_type = "Equipment"
        cursor.execute(
            "INSERT INTO equipment(equipment_id,equipment_name,status,capability) VALUES(%s,%s,'UNKNOWN','') ON DUPLICATE KEY UPDATE equipment_name=VALUES(equipment_name)",
            (payload["equipment_id"], payload["equipment_name"]),
        )
        values_json = _json_dumps(payload["values"])
        cursor.execute(
            "SELECT capability_id, values_json FROM resource_capabilities WHERE equipment_id=%s AND capability_type=%s AND version_code=%s FOR UPDATE",
            (payload["equipment_id"], payload["capability_type"], payload["version_code"]),
        )
        existing = cursor.fetchone()
        if existing:
            if not _stored_json_matches(existing["values_json"], values_json):
                raise IngestConflict("resource capability version already exists with different content")
        else:
            cursor.execute(
                """
                INSERT INTO resource_capabilities(
                  capability_id,equipment_id,capability_type,version_code,values_json,
                  source_system,source_record_id,valid_from,valid_to
                ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (payload["capability_id"], payload["equipment_id"], payload["capability_type"], payload["version_code"], values_json,
                 record["source_ref"]["source_system"], record["source_ref"]["source_record_id"],
                 _event_time(payload["valid_from"]) if payload.get("valid_from") else None,
                 _event_time(payload["valid_to"]) if payload.get("valid_to") else None),
            )
        cursor.execute("SELECT equipment_name,status,capability FROM equipment WHERE equipment_id=%s", (payload["equipment_id"],))
        equipment = cursor.fetchone()
        event_payload = {
            "record_id": record["record_id"],
            "equipment_id": payload["equipment_id"],
            "equipment_name": equipment["equipment_name"],
            "status": equipment["status"] or "UNKNOWN",
            "capability": equipment["capability"] or payload["capability_type"],
        }
    elif kind == "resource_status_snapshot":
        entity_id = payload["snapshot_id"]
        entity_type = "ResourceStatusSnapshot"
        cursor.execute(
            "INSERT INTO equipment(equipment_id,equipment_name,status,capability) VALUES(%s,%s,'UNKNOWN','') ON DUPLICATE KEY UPDATE equipment_name=VALUES(equipment_name)",
            (payload["equipment_id"], payload["equipment_name"]),
        )
        cursor.execute("SELECT snapshot_id FROM resource_status_snapshots WHERE snapshot_id=%s FOR UPDATE", (entity_id,))
        if cursor.fetchone():
            raise IngestConflict(f"Equipment snapshot {entity_id} already exists; use the original submission ID to retry")
        cursor.execute(
            """
            INSERT INTO resource_status_snapshots(
              snapshot_id,equipment_id,status,observed_at,expires_at,fetch_status,error_message,source_system
            ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (entity_id, payload["equipment_id"], payload["status"], _event_time(payload["observed_at"]), _event_time(payload["expires_at"]), payload["fetch_status"], payload.get("error_message"), record["source_ref"]["source_system"]),
        )
        if payload["fetch_status"] == "SUCCESS":
            observed = _event_time(payload["observed_at"])
            cursor.execute(
                "UPDATE equipment SET status=%s,last_event_time=%s,updated_at=NOW() "
                "WHERE equipment_id=%s AND (last_event_time IS NULL OR last_event_time<=%s)",
                (payload["status"], observed, payload["equipment_id"], observed),
            )
        event_payload = {
            "record_id": record["record_id"], **payload,
            "_extra_outbox": [{
                "entity_type": "Equipment", "entity_id": payload["equipment_id"],
                "payload": {"equipment_name": payload["equipment_name"], "status": payload["status"], "capability": None},
            }] if payload["fetch_status"] == "SUCCESS" else [],
        }
    elif kind == "extracted_fact":
        entity_id = payload["fact_id"]
        entity_type = "ExtractedFact"
        cursor.execute(
            """
            INSERT INTO extracted_facts(
              fact_id,fact_type,subject_object_id,predicate,value_json,source_asset_version_id,
              source_locator,confidence,applicability_json,review_status,batch_id
            ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,'PENDING',%s)
            """,
            (entity_id, payload["fact_type"], payload["subject_object_id"], payload["predicate"],
             _json_dumps(payload["value"]), payload.get("source_asset_version_id"), payload.get("source_locator"),
             payload.get("confidence"), _json_dumps(payload.get("applicability") or {}), batch_id),
        )
    else:
        raise ValueError(f"Unsupported planning record_type: {kind}")

    _insert_source_identity(cursor, batch_id, record, entity_type, source_entity_id or entity_id)
    return entity_type, entity_id, event_payload


def _ensure_context(cursor, key: dict[str, Any], payload: dict[str, Any]) -> None:
    product_id = key["product_id"]
    task_id = key["task_id"]
    domain_id = key["domain_id"]
    equipment_id = key["equipment_id"]
    process_id = key.get("process_id") or payload.get("process_id") or "PROC-DRILL"
    cursor.execute(
        """
        INSERT INTO product(product_id, product_batch, product_label, fixture_id, material_profile)
        VALUES(%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE product_label=VALUES(product_label), fixture_id=VALUES(fixture_id),
          material_profile=COALESCE(VALUES(material_profile), material_profile)
        """,
        (product_id, product_id, payload.get("product_label") or f"Panel {product_id}", payload.get("fixture_id"), payload.get("material_profile")),
    )
    cursor.execute(
        """
        INSERT INTO task(taskID, taskCode, productID, planStart, planEnd, progress, status, parentTaskID, taskType, target_id)
        VALUES(%s, %s, %s, CURRENT_DATE(), CURRENT_DATE(), %s, %s, NULL, 'MAIN', %s)
        ON DUPLICATE KEY UPDATE productID=VALUES(productID), target_id=VALUES(target_id)
        """,
        (task_id, task_id, product_id, payload.get("progress", 0), payload.get("task_status", "PLANNED"), product_id),
    )
    cursor.execute(
        """
        INSERT INTO equipment(equipment_id, equipment_name, status, capability)
        VALUES(%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE equipment_name=VALUES(equipment_name),
          capability=COALESCE(VALUES(capability), capability)
        """,
        (equipment_id, payload.get("equipment_name") or f"Drilling Robot {equipment_id}", payload.get("equipment_status") or "IDLE", payload.get("capability") or "drilling, sensing"),
    )
    cursor.execute(
        """
        INSERT INTO task_domain(domain_id, domain_code, domain_name, product_id, task_id, process_id, equipment_id, domain_seq, hole_count)
        VALUES(%s, %s, %s, %s, %s, %s, %s, 1, 0)
        ON DUPLICATE KEY UPDATE product_id=VALUES(product_id), task_id=VALUES(task_id),
          process_id=VALUES(process_id), equipment_id=VALUES(equipment_id)
        """,
        (domain_id, domain_id, payload.get("domain_name") or f"Task Domain {domain_id}", product_id, task_id, process_id, equipment_id),
    )


def _event_payload(record: dict[str, Any], values: dict[str, Any]) -> dict[str, Any]:
    return {"record_id": record["record_id"], "event_time": record["event_time"], **values}


def _write_task_status(cursor, record: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    key = record["business_key"]
    payload = record["payload"]
    _ensure_context(cursor, key, payload)
    task_id = key["task_id"]
    progress = int(payload.get("progress", 0))
    status = str(payload.get("status") or payload.get("task_status") or "RUNNING")
    event_time = _event_time(record["event_time"])
    cursor.execute(
        """
        UPDATE task SET progress=%s, status=%s, last_event_time=%s, updated_at=NOW()
        WHERE taskID=%s AND (last_event_time IS NULL OR last_event_time<=%s)
        """,
        (progress, status, event_time, task_id, event_time),
    )
    return "Task", task_id, _event_payload(record, {"taskID": task_id, "taskCode": task_id, "progress": progress, "status": status, "productID": key["product_id"]})


def _write_equipment_status(cursor, record: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    key = record["business_key"]
    payload = record["payload"]
    _ensure_context(cursor, key, payload)
    equipment_id = key["equipment_id"]
    status = str(payload.get("status") or payload.get("equipment_status") or "BUSY")
    event_time = _event_time(record["event_time"])
    cursor.execute(
        """
        UPDATE equipment SET status=%s, last_event_time=%s, updated_at=NOW()
        WHERE equipment_id=%s AND (last_event_time IS NULL OR last_event_time<=%s)
        """,
        (status, event_time, equipment_id, event_time),
    )
    return "Equipment", equipment_id, _event_payload(record, {"equipment_id": equipment_id, "status": status, "equipment_name": payload.get("equipment_name") or f"Drilling Robot {equipment_id}", "capability": payload.get("capability")})


def _write_hole_quality(cursor, record: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    key = record["business_key"]
    payload = record["payload"]
    _ensure_context(cursor, key, payload)
    domain_id = key["domain_id"]
    hole_id = key["hole_id"]
    node_id = f"{domain_id}:{hole_id}"
    cursor.execute(
        """
        INSERT INTO hole(hole_id, domain_id, diameter_mm, x, y, z, last_event_time)
        VALUES(%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          diameter_mm=IF(last_event_time IS NULL OR last_event_time<=VALUES(last_event_time), VALUES(diameter_mm), diameter_mm),
          x=IF(last_event_time IS NULL OR last_event_time<=VALUES(last_event_time), VALUES(x), x),
          y=IF(last_event_time IS NULL OR last_event_time<=VALUES(last_event_time), VALUES(y), y),
          z=IF(last_event_time IS NULL OR last_event_time<=VALUES(last_event_time), VALUES(z), z),
          last_event_time=IF(last_event_time IS NULL OR last_event_time<=VALUES(last_event_time), VALUES(last_event_time), last_event_time)
        """,
        (hole_id, domain_id, _as_decimal(payload.get("diameter_mm")), _as_decimal(payload.get("x")), _as_decimal(payload.get("y")), _as_decimal(payload.get("z")), _event_time(record["event_time"])),
    )
    cursor.execute("UPDATE task_domain SET hole_count=(SELECT COUNT(*) FROM hole WHERE domain_id=%s) WHERE domain_id=%s", (domain_id, domain_id))
    measurement_id = str(payload.get("measurement_id") or f"MEAS-{record['record_id']}")
    cursor.execute(
        """
        INSERT INTO hole_measurement(measurement_id, hole_id, domain_id, diameter_measured, countersink_depth, quality_status, measured_at)
        VALUES(%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE diameter_measured=VALUES(diameter_measured),
          countersink_depth=VALUES(countersink_depth), quality_status=VALUES(quality_status), measured_at=VALUES(measured_at)
        """,
        (measurement_id, hole_id, domain_id, _as_decimal(payload.get("diameter_measured")), _as_decimal(payload.get("countersink_depth")), payload.get("quality_status"), _event_time(record["event_time"])),
    )
    return "HoleFeature", node_id, _event_payload(record, {"node_id": node_id, "hole_id": hole_id, "domain_id": domain_id, **payload})


def _write_process_sample(cursor, record: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    key = record["business_key"]
    payload = record["payload"]
    _ensure_context(cursor, key, payload)
    columns = [
        "record_id", "equipment_id", "task_id", "domain_id", "hole_id", "sample_time",
        "coord_x", "coord_y", "coord_z", "spindle_speed", "feed_speed", "temperature",
        "load_value", "current_value", "spindle_torque", "cutting_power", "current_param_id",
    ]
    values = {
        "record_id": record["record_id"], "equipment_id": key["equipment_id"],
        "task_id": key["task_id"], "domain_id": key["domain_id"],
        "hole_id": key["hole_id"], "sample_time": _event_time(record["event_time"]),
        **{name: payload.get(name) for name in columns if name not in {"record_id", "equipment_id", "task_id", "domain_id", "hole_id", "sample_time"}},
    }
    cursor.execute(
        f"INSERT INTO equipment_process_samples ({', '.join(f'`{column}`' for column in columns)}) VALUES ({', '.join(['%s'] * len(columns))})",
        tuple(values[column] for column in columns),
    )
    entity_id = key["domain_id"]
    return "ProcessSampleSummary", entity_id, _event_payload(record, {"sample_time": record["event_time"], "business_key": key, "latest": payload})


def _write_attachment_pointer(cursor, batch_id: str, attachment: dict[str, Any], staged: StagedObject) -> dict[str, int]:
    record_id = attachment["record_id"]
    object_id = attachment["object_id"]
    if staged.reused:
        cursor.execute(
            "SELECT file_object_id FROM engineering_asset_versions WHERE asset_version_id=%s",
            (attachment["asset_version_id"],),
        )
        object_id = str(cursor.fetchone()["file_object_id"])
    _claim_record(cursor, batch_id, attachment, "attachment")
    content = staged.file_info["content"]
    if not staged.reused:
        cursor.execute(
        """
        INSERT INTO minio_objects(
          object_id, bucket, object_key, etag, content_type, source_path, size_bytes,
          storage_url, batch_id, sha256, object_status, staging_object_key, location_hash
        ) VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'COMMITTED', %s, %s)
        """,
        (
            object_id, attachment["bucket"], attachment["object_key"], staged.etag,
            attachment["content_type"], staged.file_info.get("filename"), len(content),
            f"minio://{attachment['bucket']}/{attachment['object_key']}", batch_id,
            staged.sha256, staged.staging_key,
            _location_hash(attachment["bucket"], attachment["object_key"]),
        ),
        )
    binding_id = attachment.get("binding_id") or _attachment_binding_id(object_id, record_id)
    cursor.execute(
        """
        INSERT INTO object_bindings(
          binding_id, business_object_id, business_object_kind, file_object_id,
          file_usage, description, batch_id
        ) VALUES(%s, %s, %s, %s, %s, %s, %s)
        """,
        (
            binding_id, attachment["business_object_id"], attachment["business_object_kind"],
            object_id, attachment["usage"],
            attachment.get("description") or f"ingested {attachment['usage']}", batch_id,
        ),
    )
    if attachment.get("asset_version_id"):
        asset_type = {
            "geometry_model": "DIGITAL_MODEL",
            "process_document": "PROCESS_DOCUMENT",
            "quality_image": "QUALITY_IMAGE",
            "ontology_file": "ONTOLOGY_FILE",
        }.get(attachment["usage"], "ENGINEERING_FILE")
        cursor.execute(
            "INSERT INTO engineering_assets(asset_id,asset_type,asset_name,source_system) VALUES(%s,%s,%s,%s) ON DUPLICATE KEY UPDATE asset_type=VALUES(asset_type),asset_name=VALUES(asset_name)",
            (attachment["asset_id"], asset_type, attachment["asset_name"], attachment["source_ref"]["source_system"]),
        )
        cursor.execute(
            "SELECT asset_version_id, sha256, file_object_id FROM engineering_asset_versions WHERE asset_id=%s AND version_code=%s FOR UPDATE",
            (attachment["asset_id"], attachment["version_code"]),
        )
        existing_version = cursor.fetchone()
        if existing_version:
            if existing_version["sha256"] != staged.sha256:
                raise IngestConflict("asset/version already exists with different file content")
            if str(existing_version["asset_version_id"]) != attachment["asset_version_id"]:
                raise IngestConflict("asset/version code is already assigned to a different asset_version_id")
        else:
            cursor.execute(
                """
                INSERT INTO engineering_asset_versions(
                  asset_version_id,asset_id,version_code,file_object_id,sha256,source_system,
                  source_record_id,effective_from,effective_to
                ) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
                """,
                (attachment["asset_version_id"], attachment["asset_id"], attachment["version_code"], object_id,
                 staged.sha256, attachment["source_ref"]["source_system"], attachment["source_ref"]["source_record_id"],
                 _event_time(attachment["effective_from"]) if attachment.get("effective_from") else None,
                 _event_time(attachment["effective_to"]) if attachment.get("effective_to") else None),
            )
        for applicable_object_id in attachment.get("applicable_object_ids", []):
            applicability_key = f"{attachment['asset_version_id']}:{applicable_object_id}"
            applicability_id = f"APP-{hashlib.sha256(applicability_key.encode()).hexdigest()}"
            cursor.execute(
                "INSERT INTO asset_version_applicability(applicability_id,asset_version_id,object_id) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE applicability_id=VALUES(applicability_id)",
                (applicability_id, attachment["asset_version_id"], applicable_object_id),
            )
        source_ref = attachment["source_ref"]
        cursor.execute(
            """
            SELECT entity_kind,entity_id FROM source_identities
            WHERE source_system=%s AND source_record_id=%s AND source_version=%s FOR UPDATE
            """,
            (source_ref["source_system"], source_ref["source_record_id"], source_ref.get("source_version") or ""),
        )
        prior_identity = cursor.fetchone()
        if prior_identity and (prior_identity["entity_kind"] != "EngineeringAssetVersion" or str(prior_identity["entity_id"]) != attachment["asset_version_id"]):
            raise IngestConflict("attachment source identity is already bound to another entity")
        if not prior_identity:
            cursor.execute(
                """
                INSERT INTO source_identities(
                  entity_kind,entity_id,source_system,source_record_id,source_version,source_locator,batch_id
                ) VALUES('EngineeringAssetVersion',%s,%s,%s,%s,%s,%s)
                """,
                (attachment["asset_version_id"], source_ref["source_system"], source_ref["source_record_id"], source_ref.get("source_version") or "", source_ref.get("source_locator"), batch_id),
            )
    event_payload = {
        "record_id": record_id, "object_id": object_id, "bucket": attachment["bucket"],
        "object_key": attachment["object_key"], "content_type": attachment["content_type"],
        "size_bytes": len(content), "sha256": staged.sha256,
        "storage_url": f"minio://{attachment['bucket']}/{attachment['object_key']}",
        "file_usage": attachment["usage"], "business_object_id": attachment["business_object_id"],
        "business_object_kind": attachment["business_object_kind"],
        "event_time": attachment.get("event_time"), "input_iri": attachment.get("input_iri"),
    }
    _insert_outbox(cursor, batch_id, record_id, "AttachmentBinding", object_id, "UPDATE", event_payload)
    if attachment.get("asset_version_id"):
        _insert_outbox(
            cursor, batch_id, record_id, "EngineeringAssetVersion", attachment["asset_version_id"],
            "UPDATE", {
                "record_id": record_id,
                "asset_id": attachment["asset_id"],
                "asset_version_id": attachment["asset_version_id"],
                "version_code": attachment["version_code"],
                "asset_name": attachment["asset_name"],
                "asset_type": asset_type,
                "sha256": staged.sha256,
                "file_object_id": object_id,
                "applicable_object_ids": attachment.get("applicable_object_ids", []),
                "event_time": attachment.get("event_time"),
                "input_iri": attachment.get("input_iri"),
            },
        )
    _finish_record(cursor, record_id, "AttachmentBinding", object_id)
    return {
        "mysql_written": 1 + int(not staged.reused),
        "minio_written": int(not staged.reused),
        "outbox_events": 1 + int(bool(attachment.get("asset_version_id"))),
    }


def _insert_outbox(
    cursor, batch_id: str, record_id: str, entity_type: str,
    entity_id: str, operation: str, payload: dict[str, Any],
) -> None:
    event_key = f"{batch_id}:{record_id}:{entity_type}:{operation}"
    cursor.execute(
        """
        INSERT INTO sync_outbox(
          batch_id, record_id, event_key, entity_type, entity_id, operation,
          payload_json, sync_status, available_at
        ) VALUES(%s, %s, %s, %s, %s, %s, %s, 'PENDING', NOW(3))
        """,
        (batch_id, record_id, event_key, entity_type, entity_id, operation, _json_dumps(payload)),
    )


def get_batch(batch_id: str) -> dict[str, Any] | None:
    rows = mysql_rows("SELECT * FROM ingest_batches WHERE batch_id=%s", (batch_id,))
    if not rows:
        return None
    records = mysql_rows(
        """
        SELECT record_id, record_type, entity_type, entity_id, status, error_message, created_at
        FROM ingest_records WHERE batch_id=%s ORDER BY created_at, record_id
        """,
        (batch_id,),
    )
    return {"batch": rows[0], "records": records}


def get_submission(submission_iri: str) -> dict[str, Any] | None:
    rows = mysql_rows(
        "SELECT batch_id FROM ingest_batches WHERE submission_iri=%s",
        (submission_iri,),
    )
    if not rows:
        return None
    result = get_batch(str(rows[0]["batch_id"]))
    if result:
        result["submission_id"] = submission_iri
    return result


def list_batches(limit: int = 30) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 200))
    return mysql_rows(
        f"""
        SELECT batch_id, source, schema_version, status, accepted, rejected,
               mysql_written, minio_written, outbox_events, compensation_status,
               error_message, created_at, updated_at, completed_at
        FROM ingest_batches ORDER BY created_at DESC LIMIT {safe_limit}
        """
    )


def recover_stale_batches(batch_id: str | None = None, force: bool = False) -> dict[str, Any]:
    cutoff = datetime.now() - timedelta(seconds=settings.ingest_staging_timeout_seconds)
    if batch_id:
        rows = mysql_rows("SELECT * FROM ingest_batches WHERE batch_id=%s", (batch_id,))
    else:
        rows = mysql_rows(
            """
            SELECT * FROM ingest_batches
            WHERE (status='STAGING' AND updated_at<%s)
               OR (status='COMMITTED' AND compensation_status='STAGING_CLEANUP_PENDING')
            ORDER BY updated_at
            """,
            (cutoff,),
        )
    recovered: list[dict[str, Any]] = []
    for row in rows:
        if row["status"] == "COMMITTED" and row.get("compensation_status") == "STAGING_CLEANUP_PENDING":
            object_rows = mysql_rows(
                """
                SELECT object_id, bucket, staging_object_key
                FROM minio_objects
                WHERE batch_id=%s AND staging_object_key IS NOT NULL
                """,
                (row["batch_id"],),
            )
            client = minio_client()
            errors = []
            for object_row in object_rows:
                error = _remove_object(client, object_row["bucket"], object_row["staging_object_key"])
                if error:
                    errors.append(
                        {
                            "bucket": object_row["bucket"],
                            "object_key": object_row["staging_object_key"],
                            "error": error,
                        }
                    )
            conn = mysql.connector.connect(**mysql_config())
            try:
                cursor = conn.cursor()
                if not errors:
                    cursor.execute(
                        "UPDATE minio_objects SET staging_object_key=NULL WHERE batch_id=%s",
                        (row["batch_id"],),
                    )
                cursor.execute(
                    "UPDATE ingest_batches SET compensation_status=%s WHERE batch_id=%s",
                    ("STAGING_CLEANUP_PENDING" if errors else "CLEAN", row["batch_id"]),
                )
                conn.commit()
            finally:
                conn.close()
            recovered.append({"batch_id": row["batch_id"], "status": "COMMITTED", "errors": errors})
            continue
        if row["status"] not in {"STAGING", "FAILED"}:
            continue
        if not force and row["status"] == "STAGING" and row["updated_at"] >= cutoff:
            continue
        manifest = row.get("manifest_json") or {}
        if isinstance(manifest, str):
            manifest = json.loads(manifest)
        errors: list[dict[str, str]] = []
        client = minio_client() if manifest.get("attachments") else None
        for attachment in manifest.get("attachments", []):
            pointer = mysql_rows(
                "SELECT object_id FROM minio_objects WHERE bucket=%s AND object_key=%s LIMIT 1",
                (attachment["bucket"], attachment["object_key"]),
            )
            if pointer:
                continue
            staging_key = f".staging/{row['batch_id']}/{attachment['object_id']}"
            for object_key in (attachment["object_key"], staging_key):
                error = _remove_object(client, attachment["bucket"], object_key)
                if error:
                    errors.append({"bucket": attachment["bucket"], "object_key": object_key, "error": error})
        conn = mysql.connector.connect(**mysql_config())
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE ingest_batches
                SET status='FAILED', compensation_status=%s,
                    error_message=COALESCE(error_message, 'Recovered stale staging batch'),
                    completed_at=COALESCE(completed_at, NOW())
                WHERE batch_id=%s
                """,
                ("COMPENSATION_FAILED" if errors else "COMPENSATED", row["batch_id"]),
            )
            conn.commit()
        finally:
            conn.close()
        recovered.append({"batch_id": row["batch_id"], "errors": errors})
    return {"executed": True, "recovered": recovered, "count": len(recovered)}


def recover_batch(batch_id: str, confirm: bool = False) -> dict[str, Any]:
    if confirm is not True:
        return {"executed": False, "message": "该操作会删除批次遗留对象，需要确认后执行。"}
    return recover_stale_batches(batch_id=batch_id, force=True)


def reproject_batch(batch_id: str, confirm: bool = False) -> dict[str, Any]:
    if confirm is not True:
        return {"executed": False, "message": "该操作会重新写入 Neo4j 投影，需要确认后执行。"}
    batch = get_batch(batch_id)
    if not batch or batch["batch"]["status"] not in {"COMMITTED", "ACCEPTED"}:
        raise ValueError(f"Committed ingest batch not found: {batch_id}")
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO sync_outbox(
              batch_id, record_id, event_key, entity_type, entity_id, operation,
              payload_json, sync_status, retry_count, available_at
            )
            SELECT batch_id, record_id,
                   CONCAT(COALESCE(event_key, CONCAT('legacy:', event_id)), ':replay:', UUID()),
                   entity_type, entity_id, operation, payload_json, 'PENDING', 0, NOW(3)
            FROM sync_outbox
            WHERE batch_id=%s AND (event_key IS NULL OR event_key NOT LIKE '%%:replay:%%')
            """,
            (batch_id,),
        )
        created = cursor.rowcount
        conn.commit()
        return {"executed": True, "batch_id": batch_id, "requeued": created}
    finally:
        conn.close()


def consistency_check(
    batch_id: str | None = None, submission_iri: str | None = None
) -> dict[str, Any]:
    if submission_iri:
        rows = mysql_rows(
            "SELECT batch_id FROM ingest_batches WHERE submission_iri=%s",
            (submission_iri,),
        )
        if not rows:
            return {"ok": False, "submission_id": submission_iri, "error": "Submission not found"}
        batch_id = str(rows[0]["batch_id"])
    result = safe_call(
        lambda: _consistency_check(batch_id),
        lambda exc: {
            "ok": False,
            **({"submission_id": submission_iri} if submission_iri else {"batch_id": batch_id}),
            "error": str(exc),
        },
    )
    if submission_iri:
        result["submission_id"] = submission_iri
        result.pop("batch_id", None)
    return result


def _consistency_check(batch_id: str | None) -> dict[str, Any]:
    params: tuple[Any, ...] = (batch_id,) if batch_id else ()
    batch_filter = "WHERE batch_id=%s" if batch_id else ""
    outbox_filter = "AND batch_id=%s" if batch_id else ""
    mysql_counts = {
        status.lower(): mysql_rows(
            f"SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status=%s {outbox_filter}",
            (status, *params),
        )[0]["n"]
        for status in ("PENDING", "PROCESSING", "FAILED", "DEAD", "SYNCED")
    }
    object_rows = mysql_rows(
        f"""
        SELECT object_id, bucket, object_key, etag, size_bytes, sha256, batch_id,
               object_status, staging_object_key
        FROM minio_objects {batch_filter}
        ORDER BY object_id LIMIT {settings.consistency_check_limit}
        """,
        params,
    )
    binding_where = "WHERE b.batch_id=%s AND o.object_id IS NULL" if batch_id else "WHERE o.object_id IS NULL"
    pointer_orphans = mysql_rows(
        f"""
        SELECT b.binding_id, b.file_object_id, b.batch_id
        FROM object_bindings b LEFT JOIN minio_objects o ON o.object_id=b.file_object_id
        {binding_where}
        """,
        params,
    )
    duplicate_locations = mysql_rows(
        f"""
        SELECT bucket, object_key, COUNT(*) AS count,
               GROUP_CONCAT(object_id ORDER BY object_id) AS object_ids
        FROM minio_objects
        {batch_filter}
        GROUP BY bucket, object_key
        HAVING COUNT(*) > 1
        ORDER BY count DESC, bucket, object_key
        """,
        params,
    )

    minio_result: dict[str, Any] = {"reachable": False, "missing": [], "mismatched": [], "staging_objects": []}
    if minio_endpoint_available():
        client = minio_client()
        available_buckets = {bucket.name for bucket in client.list_buckets()}
        minio_result["reachable"] = True
        for row in object_rows:
            try:
                stat = client.stat_object(row["bucket"], row["object_key"])
                if row.get("size_bytes") is not None and int(stat.size) != int(row["size_bytes"]):
                    minio_result["mismatched"].append(
                        {"object_id": row["object_id"], "expected_size": row["size_bytes"], "actual_size": stat.size}
                    )
            except Exception as exc:
                minio_result["missing"].append(
                    {"object_id": row["object_id"], "bucket": row["bucket"], "object_key": row["object_key"], "error": str(exc)}
                )
        buckets = available_buckets
        staging_prefix = f".staging/{batch_id}/" if batch_id else ".staging/"
        for bucket in buckets:
            for item in client.list_objects(bucket, prefix=staging_prefix, recursive=True):
                minio_result["staging_objects"].append(
                    {"bucket": bucket, "object_key": item.object_name, "last_modified": item.last_modified}
                )
                if len(minio_result["staging_objects"]) >= settings.consistency_check_limit:
                    break
    else:
        minio_result["error"] = f"MinIO endpoint is not reachable: {settings.minio_endpoint}"

    entity_filter = "AND r.batch_id=%s" if batch_id else ""
    entities = mysql_rows(
        f"""
        SELECT DISTINCT
          CASE WHEN r.entity_type='ExtractedFact' THEN 'ConfirmedFact' ELSE r.entity_type END AS entity_type,
          r.entity_id
        FROM ingest_records r
        LEFT JOIN extracted_facts f ON r.entity_type='ExtractedFact' AND f.fact_id=r.entity_id
        WHERE r.status='ACCEPTED' AND r.entity_id IS NOT NULL
          AND (r.entity_type<>'ExtractedFact' OR f.review_status='CONFIRMED') {entity_filter}
        LIMIT {settings.consistency_check_limit}
        """,
        params,
    )
    neo4j_result: dict[str, Any] = {
        "reachable": False,
        "missing_entities": [],
        "event_level_markers": "disabled",
        "projection": {
            "ok": False,
            "missing_nodes": [],
            "unexpected_nodes": [],
            "missing_relationships": [],
            "unexpected_relationships": [],
        },
    }
    if neo4j_endpoint_available():
        neo4j_result["reachable"] = True
        version_id = resolve_version()
        if entities:
            neo4j_result["missing_entities"] = run_cypher(
                """
                UNWIND $entities AS item
                OPTIONAL MATCH (n:DemoEntity {node_id:item.entity_id, ontology_version_id:$version_id})
                WITH item, n WHERE n IS NULL
                RETURN item.entity_type AS entity_type, item.entity_id AS entity_id
                """,
                entities=entities,
                version_id=version_id,
            )
        graph_counts = run_cypher(
            """
            MATCH (n:DemoEntity {ontology_version_id:$version_id})
            WITH count(n) AS nodes
            OPTIONAL MATCH (:DemoEntity {ontology_version_id:$version_id})-[r]->(:DemoEntity {ontology_version_id:$version_id})
            RETURN nodes, count(r) AS edges
            """,
            version_id=version_id,
        )
        neo4j_result.update(graph_counts[0] if graph_counts else {"nodes": 0, "edges": 0})
        from app.services.projection_service import projection_expectations

        expected = projection_expectations(version_id)
        if expected["ok"]:
            actual_nodes = {
                str(row["node_id"])
                for row in run_cypher(
                    """
                    MATCH (n:DemoEntity {ontology_version_id:$version_id})
                    RETURN n.node_id AS node_id
                    """,
                    version_id=version_id,
                )
            }
            actual_relationships = {
                (str(row["source_id"]), str(row["relation"]), str(row["target_id"]))
                for row in run_cypher(
                    """
                    MATCH (src:DemoEntity {ontology_version_id:$version_id})-[r]->
                          (dst:DemoEntity {ontology_version_id:$version_id})
                    RETURN src.node_id AS source_id, type(r) AS relation, dst.node_id AS target_id
                    """,
                    version_id=version_id,
                )
            }
            expected_nodes = set(expected["nodes"])
            expected_relationships = {
                (row["source_id"], row["relation"], row["target_id"])
                for row in expected["relationships"]
            }

            def relationship_rows(values: set[tuple[str, str, str]]) -> list[dict[str, str]]:
                return [
                    {"source_id": source_id, "relation": relation, "target_id": target_id}
                    for source_id, relation, target_id in sorted(values)
                ]

            projection_result = {
                "ok": expected_nodes == actual_nodes and expected_relationships == actual_relationships,
                "mapping_fingerprint": expected["mapping_fingerprint"],
                "expected_nodes": len(expected_nodes),
                "actual_nodes": len(actual_nodes),
                "expected_relationships": len(expected_relationships),
                "actual_relationships": len(actual_relationships),
                "missing_nodes": sorted(expected_nodes - actual_nodes),
                "unexpected_nodes": sorted(actual_nodes - expected_nodes),
                "missing_relationships": relationship_rows(expected_relationships - actual_relationships),
                "unexpected_relationships": relationship_rows(actual_relationships - expected_relationships),
            }
            neo4j_result["projection"] = projection_result
        else:
            neo4j_result["projection"] = {
                "ok": False,
                "errors": expected["errors"],
                "missing_nodes": [],
                "unexpected_nodes": [],
                "missing_relationships": [],
                "unexpected_relationships": [],
            }
    else:
        neo4j_result["error"] = f"Neo4j endpoint is not reachable: {settings.neo4j_uri}"

    unhealthy_outbox = sum(int(mysql_counts[key]) for key in ("pending", "processing", "failed", "dead"))
    ok = (
        minio_result["reachable"] and neo4j_result["reachable"] and unhealthy_outbox == 0
        and not pointer_orphans and not duplicate_locations
        and not minio_result["missing"] and not minio_result["mismatched"]
        and not minio_result["staging_objects"] and not neo4j_result["missing_entities"]
        and neo4j_result["projection"]["ok"]
    )
    return {
        "ok": ok,
        "batch_id": batch_id,
        "mysql": {
            "outbox": mysql_counts,
            "minio_objects": len(object_rows),
            "pointer_orphans": pointer_orphans,
            "duplicate_locations": duplicate_locations,
        },
        "minio": minio_result,
        "neo4j": neo4j_result,
    }
