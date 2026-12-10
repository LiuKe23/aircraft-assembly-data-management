from __future__ import annotations

import argparse
import hashlib
import json
import math
import mimetypes
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib import request
from urllib.error import HTTPError


ROOT = Path(__file__).resolve().parents[1]
BACKEND_ROOT = ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.services.jsonld_event_ingest_service import to_jsonld_event_document


def build_manifest(batch_id: str, records: int, with_files: bool) -> tuple[dict, dict[str, tuple[str, bytes, str]]]:
    stable_offset = int(hashlib.sha256(batch_id.encode("utf-8")).hexdigest()[:8], 16) % (365 * 24 * 60 * 60)
    now = (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=stable_offset)).astimezone()
    product_id = f"PANEL-{batch_id[-6:]}"
    task_id = f"TASK-{product_id}"
    domain_id = f"DOMAIN-{batch_id[-6:]}"
    equipment_id = "E-DRILL-02"
    manifest_records = [
        {
            "record_id": f"{batch_id}-TASK",
            "record_type": "task_status",
            "event_time": now.isoformat(timespec="seconds"),
            "business_key": {
                "product_id": product_id,
                "task_id": task_id,
                "domain_id": domain_id,
                "equipment_id": equipment_id,
            },
            "payload": {
                "status": "RUNNING",
                "progress": 20,
                "fixture_id": "FIXTURE-DEMO-01",
                "material_profile": "AL7050/CFRP demo panel",
            },
        },
        {
            "record_id": f"{batch_id}-EQUIPMENT",
            "record_type": "equipment_status",
            "event_time": now.isoformat(timespec="seconds"),
            "business_key": {
                "product_id": product_id,
                "task_id": task_id,
                "domain_id": domain_id,
                "equipment_id": equipment_id,
            },
            "payload": {
                "status": "BUSY",
                "equipment_name": "Drilling Robot E-DRILL-02",
                "capability": "drilling, pressure foot, spindle power collection",
            },
        },
    ]
    for index in range(1, max(1, records) + 1):
        hole_id = f"{1000 + index}"
        event_time = now + timedelta(seconds=index * 2)
        phase = index / 4.0
        manifest_records.append(
            {
                "record_id": f"{batch_id}-HOLE-{index:03d}",
                "record_type": "hole_quality",
                "event_time": event_time.isoformat(timespec="seconds"),
                "business_key": {
                    "product_id": product_id,
                    "task_id": task_id,
                    "domain_id": domain_id,
                    "hole_id": hole_id,
                    "equipment_id": equipment_id,
                },
                "payload": {
                    "diameter_mm": 6.0,
                    "diameter_measured": round(6.0 + math.sin(phase) * 0.03, 3),
                    "countersink_depth": round(1.2 + math.cos(phase) * 0.02, 3),
                    "quality_status": "OK",
                    "x": round(1200 + index * 2.5, 3),
                    "y": round(450 + math.sin(phase), 3),
                    "z": round(860 + math.cos(phase), 3),
                },
            }
        )
        manifest_records.append(
            {
                "record_id": f"{batch_id}-SAMPLE-{index:03d}",
                "record_type": "equipment_process_sample",
                "event_time": event_time.isoformat(timespec="seconds"),
                "business_key": {
                    "product_id": product_id,
                    "task_id": task_id,
                    "domain_id": domain_id,
                    "hole_id": hole_id,
                    "equipment_id": equipment_id,
                },
                "payload": {
                    "coord_x": round(1200 + index * 0.8, 3),
                    "coord_y": round(450 + math.sin(phase) * 2.0, 3),
                    "coord_z": round(860 + math.cos(phase) * 1.5, 3),
                    "spindle_speed": round(2450 + math.sin(phase) * 120, 3),
                    "feed_speed": round(580 + math.cos(phase) * 35, 3),
                    "temperature": round(42 + math.sin(phase / 2) * 3, 3),
                    "load_value": round(65 + math.sin(phase / 2) * 8, 3),
                    "current_value": round(11 + math.cos(phase) * 1.5, 3),
                    "spindle_torque": round(18 + math.sin(phase) * 2.2, 3),
                    "cutting_power": round(1.8 + math.sin(phase) * 0.35, 3),
                    "current_param_id": "PARAM-DEMO-001",
                },
            }
        )

    attachments = []
    files: dict[str, tuple[str, bytes, str]] = {}
    if with_files:
        attachments, files = build_demo_files(batch_id, domain_id, product_id)

    return {
        "schema_version": "1.0",
        "batch_id": batch_id,
        "source": "simulator",
        "records": manifest_records,
        "attachments": attachments,
    }, files


