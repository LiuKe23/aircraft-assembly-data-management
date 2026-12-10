from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pyld.jsonld import JsonLdError

from app.models.semantic import CandidateReview, SemanticJobRequest
from app.services import semantic_jobs


router = APIRouter(prefix="/api/semantic", tags=["semantic-candidates"])


def _invoke(function, *args):
    try:
        return function(*args)
    except LookupError as exc:
        raise HTTPException(404, detail=str(exc)) from exc
    except semantic_jobs.SemanticConflict as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    except JsonLdError as exc:
        raise HTTPException(422, detail="Invalid local JSON-LD context or node structure") from exc


@router.post("/jobs", status_code=202)
def post_job(payload: SemanticJobRequest):
    return _invoke(semantic_jobs.create_job, payload)


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    result = semantic_jobs.get_job(job_id)
    if result is None:
        raise HTTPException(404, detail="Semantic job not found")
    return result


@router.post("/jobs/{job_id}/retry", status_code=202)
def retry_job(job_id: str):
    return _invoke(semantic_jobs.retry_job, job_id)


@router.get("/candidates/{candidate_id}")
def get_candidate(candidate_id: str):
    result = semantic_jobs.get_candidate(candidate_id)
    if result is None:
        raise HTTPException(404, detail="Ontology candidate not found")
    return result


@router.post("/candidates/{candidate_id}/review")
def review_candidate(candidate_id: str, payload: CandidateReview):
    return _invoke(semantic_jobs.review_candidate, candidate_id, payload)


@router.get("/candidates/{candidate_id}/artifacts/{kind}")
def get_artifact(candidate_id: str, kind: str):
    content, content_type = _invoke(semantic_jobs.artifact_bytes, candidate_id, kind)
    return Response(content=content, media_type=content_type)
