from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_assembly import router as assembly_router
from app.api.routes_graph import router as graph_router
from app.api.routes_mappings import router as mappings_router
from app.api.routes_ontology import router as ontology_router
from app.api.routes_resources import router as resources_router
from app.api.routes_sync import router as sync_router
from app.api.routes_system import router as system_router
from app.api.routes_trace import router as trace_router
from app.core.config import settings

app = FastAPI(title=settings.app_name)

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


@app.get("/")
def root():
    return {"name": settings.app_name, "status": "ok"}