def build_demo_files(batch_id: str, domain_id: str, product_id: str) -> tuple[list[dict], dict[str, tuple[str, bytes, str]]]:
    files = {
        "quality_image_001": ("quality-image.txt", b"simulated quality image bytes\n", "text/plain"),
        "process_document_001": ("process-document.xml", b"<process><step name=\"drill\"/></process>\n", "application/xml"),
        "geometry_model_001": ("panel-model.stp", b"ISO-10303-21; simulated STEP payload; END-ISO-10303-21;\n", "application/octet-stream"),
    }
    attachments = [
        {
            "record_id": f"{batch_id}-ATT-IMG",
            "object_id": f"OBJ-{batch_id}-IMG",
            "file_field": "quality_image_001",
            "usage": "quality_image",
            "business_object_kind": "hole",
            "business_object_id": f"{domain_id}:1001",
            "bucket": "aero-images",
            "object_key": f"quality/{batch_id}/quality-image.txt",
            "content_type": "text/plain",
        },
        {
            "record_id": f"{batch_id}-ATT-DOC",
            "object_id": f"OBJ-{batch_id}-DOC",
            "file_field": "process_document_001",
            "usage": "process_document",
            "business_object_kind": "task_domain",
            "business_object_id": domain_id,
            "bucket": "aero-docs",
            "object_key": f"process/{batch_id}/process-document.xml",
            "content_type": "application/xml",
        },
        {
            "record_id": f"{batch_id}-ATT-GEOM",
            "object_id": f"OBJ-{batch_id}-GEOM",
            "file_field": "geometry_model_001",
            "usage": "geometry_model",
            "business_object_kind": "product_batch",
            "business_object_id": product_id,
            "bucket": "aero-geometry",
            "object_key": f"geometry/{batch_id}/panel-model.stp",
            "content_type": "application/octet-stream",
        },
    ]
    return attachments, files


