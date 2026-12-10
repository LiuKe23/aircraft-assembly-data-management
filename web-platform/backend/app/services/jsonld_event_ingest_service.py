from __future__ import annotations

import hashlib
import json
import mimetypes
import re
from copy import deepcopy
from pathlib import PurePosixPath
from typing import Any
from urllib.parse import quote, unquote, urlsplit

from pyld import jsonld

from app.models.ingest import IngestManifest, PAYLOAD_MODELS
DMO_V4_VERSION = "DMO-V4"
DMO_NAMESPACE = "http://example.org/aircraft-assembly#"
INGEST_NAMESPACE = "urn:aircraft-assembly:ingest:"
EVENT_NAMESPACE = f"{INGEST_NAMESPACE}event:"
ENTITY_NAMESPACE = f"{INGEST_NAMESPACE}entity:"
SUBMISSION_NAMESPACE = f"{INGEST_NAMESPACE}submission:"
EVENT_DOCUMENT_TYPE = f"{INGEST_NAMESPACE}EventDocument"
ATTACHMENT_EVENT_TYPE = f"{INGEST_NAMESPACE}AttachmentEvent"

EVENT_TYPE_BY_RECORD_TYPE = {
    "task_status": "TaskStatusEvent",
    "equipment_status": "EquipmentStatusEvent",
    "hole_quality": "HoleQualityEvent",
    "equipment_process_sample": "EquipmentProcessSampleEvent",
    "assembly_object": "AssemblyObjectEvent",
    "assembly_object_relation": "AssemblyObjectRelationEvent",
    "process_operation": "ProcessOperationEvent",
    "operation_target": "OperationTargetEvent",
    "operation_dependency": "OperationDependencyEvent",
    "operation_resource": "OperationResourceEvent",
    "process_parameter_set": "ProcessParameterSetEvent",
    "resource_capability": "ResourceCapabilityEvent",
    "resource_status_snapshot": "ResourceStatusSnapshotEvent",
    "extracted_fact": "ExtractedFactCandidateEvent",
}
RECORD_TYPE_BY_EVENT_IRI = {
    f"{INGEST_NAMESPACE}{event_type}": record_type
    for record_type, event_type in EVENT_TYPE_BY_RECORD_TYPE.items()
}

_RELATION_KINDS = {
    "product": "product",
    "task": "task",
    "domain": "task_domain",
    "equipment": "equipment",
    "hole": "hole",
    "process": "process",
    "about": None,
    "parentObject": "assembly_object",
    "sourceObject": "assembly_object",
    "targetObject": "assembly_object",
    "operation": "process_operation",
    "object": "assembly_object",
    "predecessorOperation": "process_operation",
    "successorOperation": "process_operation",
    "appliesToOperation": "process_operation",
    "parameterSet": "parameter_set",
    "subjectObject": "assembly_object",
    "sourceAssetVersion": "engineering_asset_version",
    "applicableTo": None,
}
_BUSINESS_RELATIONS = {
    "product": "product_id",
    "task": "task_id",
    "domain": "domain_id",
    "equipment": "equipment_id",
    "hole": "hole_id",
    "process": "process_id",
}
_FIELD_TERM_OVERRIDES = {
    "coord_x": "coordXmm",
    "coord_y": "coordYmm",
    "coord_z": "coordZmm",
    "diameter_mm": "diameterMm",
    "diameter_measured": "diameterMeasuredMm",
    "countersink_depth": "countersinkDepthMm",
    "spindle_speed": "spindleSpeedRpm",
    "feed_speed": "feedSpeedMmPerMin",
    "temperature": "temperatureC",
    "load_value": "loadPercent",
    "current_value": "currentAmp",
    "spindle_torque": "spindleTorqueNm",
    "cutting_power": "cuttingPowerKw",
    "x": "xMm",
    "y": "yMm",
    "z": "zMm",
    "progress": "progressPercent",
}
_NUMERIC_FIELDS = {
    "coord_x", "coord_y", "coord_z", "diameter_mm", "diameter_measured",
    "countersink_depth", "x", "y", "z", "spindle_speed", "feed_speed",
    "temperature", "load_value", "current_value", "spindle_torque", "cutting_power",
    "progress", "confidence", "sequence_no",
}
_JSON_FIELDS = {"applicability", "requirement", "value", "values"}
_DATETIME_FIELDS = {
    "effective_from", "effective_to", "expires_at", "observed_at", "valid_from", "valid_to"
}
_LIST_FIELDS = {"applicable_object_ids", "operation_ids"}


