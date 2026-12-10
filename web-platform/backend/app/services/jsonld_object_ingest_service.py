from __future__ import annotations

import hashlib
import json
import re
from typing import Any

from app.models.ingest import IngestManifest
from app.services.jsonld_event_ingest_service import (
    DMO_NAMESPACE, DMO_V4_VERSION, INGEST_NAMESPACE, _submission_batch_id, entity_iri,
)


_TYPES = {
    "Product": ("product", "name rootAssembly", ""),
    "Assembly": ("assembly", "name", "hasPart"),
    "Part": ("part", "name", ""),
    "ProcessOperation": ("operation", "name operationType operatesOn requiresResource", ""),
    "Equipment": ("equipment", "name", ""),
    "ResourceStatusSnapshot": ("snapshot", "equipment status observedAt expiresAt", ""),
    "EngineeringAssetVersion": ("asset", "assetKind assetId assetVersionCode about applicableTo fileField contentType", "name"),
}
_ID = r"[A-Za-z0-9][A-Za-z0-9._-]*"
_SOURCE = "jsonld-object-document"
_PREFIXES = {prefix: f"{INGEST_NAMESPACE}object:{prefix}:" for prefix, _, _ in _TYPES.values()}
_PREFIXES["submission"] = f"{INGEST_NAMESPACE}submission:"
_COMPACT = {prefix: "eq" if prefix == "equipment" else prefix for prefix in _PREFIXES}
_RELATIONS = {"rootAssembly", "hasPart", "operatesOn", "requiresResource", "equipment", "about", "applicableTo"}
_ARRAYS = {"hasPart", "operatesOn", "requiresResource", "applicableTo"}
_CAPS = {"product": 64, "equipment": 64, "snapshot": 128, "asset": 128, "submission": 128}

OBJECT_JSONLD_CONTEXT = {
    "@version": 1.1,
    "@vocab": DMO_NAMESPACE,
    **{_COMPACT[prefix]: {"@id": iri, "@prefix": True} for prefix, iri in _PREFIXES.items()},
    **{key: {"@id": f"{INGEST_NAMESPACE}{key}"} for key in ("ontologyVersion", "fileField", "contentType")},
    "assetVersionCode": {"@id": f"{INGEST_NAMESPACE}versionCode"},
    **{
        key: {"@id": f"{DMO_NAMESPACE}{key}", "@type": "@id", **({"@container": "@set"} if key in _ARRAYS else {})}
        for key in sorted(_RELATIONS)
    },
    **{
        key: {"@id": f"{DMO_NAMESPACE}{key}", "@type": "http://www.w3.org/2001/XMLSchema#dateTime"}
        for key in ("observedAt", "expiresAt")
    },
}


def _identity(value: Any, prefixes: set[str]) -> tuple[str, str]:
    if isinstance(value, dict) and set(value) == {"@id"}:
        value = value["@id"]
    if isinstance(value, str):
        for prefix in sorted(prefixes):
            for head in (f"{_COMPACT[prefix]}:", _PREFIXES[prefix]):
                if value.startswith(head):
                    identifier = value[len(head):]
                    if re.fullmatch(_ID, identifier) and len(identifier) <= _CAPS.get(prefix, 96):
                        return prefix, identifier
    raise ValueError(f"Invalid object identifier {value!r}; expected a reference for {', '.join(sorted(prefixes))}")


