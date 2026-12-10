from fastapi import APIRouter

from app.services.graph_service import available_labels, available_relations, graph_options, node_detail, query_graph
from app.services.projection_service import latest_projection_run, regenerate_graph as run_regenerate_graph

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.post("/query")
def post_graph_query(payload: dict):
    return query_graph(payload)


@router.get("/labels")
def get_labels(version_id: str | None = None):
    return available_labels(version_id)


@router.get("/relations")
def get_relations(version_id: str | None = None):
    return available_relations(version_id)


@router.get("/options")
def get_options(version_id: str | None = None):
    return graph_options(version_id)


@router.get("/node/{node_id}")
def get_node_detail(node_id: str, version_id: str | None = None):
    return node_detail(node_id, version_id)


@router.post("/regenerate")
def regenerate_graph(payload: dict | None = None):
    body = payload or {}
    return run_regenerate_graph(
        confirm=bool(body.get("confirm")),
        version_id=body.get("version_id"),
    )


@router.get("/projection-status")
def get_projection_status(version_id: str | None = None):
    return latest_projection_run(version_id)
