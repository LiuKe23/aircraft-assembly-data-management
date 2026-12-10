from __future__ import annotations

from app import main as app_main
from app.db.migrations import MIGRATIONS


def test_formal_routes_and_migration_are_registered() -> None:
    paths = {route.path for route in app_main.app.routes}
    assert "/api/assembly/dashboard" in paths
    assert "/api/assembly/refresh-samples" not in paths
    assert "/api/trace/products" in paths
    assert "/api/trace/product/{product_id}" in paths
    assert MIGRATIONS[-1][0] == "012"
    assert "/api/semantic/jobs" in paths
    assert "/api/semantic/candidates/{candidate_id}/review" in paths
    assert "/api/planning/objects" in paths
    assert "/api/planning/snapshots" in paths
    assert "/api/ontology/versions/{version_id}/context" not in paths
    assert "/api/ingest/events/context" in paths
    assert "/api/ingest/events" in paths
