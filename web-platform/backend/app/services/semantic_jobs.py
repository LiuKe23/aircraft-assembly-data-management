from __future__ import annotations

import io
import json
import logging
import re
import threading
import uuid
from contextlib import contextmanager

import mysql.connector

from app.core.config import settings
from app.models.semantic import CandidateReview, SemanticJobRequest
from app.services.legacy.data_access import jsonable, minio_client, mysql_config, mysql_rows
from app.services.semantic_document import PROMPT_VERSION, digest, dumps, inspect_document
from app.services.semantic_llm import LocalOntologyLLM
from app.services.semantic_validation import parent_snapshot, validate_candidate


logger = logging.getLogger(__name__)
_stop = threading.Event()
_thread: threading.Thread | None = None
JSON_FIELDS = {"parent_json", "request_json", "model_config_json", "calls_json", "proposal_json", "evidence_json", "diff_json", "validation_json", "artifacts_json"}


class SemanticConflict(ValueError):
    pass


@contextmanager
def transaction():
    conn = mysql.connector.connect(**mysql_config())
    try:
        conn.start_transaction()
        yield conn.cursor(dictionary=True)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _decode(row):
    if row is None:
        return None
    result = jsonable(row)
    for key in JSON_FIELDS & result.keys():
        if isinstance(result[key], str):
            result[key] = json.loads(result[key])
    return result


def create_job(request: SemanticJobRequest) -> dict:
    facts = inspect_document(request.document)
    if len(facts.facts) > 128:
        raise ValueError("Discovery is limited to 128 typed observations per job; submit smaller documents")
    parent = parent_snapshot(request.parent_version_id)
    config = {"base_url": settings.semantic_llm_base_url, "model": settings.semantic_llm_model,
              "timeout_seconds": settings.semantic_llm_timeout, "temperature": 0, "max_output_tokens": 1000}
    LocalOntologyLLM()  # Reject non-local configuration before accepting work.
    job_id = "SEM-" + uuid.uuid4().hex
    payload = request.model_dump()
    with transaction() as cursor:
        cursor.execute("""INSERT INTO semantic_jobs(job_id,status,parent_version_id,parent_fingerprint,parent_json,
            input_sha256,request_json,model_config_json,prompt_version,calls_json)
            VALUES(%s,'PENDING',%s,%s,%s,%s,%s,%s,%s,'[]')""",
            (job_id, request.parent_version_id, digest(parent), dumps(parent), digest(payload), dumps(payload), dumps(config), PROMPT_VERSION))
    return {"job_id": job_id, "status": "PENDING", "status_url": f"/api/semantic/jobs/{job_id}"}


def get_job(job_id: str) -> dict | None:
    rows = mysql_rows("SELECT * FROM semantic_jobs WHERE job_id=%s", (job_id,))
    return _decode(rows[0]) if rows else None


def get_candidate(candidate_id: str) -> dict | None:
    rows = mysql_rows("SELECT * FROM ontology_candidates WHERE candidate_id=%s", (candidate_id,))
    if not rows:
        return None
    candidate = _decode(rows[0])
    candidate["reviews"] = jsonable(mysql_rows("SELECT * FROM ontology_candidate_reviews WHERE candidate_id=%s", (candidate_id,)))
    candidate["approved_is_not_published"] = True
    return candidate


def retry_job(job_id: str) -> dict:
    old = get_job(job_id)
    if not old:
        raise LookupError("Semantic job not found")
    if old["status"] != "FAILED":
        raise SemanticConflict("Only failed jobs can be explicitly retried")
    return create_job(SemanticJobRequest.model_validate(old["request_json"]))


def review_candidate(candidate_id: str, request: CandidateReview) -> dict:
    if not request.confirm:
        raise SemanticConflict("Explicit confirm:true is required")
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise LookupError("Ontology candidate not found")
    current = digest(parent_snapshot(candidate["parent_version_id"]))
    if current != candidate["parent_fingerprint"]:
        raise SemanticConflict("Parent ontology changed; submit a new discovery job to compare and validate again")
    with transaction() as cursor:
        cursor.execute("SELECT * FROM ontology_candidates WHERE candidate_id=%s FOR UPDATE", (candidate_id,))
        row = _decode(cursor.fetchone())
        if not row or row["status"] != "PENDING_REVIEW":
            raise SemanticConflict("Only an unreviewed validated candidate can be reviewed; reviewed candidates are immutable")
        if not row["validation_json"].get("ok") or digest(row["proposal_json"]) != row["content_sha256"]:
            raise SemanticConflict("Candidate validation or content fingerprint is invalid")
        cursor.execute("""INSERT INTO ontology_candidate_reviews(candidate_id,decision,reviewer,reason,parent_fingerprint)
            VALUES(%s,%s,%s,%s,%s)""", (candidate_id, request.decision, request.reviewer, request.reason, current))
        cursor.execute("UPDATE ontology_candidates SET status=%s WHERE candidate_id=%s", (request.decision, candidate_id))
    return {"candidate_id": candidate_id, "status": request.decision, "published": False, "active_version_changed": False}


