from fastapi import APIRouter

from app.services.graph_service import available_labels, available_relations, graph_options, node_detail, query_graph
from app.services.sync_service import (
    generate_next_panel_instance as run_generate_next_panel_instance,
    generation_candidates as list_generation_candidates,
    regenerate_graph as run_regenerate_graph,
)

router = APIRouter(prefix="/api/graph", tags=["graph"])


@router.post("/query")
def post_graph_query(payload: dict):
    return query_graph(payload)


@router.get("/labels")
def get_labels():
    return available_labels()


@router.get("/relations")
def get_relations():
    return available_relations()


@router.get("/options")
def get_options():
    return graph_options()


@router.get("/node/{node_id}")
def get_node_detail(node_id: str):
    return node_detail(node_id)


@router.post("/regenerate")
def regenerate_graph(payload: dict | None = None):
    return run_regenerate_graph(confirm=bool((payload or {}).get("confirm")))


@router.get("/generation-candidates")
def get_generation_candidates():
    return list_generation_candidates()


@router.post("/generate-instance")
def generate_instance_graph(payload: dict | None = None):
    return run_generate_next_panel_instance(confirm=bool((payload or {}).get("confirm")))
