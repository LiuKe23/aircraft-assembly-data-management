from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_assembly import router as assembly_router
from app.api.routes_graph import router as graph_router
from app.api.routes_ingest import router as ingest_router
from app.api.routes_mappings import router as mappings_router
from app.api.routes_ontology import router as ontology_router
from app.api.routes_planning import router as planning_router
from app.api.routes_resources import router as resources_router
from app.api.routes_sync import router as sync_router
from app.api.routes_system import router as system_router
from app.api.routes_trace import router as trace_router
from app.api.routes_semantic import router as semantic_router
from app.services.semantic_jobs import start_semantic_worker, stop_semantic_worker
from app.core.config import settings
from app.db.graph_schema import ensure_graph_schema
from app.db.migrations import apply_migrations
from app.services.ingest_service import (
    minio_endpoint_available,
    neo4j_endpoint_available,
    recover_stale_batches,
)


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    apply_migrations()
    if minio_endpoint_available():
        try:
            recover_stale_batches()
        except Exception as exc:
            logger.warning("Stale ingest recovery failed during startup: %s", exc)
    if neo4j_endpoint_available():
        ensure_graph_schema()
    start_semantic_worker()
    try:
        yield
    finally:
        stop_semantic_worker()

app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system_router)
app.include_router(assembly_router)
app.include_router(resources_router)
app.include_router(ontology_router)
app.include_router(mappings_router)
app.include_router(graph_router)
app.include_router(trace_router)
app.include_router(sync_router)
app.include_router(ingest_router)
app.include_router(planning_router)
app.include_router(semantic_router)


@app.get("/")
def root():
    return {"name": settings.app_name, "status": "ok"}