def artifact_bytes(candidate_id: str, kind: str) -> tuple[bytes, str]:
    if kind not in {"jsonld", "owl", "report", "shapes"}:
        raise LookupError("Unknown artifact kind")
    candidate = get_candidate(candidate_id)
    if not candidate or kind not in candidate["artifacts_json"]:
        raise LookupError("Candidate artifact not found")
    location = candidate["artifacts_json"][kind]
    response = minio_client().get_object(location["bucket"], location["object_key"])
    try:
        content = response.read()
    finally:
        response.close()
        response.release_conn()
    import hashlib
    if hashlib.sha256(content).hexdigest() != location["sha256"]:
        raise SemanticConflict("Archived artifact checksum does not match")
    return content, location["content_type"]


def _persist_calls(job_id, owner, calls):
    with transaction() as cursor:
        cursor.execute("UPDATE semantic_jobs SET calls_json=%s WHERE job_id=%s AND status='RUNNING' AND worker_owner=%s", (dumps(calls), job_id, owner))
        if cursor.rowcount == 0:
            # MySQL may report no changed rows when the same snapshot is written twice.
            cursor.execute("SELECT status,worker_owner FROM semantic_jobs WHERE job_id=%s", (job_id,))
            row = cursor.fetchone()
            if not row or row["status"] != "RUNNING" or row["worker_owner"] != owner:
                raise SemanticConflict("Semantic job ownership was lost")


def _claim(owner):
    with transaction() as cursor:
        cursor.execute("SELECT * FROM semantic_jobs WHERE status='PENDING' ORDER BY created_at,job_id LIMIT 1 FOR UPDATE SKIP LOCKED")
        row = cursor.fetchone()
        if row:
            cursor.execute("UPDATE semantic_jobs SET status='RUNNING',worker_owner=%s WHERE job_id=%s", (owner, row["job_id"]))
        return _decode(row)


def recover_interrupted_jobs(cursor):
    cursor.execute("SELECT job_id,calls_json FROM semantic_jobs WHERE status='RUNNING'")
    interrupted = cursor.fetchall()
    for job in interrupted:
        calls = json.loads(job["calls_json"] or "[]") if isinstance(job["calls_json"], str) else (job["calls_json"] or [])
        cleanup_errors = []
        cursor.execute("SELECT candidate_id FROM ontology_candidates WHERE job_id=%s", (job["job_id"],))
        if not cursor.fetchone():
            for call in calls:
                if call.get("phase") != "archive":
                    continue
                for location in call.get("artifacts", {}).values():
                    key = location.get("object_key", "")
                    if not re.fullmatch(r"candidates/CAND-[0-9a-f]{32}/(?:jsonld|owl|report|shapes)", key):
                        cleanup_errors.append("Invalid archive recovery key; manual inspection required")
                        continue
                    try:
                        minio_client().remove_object(location["bucket"], key)
                    except Exception as exc:
                        cleanup_errors.append(str(exc))
        calls.append({"phase": "interruption-recovery", "compensation_errors": cleanup_errors})
        cursor.execute("""UPDATE semantic_jobs SET status='FAILED',error_message='Worker interrupted; explicit retry required',
            calls_json=%s WHERE job_id=%s AND status='RUNNING'""", (dumps(calls), job["job_id"]))
    return len(interrupted)


