from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field


BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _dotenv_values(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


_DOTENV = _dotenv_values(BACKEND_ROOT / ".env")


def _env(name: str, default: str) -> str:
    return os.environ.get(name, _DOTENV.get(name, default))


def _env_int(name: str, default: int) -> int:
    return int(_env(name, str(default)))


def _env_bool(name: str, default: bool) -> bool:
    return _env(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    app_name: str = Field(default_factory=lambda: _env("APP_NAME", "活动翼面装配中心端数据管理系统"))
    mysql_host: str = Field(default_factory=lambda: _env("MYSQL_HOST", "localhost"))
    mysql_port: int = Field(default_factory=lambda: _env_int("MYSQL_PORT", 3306))
    mysql_user: str = Field(default_factory=lambda: _env("MYSQL_USER", "root"))
    mysql_password: str = Field(default_factory=lambda: _env("MYSQL_PASSWORD", ""))
    mysql_database: str = Field(default_factory=lambda: _env("MYSQL_DATABASE", "data_integration_demo"))
    neo4j_uri: str = Field(default_factory=lambda: _env("NEO4J_URI", "bolt://localhost:7693"))
    neo4j_user: str = Field(default_factory=lambda: _env("NEO4J_USER", "neo4j"))
    neo4j_password: str = Field(default_factory=lambda: _env("NEO4J_PASSWORD", ""))
    neo4j_database: str = Field(default_factory=lambda: _env("NEO4J_DATABASE", "neo4j"))
    minio_endpoint: str = Field(default_factory=lambda: _env("MINIO_ENDPOINT", "localhost:9000"))
    minio_access_key: str = Field(default_factory=lambda: _env("MINIO_ACCESS_KEY", ""))
    minio_secret_key: str = Field(default_factory=lambda: _env("MINIO_SECRET_KEY", ""))
    minio_secure: bool = Field(default_factory=lambda: _env_bool("MINIO_SECURE", False))
    ontology_version_id: str = Field(default_factory=lambda: _env("ONTOLOGY_VERSION_ID", "DMO-V1"))
    outbox_lease_seconds: int = Field(default_factory=lambda: _env_int("OUTBOX_LEASE_SECONDS", 60))
    outbox_max_retries: int = Field(default_factory=lambda: _env_int("OUTBOX_MAX_RETRIES", 5))
    ingest_staging_timeout_seconds: int = Field(default_factory=lambda: _env_int("INGEST_STAGING_TIMEOUT_SECONDS", 300))
    consistency_check_limit: int = Field(default_factory=lambda: _env_int("CONSISTENCY_CHECK_LIMIT", 1000))
    semantic_worker_enabled: bool = Field(default_factory=lambda: _env_bool("SEMANTIC_WORKER_ENABLED", True))
    semantic_llm_base_url: str = Field(default_factory=lambda: _env("SEMANTIC_LLM_BASE_URL", "http://127.0.0.1:17843/v1"))
    semantic_llm_model: str = Field(default_factory=lambda: _env("SEMANTIC_LLM_MODEL", "qwen3:4b"))
    semantic_llm_timeout: int = Field(default_factory=lambda: _env_int("SEMANTIC_LLM_TIMEOUT_SECONDS", 600))
    semantic_archive_bucket: str = Field(default_factory=lambda: _env("SEMANTIC_ARCHIVE_BUCKET", "aero-ontology-candidates"))


settings = Settings()