def build_planning_manifest(batch_id: str) -> tuple[dict, dict[str, tuple[str, bytes, str]]]:
    stable_offset = int(hashlib.sha256(batch_id.encode("utf-8")).hexdigest()[:8], 16) % (365 * 24 * 60 * 60)
    now = (datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=stable_offset)).replace(microsecond=0)
    product_id = f"PANEL-{batch_id[-6:]}"
    assembly_id = product_id
    part_a = f"PART-A-{batch_id[-6:]}"
    part_b = f"PART-B-{batch_id[-6:]}"
    feature_id = f"JOINT-{batch_id[-6:]}"
    op_drill = f"OP-DRILL-{batch_id[-6:]}"
    op_fast = f"OP-FASTEN-{batch_id[-6:]}"
    equipment_id = "E-DRILL-02"
    model_version = f"MODEL-{batch_id[-6:]}-V1"
    document_version = f"PROC-DOC-{batch_id[-6:]}-V1"

    def record(suffix: str, kind: str, payload: dict, second: int = 0) -> dict:
        return {
            "record_id": f"{batch_id}-{suffix}",
            "record_type": kind,
            "event_time": (now + timedelta(seconds=second)).isoformat(),
            "business_key": {"product_id": product_id},
            "source_ref": {
                "source_system": "planning-simulator",
                "source_record_id": f"SRC-{batch_id}-{suffix}",
                "source_version": "1",
                "source_locator": f"simulator://{batch_id}/{suffix}",
            },
            "payload": payload,
        }

    records = [
        record("ASSEMBLY", "assembly_object", {
            "object_id": assembly_id, "object_code": product_id, "object_name": product_id,
            "object_type": "ASSEMBLY", "parent_object_id": None, "description": "Simulated aircraft assembly object",
        }),
        record("PART-A", "assembly_object", {
            "object_id": part_a, "object_code": "PANEL-LEFT", "object_name": "Left panel",
            "object_type": "PART", "parent_object_id": assembly_id,
        }),
        record("PART-B", "assembly_object", {
            "object_id": part_b, "object_code": "PANEL-RIGHT", "object_name": "Right panel",
            "object_type": "PART", "parent_object_id": assembly_id,
        }),
        record("JOINT", "assembly_object", {
            "object_id": feature_id, "object_code": "JOINT-01", "object_name": "Panel connection",
            "object_type": "CONNECTION_FEATURE", "parent_object_id": assembly_id,
        }),
        record("JOINT-PART-A", "assembly_object_relation", {
            "relation_id": f"REL-{feature_id}-{part_a}", "source_object_id": feature_id,
            "target_object_id": part_a, "relation_type": "CONNECTED_TO", "description": "Joint connects left panel",
        }),
        record("JOINT-PART-B", "assembly_object_relation", {
            "relation_id": f"REL-{feature_id}-{part_b}", "source_object_id": feature_id,
            "target_object_id": part_b, "relation_type": "CONNECTED_TO", "description": "Joint connects right panel",
        }),
        record("OP-DRILL", "process_operation", {
            "operation_id": op_drill, "operation_code": "DRILL-01", "operation_name": "Drill joint holes",
            "operation_type": "DRILLING", "sequence_no": 10, "description": "Prepare matched holes on the joint",
        }, 1),
        record("OP-FASTEN", "process_operation", {
            "operation_id": op_fast, "operation_code": "FASTEN-01", "operation_name": "Install fasteners",
            "operation_type": "FASTENING", "sequence_no": 20, "description": "Install fasteners after drilling",
        }, 2),
        record("TARGET-DRILL", "operation_target", {
            "target_id": f"TARGET-{op_drill}-{feature_id}", "operation_id": op_drill,
            "object_id": feature_id, "target_role": "PRIMARY",
        }, 3),
        record("TARGET-FASTEN-A", "operation_target", {
            "target_id": f"TARGET-{op_fast}-{part_a}", "operation_id": op_fast,
            "object_id": part_a, "target_role": "JOINED_PART",
        }, 4),
        record("TARGET-FASTEN-B", "operation_target", {
            "target_id": f"TARGET-{op_fast}-{part_b}", "operation_id": op_fast,
            "object_id": part_b, "target_role": "JOINED_PART",
        }, 5),
        record("DEPENDENCY", "operation_dependency", {
            "dependency_id": f"DEP-{op_drill}-{op_fast}", "predecessor_operation_id": op_drill,
            "successor_operation_id": op_fast, "dependency_type": "FINISH_TO_START",
        }, 6),
        record("RESOURCE-REQ", "operation_resource", {
            "binding_id": f"REQ-{op_drill}-{equipment_id}", "operation_id": op_drill,
            "equipment_id": equipment_id, "equipment_name": "Drilling Robot E-DRILL-02",
            "requirement": {"capability": "drilling", "minimum_accuracy_mm": 0.1},
        }, 7),
        record("PARAMETERS", "process_parameter_set", {
            "parameter_set_id": f"PARAMSET-{batch_id[-6:]}-V1", "parameter_code": "DRILL-JOINT",
            "version_code": "1.0", "values": {"spindle_speed_rpm": 2450, "feed_mm_min": 580, "nominal_diameter_mm": 6.0},
            "operation_ids": [op_drill],
        }, 8),
        record("CAPABILITY", "resource_capability", {
            "capability_id": f"CAP-{equipment_id}-DRILL-V1", "equipment_id": equipment_id,
            "equipment_name": "Drilling Robot E-DRILL-02", "capability_type": "DRILLING",
            "version_code": "1.0", "values": {"max_spindle_speed_rpm": 6000, "position_accuracy_mm": 0.05},
        }, 9),
        record("RESOURCE-STATUS", "resource_status_snapshot", {
            "snapshot_id": f"STATUS-{equipment_id}-{batch_id[-6:]}", "equipment_id": equipment_id,
            "equipment_name": "Drilling Robot E-DRILL-02", "status": "AVAILABLE",
            "observed_at": now.isoformat(), "expires_at": (now + timedelta(hours=1)).isoformat(),
            "fetch_status": "SUCCESS",
        }, 10),
        record("FACT-DIAMETER", "extracted_fact", {
            "fact_id": f"FACT-{batch_id[-6:]}-DIAMETER", "fact_type": "PROCESS_REQUIREMENT",
            "subject_object_id": feature_id, "predicate": "nominal_hole_diameter_mm", "value": 6.0,
            "source_asset_version_id": model_version, "source_locator": "model://joint/hole-pattern/diameter",
            "confidence": 0.96, "applicability": {"object_id": feature_id, "design_state": "current"},
        }, 11),
        record("FACT-FASTENER", "extracted_fact", {
            "fact_id": f"FACT-{batch_id[-6:]}-FASTENER", "fact_type": "PROCESS_NOTE",
            "subject_object_id": part_a, "predicate": "fastener_installation_note", "value": "Verify fit before final tightening",
            "source_asset_version_id": document_version, "source_locator": "page=2;section=3.1",
            "confidence": 0.82, "applicability": {"object_id": part_a, "operation_id": op_fast},
        }, 12),
    ]
    files = {
        "planning_model": ("assembly-model.step", b"ISO-10303-21; simulated immutable assembly model; END-ISO-10303-21;\n", "application/octet-stream"),
        "planning_process_doc": ("process-plan.xml", b"<process><operation>drill</operation><operation>fasten</operation></process>\n", "application/xml"),
    }
    attachments = [
        {
            "record_id": f"{batch_id}-ASSET-MODEL", "object_id": f"OBJ-{batch_id}-MODEL",
            "file_field": "planning_model", "usage": "geometry_model", "business_object_kind": "assembly_object",
            "business_object_id": assembly_id, "bucket": "aero-geometry", "object_key": f"planning/{batch_id}/assembly-model.step",
            "content_type": "application/octet-stream", "asset_id": f"ASSET-MODEL-{batch_id[-6:]}",
            "asset_version_id": model_version, "version_code": "1.0", "asset_name": "Assembly digital model",
            "applicable_object_ids": [assembly_id, part_a, part_b, feature_id],
            "source_ref": {"source_system": "planning-simulator", "source_record_id": f"SRC-{batch_id}-MODEL", "source_version": "1", "source_locator": "simulator://model/assembly.step"},
        },
        {
            "record_id": f"{batch_id}-ASSET-DOC", "object_id": f"OBJ-{batch_id}-DOC",
            "file_field": "planning_process_doc", "usage": "process_document", "business_object_kind": "assembly_object",
            "business_object_id": assembly_id, "bucket": "aero-docs", "object_key": f"planning/{batch_id}/process-plan.xml",
            "content_type": "application/xml", "asset_id": f"ASSET-DOC-{batch_id[-6:]}",
            "asset_version_id": document_version, "version_code": "1.0", "asset_name": "Assembly process document",
            "applicable_object_ids": [assembly_id, part_a, part_b, feature_id],
            "source_ref": {"source_system": "planning-simulator", "source_record_id": f"SRC-{batch_id}-DOC", "source_version": "1", "source_locator": "simulator://document/process-plan.xml"},
        },
    ]
    return {
        "schema_version": "2.0", "batch_id": batch_id, "source": "planning-simulator",
        "records": records, "attachments": attachments,
    }, files


