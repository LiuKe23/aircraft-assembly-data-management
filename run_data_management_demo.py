from __future__ import annotations

import csv
import hashlib
import json
import re
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import mysql.connector
import requests
from minio import Minio
from minio.commonconfig import CopySource

from ontology_neo4j44 import class_mappings, init_dmo_v1, relation_mappings


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data_management_demo_output"
DATA = Path("D:/Projects/data")

MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "123456",
    "database": "data_integration_demo",
    "charset": "utf8mb4",
    "use_unicode": True,
}

NEO4J_URL = "http://localhost:7480/db/neo4j/tx/commit"
NEO4J_AUTH = ("neo4j", "123456")
MINIO_ENDPOINT = "localhost:9000"
MINIO_ACCESS_KEY = "minio"
MINIO_SECRET_KEY = "12345678"
MINIO_LEGACY_BUCKET = "data-demo"
MINIO_OLD_PROCESS_BUCKET = "aero-process"
MINIO_DOCS_BUCKET = "aero-docs"
MINIO_IMAGES_BUCKET = "aero-images"
MINIO_ONTOLOGY_BUCKET = "aero-ontology"
MINIO_GEOMETRY_BUCKET = "aero-geometry"
ONTOLOGY_VERSION_ID = "DMO-V1"
ONTOLOGY_OBJECT_KEY = "data-management-demo-ontology-v1.owl"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="milliseconds")


def mysql_conn():
    return mysql.connector.connect(**MYSQL_CONFIG)


def mysql_exec(cursor, sql: str, params: tuple[Any, ...] | None = None) -> None:
    cursor.execute(sql, params or ())


def neo4j_run(statements: list[dict[str, Any]]) -> dict[str, Any]:
    response = requests.post(
        NEO4J_URL,
        auth=NEO4J_AUTH,
        headers={"Content-Type": "application/json; charset=utf-8"},
        data=json.dumps({"statements": statements}, ensure_ascii=False).encode("utf-8"),
        timeout=30,
    )
    response.raise_for_status()
    body = response.json()
    if body.get("errors"):
        raise RuntimeError(json.dumps(body["errors"], ensure_ascii=False, indent=2))
    return body


