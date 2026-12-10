"""Real local-model candidate loop; never submits business ingest or publishes an ontology."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import httpx


BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))


def sample(parent):
    types = {c["name"]: c["iri"] for c in parent["classes"]}
    return {
        "@context": {"@vocab": "http://example.org/aircraft-assembly#",
            "targetsPart": {"@type": "@id"}, "requiresResource": {"@type": "@id"}},
        "@id": "urn:semantic:synthetic-planning-example",
        "@graph": [
            {"@id": "urn:part:SEM-PART-01", "@type": types["Part"], "diameterMm": 6.25},
            {"@id": "urn:equipment:SEM-DRILL-01", "@type": types["Equipment"], "status": "AVAILABLE"},
            {"@id": "urn:operation:SEM-OP-01", "@type": types["ProcessOperation"],
             "targetsPart": "urn:part:SEM-PART-01", "requiresResource": "urn:equipment:SEM-DRILL-01"},
        ],
    }


def formal_snapshot():
    from app.services.legacy.data_access import mysql_rows, run_cypher
    from app.services.semantic_document import digest
    tables = mysql_rows("SELECT TABLE_NAME AS name FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME")
    excluded = {"semantic_jobs", "ontology_candidates", "ontology_candidate_reviews", "schema_migrations"}
    business = {}
    for table in tables:
        name = table["name"]
        if name in excluded:
            continue
        if not all(c.isalnum() or c == "_" for c in name):
            raise ValueError("Unsafe table name")
        rows = mysql_rows(f"SELECT * FROM `{name}`")
        encoded = sorted(json.dumps(r, default=str, sort_keys=True) for r in rows)
        business[name] = {"count": len(rows), "sha256": digest(encoded)}
    graph = run_cypher("MATCH (n) RETURN labels(n) AS labels,properties(n) AS props")
    edges = run_cypher("MATCH (a)-[r]->(b) RETURN properties(a) AS source,type(r) AS type,properties(r) AS props,properties(b) AS target")
    stable = lambda rows: sorted(json.dumps(r, sort_keys=True, default=str) for r in rows)
    return {"business_tables": business, "graph_nodes": len(graph), "graph_edges": len(edges),
            "graph_sha256": digest({"nodes": stable(graph), "edges": stable(edges)})}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8011")
    parser.add_argument("--parent-version", default="DMO-V4")
    parser.add_argument("--decision", choices=["APPROVED", "REJECTED"], default="APPROVED")
    parser.add_argument("--reviewer", default="candidate-demo-engineer")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--retry-job", help="Explicitly retry an existing FAILED job using its stored input")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    from app.services.semantic_validation import parent_snapshot
    from app.services.semantic_document import pointer
    parent = parent_snapshot(args.parent_version)
    document = sample(parent)
    before = formal_snapshot()
    report = {"test_kind": "real-local-LLM-and-three-stores", "synthetic_data": True,
              "input": document, "before": before}
    try:
        with httpx.Client(base_url=args.base_url, timeout=30, trust_env=False) as client:
            if args.retry_job:
                previous = client.get(f"/api/semantic/jobs/{args.retry_job}")
                previous.raise_for_status()
                document = previous.json()["request_json"]["document"]
                report["input"] = document
                report["retry_of"] = args.retry_job
                submitted = client.post(f"/api/semantic/jobs/{args.retry_job}/retry")
            else:
                submitted = client.post("/api/semantic/jobs", json={"document": document, "goal": "Identify evidenced classes, attributes and relations for offline assembly process planning.", "parent_version_id": args.parent_version})
            submitted.raise_for_status()
            report["submission"] = submitted.json()
            job_id = report["submission"]["job_id"]
            deadline = time.monotonic() + args.timeout
            while True:
                response = client.get(f"/api/semantic/jobs/{job_id}")
                response.raise_for_status()
                job = response.json()
                if job["status"] in {"SUCCEEDED", "FAILED"}:
                    break
                if time.monotonic() > deadline:
                    raise TimeoutError(f"Job {job_id} is still {job['status']}; inspect its status without resubmitting")
                time.sleep(2)
            report["job"] = job
            if job["status"] != "SUCCEEDED":
                raise RuntimeError(job["error_message"])
            cid = job["candidate_id"]
            response = client.get(f"/api/semantic/candidates/{cid}")
            response.raise_for_status()
            candidate = response.json()
            report["candidate"] = candidate
            assert candidate["validation_json"]["ok"]
            for evidence in candidate["evidence_json"]:
                assert pointer(document, evidence["pointer"]) == evidence["value"]
            report["artifacts"] = []
            for kind, location in candidate["artifacts_json"].items():
                response = client.get(f"/api/semantic/candidates/{cid}/artifacts/{kind}")
                response.raise_for_status()
                checksum = hashlib.sha256(response.content).hexdigest()
                assert checksum == location["sha256"]
                report["artifacts"].append({"kind": kind, "bytes": len(response.content), "sha256_matches": True})
            payload = {"decision": args.decision, "reviewer": args.reviewer, "confirm": True}
            if args.decision == "REJECTED":
                payload["reason"] = "Synthetic demonstration of the rejection path; not engineering approval"
            response = client.post(f"/api/semantic/candidates/{cid}/review", json=payload)
            response.raise_for_status()
            report["review"] = response.json()
            repeated = client.post(f"/api/semantic/candidates/{cid}/review", json=payload)
            report["duplicate_review_status"] = repeated.status_code
            assert repeated.status_code == 409
            report["ok"] = True
    except Exception as exc:
        report.update(ok=False, error=str(exc))
    finally:
        report["after"] = formal_snapshot()
        report["formal_stores_unchanged"] = before == report["after"]
        report["ok"] = bool(report.get("ok")) and report["formal_stores_unchanged"]
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("ok", "error", "submission", "review", "formal_stores_unchanged")}, ensure_ascii=False, indent=2))
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