def _digest(*parts: str) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def parse_jsonld_object_document(document: Any, *, validate_relation_types: bool = True) -> tuple[IngestManifest, str]:
    if not isinstance(document, dict) or set(document) != {"@context", "@id", "ontologyVersion", "@graph"}:
        raise ValueError("Object document requires @context, @id, ontologyVersion and @graph")
    if document["@context"] != OBJECT_JSONLD_CONTEXT or document["ontologyVersion"] != DMO_V4_VERSION:
        raise ValueError("Use the local DMO-V4 object @context and ontologyVersion")
    if not isinstance(document["@id"], str):
        raise ValueError("Document @id must be a string")
    _, submission_id = _identity(document["@id"], {"submission"})
    submission = f"{_PREFIXES['submission']}{submission_id}"
    batch_id = _submission_batch_id(submission)
    graph = document["@graph"]
    if not isinstance(graph, list) or not graph:
        raise ValueError("@graph must be a non-empty array of nodes")

    nodes: dict[tuple[str, str], dict] = {}
    seen_ids: set[tuple[str, str]] = set()
    for node in graph:
        if not isinstance(node, dict) or not isinstance(node.get("@type"), str) or node["@type"] not in _TYPES:
            raise ValueError("Unsupported or missing object @type")
        prefix, required, optional = _TYPES[node["@type"]]
        required_fields = set(required.split()) | {"@id", "@type"}
        if required_fields - node.keys() or node.keys() - required_fields - set(optional.split()):
            raise ValueError(f"Invalid fields for {node['@type']}: missing {sorted(required_fields - node.keys())}, "
                             f"unexpected {sorted(node.keys() - required_fields - set(optional.split()))}")
        if not isinstance(node["@id"], str):
            raise ValueError("Node @id must be a string")
        key = _identity(node["@id"], {prefix})
        unique_key = (prefix, key[1].casefold())
        if unique_key in seen_ids:
            raise ValueError(f"Duplicate node @id: {node['@id']}")
        seen_ids.add(unique_key)
        for field in node.keys() - _RELATIONS - {"@id", "@type"}:
            value = node[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
            if field in {"observedAt", "expiresAt"} and not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})", value
            ):
                raise ValueError(f"{field} must be a date-time with timezone")
        nodes[key] = node

    def ref(value: Any, *prefixes: str) -> tuple[str, str]:
        allowed = set(prefixes) if validate_relation_types else set(_PREFIXES) - {"submission"}
        key = _identity(value, allowed)
        if key not in nodes:
            raise ValueError(f"Reference must be declared in @graph: {value!r}")
        return key

    def refs(values: Any, *prefixes: str) -> list[tuple[str, str]]:
        if not isinstance(values, list) or not values:
            raise ValueError("Expected a non-empty array of object references")
        keys = [ref(value, *prefixes) for value in values]
        if len(set(keys)) != len(keys):
            raise ValueError("Duplicate object reference")
        return sorted(keys)

    parents: dict[tuple[str, str], tuple[str, str]] = {}
    for key, node in sorted(nodes.items()):
        children = ([ref(node["rootAssembly"], "assembly")] if key[0] == "product" else
                    refs(node["hasPart"], "assembly", "part") if "hasPart" in node else [])
        for child in children:
            if child in parents:
                raise ValueError(f"Object {child[1]} has more than one parent")
            parents[child] = key

    products: dict[tuple[str, str], str] = {}
    for key in nodes:
        if key[0] not in {"product", "assembly", "part"}:
            continue
        path: set[tuple[str, str]] = set()
        current = key
        while current[0] != "product":
            if current in path or current not in parents:
                raise ValueError(f"Product structure has a cycle or no product root: {key[1]}")
            path.add(current)
            current = parents[current]
        products[key] = current[1]

    object_ids = [identifier for kind, identifier in products]
    if len(set(map(str.casefold, object_ids))) != len(object_ids):
        raise ValueError("Product, assembly and part codes must be unique within @graph")

    records: list[dict] = []
    attachments: list[dict] = []

    def audit(key: tuple[str, str], kind: str, relation_key: str = "") -> dict:
        iri = _PREFIXES[key[0]] + key[1]
        action = _digest(submission, iri, kind, relation_key)
        return {
            "record_id": f"OBJREC-{action}",
            "input_iri": f"{INGEST_NAMESPACE}object-record:{action}",
            "input_type_iri": DMO_NAMESPACE + nodes[key]["@type"],
            "ontology_version_id": DMO_V4_VERSION,
            "source_ref": {"source_system": _SOURCE, "source_record_id": _digest(iri, kind, relation_key)},
        }

    def record(key, kind, payload, *, product=None, time=None, relation_key="", relations=None):
        records.append({**audit(key, kind, relation_key), "record_type": kind, "event_time": time,
                        "business_key": {"product_id": product}, "payload": payload,
                        "event_relations": {"nodeIri": _PREFIXES[key[0]] + key[1], **(relations or {})}})

    operation_products = {}
    for key, node in sorted(nodes.items()):
        kind, identifier = key
        if kind in {"product", "assembly", "part"}:
            parent = parents.get(key)
            record(key, "assembly_object", {
                "object_id": identifier, "object_code": identifier, "object_type": kind.upper(),
                "object_name": node["name"], "parent_object_id": parent[1] if parent else None,
            }, product=products[key], relations={"parent": entity_iri("assembly_object", parent[1])} if parent else {})
        elif kind == "equipment":
            record(key, "equipment_profile", {"equipment_id": identifier, "equipment_name": node["name"]})
        elif kind == "operation":
            targets = refs(node["operatesOn"], "part")
            equipment = refs(node["requiresResource"], "equipment")
            product = products[targets[0]]
            if any(products[target] != product for target in targets):
                raise ValueError("Operation targets must belong to the same product")
            operation_products[key] = product
            record(key, "process_operation", {"operation_id": identifier, "operation_code": identifier,
                   "operation_name": node["name"], "operation_type": node["operationType"]}, product=product)
            for target in targets:
                record(key, "operation_target", {"target_id": f"TARGET-{_digest(identifier, target[1])}",
                       "operation_id": identifier, "object_id": target[1], "target_role": "TARGET"},
                       product=product, relation_key=target[1], relations={"operatesOn": entity_iri("assembly_object", target[1])})
            for device in equipment:
                record(key, "operation_resource", {"binding_id": f"RESOURCE-{_digest(identifier, device[1])}",
                       "operation_id": identifier, "equipment_id": device[1], "equipment_name": nodes[device]["name"]},
                       product=product, relation_key=device[1], relations={"requiresResource": entity_iri("equipment", device[1])})
        elif kind == "snapshot":
            device = ref(node["equipment"], "equipment")
            record(key, "resource_status_snapshot", {"snapshot_id": identifier, "equipment_id": device[1],
                   "equipment_name": nodes[device]["name"], "status": node["status"],
                   "observed_at": node["observedAt"], "expires_at": node["expiresAt"]},
                   time=node["observedAt"], relations={"equipment": entity_iri("equipment", device[1])})

    for key, node in sorted(nodes.items()):
        if key[0] != "asset":
            continue
        if node["assetKind"] == "PROCESS_DOCUMENT" and node["contentType"] == "application/pdf":
            owner = ref(node["about"], "operation")
            scope = refs(node["applicableTo"], "part")
            product, owner_kind, usage, bucket = operation_products[owner], "process_operation", "process_document", "aero-docs"
        elif node["assetKind"] == "DIGITAL_MODEL" and node["contentType"] == "model/step":
            owner = ref(node["about"], "product", "part")
            scope = refs(node["applicableTo"], "product", "part")
            product, owner_kind, usage, bucket = products[owner], "assembly_object", "geometry_model", "aero-geometry"
        else:
            raise ValueError("Expected PROCESS_DOCUMENT with application/pdf or DIGITAL_MODEL with model/step")
        if any(products[target] != product for target in scope):
            raise ValueError("Asset owner and applicability must belong to the same product")
        field = node["fileField"]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,127}", field) or field == "document":
            raise ValueError("Invalid or reserved fileField")
        info = audit(key, "asset_version")
        object_id = f"OBJ-{_digest(info['record_id'])[:60]}"
        attachments.append({**info, "object_id": object_id, "file_field": field, "usage": usage,
                            "business_object_kind": owner_kind, "business_object_id": owner[1],
                            "bucket": bucket, "object_key": f"objects/{batch_id}/{object_id}/{field}",
                            "content_type": node["contentType"], "asset_id": node["assetId"],
                            "asset_version_id": key[1], "version_code": node["assetVersionCode"],
                            "asset_name": node.get("name", node["assetId"]),
                            "applicable_object_ids": [target[1] for target in scope],
                            "event_relations": {"nodeIri": _PREFIXES[key[0]] + key[1], "about": entity_iri(owner_kind, owner[1]),
                                                "applicableTo": [entity_iri("assembly_object", item[1]) for item in scope]},
                            "content_json": {field: value for field, value in node.items() if not field.startswith("@") and field not in _RELATIONS}})

    manifest = IngestManifest.model_validate({"schema_version": "4.0", "batch_id": batch_id,
        "source": _SOURCE, "records": records, "attachments": attachments})
    return manifest, submission