def jsonable(value: Any) -> Any:
    if isinstance(value, (datetime,)):
        return value.isoformat(sep=" ", timespec="milliseconds")
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    if hasattr(value, "to_eng_string"):
        return str(value)
    if isinstance(value, dict):
        return {k: jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [jsonable(v) for v in value]
    return value


def quote_mysql_identifier(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError(f"Unsafe MySQL identifier: {name}")
    return f"`{name}`"


def quote_neo4j_relation_type(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
        raise ValueError(f"Unsafe Neo4j relation type: {name}")
    return f"`{name}`"


def safe_sql_fragment(fragment: str | None, *, allow_empty: bool = True) -> str:
    fragment = (fragment or "").strip()
    if not fragment:
        if allow_empty:
            return ""
        raise ValueError("SQL fragment cannot be empty")
    forbidden = [";", "--", "/*", "*/", "#"]
    if any(token in fragment for token in forbidden):
        raise ValueError(f"Unsafe SQL fragment: {fragment}")
    return fragment


def sql_alias(expression: str) -> str:
    expression = expression.strip()
    if "." in expression and not expression.startswith("'"):
        expression = expression.rsplit(".", 1)[1]
    expression = expression.strip("`'\" ")
    expression = re.sub(r"[^A-Za-z0-9_]+", "_", expression)
    return expression or "value"


def split_property_fields(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [safe_sql_fragment(field) for field in raw.split(",") if field.strip()]


def build_source_sql(mapping: dict[str, Any], *, relation: bool) -> str:
    table = quote_mysql_identifier(mapping["source_table"])
    alias = quote_mysql_identifier(mapping.get("source_alias") or "s").strip("`")
    join_clause = safe_sql_fragment(mapping.get("join_clause", ""))
    where_clause = safe_sql_fragment(mapping.get("where_clause", ""))
    property_fields = split_property_fields(mapping.get("property_fields_json"))

    select_items: list[str]
    if relation:
        select_items = [
            f"{safe_sql_fragment(mapping['from_field'], allow_empty=False)} AS source_id",
            f"{safe_sql_fragment(mapping['to_field'], allow_empty=False)} AS target_id",
        ]
    else:
        select_items = [
            f"{safe_sql_fragment(mapping['id_field'], allow_empty=False)} AS node_id",
            f"{safe_sql_fragment(mapping['label_field'], allow_empty=False)} AS label",
        ]

    for field in property_fields:
        alias_name = sql_alias(field)
        if alias_name in {"node_id", "label", "node_type", "source_id", "target_id"}:
            alias_name = f"prop_{alias_name}"
        select_items.append(f"{field} AS {quote_mysql_identifier(alias_name)}")

    sql = f"SELECT {', '.join(select_items)} FROM {table} {alias}"
    if join_clause:
        sql += f" {join_clause}"
    if where_clause:
        sql += f" WHERE {where_clause}"
    return sql


def minio_client() -> Minio:
    return Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=False,
    )


def cleanup_legacy_demo_bucket() -> None:
    client = minio_client()
    try:
        if not client.bucket_exists(MINIO_LEGACY_BUCKET):
            return
        for obj in client.list_objects(MINIO_LEGACY_BUCKET, recursive=True):
            client.remove_object(MINIO_LEGACY_BUCKET, obj.object_name)
        client.remove_bucket(MINIO_LEGACY_BUCKET)
    except Exception as exc:
        print(f"MinIO legacy bucket cleanup skipped: {exc}")


def ensure_bucket(client: Minio, bucket: str) -> None:
    if not client.bucket_exists(bucket):
        client.make_bucket(bucket)


def migrate_existing_minio_buckets() -> None:
    client = minio_client()
    try:
        for bucket in [MINIO_DOCS_BUCKET, MINIO_IMAGES_BUCKET, MINIO_ONTOLOGY_BUCKET, MINIO_GEOMETRY_BUCKET]:
            ensure_bucket(client, bucket)

        if client.bucket_exists(MINIO_OLD_PROCESS_BUCKET):
            for obj in list(client.list_objects(MINIO_OLD_PROCESS_BUCKET, recursive=True)):
                target_key = f"process/{obj.object_name}"
                client.copy_object(
                    MINIO_DOCS_BUCKET,
                    target_key,
                    CopySource(MINIO_OLD_PROCESS_BUCKET, obj.object_name),
                )
                client.remove_object(MINIO_OLD_PROCESS_BUCKET, obj.object_name)
            client.remove_bucket(MINIO_OLD_PROCESS_BUCKET)

        image_source = DATA / "缺陷图片.png"
        if image_source.exists():
            client.fput_object(
                MINIO_IMAGES_BUCKET,
                "quality/defect-sample.png",
                str(image_source),
                content_type="image/png",
            )
    except Exception as exc:
        print(f"MinIO bucket migration skipped: {exc}")


def write_demo_ontology_file() -> Path:
    path = OUT / ONTOLOGY_OBJECT_KEY
    content = """<?xml version="1.0" encoding="UTF-8"?>
<rdf:RDF
  xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"
  xmlns:rdfs="http://www.w3.org/2000/01/rdf-schema#"
  xmlns:owl="http://www.w3.org/2002/07/owl#"
  xmlns:xsd="http://www.w3.org/2001/XMLSchema#"
  xmlns:dmo="http://example.org/data-management-demo#">

  <owl:Ontology rdf:about="http://example.org/data-management-demo">
    <rdfs:label>Data Management Demo Ontology V1</rdfs:label>
    <owl:versionInfo>DMO-V1</owl:versionInfo>
  </owl:Ontology>

  <owl:Class rdf:about="http://example.org/data-management-demo#ProductInstance"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#PanelInstance"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#HoleGroup"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#HoleFeature"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#TaskGroup"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#Task"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#Process"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#Equipment"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#DigitalModel"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#ProcessDocument"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#Image"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#Document"/>
  <owl:Class rdf:about="http://example.org/data-management-demo#OntologyFile"/>

  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#hasComponent">
    <rdfs:domain rdf:resource="http://example.org/data-management-demo#ProductInstance"/>
    <rdfs:range rdf:resource="http://example.org/data-management-demo#PanelInstance"/>
    <rdfs:comment>ProductInstance -> PanelInstance</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#hasHoleGroup">
    <rdfs:domain rdf:resource="http://example.org/data-management-demo#PanelInstance"/>
    <rdfs:range rdf:resource="http://example.org/data-management-demo#HoleGroup"/>
    <rdfs:comment>PanelInstance -> HoleGroup</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#contains">
    <rdfs:comment>HoleGroup -> HoleFeature and TaskGroup -> Task</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#operatesOn">
    <rdfs:comment>TaskGroup -> PanelInstance and Task -> HoleGroup</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#requiresProcess">
    <rdfs:domain rdf:resource="http://example.org/data-management-demo#HoleGroup"/>
    <rdfs:range rdf:resource="http://example.org/data-management-demo#Process"/>
    <rdfs:comment>HoleGroup -> Process</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#allocatedTo">
    <rdfs:domain rdf:resource="http://example.org/data-management-demo#Task"/>
    <rdfs:range rdf:resource="http://example.org/data-management-demo#Equipment"/>
    <rdfs:comment>Task -> Equipment</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#hasModel">
    <rdfs:domain rdf:resource="http://example.org/data-management-demo#PanelInstance"/>
    <rdfs:range rdf:resource="http://example.org/data-management-demo#DigitalModel"/>
    <rdfs:comment>PanelInstance -> DigitalModel</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#hasAttachment">
    <rdfs:comment>HoleGroup -> ProcessDocument and HoleFeature -> Image</rdfs:comment>
  </owl:ObjectProperty>
  <owl:ObjectProperty rdf:about="http://example.org/data-management-demo#usesOntology">
    <rdfs:comment>Demo graph -> ontology version object</rdfs:comment>
  </owl:ObjectProperty>
</rdf:RDF>
"""
    path.write_text(content, encoding="utf-8")
    return path


def upload_demo_ontology() -> dict[str, Any]:
    ontology_path = write_demo_ontology_file()
    data = ontology_path.read_bytes()
    etag = hashlib.md5(data).hexdigest()
    try:
        client = minio_client()
        ensure_bucket(client, MINIO_ONTOLOGY_BUCKET)
        result = client.fput_object(
            MINIO_ONTOLOGY_BUCKET,
            ONTOLOGY_OBJECT_KEY,
            str(ontology_path),
            content_type="application/rdf+xml",
        )
        etag = result.etag
    except Exception as exc:
        print(f"MinIO ontology upload skipped; pointer retained: {exc}")
    return {
        "object_id": "OBJ-ONTO-DMO-V1",
        "bucket": MINIO_ONTOLOGY_BUCKET,
        "object_key": ONTOLOGY_OBJECT_KEY,
        "etag": etag,
        "content_type": "application/rdf+xml",
        "source_path": str(ontology_path),
        "size_bytes": ontology_path.stat().st_size,
        "storage_url": f"minio://{MINIO_ONTOLOGY_BUCKET}/{ONTOLOGY_OBJECT_KEY}",
        "object_kind": "OntologyFile",
        "file_hash": hashlib.sha256(data).hexdigest(),
    }


def discover_existing_minio_objects() -> list[dict[str, Any]]:
    client = minio_client()
    ontology_object = upload_demo_ontology()
    selected = [
        ("OBJ-DOC-001", MINIO_DOCS_BUCKET, "XF-HDYMZK 活动翼面机器人制孔详细评审方案20210518-CZD.pptx", "Document"),
        ("OBJ-GEOM-001", MINIO_GEOMETRY_BUCKET, "qianyuan203.stp", "DigitalModel"),
        ("OBJ-PROCESS-DOC-001", MINIO_DOCS_BUCKET, "process/工艺参数文件.xml", "ProcessDocument"),
        ("OBJ-IMG-001", MINIO_IMAGES_BUCKET, "quality/defect-sample.png", "Image"),
    ]
    objects: list[dict[str, Any]] = [ontology_object]
    for object_id, bucket, key, object_kind in selected:
        stat = None
        try:
            stat = client.stat_object(bucket, key)
        except Exception as exc:
            print(f"MinIO stat skipped for {bucket}/{key}; pointer retained: {exc}")
        objects.append(
            {
                "object_id": object_id,
                "bucket": bucket,
                "object_key": key,
                "etag": stat.etag if stat and stat.etag else "",
                "content_type": stat.content_type if stat and stat.content_type else "application/octet-stream",
                "source_path": f"minio://{bucket}/{key}",
                "size_bytes": stat.size if stat and stat.size else 0,
                "storage_url": f"minio://{bucket}/{key}",
                "object_kind": object_kind,
            }
        )
    return objects


def column_exists(cursor, table: str, column: str) -> bool:
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM information_schema.columns
        WHERE table_schema = DATABASE()
          AND table_name = %s
          AND column_name = %s
        """,
        (table, column),
    )
    return bool(cursor.fetchone()[0])


def setup_mysql_schema() -> None:
    with mysql_conn() as conn:
        cursor = conn.cursor()
        for column_sql in [
            "ALTER TABLE tasks ADD COLUMN progress INT NOT NULL DEFAULT 0",
            "ALTER TABLE tasks ADD COLUMN status VARCHAR(32) NOT NULL DEFAULT 'PLANNED'",
            "ALTER TABLE tasks ADD COLUMN updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
        ]:
            column = column_sql.split(" ADD COLUMN ", 1)[1].split()[0]
            if not column_exists(cursor, "tasks", column):
                mysql_exec(cursor, column_sql)

        for stmt in [
            "DROP TRIGGER IF EXISTS trg_tasks_ai_sync",
            "DROP TRIGGER IF EXISTS trg_tasks_au_sync",
            "DROP TRIGGER IF EXISTS trg_tasks_bd_sync",
            "DROP TRIGGER IF EXISTS trg_equipment_au_sync",
            """
            CREATE TABLE IF NOT EXISTS sync_outbox (
              event_id BIGINT AUTO_INCREMENT PRIMARY KEY,
              entity_type VARCHAR(64) NOT NULL,
              entity_id VARCHAR(128) NOT NULL,
              operation ENUM('INSERT','UPDATE','DELETE') NOT NULL,
              payload_json JSON NOT NULL,
              created_at TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
              synced_at TIMESTAMP(3) NULL,
              sync_status ENUM('PENDING','SYNCED','FAILED') NOT NULL DEFAULT 'PENDING',
              error_message TEXT NULL,
              latency_ms INT NULL,
              KEY idx_sync_pending (sync_status, event_id),
              KEY idx_sync_entity (entity_type, entity_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS graph_templates (
              template_id VARCHAR(64) PRIMARY KEY,
              template_name VARCHAR(128) NOT NULL,
              root_type VARCHAR(64) NOT NULL,
              ontology_version_id VARCHAR(64) NULL,
              description TEXT
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS process_catalog (
              process_id VARCHAR(64) PRIMARY KEY,
              process_code VARCHAR(64) NOT NULL,
              process_name VARCHAR(128) NOT NULL,
              description VARCHAR(255) NULL
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS equipment_catalog (
              equipment_id VARCHAR(64) PRIMARY KEY,
              equipment_name VARCHAR(128) NOT NULL,
              status VARCHAR(32) NOT NULL DEFAULT 'IDLE',
              capability VARCHAR(255) NOT NULL,
              updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
              KEY idx_equipment_status (status, equipment_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS ontology_versions (
              ontology_version_id VARCHAR(64) PRIMARY KEY,
              bucket VARCHAR(64) NOT NULL,
              object_key VARCHAR(255) NOT NULL,
              storage_url VARCHAR(512) NOT NULL,
              file_hash VARCHAR(128) NOT NULL,
              is_active TINYINT NOT NULL DEFAULT 1,
              created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
              description TEXT,
              KEY idx_ontology_active (is_active, ontology_version_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS ontology_relation_rules (
              rule_id VARCHAR(64) PRIMARY KEY,
              ontology_version_id VARCHAR(64) NOT NULL,
              relation_name VARCHAR(64) NOT NULL,
              source_desc VARCHAR(128) NOT NULL,
              target_desc VARCHAR(128) NOT NULL,
              cypher_statement TEXT NOT NULL,
              is_active TINYINT NOT NULL DEFAULT 1,
              sort_order INT NOT NULL,
              KEY idx_rule_active (ontology_version_id, is_active, sort_order)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS product_instances (
              instance_id VARCHAR(64) PRIMARY KEY,
              template_id VARCHAR(64) NOT NULL,
              parent_id VARCHAR(64) NULL,
              instance_type VARCHAR(64) NOT NULL,
              instance_name VARCHAR(128) NOT NULL,
              sequence_no INT NOT NULL,
              variant_note VARCHAR(255) NULL,
              KEY idx_product_template (template_id),
              KEY idx_product_parent (parent_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS feature_instances (
              feature_id VARCHAR(64) PRIMARY KEY,
              owner_instance_id VARCHAR(64) NOT NULL,
              feature_type VARCHAR(64) NOT NULL,
              feature_name VARCHAR(128) NOT NULL,
              diameter_mm DECIMAL(10,3) NOT NULL,
              x DECIMAL(12,3) NOT NULL,
              y DECIMAL(12,3) NOT NULL,
              z DECIMAL(12,3) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              task_id VARCHAR(64) NOT NULL,
              KEY idx_feature_owner (owner_instance_id),
              KEY idx_feature_process (process_id),
              KEY idx_feature_task (task_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS hole_groups (
              group_id VARCHAR(64) PRIMARY KEY,
              group_name VARCHAR(128) NOT NULL,
              panel_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              group_code VARCHAR(64) NOT NULL,
              hole_count INT NOT NULL,
              KEY idx_hole_group_panel (panel_id),
              KEY idx_hole_group_process (process_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS resource_bindings (
              binding_id VARCHAR(64) PRIMARY KEY,
              task_id VARCHAR(64) NOT NULL,
              process_id VARCHAR(64) NOT NULL,
              equipment_id VARCHAR(64) NOT NULL,
              resource_type VARCHAR(64) NOT NULL,
              binding_reason VARCHAR(255) NOT NULL,
              KEY idx_binding_task (task_id),
              KEY idx_binding_process_equipment (process_id, equipment_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS minio_objects (
              object_id VARCHAR(64) PRIMARY KEY,
              bucket VARCHAR(64) NOT NULL,
              object_key VARCHAR(255) NOT NULL,
              etag VARCHAR(64) NOT NULL,
              content_type VARCHAR(128) NOT NULL,
              source_path VARCHAR(512) NOT NULL,
              size_bytes BIGINT NOT NULL,
              storage_url VARCHAR(512) NOT NULL,
              KEY idx_minio_key (bucket, object_key)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
            """
            CREATE TABLE IF NOT EXISTS object_semantic_bindings (
              binding_id VARCHAR(64) PRIMARY KEY,
              owner_id VARCHAR(64) NOT NULL,
              relation_name VARCHAR(64) NOT NULL,
              object_id VARCHAR(64) NOT NULL,
              semantic_class VARCHAR(64) NOT NULL,
              description VARCHAR(255) NULL,
              KEY idx_object_semantic_class (semantic_class),
              KEY idx_object_semantic_owner (owner_id, relation_name)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """,
        ]:
            mysql_exec(cursor, stmt)

        if not column_exists(cursor, "graph_templates", "ontology_version_id"):
            mysql_exec(cursor, "ALTER TABLE graph_templates ADD COLUMN ontology_version_id VARCHAR(64) NULL")
        if not column_exists(cursor, "tasks", "parentTaskID"):
            mysql_exec(cursor, "ALTER TABLE tasks ADD COLUMN parentTaskID VARCHAR(64) NULL")
        if not column_exists(cursor, "tasks", "taskType"):
            mysql_exec(cursor, "ALTER TABLE tasks ADD COLUMN taskType VARCHAR(32) NULL")
        if not column_exists(cursor, "tasks", "target_id"):
            mysql_exec(cursor, "ALTER TABLE tasks ADD COLUMN target_id VARCHAR(64) NULL")
        for column_sql in [
            "ALTER TABLE equipment_catalog ADD COLUMN status VARCHAR(32) NOT NULL DEFAULT 'IDLE'",
            "ALTER TABLE equipment_catalog ADD COLUMN updated_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP",
        ]:
            column = column_sql.split(" ADD COLUMN ", 1)[1].split()[0]
            if not column_exists(cursor, "equipment_catalog", column):
                mysql_exec(cursor, column_sql)

        triggers = [
            """
            CREATE TRIGGER trg_tasks_ai_sync
            AFTER INSERT ON tasks
            FOR EACH ROW
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task',
              NEW.taskID,
              'INSERT',
              JSON_OBJECT(
                'taskID', NEW.taskID,
                'taskCode', NEW.taskCode,
                'productID', NEW.productID,
                'planStart', NEW.planStart,
                'planEnd', NEW.planEnd,
                'factStart', NEW.factStart,
                'factEnd', NEW.factEnd,
                'progress', NEW.progress,
                'status', NEW.status,
                'parentTaskID', NEW.parentTaskID,
                'taskType', NEW.taskType,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            )
            """,
            """
            CREATE TRIGGER trg_tasks_au_sync
            AFTER UPDATE ON tasks
            FOR EACH ROW
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task',
              NEW.taskID,
              'UPDATE',
              JSON_OBJECT(
                'taskID', NEW.taskID,
                'taskCode', NEW.taskCode,
                'productID', NEW.productID,
                'planStart', NEW.planStart,
                'planEnd', NEW.planEnd,
                'factStart', NEW.factStart,
                'factEnd', NEW.factEnd,
                'progress', NEW.progress,
                'status', NEW.status,
                'parentTaskID', NEW.parentTaskID,
                'taskType', NEW.taskType,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            )
            """,
            """
            CREATE TRIGGER trg_tasks_bd_sync
            BEFORE DELETE ON tasks
            FOR EACH ROW
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Task',
              OLD.taskID,
              'DELETE',
              JSON_OBJECT(
                'taskID', OLD.taskID,
                'taskCode', OLD.taskCode,
                'productID', OLD.productID,
                'progress', OLD.progress,
                'status', OLD.status,
                'parentTaskID', OLD.parentTaskID,
                'taskType', OLD.taskType,
                'deleted_at', DATE_FORMAT(NOW(3), '%Y-%m-%d %H:%i:%s.%f')
              )
            )
            """,
            """
            CREATE TRIGGER trg_equipment_au_sync
            AFTER UPDATE ON equipment_catalog
            FOR EACH ROW
            INSERT INTO sync_outbox(entity_type, entity_id, operation, payload_json)
            VALUES(
              'Equipment',
              NEW.equipment_id,
              'UPDATE',
              JSON_OBJECT(
                'equipment_id', NEW.equipment_id,
                'equipment_name', NEW.equipment_name,
                'status', NEW.status,
                'capability', NEW.capability,
                'updated_at', DATE_FORMAT(NEW.updated_at, '%Y-%m-%d %H:%i:%s.%f')
              )
            )
            """,
        ]
        for trigger in triggers:
            mysql_exec(cursor, trigger)

        conn.commit()


def create_kg_mapping_views() -> None:
    # The current demo uses field-level mappings stored in Neo4j, not black-box MySQL kg_* views.
    # This hook is intentionally kept as a no-op for older callers.
    return None


def reset_demo_data() -> None:
    with mysql_conn() as conn:
        cursor = conn.cursor()
        for stmt in [
            "DELETE FROM sync_outbox",
            "DELETE FROM object_semantic_bindings",
            "DELETE FROM hole_groups",
            "DELETE FROM feature_instances",
            "DELETE FROM resource_bindings",
            "DELETE FROM product_instances",
            "DELETE FROM graph_templates",
            "DELETE FROM ontology_versions WHERE ontology_version_id='DMO-V1'",
            "DELETE FROM minio_objects",
            "DELETE FROM tasks WHERE taskID LIKE 'T-DEMO-%' OR taskID LIKE 'T-PANEL-%' OR taskID LIKE 'TG-PANEL-%' OR taskID LIKE 'T-HG-%'",
        ]:
            mysql_exec(cursor, stmt)
        conn.commit()


def seed_template_mysql() -> None:
    cleanup_legacy_demo_bucket()
    migrate_existing_minio_buckets()
    objects = discover_existing_minio_objects()
    ontology_object = next(obj for obj in objects if obj["object_id"] == "OBJ-ONTO-DMO-V1")

    with mysql_conn() as conn:
        cursor = conn.cursor()
        mysql_exec(
            cursor,
            """
            INSERT INTO ontology_versions(ontology_version_id, bucket, object_key, storage_url, file_hash, is_active, description)
            VALUES(%s, %s, %s, %s, %s, 1, '数据管理 Demo 专用本体和映射规则')
            ON DUPLICATE KEY UPDATE
              bucket=VALUES(bucket),
              object_key=VALUES(object_key),
              storage_url=VALUES(storage_url),
              file_hash=VALUES(file_hash),
              is_active=VALUES(is_active),
              description=VALUES(description)
            """,
            (
                ONTOLOGY_VERSION_ID,
                ontology_object["bucket"],
                ontology_object["object_key"],
                ontology_object["storage_url"],
                ontology_object["file_hash"],
            ),
        )
        mysql_exec(
            cursor,
            """
            INSERT INTO graph_templates(template_id, template_name, root_type, ontology_version_id, description)
            VALUES('PANEL_TEMPLATE_A', '活动翼面壁板-孔组任务模板', 'ProductInstance', %s,
                   '产品 -> 壁板 -> 孔组 -> 孔；任务组作用壁板并包含孔组任务；孔组任务作用孔组并分配设备')
            ON DUPLICATE KEY UPDATE
              template_name=VALUES(template_name),
              ontology_version_id=VALUES(ontology_version_id),
              description=VALUES(description)
            """,
            (ONTOLOGY_VERSION_ID,),
        )
        mysql_exec(
            cursor,
            """
            INSERT INTO process_catalog(process_id, process_code, process_name, description)
            VALUES('PROC-DRILL', 'PROC-DRILL', '机器人制孔工艺', '转速、进给、压脚压力等制孔工艺参数')
            ON DUPLICATE KEY UPDATE
              process_code=VALUES(process_code),
              process_name=VALUES(process_name),
              description=VALUES(description)
            """,
        )
        mysql_exec(
            cursor,
            """
            INSERT INTO equipment_catalog(equipment_id, equipment_name, status, capability)
            VALUES('E-DRILL-02', '制孔机器人 E-DRILL-02', 'IDLE', 'drilling, pressure foot, spindle power collection')
            ON DUPLICATE KEY UPDATE
              equipment_name=VALUES(equipment_name),
              status=VALUES(status),
              capability=VALUES(capability)
            """,
        )
        mysql_exec(
            cursor,
            """
            INSERT INTO product_instances(instance_id, template_id, parent_id, instance_type, instance_name, sequence_no, variant_note)
            VALUES('PROD-DEMO-A', 'PANEL_TEMPLATE_A', NULL, 'ProductInstance', '活动翼面群机制造 Demo 产品', 0, '模板展开根产品')
            ON DUPLICATE KEY UPDATE instance_name=VALUES(instance_name), variant_note=VALUES(variant_note)
            """,
        )
        for panel_no in range(1, 2):
            panel_id = f"PANEL-A-{panel_no:03d}"
            group_id = f"HG-A-{panel_no:03d}"
            task_group_id = f"TG-PANEL-{panel_no:03d}"
            task_id = f"T-HG-{panel_no:03d}"
            mysql_exec(
                cursor,
                """
                INSERT INTO product_instances(instance_id, template_id, parent_id, instance_type, instance_name, sequence_no, variant_note)
                VALUES(%s, 'PANEL_TEMPLATE_A', 'PROD-DEMO-A', 'PanelInstance', %s, %s, %s)
                ON DUPLICATE KEY UPDATE instance_name=VALUES(instance_name), variant_note=VALUES(variant_note)
                """,
                (panel_id, f"壁板{panel_no:03d}", panel_no, f"局部厚度/孔位差异样例 {panel_no}"),
            )
            mysql_exec(
                cursor,
                """
                INSERT INTO hole_groups(group_id, group_name, panel_id, process_id, group_code, hole_count)
                VALUES(%s, %s, %s, 'PROC-DRILL', %s, 3)
                ON DUPLICATE KEY UPDATE group_name=VALUES(group_name), panel_id=VALUES(panel_id),
                  process_id=VALUES(process_id), group_code=VALUES(group_code), hole_count=VALUES(hole_count)
                """,
                (group_id, f"孔组{panel_no:03d}", panel_id, f"HG-CODE-{panel_no:03d}"),
            )
            mysql_exec(
                cursor,
                """
                INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, factStart, factEnd,
                                  progress, status, parentTaskID, taskType, target_id)
                VALUES(%s, %s, 'PROD-DEMO-A', '2026-05-24', '2026-05-24', NULL, NULL,
                       0, 'PLANNED', NULL, 'TaskGroup', %s)
                """,
                (task_group_id, f"TK-PANEL-GROUP-{panel_no:03d}", panel_id),
            )
            mysql_exec(
                cursor,
                """
                INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, factStart, factEnd,
                                  progress, status, parentTaskID, taskType, target_id)
                VALUES(%s, %s, 'PROD-DEMO-A', '2026-05-24', '2026-05-24', NULL, NULL,
                       0, 'PLANNED', %s, 'Task', %s)
                """,
                (task_id, f"TK-HOLE-GROUP-{panel_no:03d}", task_group_id, group_id),
            )
            for hole_no in range(1, 4):
                idx = (panel_no - 1) * 3 + hole_no
                feature_id = f"HOLE-A-{idx:03d}"
                x = 24000 + panel_no * 85 + hole_no * 12.5
                y = -10750 + panel_no * 24 + hole_no * 5.5
                z = 2380 + hole_no * 0.35
                mysql_exec(
                    cursor,
                    """
                    INSERT INTO feature_instances(feature_id, owner_instance_id, feature_type, feature_name,
                                                  diameter_mm, x, y, z, process_id, task_id)
                    VALUES(%s, %s, 'HoleFeature', %s, 10.000, %s, %s, %s, 'PROC-DRILL', %s)
                    ON DUPLICATE KEY UPDATE owner_instance_id=VALUES(owner_instance_id), x=VALUES(x), y=VALUES(y), z=VALUES(z)
                    """,
                    (feature_id, group_id, f"孔特征{idx:03d}", x, y, z, task_id),
                )
            mysql_exec(
                cursor,
                """
                INSERT INTO resource_bindings(binding_id, task_id, process_id, equipment_id, resource_type, binding_reason)
                VALUES(%s, %s, 'PROC-DRILL', 'E-DRILL-02', 'EquipmentInstance', '孔组任务按制孔能力与空闲状态自动分配')
                ON DUPLICATE KEY UPDATE equipment_id=VALUES(equipment_id), binding_reason=VALUES(binding_reason)
                """,
                (f"BIND-HG-{panel_no:03d}", task_id),
            )
        for obj in objects:
            mysql_exec(
                cursor,
                """
                INSERT INTO minio_objects(object_id, bucket, object_key, etag, content_type, source_path, size_bytes, storage_url)
                VALUES(%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE source_path=VALUES(source_path), size_bytes=VALUES(size_bytes), storage_url=VALUES(storage_url)
                """,
                (
                    obj["object_id"],
                    obj["bucket"],
                    obj["object_key"],
                    obj["etag"],
                    obj["content_type"],
                    obj["source_path"],
                    obj["size_bytes"],
                    obj["storage_url"],
                ),
            )
        semantic_rows = [
            ("OSB-GEOM-001", "PANEL-A-001", "hasModel", "OBJ-GEOM-001", "DigitalModel", "壁板关联 STP 数模"),
            ("OSB-DOC-001", "HG-A-001", "hasAttachment", "OBJ-PROCESS-DOC-001", "ProcessDocument", "孔组关联工艺文档"),
            ("OSB-IMG-001", "HOLE-A-001", "hasAttachment", "OBJ-IMG-001", "Image", "孔特征关联质量图片"),
            ("OSB-DOC-002", "PROD-DEMO-A", "hasAttachment", "OBJ-PPT-001", "Document", "产品关联项目文档"),
            ("OSB-ONTO-001", "PROD-DEMO-A", "usesOntology", "OBJ-ONTO-DMO-V1", "OntologyFile", "产品实例图使用的本体文件"),
        ]
        for row in semantic_rows:
            mysql_exec(
                cursor,
                """
                INSERT INTO object_semantic_bindings(binding_id, owner_id, relation_name, object_id, semantic_class, description)
                VALUES(%s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE owner_id=VALUES(owner_id), relation_name=VALUES(relation_name),
                  object_id=VALUES(object_id), semantic_class=VALUES(semantic_class), description=VALUES(description)
                """,
                row,
            )
        conn.commit()


def sync_outbox_once(limit: int = 200) -> list[dict[str, Any]]:
    synced: list[dict[str, Any]] = []
    with mysql_conn() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT event_id, entity_type, entity_id, operation, payload_json, created_at
            FROM sync_outbox
            WHERE sync_status='PENDING'
            ORDER BY event_id
            LIMIT %s
            """,
            (limit,),
        )
        events = cursor.fetchall()
        for event in events:
            payload = event["payload_json"]
            if isinstance(payload, str):
                payload = json.loads(payload)
            event_id = int(event["event_id"])
            start = time.perf_counter()
            try:
                if event["entity_type"] == "Task":
                    node_type = payload.get("taskType") or ("TaskGroup" if str(payload["taskID"]).startswith("TG-PANEL-") else "Task")
                    if event["operation"] == "DELETE":
                        statement = {
                            "statement": """
                            MATCH (t:DemoEntity {node_id:$taskID})
                            DETACH DELETE t
                            RETURN $taskID AS node_id, true AS deleted
                            """,
                            "parameters": {
                                "taskID": payload["taskID"],
                            },
                        }
                    else:
                        statement = {
                            "statement": """
                            MERGE (t:DemoEntity {node_id:$taskID})
                            SET t.label=$taskCode,
                                t.taskCode=$taskCode,
                                t.progress=$progress,
                                t.status=$status,
                                t.updated_at=$updated_at,
                                t.ontology_version_id=$ontology_version_id,
                                t.mysql_sync_version=$event_id,
                                t.sync_source='mysql_outbox'
                            REMOVE t.productID, t.parentTaskID, t.node_type, t.deleted, t.deleted_at
                            WITH t
                            CALL apoc.create.addLabels(t, [$node_type]) YIELD node
                            RETURN node.node_id AS node_id, node.progress AS progress, node.status AS status
                            """,
                            "parameters": {
                                "taskID": payload["taskID"],
                                "taskCode": payload.get("taskCode", payload["taskID"]),
                                "node_type": node_type,
                                "progress": int(payload.get("progress") or 0),
                                "status": payload.get("status", "PLANNED"),
                                "updated_at": payload.get("updated_at", ""),
                                "ontology_version_id": ONTOLOGY_VERSION_ID,
                                "event_id": event_id,
                            },
                        }
                    neo4j_run([statement])
                elif event["entity_type"] == "Equipment":
                    statement = {
                        "statement": """
                        MERGE (e:DemoEntity:Equipment {node_id:$equipment_id})
                        SET e.label=$equipment_name,
                            e.equipment_name=$equipment_name,
                            e.status=$status,
                            e.capability=$capability,
                            e.updated_at=$updated_at,
                            e.ontology_version_id=$ontology_version_id,
                            e.mysql_sync_version=$event_id,
                            e.sync_source='mysql_outbox'
                        REMOVE e.node_type, e.deleted, e.deleted_at
                        RETURN e.node_id AS node_id, e.status AS status
                        """,
                        "parameters": {
                            "equipment_id": payload["equipment_id"],
                            "equipment_name": payload.get("equipment_name", payload["equipment_id"]),
                            "status": payload.get("status", "IDLE"),
                            "capability": payload.get("capability", ""),
                            "updated_at": payload.get("updated_at", ""),
                            "ontology_version_id": ONTOLOGY_VERSION_ID,
                            "event_id": event_id,
                        },
                    }
                    neo4j_run([statement])
                latency = int((time.perf_counter() - start) * 1000)
                update_cursor = conn.cursor()
                update_cursor.execute(
                    """
                    UPDATE sync_outbox
                    SET sync_status='SYNCED', synced_at=NOW(3), latency_ms=%s, error_message=NULL
                    WHERE event_id=%s
                    """,
                    (latency, event_id),
                )
                conn.commit()
                synced.append({**event, "payload_json": payload, "latency_ms": latency})
            except Exception as exc:
                update_cursor = conn.cursor()
                update_cursor.execute(
                    """
                    UPDATE sync_outbox
                    SET sync_status='FAILED', error_message=%s
                    WHERE event_id=%s
                    """,
                    (str(exc)[:1000], event_id),
                )
                conn.commit()
                raise
    return synced


def clear_seed_outbox_events() -> None:
    with mysql_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM sync_outbox")
        conn.commit()


def mysql_view_rows(source_name: str) -> list[dict[str, Any]]:
    with mysql_conn() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f"SELECT * FROM {quote_mysql_identifier(source_name)}")
        return cursor.fetchall()


def mysql_mapping_rows(mapping: dict[str, Any], *, relation: bool) -> list[dict[str, Any]]:
    sql = build_source_sql(mapping, relation=relation)
    with mysql_conn() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql)
        return cursor.fetchall()


def import_template_graph_to_neo4j() -> dict[str, int]:
    node_mappings = class_mappings(ONTOLOGY_VERSION_ID)
    edge_mappings = relation_mappings(ONTOLOGY_VERSION_ID)

    try:
        neo4j_run([{"statement": "CREATE INDEX ON :Task(node_id)", "parameters": {}}])
    except RuntimeError as exc:
        if (
            "AlreadyIndexedException" not in str(exc)
            and "EquivalentSchemaRuleAlreadyExistsException" not in str(exc)
            and "EquivalentSchemaRuleAlreadyExists" not in str(exc)
        ):
            raise

    neo4j_run(
        [
            {
                "statement": """
                MATCH (o:DemoEntity)
                WHERE o.ontology_version_id = $ontology_version_id
                   OR o.node_id = 'PROD-DEMO-A'
                   OR o.node_id STARTS WITH 'PANEL-A-'
                   OR o.node_id STARTS WITH 'HG-A-'
                   OR o.node_id STARTS WITH 'HOLE-A-'
                   OR o.node_id STARTS WITH 'TG-PANEL-'
                   OR o.node_id STARTS WITH 'T-HG-'
                   OR o.node_id STARTS WITH 'T-PANEL-'
                   OR o.node_id STARTS WITH 'OBJ-'
                   OR o.node_id IN ['PROC-DRILL','E-DRILL-02']
                DETACH DELETE o
                """,
                "parameters": {"ontology_version_id": ONTOLOGY_VERSION_ID},
            }
        ]
    )

    statements: list[dict[str, Any]] = []
    node_count = 0
    for mapping in node_mappings:
        rows = mysql_mapping_rows(mapping, relation=False)
        for row in rows:
            node_id = row["node_id"]
            label = row.get("label") or node_id
            props = jsonable(dict(row))
            statements.append(
                {
                    "statement": """
                    MERGE (n:DemoEntity {node_id:$node_id})
                    SET n.label=$label,
                        n.source=$source_name,
                        n.ontology_version_id=$ontology_version_id
                    SET n += $props
                    REMOVE n.node_type, n.deleted, n.deleted_at, n.productID, n.parentTaskID,
                           n.owner_instance_id, n.process_id, n.task_id
                    WITH n
                    CALL apoc.create.addLabels(n, [$class_name]) YIELD node
                    RETURN node.node_id AS node_id
                    """,
                    "parameters": {
                        "node_id": node_id,
                        "label": label,
                        "class_name": mapping["class_name"],
                        "source_name": mapping["source_table"],
                        "ontology_version_id": ONTOLOGY_VERSION_ID,
                        "props": props,
                    },
                }
            )
            node_count += 1

    for i in range(0, len(statements), 50):
        try:
            neo4j_run(statements[i : i + 50])
        except RuntimeError as exc:
            if "AlreadyIndexedException" not in str(exc) and "EquivalentSchemaRuleAlreadyExistsException" not in str(exc):
                raise

    neo4j_run(
        [
            {
                "statement": """
                MATCH (n:DemoEntity)
                WHERE (n:DigitalModel OR n:ProcessDocument OR n:Image OR n:Document OR n:OntologyFile)
                  AND n.ontology_version_id=$ontology_version_id
                SET n:ObjectResource
                """,
                "parameters": {"ontology_version_id": ONTOLOGY_VERSION_ID},
            },
            {
                "statement": """
                MATCH (n:DemoEntity)
                WHERE (n:ProductInstance OR n:PanelInstance)
                  AND n.ontology_version_id=$ontology_version_id
                SET n:ProductGraph
                """,
                "parameters": {"ontology_version_id": ONTOLOGY_VERSION_ID},
            },
        ]
    )

    edge_count = 0
    for mapping in edge_mappings:
        rows = mysql_mapping_rows(mapping, relation=True)
        rel_statements = []
        relation_type = quote_neo4j_relation_type(mapping["relation_name"])
        for row in rows:
            source_id = row["source_id"]
            target_id = row["target_id"]
            rel_props = jsonable({k: v for k, v in row.items() if k not in {"source_id", "target_id"}})
            rel_statements.append(
                {
                    "statement": f"""
                    MATCH (source:DemoEntity {{node_id:$source_id, ontology_version_id:$ontology_version_id}})
                    MATCH (target:DemoEntity {{node_id:$target_id, ontology_version_id:$ontology_version_id}})
                    WHERE $domain IN labels(source) AND $range IN labels(target)
                    MERGE (source)-[rel:{relation_type} {{
                        ontology_version_id:$ontology_version_id,
                        relation_rule_id:$rule_id
                    }}]->(target)
                    SET rel.relation=$relation_name,
                        rel.source='neo4j_mapping_graph',
                        rel.mapping_source=$source_name
                    SET rel += $rel_props
                    RETURN count(rel) AS n
                    """,
                    "parameters": {
                        "source_id": source_id,
                        "target_id": target_id,
                        "domain": mapping["domain"],
                        "range": mapping["range"],
                        "relation_name": mapping["relation_name"],
                        "rule_id": mapping["rule_id"],
                        "source_name": mapping["source_table"],
                        "ontology_version_id": ONTOLOGY_VERSION_ID,
                        "rel_props": rel_props,
                    },
                }
            )
        for i in range(0, len(rel_statements), 50):
            neo4j_run(rel_statements[i : i + 50])
        edge_count += len(rows)

    return {
        "node_mappings": len(node_mappings),
        "relation_mappings": len(edge_mappings),
        "nodes_loaded": node_count,
        "edges_loaded": edge_count,
        "rules": len(edge_mappings),
        "applied_rules": len(edge_mappings),
    }


def cleanup_redundant_instance_props() -> None:
    neo4j_run(
        [
            {
                "statement": """
                MATCH (n:DemoEntity {ontology_version_id:$ontology_version_id})
                REMOVE n.node_type, n.deleted, n.deleted_at,
                       n.productID, n.parentTaskID,
                       n.owner_instance_id, n.process_id, n.task_id
                """,
                "parameters": {"ontology_version_id": ONTOLOGY_VERSION_ID},
            }
        ]
    )


def run_crud_demo_and_benchmark() -> list[dict[str, Any]]:
    with mysql_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE equipment_catalog SET status='BUSY' WHERE equipment_id='E-DRILL-02'")
        cursor.execute("UPDATE tasks SET progress=35, status='RUNNING' WHERE taskID='T-HG-001'")
        cursor.execute(
            """
            INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, factStart, factEnd,
                              progress, status, parentTaskID, taskType, target_id)
            VALUES('T-DEMO-INSERT', 'TK-DEMO-INSERT', 'PROD-DEMO-A', '2026-05-24', '2026-05-24',
                   NULL, NULL, 10, 'PLANNED', 'TG-PANEL-001', 'Task', 'HG-A-001')
            """
        )
        cursor.execute("UPDATE tasks SET progress=65, status='RUNNING' WHERE taskID='T-DEMO-INSERT'")
        cursor.execute("DELETE FROM tasks WHERE taskID='T-DEMO-INSERT'")
        for value in range(100):
            cursor.execute(
                "UPDATE tasks SET progress=%s, status='RUNNING' WHERE taskID='T-HG-001'",
                (value % 101,),
            )
        cursor.execute("UPDATE tasks SET progress=65, status='RUNNING' WHERE taskID='T-HG-001'")
        cursor.execute("UPDATE equipment_catalog SET status='IDLE' WHERE equipment_id='E-DRILL-02'")
        conn.commit()

    synced: list[dict[str, Any]] = []
    while True:
        batch = sync_outbox_once(limit=250)
        synced.extend(batch)
        if not batch:
            break
    cleanup_redundant_instance_props()
    return synced


def cleanup_instance_redundant_properties() -> None:
    neo4j_run(
        [
            {
                "statement": """
                MATCH (n:DemoEntity {ontology_version_id:$ontology_version_id})
                REMOVE n.node_type, n.deleted, n.deleted_at, n.productID, n.parentTaskID,
                       n.owner_instance_id, n.process_id, n.task_id
                """,
                "parameters": {"ontology_version_id": ONTOLOGY_VERSION_ID},
            }
        ]
    )


def fetch_mysql_summary() -> dict[str, Any]:
    with mysql_conn() as conn:
        cursor = conn.cursor(dictionary=True)
        summary: dict[str, Any] = {}
        for name, sql in {
            "tasks": "SELECT COUNT(*) AS n FROM tasks",
            "outbox_synced": "SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='SYNCED'",
            "outbox_failed": "SELECT COUNT(*) AS n FROM sync_outbox WHERE sync_status='FAILED'",
            "panels": "SELECT COUNT(*) AS n FROM product_instances WHERE instance_type='PanelInstance'",
            "hole_groups": "SELECT COUNT(*) AS n FROM hole_groups",
            "features": "SELECT COUNT(*) AS n FROM feature_instances",
            "minio_objects": "SELECT COUNT(*) AS n FROM minio_objects",
        }.items():
            cursor.execute(sql)
            summary[name] = cursor.fetchone()["n"]
        cursor.execute("SELECT status, updated_at FROM equipment_catalog WHERE equipment_id='E-DRILL-02'")
        summary["equipment"] = cursor.fetchone()
        cursor.execute(
            """
            SELECT event_id, entity_id, operation, sync_status, latency_ms
            FROM sync_outbox
            ORDER BY event_id DESC
            LIMIT 8
            """
        )
        summary["recent_events"] = cursor.fetchall()
        cursor.execute(
            """
            SELECT taskID, taskCode, productID, progress, status, updated_at
            FROM tasks
            WHERE taskID='T-HG-001'
            """
        )
        summary["task"] = cursor.fetchone()
        return summary


def fetch_neo4j_summary() -> dict[str, Any]:
    result = neo4j_run(
        [
            {
                "statement": """
                MATCH (t:Task {node_id:'T-HG-001'})
                RETURN t.node_id AS taskID, t.progress AS progress, t.status AS status,
                       t.mysql_sync_version AS mysql_sync_version
                """,
                "parameters": {},
            },
            {
                "statement": """
                MATCH (p:ProductInstance {node_id:'PROD-DEMO-A'})-[:hasComponent]->(panel:PanelInstance)-[:hasHoleGroup]->(group:HoleGroup)-[:contains]->(hole:HoleFeature)
                RETURN count(DISTINCT panel) AS panels, count(DISTINCT group) AS hole_groups, count(DISTINCT hole) AS holes
                """,
                "parameters": {},
            },
            {
                "statement": """
                MATCH (task:Task {node_id:'T-HG-001'})-[:allocatedTo]->(eq:Equipment {node_id:'E-DRILL-02'})
                RETURN count(task) AS allocated_tasks
                """,
                "parameters": {},
            },
            {
                "statement": """
                MATCH (eq:Equipment {node_id:'E-DRILL-02'})
                RETURN eq.status AS status, eq.updated_at AS updated_at,
                       eq.mysql_sync_version AS mysql_sync_version
                """,
                "parameters": {},
            },
            {
                "statement": """
                MATCH (p:DemoEntity {node_id:'PROD-DEMO-A'})-[*1..5]->(n)
                RETURN count(DISTINCT n) AS reachable_nodes
                """,
                "parameters": {},
            },
        ]
    )
    data: dict[str, Any] = {}
    names = ["task", "template_counts", "allocated", "equipment", "reachable"]
    for name, res in zip(names, result["results"]):
        rows = []
        cols = res["columns"]
        for row in res["data"]:
            rows.append(dict(zip(cols, row["row"])))
        data[name] = rows
    return data


def write_demo_queries() -> None:
    (OUT / "demo_mysql_crud.sql").write_text(
        """-- SQLyog 演示：MySQL 是业务主库，Neo4j 由后台 worker 实时同步
USE data_integration_demo;

-- 1. 修改设备状态：Neo4j 的 Equipment.status 应实时变化
SELECT equipment_id, equipment_name, status, updated_at
FROM equipment_catalog
WHERE equipment_id='E-DRILL-02';

UPDATE equipment_catalog
SET status='BUSY'
WHERE equipment_id='E-DRILL-02';

UPDATE equipment_catalog
SET status='IDLE'
WHERE equipment_id='E-DRILL-02';

-- 2. 修改任务进度：Neo4j 的 Task.progress/status 应实时变化
SELECT taskID, taskCode, productID, parentTaskID, taskType, target_id, progress, status, updated_at
FROM tasks
WHERE taskID='T-HG-001';

UPDATE tasks
SET progress=35, status='RUNNING'
WHERE taskID='T-HG-001';

SELECT event_id, entity_type, entity_id, operation, payload_json, sync_status, latency_ms
FROM sync_outbox
ORDER BY event_id DESC
LIMIT 10;

-- 3. 增加孔组任务：Neo4j 出现 T-DEMO-LIVE 节点
INSERT INTO tasks(taskID, taskCode, productID, planStart, planEnd, factStart, factEnd,
                  progress, status, parentTaskID, taskType, target_id)
VALUES('T-DEMO-LIVE', 'TK-DEMO-LIVE', 'PROD-DEMO-A', '2026-05-24', '2026-05-24',
       NULL, NULL, 5, 'PLANNED', 'TG-PANEL-001', 'Task', 'HG-A-001');

-- 4. 修改新任务：Neo4j 节点属性同步变化
UPDATE tasks
SET progress=80, status='RUNNING'
WHERE taskID='T-DEMO-LIVE';

-- 5. 删除任务：Neo4j 物理删除该临时任务节点，展示“减少任务节点”
DELETE FROM tasks
WHERE taskID='T-DEMO-LIVE';
""",
        encoding="utf-8",
    )
    (OUT / "demo_neo4j_queries.cypher").write_text(
        """// Neo4j Browser 演示：查看 MySQL 同步后的设备状态
MATCH (e:Equipment {node_id:'E-DRILL-02'})
RETURN e.node_id AS equipment_id,
       e.status AS status,
       e.updated_at AS updated_at,
       e.mysql_sync_version AS mysql_sync_version;

// 查看 MySQL 同步后的孔组任务进度
MATCH (t:Task {node_id:'T-HG-001'})
RETURN t.node_id AS taskID,
       t.progress AS progress,
       t.status AS status,
       t.updated_at AS updated_at,
       t.mysql_sync_version AS mysql_sync_version;

// 查看被删除任务：返回 0 表示 Neo4j 任务节点已减少
MATCH (t:Task {node_id:'T-DEMO-LIVE'})
RETURN count(t) AS remaining_task_nodes;

// 模板自动长图谱：产品 -> 壁板 -> 孔组 -> 孔
MATCH path=(p:ProductInstance {node_id:'PROD-DEMO-A'})
  -[:hasComponent]->(panel:PanelInstance)
  -[:hasHoleGroup]->(group:HoleGroup)
  -[:contains]->(hole:HoleFeature)
RETURN path
LIMIT 10;

// 孔组任务视角：任务组作用壁板，孔组任务作用孔组，并分配设备
MATCH path=(tg:TaskGroup)-[:contains]->(task:Task)-[:operatesOn]->(group:HoleGroup)
OPTIONAL MATCH (tg)-[:operatesOn]->(panel:PanelInstance)
OPTIONAL MATCH (task)-[:allocatedTo]->(eq:Equipment)
OPTIONAL MATCH (group)-[:requiresProcess]->(proc:Process)
RETURN path,
       panel.node_id AS panel,
       eq.node_id AS equipment,
       eq.status AS equipment_status,
       proc.node_id AS process
LIMIT 10;

// 孔组对应的工艺文档、孔照片和壁板数模对象指针
MATCH (task:Task {node_id:'T-HG-001'})-[:operatesOn]->(group:HoleGroup)
OPTIONAL MATCH (group)-[:hasAttachment]->(doc:ProcessDocument)
OPTIONAL MATCH (group)-[:contains]->(hole:HoleFeature)-[:hasAttachment]->(img:Image)
OPTIONAL MATCH (panel:PanelInstance)-[:hasHoleGroup]->(group)
OPTIONAL MATCH (panel)-[:hasModel]->(model:DigitalModel)
RETURN task.node_id AS task,
       group.node_id AS hole_group,
       doc.storage_url AS process_doc,
       img.storage_url AS hole_image,
       model.storage_url AS panel_model;

// 本体版本追溯：实例图谱使用 DMO-V1，OWL 文件在 aero-ontology 新建对象中
MATCH (p:ProductInstance {node_id:'PROD-DEMO-A'})-[:usesOntology]->(onto:OntologyFile)
RETURN p.node_id AS product,
       onto.storage_url AS ontology_file,
       onto.size_bytes AS ontology_size,
       onto.ontology_version_id AS ontology_version;

// 查询 MinIO 对象指针
MATCH (n:DemoEntity)-[:hasModel|hasAttachment|usesOntology]->(obj:ObjectResource)
RETURN n.node_id AS owner,
       labels(obj) AS object_labels,
       obj.storage_url AS minio_pointer,
       obj.source AS local_source
LIMIT 20;
""",
        encoding="utf-8",
    )


def write_reports(synced: list[dict[str, Any]], template_counts: dict[str, int]) -> None:
    OUT.mkdir(exist_ok=True)
    latencies = [int(row["latency_ms"]) for row in synced if row.get("latency_ms") is not None]
    with (OUT / "sync_benchmark.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["event_id", "entity_id", "operation", "latency_ms"])
        writer.writeheader()
        for row in synced:
            writer.writerow(
                {
                    "event_id": row["event_id"],
                    "entity_id": row["entity_id"],
                    "operation": row["operation"],
                    "latency_ms": row["latency_ms"],
                }
            )

    mysql_summary = fetch_mysql_summary()
    neo4j_summary = fetch_neo4j_summary()
    avg_latency = round(statistics.mean(latencies), 2) if latencies else 0
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95) - 1] if latencies else 0
    max_latency = max(latencies) if latencies else 0

    report = [
        "# 数据管理 Demo 运行结果",
        "",
        f"- 运行时间：{now_iso()}",
        "- 同步方案：MySQL Trigger + sync_outbox + Python Worker + Neo4j HTTP API。",
        "- MinIO：使用 `aero-docs`、`aero-geometry`、`aero-images`、`aero-ontology` 四类桶保存对象指针。",
        f"- 本体版本：`{ONTOLOGY_VERSION_ID}`，节点和边均写入 `ontology_version_id`。",
        "",
        "## 1. MySQL -> Neo4j 孔组任务进度同步",
        "",
        f"- 已同步事件数：{mysql_summary['outbox_synced']}，失败事件数：{mysql_summary['outbox_failed']}。",
        f"- 延迟指标：平均 {avg_latency} ms，P95 {p95_latency} ms，最大 {max_latency} ms。",
        f"- T-HG-001 MySQL：progress={mysql_summary['task']['progress']}，status={mysql_summary['task']['status']}。",
        f"- T-HG-001 Neo4j：`{neo4j_summary['task'][0] if neo4j_summary['task'] else '未查到'}`。",
        f"- E-DRILL-02 MySQL：status={mysql_summary['equipment']['status']}。",
        f"- E-DRILL-02 Neo4j：`{neo4j_summary['equipment'][0] if neo4j_summary['equipment'] else '未查到'}`。",
        "",
        "## 2. CRUD 同步效果",
        "",
        "- INSERT：新增 `T-DEMO-INSERT` 后，Neo4j 自动 MERGE 任务节点。",
        "- UPDATE：更新 `progress/status` 后，Neo4j 同步节点属性。",
        "- EQUIPMENT UPDATE：更新 `equipment_catalog.status` 后，Neo4j 同步设备状态。",
        "- DELETE：删除临时任务后，Neo4j 物理删除对应任务节点，展示“减少任务节点”的同步效果。",
        "- SQLyog 演示脚本：`data_management_demo_output/demo_mysql_crud.sql`。",
        "- Neo4j 查询脚本：`data_management_demo_output/demo_neo4j_queries.cypher`。",
        "",
        "## 3. 本体 + 映射规则自动生成实例图",
        "",
        f"- 映射驱动加载：类映射 {template_counts['node_mappings']} 条，关系映射 {template_counts['relation_mappings']} 条，节点 {template_counts['nodes_loaded']} 个，候选边 {template_counts['edges_loaded']} 条。",
        "- 本体先定义 `ProductInstance/PanelInstance/HoleGroup/HoleFeature/TaskGroup/Task` 和关系，字段映射只负责把 MySQL 字段投影成这些语义对象。",
        "- 生成器不再写业务 domain/range 分支，只读取 Neo4j 中字段级 `ClassMapping` 和 `RelationMapping`。",
        f"- Neo4j 图谱统计：`{neo4j_summary['template_counts'][0] if neo4j_summary['template_counts'] else '未查到'}`。",
        f"- 分配到 `E-DRILL-02` 的模板任务数：`{neo4j_summary['allocated'][0] if neo4j_summary['allocated'] else '未查到'}`。",
        f"- 从产品根节点 5 跳可达节点数：`{neo4j_summary['reachable'][0] if neo4j_summary['reachable'] else '未查到'}`。",
        "",
        "## 4. 用到的关键索引和映射",
        "",
        "- MySQL：`idx_sync_pending(sync_status,event_id)` 支撑同步器按事件顺序读取。",
        "- MySQL：`idx_feature_owner(owner_instance_id)` 支撑 `HoleGroup -[:contains]-> HoleFeature` 的字段匹配。",
        "- MySQL：`idx_binding_process_equipment(process_id,equipment_id)` 支撑资源绑定视图。",
        "- Neo4j：`OntologyClass - HAS_CLASS_MAPPING -> ClassMapping` 描述类从哪个 MySQL 表、哪个字段来。",
        "- Neo4j：`OntologyRelation - HAS_RELATION_MAPPING -> RelationMapping` 描述关系从哪个 MySQL 表、join、source/target 字段来。",
        "- Neo4j：`:DemoEntity(node_id)` 和 `:Task(node_id)` 支撑实例节点定位。",
        "",
        "## 5. 汇报口径",
        "",
        "- 本体定义类和关系，映射规则定义数据从哪里来、字段怎么对应。",
        "- Python 生成器只做通用加载，不写具体业务关系分支。",
        "- MySQL 视图负责复杂匹配，Neo4j 存本体图、映射图和实例图。",
        "- MinIO 负责大对象文件，Neo4j 实例图只保存对象指针；对象语义由 `object_semantic_bindings.semantic_class` 和本体关系决定，不由 bucket 决定。",
        "- 128 块壁板是同一模板机制的规模扩展，本 demo 用 1 块壁板、1 个孔组、3 个孔保持可读。",
    ]
    (OUT / "sync_benchmark_report.md").write_text("\n".join(report), encoding="utf-8")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    ontology_counts = init_dmo_v1()
    setup_mysql_schema()
    reset_demo_data()
    seed_template_mysql()
    clear_seed_outbox_events()
    create_kg_mapping_views()
    template_counts = import_template_graph_to_neo4j()
    synced = run_crud_demo_and_benchmark()
    cleanup_instance_redundant_properties()
    write_demo_queries()
    write_reports(synced, template_counts)
    print(
        json.dumps(
            {"output": str(OUT), "ontology": ontology_counts, "synced_events": len(synced), "template": template_counts},
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