def run_job(job: dict, owner: str, owns_lock=lambda: True):
    calls = []
    uploaded = []
    candidate_id = "CAND-" + uuid.uuid4().hex
    persist = lambda value: _persist_calls(job["job_id"], owner, value)
    try:
        request = job["request_json"]
        facts = inspect_document(request["document"])
        if job.get("prompt_version", PROMPT_VERSION) != PROMPT_VERSION:
            raise SemanticConflict("Prompt version changed; explicitly retry this job")
        raw = LocalOntologyLLM(job.get("model_config_json")).generate(facts.facts, request["goal"], calls, persist)
        checked = validate_candidate(request["document"], raw.model_dump(), job["parent_json"])
        if not owns_lock():
            raise SemanticConflict("Worker lock was lost; no candidate may be committed")
        client = minio_client()
        bucket = settings.semantic_archive_bucket
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)
        import hashlib
        artifacts = {kind: {"bucket": bucket, "object_key": f"candidates/{candidate_id}/{kind}", "content_type": content_type,
                     "sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)}
                     for kind, (content, content_type) in checked["artifacts"].items()}
        calls.append({"phase": "archive", "artifacts": artifacts})
        persist(calls)
        for kind, location in artifacts.items():
            # Record intent before upload, including the accepted-but-response-lost window.
            uploaded.append(location)
            content, content_type = checked["artifacts"][kind]
            client.put_object(bucket, location["object_key"], io.BytesIO(content), len(content), content_type=content_type)
        status = "PENDING_REVIEW" if checked["validation"]["ok"] else "INVALID"
        with transaction() as cursor:
            cursor.execute("SELECT status,worker_owner FROM semantic_jobs WHERE job_id=%s FOR UPDATE", (job["job_id"],))
            claimed = cursor.fetchone()
            if not claimed or claimed["status"] != "RUNNING" or claimed["worker_owner"] != owner or not owns_lock():
                raise SemanticConflict("Semantic worker ownership changed")
            cursor.execute("""INSERT INTO ontology_candidates(candidate_id,job_id,status,parent_version_id,parent_fingerprint,
                content_sha256,proposal_json,evidence_json,diff_json,validation_json,artifacts_json)
                VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (candidate_id, job["job_id"], status, job["parent_version_id"], job["parent_fingerprint"], digest(checked["proposal"]),
                 dumps(checked["proposal"]), dumps(checked["evidence"]), dumps(checked["diff"]), dumps(checked["validation"]), dumps(artifacts)))
            cursor.execute("UPDATE semantic_jobs SET status=%s,candidate_id=%s,error_message=%s WHERE job_id=%s",
                ("SUCCEEDED" if status == "PENDING_REVIEW" else "FAILED", candidate_id,
                 None if status == "PENDING_REVIEW" else "Candidate validation failed; see candidate report", job["job_id"]))
    except Exception as exc:
        # If commit acknowledgement was lost, do not delete an already committed archive.
        try:
            committed = bool(mysql_rows("SELECT candidate_id FROM ontology_candidates WHERE candidate_id=%s", (candidate_id,)))
        except Exception:
            committed = True  # Unknown commit outcome: preserve bytes and recorded intent.
        compensation_errors = []
        if not committed:
            for location in reversed(uploaded):
                try:
                    minio_client().remove_object(location["bucket"], location["object_key"])
                except Exception as cleanup:
                    compensation_errors.append(str(cleanup))
        calls.append({"phase": "failure", "error": str(exc), "compensation_errors": compensation_errors})
        with transaction() as cursor:
            cursor.execute("""UPDATE semantic_jobs SET status='FAILED',error_message=%s,calls_json=%s
                WHERE job_id=%s AND status='RUNNING' AND worker_owner=%s""", (str(exc), dumps(calls), job["job_id"], owner))


def _worker_loop():
    owner = uuid.uuid4().hex
    lock = "semantic-worker-" + digest(mysql_config()["database"])[:32]
    while not _stop.is_set():
        conn = None
        try:
            conn = mysql.connector.connect(**mysql_config())
            conn.autocommit = True
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT GET_LOCK(%s,0) AS acquired", (lock,))
            if cursor.fetchone()["acquired"] != 1:
                _stop.wait(2)
                continue
            # The advisory lock is held across inference and commits, including multiple API processes.
            recover_interrupted_jobs(cursor)

            def owns_lock():
                cursor.execute("SELECT IS_USED_LOCK(%s)=CONNECTION_ID() AS owned", (lock,))
                return not _stop.is_set() and bool(cursor.fetchone()["owned"])

            while not _stop.is_set():
                cursor.execute("SELECT 1")
                cursor.fetchone()
                job = _claim(owner)
                if job:
                    run_job(job, owner, owns_lock)
                else:
                    _stop.wait(1)
        except Exception as exc:
            logger.warning("Semantic worker unavailable: %s", exc)
            _stop.wait(5)
        finally:
            if conn is not None:
                conn.close()


def start_semantic_worker():
    global _thread
    if settings.semantic_worker_enabled and (_thread is None or not _thread.is_alive()):
        _stop.clear()
        _thread = threading.Thread(target=_worker_loop, name="semantic-candidates", daemon=True)
        _thread.start()


def stop_semantic_worker():
    _stop.set()
    if _thread is not None:
        _thread.join(timeout=2)