def encode_multipart(
    manifest: dict,
    files: dict[str, tuple[str, bytes, str]],
) -> tuple[bytes, str]:
    boundary = f"----codex-ingest-{uuid.uuid4().hex}"
    chunks: list[bytes] = []

    def add(value: str | bytes) -> None:
        chunks.append(value if isinstance(value, bytes) else value.encode("utf-8"))

    add(f"--{boundary}\r\n")
    add('Content-Disposition: form-data; name="manifest"\r\n')
    add("Content-Type: application/json; charset=utf-8\r\n\r\n")
    add(json.dumps(manifest, ensure_ascii=False))
    add("\r\n")
    for field, (filename, content, content_type) in files.items():
        add(f"--{boundary}\r\n")
        add(f'Content-Disposition: form-data; name="files"; filename="{field}"\r\n')
        add(f"Content-Type: {content_type or mimetypes.guess_type(filename)[0] or 'application/octet-stream'}\r\n\r\n")
        add(content)
        add("\r\n")
    add(f"--{boundary}--\r\n")
    return b"".join(chunks), boundary


def encode_event_multipart(
    document: dict,
    files: dict[str, tuple[str, bytes, str]],
) -> tuple[bytes, str]:
    boundary = f"----codex-event-ingest-{uuid.uuid4().hex}"
    chunks: list[bytes] = []

    def add(value: str | bytes) -> None:
        chunks.append(value if isinstance(value, bytes) else value.encode("utf-8"))

    add(f"--{boundary}\r\n")
    add('Content-Disposition: form-data; name="document"\r\n')
    add("Content-Type: application/ld+json; charset=utf-8\r\n\r\n")
    add(json.dumps(document, ensure_ascii=False))
    add("\r\n")
    for field, (filename, content, content_type) in files.items():
        add(f"--{boundary}\r\n")
        add(f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n')
        add(f"Content-Type: {content_type or mimetypes.guess_type(filename)[0] or 'application/octet-stream'}\r\n\r\n")
        add(content)
        add("\r\n")
    add(f"--{boundary}--\r\n")
    return b"".join(chunks), boundary


def post_json(url: str, payload: dict, content_type: str = "application/json") -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(url, data=data, headers={"Content-Type": content_type}, method="POST")
    try:
        with request.urlopen(req, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc


def get_json(url: str) -> dict:
    req = request.Request(url, headers={"Accept": "application/json"}, method="GET")
    try:
        with request.urlopen(req, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc


def submit(
    base_url: str,
    manifest: dict,
    files: dict[str, tuple[str, bytes, str]],
    *,
    event_document: bool = False,
) -> dict:
    if event_document:
        endpoint = f"{base_url.rstrip('/')}/api/ingest/events"
        if not files:
            return post_json(endpoint, manifest, content_type="application/ld+json")
        body, boundary = encode_event_multipart(manifest, files)
        req = request.Request(
            endpoint,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=120) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code} from {req.full_url}: {body}") from exc
    if not files:
        return post_json(
            f"{base_url.rstrip('/')}/api/ingest/batches",
            manifest,
        )
    body, boundary = encode_multipart(manifest, files)
    req = request.Request(
        f"{base_url.rstrip('/')}/api/ingest/batches",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=120) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code} from {req.full_url}: {body}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description="Submit simulated aircraft assembly data to the ingest API.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8010")
    parser.add_argument(
        "--submission-id", "--batch-id", dest="submission_id",
        default=f"SIM-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        help="用于重试的提交种子；外部请求发送根 JSON-LD @id，不发送 batch_id",
    )
    parser.add_argument("--records", type=int, default=3)
    parser.add_argument("--with-files", action="store_true")
    parser.add_argument("--planning", action="store_true", help="生成固定的 V2 工艺规划演示数据集")
    parser.add_argument("--legacy-batch-api", action="store_true", help="通过旧 /api/ingest/batches 兼容接口提交")
    parser.add_argument("--sync-after-submit", action="store_true")
    parser.add_argument("--verify", action="store_true", help="提交并同步后检查批次、一致性和产品追溯")
    args = parser.parse_args()

    if args.verify and not args.sync_after_submit:
        parser.error("--verify requires --sync-after-submit")

    seed = args.submission_id
    manifest, files = (
        build_planning_manifest(seed)
        if args.planning
        else build_manifest(seed, args.records, args.with_files)
    )
    event_document = not args.legacy_batch_api
    if event_document:
        submission_iri = f"urn:aircraft-assembly:ingest:submission:{seed}"
        try:
            public_document = to_jsonld_event_document(manifest, submission_iri)
        except ValueError as exc:
            parser.error(f"Cannot convert simulator data to JSON-LD event document: {exc}")
    else:
        submission_iri = None
        public_document = manifest
    result = submit(
        args.base_url,
        public_document,
        files,
        event_document=event_document,
    )
    sync_result: dict = {}
    if args.sync_after_submit:
        sync_result = post_json(f"{args.base_url.rstrip('/')}/api/sync/mysql-once", {"confirm": True})
    if not args.verify:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if sync_result:
            print(json.dumps(sync_result, ensure_ascii=False, indent=2))
        return

    base_url = args.base_url.rstrip("/")
    if event_document:
        query = urlencode({"submission_iri": submission_iri})
        batch = get_json(f"{base_url}/api/ingest/submissions/status?{query}")
        consistency = get_json(f"{base_url}/api/resources/consistency-check?{query}")
    else:
        batch = get_json(f"{base_url}/api/ingest/batches/{seed}")
        consistency = get_json(f"{base_url}/api/resources/consistency-check?batch_id={seed}")
    product_id = manifest["records"][0]["business_key"]["product_id"]
    if args.planning:
        objects = get_json(f"{base_url}/api/planning/objects?product_id={product_id}")
        facts = get_json(f"{base_url}/api/planning/facts?status=PENDING")
        product_trace_ok = any(item.get("object_id") == product_id for item in objects.get("items", []))
        product_trace = {"objects": objects, "facts": facts}
    else:
        product_trace = get_json(f"{base_url}/api/trace/product/{product_id}")
        product_trace_ok = product_trace.get("product", {}).get("node_id", product_trace.get("product", {}).get("product_id")) == product_id
    batch_data = batch.get("batch", batch)
    outbox = consistency.get("mysql", {}).get("outbox", {})
    minio = consistency.get("minio", {})
    neo4j = consistency.get("neo4j", {})
    report = {
        "ok": bool(
            batch_data.get("status") == "COMMITTED"
            and consistency.get("ok") is True
            and product_trace_ok
        ),
        "submission_id": submission_iri if event_document else None,
        "batch_status": batch_data.get("status"),
        "accepted": batch_data.get("accepted", result.get("accepted", 0)),
        "minio_written": batch_data.get("minio_written", result.get("minio_written", 0)),
        "synced": sync_result.get("synced", 0),
        "pending": outbox.get("pending", 0),
        "processing": outbox.get("processing", 0),
        "failed": outbox.get("failed", 0),
        "dead": outbox.get("dead", 0),
        "minio_missing": len(minio.get("missing", [])),
        "neo4j_missing": len(neo4j.get("missing_entities", [])),
        "product_trace_ok": product_trace_ok,
        "planning_objects": len(product_trace.get("objects", {}).get("items", [])) if args.planning else None,
        "pending_facts": product_trace.get("facts", {}).get("count", 0) if args.planning else None,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
