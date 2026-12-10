"""Prepare then explicitly submit isolated synthetic inputs through public APIs."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

WEB = Path(__file__).resolve().parents[1]
RUN = "SYNTH-20261204-001"
BASE = "http://127.0.0.1:8010"


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, default=str)


def text(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(value)


def sha(content):
    return hashlib.sha256(content).hexdigest()


class API:
    def __init__(self, folder):
        import httpx
        self.client = httpx.Client(base_url=BASE, timeout=120, trust_env=False)
        self.folder = folder

    def call(self, name, method, route, **kwargs):
        started = time.perf_counter()
        response = self.client.request(method, route, **kwargs)
        try:
            body = response.json()
        except ValueError:
            body = response.text
        write(self.folder / (name + ".json"), {"method": method, "url": str(response.url),
              "http_status": response.status_code, "elapsed_seconds": time.perf_counter()-started, "body": body})
        response.raise_for_status()
        return body


def create_pdf(root):
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from pypdf import PdfReader
    import pypdfium2 as pdfium
    path = root / "inputs/process.pdf"
    page = canvas.Canvas(str(path), pagesize=A4)
    page.setTitle("Synthetic process document - upload check only")
    page.setFont("Helvetica-Bold", 18)
    page.drawString(48, 790, "Synthetic Assembly Process")
    page.setFont("Helvetica-Bold", 11)
    page.drawString(48, 758, "UPLOAD CHECK ONLY - NOT APPROVED FOR PRODUCTION")
    page.setFont("Helvetica", 11)
    lines = ["Run: " + RUN, "Asset version: V1", "Operation: synthetic drilling",
             "Targets: two synthetic parts", "Equipment: synthetic EQ01",
             "Illustrative diameter: 5 mm", "Illustrative spindle speed: 1200 rpm",
             "Illustrative feed: 40 mm/min", "",
             "All objects and values are artificial software-test inputs.",
             "No real aircraft geometry, production capability or quality result is asserted.",
             "The platform stores this PDF; it does not extract its process parameters."]
    for index, line in enumerate(lines):
        page.drawString(48, 724 - index * 22, line)
    page.showPage(); page.save()
    reader = PdfReader(path)
    assert len(reader.pages) == 1
    assert "NOT APPROVED FOR PRODUCTION" in reader.pages[0].extract_text()
    doc = pdfium.PdfDocument(str(path))
    image = doc[0].render(scale=1.2).to_pil()
    (root / "previews").mkdir()
    image.save(root / "previews/process.png")
    write(root / "pdf-validation.json", {"pages": 1, "text_check": True, "rendered": "previews/process.png"})


def prepare(root, pdf_python):
    root.mkdir(parents=True, exist_ok=False)
    (root / "inputs").mkdir()
    api = API(root / "preparation")
    context = api.call("context", "GET", "/api/ingest/events/context")
    state = api.call("system", "GET", "/api/system/status")
    assert all(s["status"] == "ONLINE" for s in state["services"])
    active = api.call("active", "GET", "/api/ontology/active-version")
    assert active["version_id"] == "DMO-V4"
    before = api.call("baseline", "GET", "/api/resources/consistency-check")
    assert all(before["mysql"]["outbox"][k] == 0 for k in ("pending", "processing", "failed", "dead"))
    ids = {key: RUN + "-" + suffix for key, suffix in {
        "product": "PRODUCT", "assembly": "ASSEMBLY", "part1": "PART01", "part2": "PART02",
        "operation": "DRILL", "equipment": "EQ01", "json_equipment": "EQ02", "snapshot": "STATE01",
        "pdf_asset": "DOC", "pdf_version": "DOC-V1", "step_asset": "MODEL", "step_version": "MODEL-V1"}.items()}
    for identifier in (ids["product"], ids["assembly"], ids["part1"], ids["part2"]):
        response = api.client.get("/api/planning/objects/" + identifier + "/context")
        assert response.status_code == 404, "Synthetic ID already exists; refusing to overwrite"
    for identifier in (ids["equipment"], ids["json_equipment"]):
        response = api.client.get("/api/planning/resources/" + identifier + "/context")
        assert response.status_code == 404, "Equipment ID already exists"
    now = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    observed, expires = now.isoformat(), (now + timedelta(hours=2)).isoformat()
    ref = lambda prefix, key: {"@id": prefix + ":" + ids[key]}
    nodes = [
        {"@id": "product:"+ids["product"], "@type": "Product", "name": "合成测试产品", "rootAssembly": ref("assembly", "assembly")},
        {"@id": "assembly:"+ids["assembly"], "@type": "Assembly", "name": "合成测试壁板组件", "hasPart": [ref("part", "part1"), ref("part", "part2")]},
        {"@id": "part:"+ids["part1"], "@type": "Part", "name": "合成壁板零件"},
        {"@id": "part:"+ids["part2"], "@type": "Part", "name": "合成连接支架"},
        {"@id": "eq:"+ids["equipment"], "@type": "Equipment", "name": "合成制孔设备"},
        {"@id": "operation:"+ids["operation"], "@type": "ProcessOperation", "name": "合成制孔操作", "operationType": "DRILLING",
         "operatesOn": [ref("part", "part1"), ref("part", "part2")], "requiresResource": [ref("eq", "equipment")]},
        {"@id": "snapshot:"+ids["snapshot"], "@type": "ResourceStatusSnapshot", "equipment": ref("eq", "equipment"),
         "status": "AVAILABLE", "observedAt": observed, "expiresAt": expires},
        {"@id": "asset:"+ids["pdf_version"], "@type": "EngineeringAssetVersion", "name": "合成工艺文件",
         "assetKind": "PROCESS_DOCUMENT", "assetId": ids["pdf_asset"], "assetVersionCode": "V1", "about": ref("operation", "operation"),
         "applicableTo": [ref("part", "part1"), ref("part", "part2")], "fileField": "process_pdf", "contentType": "application/pdf"},
        {"@id": "asset:"+ids["step_version"], "@type": "EngineeringAssetVersion", "name": "STEP文件传输样本",
         "assetKind": "DIGITAL_MODEL", "assetId": ids["step_asset"], "assetVersionCode": "V1", "about": ref("part", "part1"),
         "applicableTo": [ref("part", "part1")], "fileField": "digital_model", "contentType": "model/step"}]
    document = {"@context": context, "@id": "submission:" + RUN, "ontologyVersion": "DMO-V4", "@graph": nodes}
    write(root / "inputs/document.jsonld", document)
    legacy = {"schema_version": "2.0", "batch_id": "JSON-"+RUN, "source": "synthetic-upload-check", "attachments": [],
        "records": [{"record_id": RUN+"-PROFILE", "record_type": "equipment_profile", "event_time": observed,
            "business_key": {}, "payload": {"equipment_id": ids["json_equipment"], "equipment_name": "普通JSON合成设备档案"},
            "source_ref": {"source_system": "synthetic-upload-check", "source_record_id": RUN+"-PROFILE"}}]}
    write(root / "inputs/legacy-equipment.json", legacy)
    text(root / "inputs/model.step", "\n".join([
        "ISO-10303-21;", "HEADER;", "FILE_DESCRIPTION(('SYNTHETIC TRANSFER FIXTURE ONLY'),'2;1');",
        "FILE_NAME('model.step','"+observed+"',('synthetic'),('upload-check'),'none','none','NOT A PRODUCTION MODEL');",
        "FILE_SCHEMA(('CONFIG_CONTROL_DESIGN'));", "ENDSEC;", "DATA;",
        "#1=CARTESIAN_POINT('P0',(0.,0.,0.));", "#2=CARTESIAN_POINT('P1',(20.,0.,0.));",
        "#3=CARTESIAN_POINT('P2',(20.,10.,0.));", "#4=CARTESIAN_POINT('P3',(0.,10.,0.));",
        "#5=POLYLINE('SYNTHETIC_RECTANGLE',(#1,#2,#3,#4,#1));", "ENDSEC;", "END-ISO-10303-21;", ""]))
    subprocess.run([str(pdf_python), str(Path(__file__).resolve()), "pdf", "--output", str(root)],
                   check=True, env={**os.environ, "PYTHONUTF8": "1"}, timeout=60)
    files = [{"field": field, "path": file, "content_type": ctype, "sha256": sha((root/file).read_bytes()), "bytes": (root/file).stat().st_size}
             for field, file, ctype in [("process_pdf", "inputs/process.pdf", "application/pdf"), ("digital_model", "inputs/model.step", "model/step")]]
    write(root / "dataset.json", {"run_id": RUN, "ids": ids, "observed_at": observed, "expires_at": expires,
        "submission_id": "urn:aircraft-assembly:ingest:submission:"+RUN, "json_batch_id": legacy["batch_id"],
        "files": files, "jsonld_nodes": len(nodes), "data_nature": "synthetic software upload smoke test; not E1/thesis evidence"})
    lines = ["# 本次合成输入数据说明", "", "全部为平台上传测试数据，不是真实工程数据，也不是第3章本体实验输入。", "",
        "## JSON-LD 提交", "接口：POST /api/ingest/events；multipart/form-data；document字段为inputs/document.jsonld。",
        "文档采用DMO-V4本地上下文。以下节点及引用一并提交，不从名称推断关系。", "",
        "|类型|编号|内容或关联|", "|---|---|---|"]
    for node in nodes:
        description = {k: v for k,v in node.items() if k not in {"@id", "@type"}}
        lines.append(f"|{node['@type']}|{node['@id']}|{json.dumps(description, ensure_ascii=False)}|")
    lines += ["", "## 普通 JSON 兼容提交", "接口：POST /api/ingest/batches；application/json。",
        f"文件：inputs/legacy-equipment.json；只新增设备档案{ids['json_equipment']}，不改变已有设备。", "",
        "## 文件与限制", "PDF是1页可阅读的合成工艺说明，包含明确的测试标记及示例参数；平台不会自动抽取正文参数。",
        "STEP仅为四个测试点和矩形折线的传输样本，不是完整AP203装配数模；不声称已经过CAD几何有效性验证。",
        "文件不做Base64；fileField与真实上传文件段对应。存储位置由服务端分配。", "",
        "|文件字段|输入文件|字节数|SHA-256|", "|---|---|---:|---|"]
    lines += [f"|{f['field']}|{f['path']}|{f['bytes']}|{f['sha256']}|" for f in files]
    lines += ["", "## 验证计划", "检查提交结果、状态查询、重复提交幂等、文件回读SHA-256及本次提交的一致性。",
        "仅当全局无其他未处理事件时执行同步，不处理既有异常事件、不修改本体版本、不删除旧数据。",
        "正式字段表与其他示例见web-platform/docs/jsonld-event-ingest-contract.md；普通JSON兼容结构见data-classification-method.md第3节。"]
    text(root / "输入数据说明.md", "\n".join(lines)+"\n")
    api.client.close()
    print(json.dumps({"prepared": str(root), "nodes": len(nodes), "files": files, "ids": ids}, ensure_ascii=True))


def submit(root, confirm):
    if not confirm:
        raise ValueError("Submission writes synthetic data; pass --confirm after reviewing the prepared files")
    data = json.loads((root / "dataset.json").read_text(encoding="utf-8"))
    document = json.loads((root / "inputs/document.jsonld").read_text(encoding="utf-8"))
    legacy = json.loads((root / "inputs/legacy-equipment.json").read_text(encoding="utf-8"))
    folder = root / "reports" / str(time.time_ns())
    api = API(folder)
    def consistency(name, **params):
        return api.call(name, "GET", "/api/resources/consistency-check", params=params)
    def upload_ld(name):
        files = {}
        for f in data["files"]:
            content = (root / f["path"]).read_bytes()
            assert sha(content) == f["sha256"]
            files[f["field"]] = (Path(f["path"]).name, content, f["content_type"])
        return api.call(name, "POST", "/api/ingest/events", data={"document": json.dumps(document, ensure_ascii=False)}, files=files)
    try:
        before = consistency("baseline-before-upload")
        assert all(before["mysql"]["outbox"][k] == 0 for k in ("pending", "processing", "failed", "dead"))
        first = upload_ld("jsonld-upload")
        ordinary = api.call("json-upload", "POST", "/api/ingest/batches", json=legacy)
        repeated = upload_ld("jsonld-repeat")
        repeated_json = api.call("json-repeat", "POST", "/api/ingest/batches", json=legacy)
        assert repeated["idempotent"] and repeated_json["idempotent"]
        own = consistency("jsonld-before-sync", submission_iri=data["submission_id"])
        plain = consistency("json-before-sync", batch_id=data["json_batch_id"])
        global_state = consistency("global-before-sync")
        expected_pending = own["mysql"]["outbox"]["pending"] + plain["mysql"]["outbox"]["pending"]
        states = global_state["mysql"]["outbox"]
        sync = {"executed": False, "reason": "unrelated or unhealthy events present"}
        if states["pending"] == expected_pending and all(states[k] == 0 for k in ("processing", "failed", "dead")):
            sync = api.call("sync", "POST", "/api/sync/mysql-once", json={"confirm": True})
        a_status = api.call("jsonld-status", "GET", "/api/ingest/submissions/status", params={"submission_iri": data["submission_id"]})
        b_status = api.call("json-status", "GET", "/api/ingest/batches/"+data["json_batch_id"])
        a_check = consistency("jsonld-final-consistency", submission_iri=data["submission_id"])
        b_check = consistency("json-final-consistency", batch_id=data["json_batch_id"])
        downloads = []
        for index, key in enumerate(("pdf_asset", "step_asset")):
            versions = api.call(key, "GET", "/api/planning/assets/"+data["ids"][key]+"/versions")
            version = versions["versions"][0]
            object_id = version["file_object_id"]
            response = api.client.get("/api/trace/image/"+object_id)
            response.raise_for_status()
            original = data["files"][index]
            good = sha(response.content) == original["sha256"]
            assert good, "Downloaded attachment differs from original"
            (folder / "downloads").mkdir(exist_ok=True)
            (folder / "downloads" / Path(original["path"]).name).write_bytes(response.content)
            downloads.append({"object_id": object_id, "bucket": version["bucket"], "object_key": version["object_key"],
                "http_status": response.status_code, "bytes": len(response.content), "sha256_equal": good,
                "url": BASE+"/api/trace/image/"+object_id})
        api.call("part-context", "GET", "/api/planning/objects/"+data["ids"]["part1"]+"/context")
        trace = api.client.get("/api/trace/product/"+data["ids"]["product"])
        write(folder / "product-trace.json", {"http_status": trace.status_code, "body": trace.json()})
        result = {"ok": a_status["status"] == "COMMITTED" and b_status["batch"]["status"] == "COMMITTED" and all(d["sha256_equal"] for d in downloads),
            "jsonld": first, "json": ordinary, "idempotent_jsonld": repeated["idempotent"], "idempotent_json": repeated_json["idempotent"],
            "sync": sync, "jsonld_consistency": a_check, "json_consistency": b_check, "downloads": downloads,
            "product_trace_http_status": trace.status_code, "data_retained": True, "not_thesis_experiment": True}
        result["upload_ok"] = result["ok"]
        result["closed_loop_ok"] = result["upload_ok"] and a_check["ok"] and b_check["ok"] and trace.status_code == 200
        write(folder / "result.json", result)
        text(folder / "结果说明.md", "# 合成数据上传验证结果\n\n"+
             f"上传与文件回读成功：{result['ok']}。JSON-LD接收{first.get('accepted')}条，普通JSON接收{ordinary.get('accepted')}条。\n\n"+
             f"两种格式重复提交均幂等：{repeated['idempotent'] and repeated_json['idempotent']}。\n\n"+
             f"本次JSON-LD一致性：{a_check['ok']}；普通JSON一致性：{b_check['ok']}。\n\n"+
             f"附件下载及SHA-256一致：{len(downloads)}/{len(downloads)}；产品图谱接口HTTP状态：{trace.status_code}。\n\n"+
             "完整状态、文件指针和原始接口响应见同目录JSON。仅证明本次小规模合成输入的接口与存储行为，不证明工业性能、CAD几何有效或工艺正确。\n")
        print(json.dumps({"report": str(folder), "upload_ok": result["ok"], "jsonld_accepted": first.get("accepted"),
                          "json_accepted": ordinary.get("accepted"), "sync_synced": sync.get("synced"),
                          "jsonld_consistency": a_check["ok"], "json_consistency": b_check["ok"], "downloads": downloads}, ensure_ascii=True))
    finally:
        api.client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["prepare", "pdf", "submit"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdf-python", type=Path)
    parser.add_argument("--confirm", action="store_true")
    args = parser.parse_args()
    root = args.output.resolve()
    if not root.is_relative_to((WEB / "experiments/ingest").resolve()):
        raise ValueError("Use an isolated ingest smoke-test folder")
    if args.mode == "prepare":
        if not args.pdf_python:
            parser.error("--pdf-python is required for prepare")
        prepare(root, args.pdf_python)
    elif args.mode == "pdf":
        create_pdf(root)
    else:
        submit(root, args.confirm)