def _camel(name: str) -> str:
    first, *rest = name.split("_")
    return first + "".join(part[:1].upper() + part[1:] for part in rest)


_FIELD_TO_TERM = {
    field: _FIELD_TERM_OVERRIDES.get(field, _camel(field))
    for model in PAYLOAD_MODELS.values()
    for field in model.model_fields
}
_TERM_TO_FIELD = {term: field for field, term in _FIELD_TO_TERM.items()}


def _term(iri: str, *, value_type: str | None = None, container: str | None = None) -> dict[str, str]:
    result = {"@id": iri}
    if value_type:
        result["@type"] = value_type
    if container:
        result["@container"] = container
    return result


_EVENT_CONTEXT: dict[str, Any] = {
    "@version": 1.1,
    "dmo": {"@id": DMO_NAMESPACE, "@prefix": True},
    "xsd": {"@id": "http://www.w3.org/2001/XMLSchema#", "@prefix": True},
    "ontologyVersion": _term(f"{INGEST_NAMESPACE}ontologyVersion"),
    "eventTime": _term(
        f"{INGEST_NAMESPACE}eventTime",
        value_type="http://www.w3.org/2001/XMLSchema#dateTime",
    ),
    "sourceSystem": _term(f"{INGEST_NAMESPACE}sourceSystem"),
    "sourceRecordId": _term(f"{INGEST_NAMESPACE}sourceRecordId"),
    "sourceVersion": _term(f"{INGEST_NAMESPACE}sourceVersion"),
    "sourceLocator": _term(f"{INGEST_NAMESPACE}sourceLocator"),
    "usage": _term(f"{INGEST_NAMESPACE}usage"),
    "fileField": _term(f"{INGEST_NAMESPACE}fileField"),
    "contentType": _term(f"{INGEST_NAMESPACE}contentType"),
    "assetId": _term(f"{INGEST_NAMESPACE}assetId"),
    "assetVersionId": _term(f"{INGEST_NAMESPACE}assetVersionId"),
    "assetVersionCode": _term(f"{INGEST_NAMESPACE}versionCode"),
    "versionCode": _term(f"{INGEST_NAMESPACE}versionCode"),
    "assetName": _term(f"{INGEST_NAMESPACE}assetName"),
    "description": _term(f"{INGEST_NAMESPACE}description"),
    "effectiveFrom": _term(
        f"{INGEST_NAMESPACE}effectiveFrom",
        value_type="http://www.w3.org/2001/XMLSchema#dateTime",
    ),
    "effectiveTo": _term(
        f"{INGEST_NAMESPACE}effectiveTo",
        value_type="http://www.w3.org/2001/XMLSchema#dateTime",
    ),
    "about": {"@id": f"{DMO_NAMESPACE}about", "@type": "@id"},
    "parentObject": {"@id": f"{DMO_NAMESPACE}parentObject", "@type": "@id"},
    "sourceObject": {"@id": f"{DMO_NAMESPACE}sourceObject", "@type": "@id"},
    "targetObject": {"@id": f"{DMO_NAMESPACE}targetObject", "@type": "@id"},
    "operation": {"@id": f"{DMO_NAMESPACE}operation", "@type": "@id"},
    "object": {"@id": f"{DMO_NAMESPACE}object", "@type": "@id"},
    "predecessorOperation": {"@id": f"{DMO_NAMESPACE}predecessorOperation", "@type": "@id"},
    "successorOperation": {"@id": f"{DMO_NAMESPACE}successorOperation", "@type": "@id"},
    "appliesToOperation": {
        "@id": f"{DMO_NAMESPACE}appliesToOperation",
        "@type": "@id",
        "@container": "@set",
    },
    "parameterSet": {"@id": f"{DMO_NAMESPACE}parameterSet", "@type": "@id"},
    "subjectObject": {"@id": f"{DMO_NAMESPACE}subjectObject", "@type": "@id"},
    "sourceAssetVersion": {"@id": f"{DMO_NAMESPACE}sourceAssetVersion", "@type": "@id"},
    "applicableTo": {
        "@id": f"{DMO_NAMESPACE}applicableTo",
        "@type": "@id",
        "@container": "@set",
    },
}
for _relation in _BUSINESS_RELATIONS:
    _EVENT_CONTEXT[_relation] = {"@id": f"{DMO_NAMESPACE}{_relation}", "@type": "@id"}
