from __future__ import annotations

import os
from datetime import datetime

import pytest

from app.db.migrations import apply_migrations
from app.models.ingest import IngestManifest
from app.models.planning import FactReviewRequest
from app.services.ingest_service import (
    consistency_check,
    ingest_batch,
    minio_endpoint_available,
    neo4j_endpoint_available,
)
from app.services.outbox_service import sync_mysql_once
from app.services.legacy.data_access import run_cypher
from app.services.ontology_version_service import active_version
from app.services.planning_service import review_fact
from app.services.projection_service import mapping_preflight
from tools.simulate_ingest import build_planning_manifest


pytestmark = pytest.mark.integration


def integration_enabled() -> bool:
    return os.environ.get("RUN_PIPELINE_INTEGRATION") == "1"


@pytest.mark.skipif(not integration_enabled(), reason="set RUN_PIPELINE_INTEGRATION=1 to run")
def test_three_store_pipeline_and_idempotency() -> None:
    assert minio_endpoint_available(), "MinIO is not reachable"
    assert neo4j_endpoint_available(), "Neo4j is not reachable"
    apply_migrations()
    assert active_version()["version_id"] == "DMO-V4"
    preflight = mapping_preflight("DMO-V4")
    assert preflight["ok"] is True, preflight

    batch_id = f"INGEST-PYTEST-PLAN-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    manifest_data, generated_files = build_planning_manifest(batch_id)
    manifest = IngestManifest.model_validate(manifest_data)
    files = {
        field: {"filename": filename, "content": content, "content_type": content_type}
        for field, (filename, content, content_type) in generated_files.items()
    }

    first = ingest_batch(manifest, files)
    assert first["ok"] is True
    assert first["accepted"] == 20
    assert first["minio_written"] == 2

    duplicate = ingest_batch(manifest, files)
    assert duplicate["ok"] is True
    assert duplicate["idempotent"] is True

    fact_ids = [record["payload"]["fact_id"] for record in manifest_data["records"] if record["record_type"] == "extracted_fact"]
    assert len(fact_ids) == 2
    before_review = run_cypher(
        """
        UNWIND $fact_ids AS fact_id
        OPTIONAL MATCH (n:DemoEntity {node_id:fact_id, ontology_version_id:$version_id})
        RETURN fact_id, labels(n) AS labels
        """,
        fact_ids=fact_ids,
        version_id="DMO-V4",
    )
    assert all(row["labels"] is None for row in before_review)

    review_fact(fact_ids[0], FactReviewRequest(decision="CONFIRMED", reviewer="pytest", confirm=True))
    review_fact(
        fact_ids[1],
        FactReviewRequest(decision="REJECTED", reviewer="pytest", rejection_reason="integration test", confirm=True),
    )

    sync_result = sync_mysql_once(confirm=True)
    assert sync_result["executed"] is True
    assert sync_result["failed"] == 0

    report = consistency_check(batch_id)
    assert report["ok"] is True, report
    assert report["neo4j"]["projection"]["ok"] is True, report
    after_review = run_cypher(
        """
        UNWIND $fact_ids AS fact_id
        OPTIONAL MATCH (n:DemoEntity {node_id:fact_id, ontology_version_id:$version_id})
        RETURN fact_id, labels(n) AS labels
        """,
        fact_ids=fact_ids,
        version_id="DMO-V4",
    )
    assert "ConfirmedFact" in after_review[0]["labels"]
    assert after_review[1]["labels"] is None
    assert active_version()["version_id"] == "DMO-V4"
