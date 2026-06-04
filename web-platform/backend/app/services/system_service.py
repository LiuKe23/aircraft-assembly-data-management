from __future__ import annotations

from app.core.config import settings
from app.services.legacy.data_access import mysql_rows, run_cypher, safe_call
from app.services.mock_data import ACCESS_POLICIES, OPERATION_LOGS, SYSTEM_USERS


def status() -> dict:
    mysql_status = safe_call(lambda: mysql_rows("SELECT 1 AS ok")[0]["ok"], lambda exc: f"ERROR: {exc}")
    neo4j_status = safe_call(lambda: run_cypher("RETURN 1 AS ok")[0]["ok"], lambda exc: f"ERROR: {exc}")
    minio_status = "READY"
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
            {"name": "MinIO", "target": settings.minio_endpoint, "status": minio_status, "detail": "对象资源服务"},
        ],
        "users": SYSTEM_USERS,
        "accessPolicies": ACCESS_POLICIES,
        "operationLogs": OPERATION_LOGS,
        "note": "系统管理为平台展示壳子，当前未接入真实权限后端。",
    }