for _field, _term_name in _FIELD_TO_TERM.items():
    if _term_name in _EVENT_CONTEXT:
        continue
    _EVENT_CONTEXT[_term_name] = _term(
        f"{DMO_NAMESPACE}{_term_name}",
        value_type=(
            "@json" if _field in _JSON_FIELDS
            else "http://www.w3.org/2001/XMLSchema#dateTime" if _field in _DATETIME_FIELDS
            else "http://www.w3.org/2001/XMLSchema#decimal" if _field in _NUMERIC_FIELDS
            else None
        ),
        container="@set" if _field in _LIST_FIELDS else None,
    )

EVENT_JSONLD_CONTEXT = deepcopy(_EVENT_CONTEXT)
_ROOT_KEYS = {"@context", "@id", "@type", "ontologyVersion", "@graph"}
_COMMON_EVENT_KEYS = {
    "@id", "@type", "eventTime", "sourceSystem", "sourceRecordId", "sourceVersion", "sourceLocator"
}
_ATTACHMENT_KEYS = _COMMON_EVENT_KEYS | {
    "about", "usage", "fileField", "contentType", "assetId", "assetVersionId", "assetVersionCode", "versionCode",
    "assetName", "description", "effectiveFrom", "effectiveTo", "applicableTo",
}

_SPECIAL_RELATION_FIELDS: dict[str, dict[str, str]] = {
    "assembly_object": {"parent_object_id": "parentObject"},
    "assembly_object_relation": {
        "source_object_id": "sourceObject", "target_object_id": "targetObject"
    },
    "operation_target": {"operation_id": "operation", "object_id": "object"},
    "operation_dependency": {
        "predecessor_operation_id": "predecessorOperation",
        "successor_operation_id": "successorOperation",
    },
    "operation_resource": {"operation_id": "operation", "equipment_id": "equipment"},
    "process_parameter_set": {"operation_ids": "appliesToOperation"},
    "resource_capability": {"equipment_id": "equipment"},
    "resource_status_snapshot": {"equipment_id": "equipment"},
    "extracted_fact": {
        "subject_object_id": "subjectObject", "source_asset_version_id": "sourceAssetVersion"
    },
}
_ABOUT_FIELDS = {
    "assembly_object": ("assembly_object", "object_id"),
    "process_operation": ("process_operation", "operation_id"),
    "process_parameter_set": ("parameter_set", "parameter_set_id"),
}
_ID_FROM_EVENT = {
    "operation_target": "target_id",
    "operation_dependency": "dependency_id",
    "operation_resource": "binding_id",
    "resource_capability": "capability_id",
    "resource_status_snapshot": "snapshot_id",
    "extracted_fact": "fact_id",
}
_USAGE_BUCKET = {
    "geometry_model": ("aero-geometry", "geometry"),
    "process_document": ("aero-docs", "process"),
    "quality_image": ("aero-images", "quality"),
    "ontology_file": ("aero-ontology", "ontology"),
}


def event_jsonld_context(version_id: str = DMO_V4_VERSION) -> dict[str, Any]:
    if version_id != DMO_V4_VERSION:
        raise ValueError(f"JSON-LD event context is not available for ontology version {version_id}")
    return {"@context": deepcopy(EVENT_JSONLD_CONTEXT)}


def _validate_local_context(value: Any) -> None:
    if not isinstance(value, dict) or value.get("@version") != 1.1:
        raise ValueError("@context must use the local DMO-V4 context with JSON-LD 1.1")
    unknown = sorted(set(value) - set(EVENT_JSONLD_CONTEXT))
    if unknown:
        raise ValueError(f"@context contains an unsupported term: {unknown[0]}")
    for term, definition in value.items():
        if definition != EVENT_JSONLD_CONTEXT[term]:
            raise ValueError(f"@context term {term} does not match the local DMO-V4 definition")


def _type_iri(value: Any, path: str) -> str:
    if isinstance(value, list) and len(value) == 1:
        value = value[0]
    if not isinstance(value, str):
        raise ValueError(f"{path} must declare exactly one @type")
    if value.startswith("dmo:"):
        value = f"{DMO_NAMESPACE}{value[4:]}"
    if not urlsplit(value).scheme:
        raise ValueError(f"{path} must be a supported absolute IRI")
    return value


