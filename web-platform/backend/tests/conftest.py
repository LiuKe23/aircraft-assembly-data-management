from __future__ import annotations

import sys
from pathlib import Path

import pytest


BACKEND_ROOT = Path(__file__).resolve().parents[1]
WEB_PLATFORM_ROOT = BACKEND_ROOT.parent

for path in (BACKEND_ROOT, WEB_PLATFORM_ROOT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@pytest.fixture(autouse=True)
def isolate_unit_tests_from_runtime_stores(monkeypatch, request):
    if request.node.get_closest_marker("integration"):
        yield
        return

    from app import main as app_main

    monkeypatch.setattr(app_main, "apply_migrations", lambda: [])
    monkeypatch.setattr(app_main, "minio_endpoint_available", lambda: False)
    monkeypatch.setattr(app_main, "neo4j_endpoint_available", lambda: False)
    monkeypatch.setattr(app_main, "start_semantic_worker", lambda: None)
    monkeypatch.setattr(app_main, "stop_semantic_worker", lambda: None)
    yield
