from __future__ import annotations

from app.core.config import settings
from app.db.migrations import migration_status
from app.services.ingest_service import minio_endpoint_available, neo4j_endpoint_available
from app.services.legacy.data_access import minio_client, mysql_rows, run_cypher, safe_call
from app.services.mock_data import ACCESS_POLICIES, OPERATION_LOGS, SYSTEM_USERS


def status() -> dict:
    mysql_status = safe_call(lambda: mysql_rows("SELECT 1 AS ok")[0]["ok"], lambda exc: f"ERROR: {exc}")
    neo4j_status = (
        safe_call(lambda: run_cypher("RETURN 1 AS ok")[0]["ok"], lambda exc: f"ERROR: {exc}")
        if neo4j_endpoint_available()
        else f"ERROR: endpoint is not reachable: {settings.neo4j_uri}"
    )
    minio_status = (
        safe_call(lambda: len(minio_client().list_buckets()), lambda exc: f"ERROR: {exc}")
        if minio_endpoint_available()
        else f"ERROR: endpoint is not reachable: {settings.minio_endpoint}"
    )
    migrations = safe_call(migration_status, lambda exc: {"error": str(exc), "pending": ["unknown"]})
    return {
        "systemName": settings.app_name,
        "services": [
            {
                "name": "MySQL",
                "target": settings.mysql_database,
                "status": "ONLINE" if mysql_status == 1 else "OFFLINE",
                "detail": str(mysql_status),
            },
            {
                "name": "Neo4j",
                "target": settings.neo4j_uri,
                "status": "ONLINE" if neo4j_status == 1 else "OFFLINE",
                "detail": str(neo4j_status),
            },
            {
                "name": "MinIO",
                "target": settings.minio_endpoint,
                "status": "ONLINE" if isinstance(minio_status, int) else "OFFLINE",
                "detail": f"{minio_status} buckets" if isinstance(minio_status, int) else str(minio_status),
            },
        ],
        "users": SYSTEM_USERS,
        "accessPolicies": ACCESS_POLICIES,
        "operationLogs": OPERATION_LOGS,
        "migrations": migrations,
        "note": "系统管理为平台展示壳子，当前未接入真实权限后端。",
    }