def _absolute_iri(value: Any, path: str) -> str:
    if not isinstance(value, str) or len(value) > 512 or not urlsplit(value).scheme:
        raise ValueError(f"{path} must be an absolute IRI no longer than 512 characters")
    return value


def entity_iri(kind: str, identifier: str) -> str:
    return f"{ENTITY_NAMESPACE}{kind}:{quote(str(identifier), safe='-._~')}"


def _entity_ref(value: Any, path: str, expected_kind: str | None = None) -> tuple[str, str, str]:
    if isinstance(value, dict):
        if set(value) != {"@id"}:
            raise ValueError(f"{path} must be an @id reference")
        value = value["@id"]
    iri = _absolute_iri(value, path)
    if not iri.startswith(ENTITY_NAMESPACE):
        raise ValueError(f"{path} must use a canonical aircraft-assembly entity IRI")
    remainder = iri[len(ENTITY_NAMESPACE):]
    kind, separator, encoded_id = remainder.partition(":")
    identifier = unquote(encoded_id)
    if not separator or not kind or not identifier or quote(identifier, safe="-._~") != encoded_id:
        raise ValueError(f"{path} must contain a canonical entity identifier")
    if expected_kind and kind != expected_kind:
        raise ValueError(f"{path} must reference an entity of kind {expected_kind}")
    return iri, kind, identifier


def _record_id(iri: str) -> str:
    return f"EVT-{hashlib.sha256(iri.encode('utf-8')).hexdigest()}"


def _submission_batch_id(iri: str) -> str:
    return f"INGEST-{hashlib.sha256(iri.encode('utf-8')).hexdigest()}"


def _source_ref(node: dict[str, Any], path: str) -> dict[str, Any]:
    required = ("sourceSystem", "sourceRecordId")
    if any(not isinstance(node.get(key), str) or not node[key].strip() for key in required):
        raise ValueError(f"{path} requires sourceSystem and sourceRecordId")
    result = {
        "source_system": node["sourceSystem"],
        "source_record_id": node["sourceRecordId"],
        "source_version": node.get("sourceVersion") or "",
    }
    if node.get("sourceLocator") is not None:
        result["source_locator"] = node["sourceLocator"]
    return result


def _one_relation(node: dict[str, Any], name: str, path: str, required: bool = False, kind: str | None = None):
    value = node.get(name)
    if value is None:
        if required:
            raise ValueError(f"{path}.{name} is required")
        return None
    if isinstance(value, list):
        if len(value) != 1:
            raise ValueError(f"{path}.{name} must contain exactly one reference")
        value = value[0]
    return _entity_ref(value, f"{path}.{name}", kind)


def _many_relations(node: dict[str, Any], name: str, path: str, kind: str | None = None) -> list[tuple[str, str, str]]:
    value = node.get(name, [])
    if not isinstance(value, list):
        value = [value]
    return [_entity_ref(item, f"{path}.{name}[{index}]", kind) for index, item in enumerate(value)]


def _object_id_from_kind(ref: tuple[str, str, str] | None) -> str | None:
    return ref[2] if ref else None


def _event_payload(node: dict[str, Any], record_type: str, event_iri: str) -> dict[str, Any]:
    path = f"event {event_iri}"
    model = PAYLOAD_MODELS[record_type]
    relation_fields = _SPECIAL_RELATION_FIELDS.get(record_type, {})
    payload: dict[str, Any] = {}
    for field in model.model_fields:
        if field in relation_fields or field in _ABOUT_FIELDS.get(record_type, (None, None))[1:]:
            continue
        if field == _ID_FROM_EVENT.get(record_type):
            continue
        term = _FIELD_TO_TERM[field]
        if term in node:
            payload[field] = node[term]

    about = _one_relation(node, "about", path, required=record_type in _ABOUT_FIELDS)
    if record_type in _ABOUT_FIELDS:
        expected_kind, field = _ABOUT_FIELDS[record_type]
        if about and about[1] != expected_kind:
            raise ValueError(f"{path}.about must reference an entity of kind {expected_kind}")
        payload[field] = _object_id_from_kind(about)
    for field, relation_name in relation_fields.items():
        expected_kind = _RELATION_KINDS[relation_name]
        required = model.model_fields[field].is_required()
        if field in _LIST_FIELDS:
            refs = _many_relations(node, relation_name, path, expected_kind)
            payload[field] = [item[2] for item in refs]
        else:
            ref = _one_relation(node, relation_name, path, required=required, kind=expected_kind)
            if ref:
                payload[field] = ref[2]
    if record_type in _ID_FROM_EVENT:
        payload[_ID_FROM_EVENT[record_type]] = _record_id(event_iri)

    for field, relation_name in _SPECIAL_RELATION_FIELDS.get(record_type, {}).items():
        if relation_name not in node:
            continue
        value = node[relation_name]
        if field in _LIST_FIELDS:
            continue
        if field in payload and payload[field] is None:
            payload.pop(field)

    validated = model.model_validate(payload)
    return validated.model_dump(exclude_none=True)


