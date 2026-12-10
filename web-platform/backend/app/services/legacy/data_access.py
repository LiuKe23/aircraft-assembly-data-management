from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from typing import Any

import mysql.connector
from minio import Minio
from neo4j import GraphDatabase

from app.core.config import settings


def mysql_config() -> dict[str, Any]:
    return {
        "host": settings.mysql_host,
        "port": settings.mysql_port,
        "user": settings.mysql_user,
        "password": settings.mysql_password,
        "database": settings.mysql_database,
        "charset": "utf8mb4",
        "use_unicode": True,
    }


def mysql_rows(sql: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    conn = mysql.connector.connect(**mysql_config())
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params or ())
        return cursor.fetchall()
    finally:
        conn.close()


@contextmanager
def mysql_connection():
    conn = mysql.connector.connect(**mysql_config())
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def neo4j_session():
    driver = GraphDatabase.driver(settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password))
    try:
        with driver.session(database=settings.neo4j_database) as session:
            yield session
    finally:
        driver.close()


def run_cypher(query: str, **params: Any) -> list[dict[str, Any]]:
    with neo4j_session() as session:
        return [record.data() for record in session.run(query, **params)]


def minio_client() -> Minio:
    return Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )


def jsonable(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat(sep=" ", timespec="milliseconds")
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if hasattr(value, "iso_format"):
        return value.iso_format()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: jsonable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [jsonable(item) for item in value]
    return value


def safe_call(fn, fallback):
    try:
        return jsonable(fn())
    except Exception as exc:
        return fallback(exc)
