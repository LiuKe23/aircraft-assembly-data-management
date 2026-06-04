from __future__ import annotations

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "活动翼面装配中心端数据管理系统"
    mysql_host: str = "localhost"
    mysql_user: str = "root"
    mysql_password: str = "123456"
    mysql_database: str = "data_integration_demo"
    neo4j_uri: str = "bolt://localhost:7693"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "123456"
    neo4j_database: str = "neo4j"
    minio_endpoint: str = "localhost:9000"
    minio_access_key: str = "minio"
    minio_secret_key: str = "12345678"
    ontology_version_id: str = "DMO-V1"


settings = Settings()