def _event_relations(node: dict[str, Any], path: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for name, kind in _RELATION_KINDS.items():
        if name not in node:
            continue
        if name in {"applicableTo", "appliesToOperation"}:
            result[name] = [item[0] for item in _many_relations(node, name, path, kind)]
        else:
            result[name] = _one_relation(node, name, path, kind=kind)[0]
    return result


def _business_key(node: dict[str, Any], record_type: str, path: str) -> dict[str, Any]:
    key = {}
    core_record = record_type in {
        "task_status", "equipment_status", "hole_quality", "equipment_process_sample"
    }
    for relation, field in _BUSINESS_RELATIONS.items():
        required = field == "product_id" or core_record and field not in {"hole_id", "process_id"}
        if field == "hole_id" and record_type in {"hole_quality", "equipment_process_sample"}:
            required = True
        ref = _one_relation(node, relation, path, required=required)
        if ref:
            if field == "hole_id":
                if ":" not in ref[2]:
                    raise ValueError(f"{path}.hole must use a domain-qualified hole identifier")
                domain_id, hole_id = ref[2].split(":", 1)
                if key.get("domain_id") and domain_id != key["domain_id"]:
                    raise ValueError(f"{path}.hole domain does not match the domain relation")
                key[field] = hole_id
                key.setdefault("domain_id", domain_id)
            else:
                key[field] = ref[2]
    return key


def _content_fields(record_type: str) -> set[str]:
    relation_fields = set(_SPECIAL_RELATION_FIELDS.get(record_type, {}))
    relation_fields.update(_ABOUT_FIELDS.get(record_type, (None, None))[1:])
    relation_fields.add(_ID_FROM_EVENT.get(record_type, ""))
    return set(PAYLOAD_MODELS[record_type].model_fields) - relation_fields


def _normalize_attachment(
    node: dict[str, Any], submission_batch_id: str, index: int
) -> dict[str, Any]:
    event_iri = _absolute_iri(node.get("@id"), f"@graph[{index}].@id")
    path = f"attachment {event_iri}"
    source_ref = _source_ref(node, path)
    about = _one_relation(node, "about", path, required=True)
    allowed_owner_kinds = {"product", "task_domain", "hole", "assembly_object", "process_operation"}
    if about[1] not in allowed_owner_kinds:
        raise ValueError(f"{path}.about references an unsupported attachment owner kind")
    usage = node.get("usage")
    if usage not in _USAGE_BUCKET:
        raise ValueError(f"{path}.usage is unsupported")
    file_field = node.get("fileField")
    if not isinstance(file_field, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,127}", file_field):
        raise ValueError(f"{path}.fileField must be a simple multipart field name")
    content_type = node.get("contentType")
    if not isinstance(content_type, str) or "/" not in content_type:
        raise ValueError(f"{path}.contentType is required")
    object_id = f"OBJ-{hashlib.sha256(event_iri.encode('utf-8')).hexdigest()[:60]}"
    bucket, prefix = _USAGE_BUCKET[usage]
    filename = PurePosixPath(file_field).name
    asset_id = node.get("assetId")
    asset_version_id = node.get("assetVersionId")
    version_code = node.get("versionCode")
    asset_name = node.get("assetName")
    if "assetVersionCode" in node:
        asset_version_code = node["assetVersionCode"]
        if not isinstance(asset_version_code, str) or not asset_version_code.strip():
            raise ValueError(f"{path}.assetVersionCode must be a non-empty string")
        if not isinstance(asset_id, str) or not asset_id.strip():
            raise ValueError(f"{path}.assetId is required with assetVersionCode")
        if "versionCode" in node and version_code != asset_version_code:
            raise ValueError(f"{path}.assetVersionCode and versionCode must match when both are provided")
        version_code = asset_version_code
        if asset_version_id is None:
            identity = json.dumps([asset_id, version_code], ensure_ascii=False, separators=(",", ":"))
            asset_version_id = f"ASSETVER-{hashlib.sha256(identity.encode('utf-8')).hexdigest()}"
        if asset_name is None:
            asset_name = asset_id
    applicable_refs = _many_relations(node, "applicableTo", path)
    if any(item[1] not in allowed_owner_kinds for item in applicable_refs):
        raise ValueError(f"{path}.applicableTo contains an unsupported object kind")
    applicable_assembly_objects = [item[2] for item in applicable_refs if item[1] == "assembly_object"]
    legacy_owner_kind = {"product": "product_batch", "task_domain": "task_domain"}.get(about[1], about[1])
    return {
        "record_id": _record_id(event_iri),
        "input_iri": event_iri,
        "input_type_iri": ATTACHMENT_EVENT_TYPE,
        "ontology_version_id": DMO_V4_VERSION,
        "event_time": node.get("eventTime"),
        "source_ref": source_ref,
        "event_relations": {"about": about[0], "applicableTo": [item[0] for item in applicable_refs]},
        "object_id": object_id,
        "file_field": file_field,
        "usage": usage,
        "business_object_kind": legacy_owner_kind,
        "business_object_id": about[2],
        "bucket": bucket,
        "object_key": f"events/{submission_batch_id}/{prefix}/{object_id}/{filename}",
        "content_type": content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream",
        "asset_id": asset_id,
        "asset_version_id": asset_version_id,
        "version_code": version_code,
        "asset_name": asset_name,
        "applicable_object_ids": applicable_assembly_objects,
        "effective_from": node.get("effectiveFrom"),
        "effective_to": node.get("effectiveTo"),
        "description": node.get("description"),
        "content_json": {
            key: node[key]
            for key in (
                "usage", "fileField", "contentType", "assetId", "assetVersionId",
                "assetVersionCode", "versionCode", "assetName", "description",
            )
            if key in node
        },
    }


def parse_jsonld_event_document(document: Any) -> tuple[IngestManifest, str]:
    if not isinstance(document, dict):
        raise ValueError("JSON-LD event document must be a JSON object")
    unknown_root = sorted(set(document) - _ROOT_KEYS)
    if unknown_root:
        raise ValueError(f"Unknown JSON-LD event document property: {unknown_root[0]}")
    _validate_local_context(document.get("@context"))
    if document.get("ontologyVersion") != DMO_V4_VERSION:
        raise ValueError(f"ontologyVersion must be {DMO_V4_VERSION}")
    submission_iri = _absolute_iri(document.get("@id"), "document.@id")
    if _type_iri(document.get("@type"), "document.@type") != EVENT_DOCUMENT_TYPE:
        raise ValueError(f"document @type must be {EVENT_DOCUMENT_TYPE}")
    graph = document.get("@graph")
    if not isinstance(graph, list) or not graph:
        raise ValueError("@graph must be a non-empty array of event nodes")
    context_terms = set(document["@context"])
    for key in ("ontologyVersion",):
        if key not in context_terms:
            raise ValueError(f"@context must define {key}")
    for index, node in enumerate(graph):
        if not isinstance(node, dict):
            continue
        missing_terms = sorted(key for key in node if not key.startswith("@") and key not in context_terms)
        if missing_terms:
            raise ValueError(f"Unknown property or @context term {missing_terms[0]} at @graph[{index}]")
        event_type = node.get("@type")
        types = event_type if isinstance(event_type, list) else [event_type]
        for item in types:
            if (
                isinstance(item, str)
                and ":" in item
                and not item.startswith(("http://", "https://", "urn:"))
                and item.split(":", 1)[0] not in context_terms
            ):
                raise ValueError(f"@context does not define event type prefix at @graph[{index}]")
    try:
        expanded = jsonld.expand(
            document,
            options={
                "base": "urn:aircraft-assembly:document:",
                "documentLoader": lambda url, options=None: (_ for _ in ()).throw(
                    ValueError(f"Remote JSON-LD context loading is disabled: {url}")
                ),
            },
        )
    except Exception as exc:
        raise ValueError(f"Invalid JSON-LD event document: {exc}") from exc
    if not expanded:
        raise ValueError("JSON-LD event document expanded to an empty graph")

    batch_id = _submission_batch_id(submission_iri)
    seen_iris: set[str] = set()
    records: list[dict[str, Any]] = []
    attachments: list[dict[str, Any]] = []
    source_ids: set[tuple[str, str, str]] = set()
    for index, node in enumerate(graph):
        path = f"@graph[{index}]"
        if not isinstance(node, dict):
            raise ValueError(f"{path} must be an object")
        iri = _absolute_iri(node.get("@id"), f"{path}.@id")
        if iri in seen_iris:
            raise ValueError(f"Duplicate event @id: {iri}")
        seen_iris.add(iri)
        type_iri = _type_iri(node.get("@type"), f"{path}.@type")
        if node.get("eventTime") is None:
            raise ValueError(f"{path}.eventTime is required")
        source_ref = _source_ref(node, path)
        source_identity = (
            source_ref["source_system"], source_ref["source_record_id"], source_ref.get("source_version", "")
        )
        if source_identity in source_ids:
            raise ValueError(f"Duplicate source identity in JSON-LD event document: {source_identity[0]}/{source_identity[1]}")
        source_ids.add(source_identity)

        if type_iri == ATTACHMENT_EVENT_TYPE:
            unknown = sorted(set(node) - _ATTACHMENT_KEYS)
            if unknown:
                raise ValueError(f"Unknown property at {path}: {unknown[0]}")
            attachments.append(_normalize_attachment(node, batch_id, index))
            continue

        record_type = RECORD_TYPE_BY_EVENT_IRI.get(type_iri)
        if not record_type:
            raise ValueError(f"Unsupported JSON-LD event @type: {type_iri}")
        allowed = _COMMON_EVENT_KEYS | set(_FIELD_TO_TERM.values()) | set(_RELATION_KINDS)
        unknown = sorted(set(node) - allowed)
        if unknown:
            raise ValueError(f"Unknown property at {path}: {unknown[0]}")
        expected_payload_terms = {_FIELD_TO_TERM[field] for field in _content_fields(record_type)}
        allowed_for_type = _COMMON_EVENT_KEYS | expected_payload_terms | set(_BUSINESS_RELATIONS)
        allowed_for_type.update(_SPECIAL_RELATION_FIELDS.get(record_type, {}).values())
        allowed_for_type.update({"about"} if record_type in _ABOUT_FIELDS else set())
        if set(node) - allowed_for_type:
            extra = sorted(set(node) - allowed_for_type)[0]
            raise ValueError(f"Property {extra} is not allowed for event type {type_iri}")

        key = _business_key(node, record_type, path)
        payload = _event_payload(node, record_type, iri)
        input_relations = _event_relations(node, path)
        records.append(
            {
                "record_id": _record_id(iri),
                "record_type": record_type,
                "event_time": node["eventTime"],
                "business_key": key,
                "payload": payload,
                "source_ref": source_ref,
                "input_iri": iri,
                "input_type_iri": type_iri,
                "ontology_version_id": DMO_V4_VERSION,
                "event_relations": input_relations,
            }
        )

    normalized = IngestManifest.model_validate(
        {
            "schema_version": "4.0",
            "batch_id": batch_id,
            "source": "jsonld-event-document",
            "records": records,
            "attachments": attachments,
        }
    )
    return normalized, submission_iri


def to_jsonld_event_document(manifest: dict[str, Any], submission_iri: str | None = None) -> dict[str, Any]:
    """Convert simulator fixtures to the public event-document contract."""
    batch_id = str(manifest["batch_id"])
    submission_iri = submission_iri or f"{SUBMISSION_NAMESPACE}{quote(batch_id, safe='-._~')}"
    nodes: list[dict[str, Any]] = []
    for record in manifest.get("records", []):
        record_type = record["record_type"]
        if record_type not in EVENT_TYPE_BY_RECORD_TYPE:
            raise ValueError(f"Unsupported simulator record_type: {record_type}")
        payload = dict(record.get("payload") or {})
        if record_type in _ID_FROM_EVENT:
            payload.pop(_ID_FROM_EVENT[record_type], None)
        node: dict[str, Any] = {
            "@id": f"{EVENT_NAMESPACE}{quote(record['record_id'], safe='-._~')}",
            "@type": f"{INGEST_NAMESPACE}{EVENT_TYPE_BY_RECORD_TYPE[record_type]}",
            "eventTime": record["event_time"],
        }
        source_ref = record.get("source_ref") or {
            "source_system": manifest.get("source", "simulator"),
            "source_record_id": record["record_id"],
            "source_version": "1",
        }
        node.update(
            {
                "sourceSystem": source_ref["source_system"],
                "sourceRecordId": source_ref["source_record_id"],
                "sourceVersion": source_ref.get("source_version") or "",
            }
        )
        if source_ref.get("source_locator"):
            node["sourceLocator"] = source_ref["source_locator"]
        business_key = record.get("business_key") or {}
        for field, kind in (("product_id", "product"), ("task_id", "task"), ("domain_id", "task_domain"),
                            ("equipment_id", "equipment"), ("hole_id", "hole"), ("process_id", "process")):
            if business_key.get(field):
                relation = {"product_id": "product", "task_id": "task", "domain_id": "domain",
                            "equipment_id": "equipment", "hole_id": "hole", "process_id": "process"}[field]
                identifier = business_key[field]
                if field == "hole_id":
                    identifier = f"{business_key['domain_id']}:{identifier}"
                node[relation] = {"@id": entity_iri(kind, identifier)}

        relation_fields = _SPECIAL_RELATION_FIELDS.get(record_type, {})
        about_kind, about_field = _ABOUT_FIELDS.get(record_type, (None, None))
        if about_field and payload.get(about_field):
            node["about"] = {"@id": entity_iri(about_kind, payload.pop(about_field))}
        for field, relation in relation_fields.items():
            if field not in payload:
                continue
            kind = _RELATION_KINDS[relation]
            if field in _LIST_FIELDS:
                node[relation] = [{"@id": entity_iri(kind, item)} for item in payload.pop(field)]
            elif payload[field] is not None:
                node[relation] = {"@id": entity_iri(kind, payload.pop(field))}
            else:
                payload.pop(field)
        for field, value in payload.items():
            term = _FIELD_TO_TERM[field]
            node[term] = value
        nodes.append(node)

    for attachment in manifest.get("attachments", []):
        owner_kind = attachment.get("business_object_kind")
        owner_id = attachment.get("business_object_id")
        owner_kind = {
            "product_batch": "product", "task_domain": "task_domain", "hole": "hole",
            "assembly_object": "assembly_object", "process_operation": "process_operation",
        }.get(owner_kind, owner_kind)
        node = {
            "@id": f"{EVENT_NAMESPACE}{quote(attachment['record_id'], safe='-._~')}",
            "@type": ATTACHMENT_EVENT_TYPE,
            "eventTime": manifest.get("created_at") or manifest.get("event_time") or "2026-01-01T00:00:00+00:00",
            "sourceSystem": (attachment.get("source_ref") or {}).get("source_system", manifest.get("source", "simulator")),
            "sourceRecordId": (attachment.get("source_ref") or {}).get("source_record_id", attachment["record_id"]),
            "sourceVersion": (attachment.get("source_ref") or {}).get("source_version", "1"),
            "about": {"@id": entity_iri(owner_kind, owner_id)},
            "usage": attachment["usage"],
            "fileField": attachment["file_field"],
            "contentType": attachment["content_type"],
            "applicableTo": [
                {"@id": entity_iri(owner_kind, object_id)}
                for object_id in (attachment.get("applicable_object_ids") or [owner_id])
            ],
        }
        if attachment.get("asset_version_id"):
            node.update(
                {
                    "assetId": attachment["asset_id"],
                    "assetVersionId": attachment["asset_version_id"],
                    "versionCode": attachment["version_code"],
                    "assetName": attachment["asset_name"],
                }
            )
        source_ref = attachment.get("source_ref") or {}
        if source_ref.get("source_locator"):
            node["sourceLocator"] = source_ref["source_locator"]
        if attachment.get("description"):
            node["description"] = attachment["description"]
        if attachment.get("effective_from"):
            node["effectiveFrom"] = attachment["effective_from"]
        if attachment.get("effective_to"):
            node["effectiveTo"] = attachment["effective_to"]
        nodes.append(node)

    return {
        "@context": deepcopy(EVENT_JSONLD_CONTEXT),
        "@id": submission_iri,
        "@type": EVENT_DOCUMENT_TYPE,
        "ontologyVersion": DMO_V4_VERSION,
        "@graph": nodes,
    }
