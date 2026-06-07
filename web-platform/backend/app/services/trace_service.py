from __future__ import annotations

from app.services.legacy.data_access import minio_client, mysql_rows, run_cypher, safe_call


def task_options() -> list[dict]:
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (t:Task)
            WHERE coalesce(t.ontology_version_id,'DMO-V1')='DMO-V1'
            RETURN t.node_id AS task_id, t.label AS label, t.progress AS progress, t.status AS status
            ORDER BY t.node_id
            """
        ),
        lambda exc: [{"task_id": "TASK-SRC-003", "label": "任务来源003", "progress": 0, "status": "PLANNED"}],
    )


def task_trace(task_id: str) -> dict:
    context_rows = safe_call(
        lambda: run_cypher(
            """
            MATCH (task:Task {node_id:$task_id})
            OPTIONAL MATCH (task)-[:operatesOn]->(product:Product)
            OPTIONAL MATCH (domain:TaskDomain)-[:belongsTo]->(task)
            OPTIONAL MATCH (domain)-[:allocatedTo]->(eq:Equipment)
            OPTIONAL MATCH (domain)-[:requiresProcess]->(proc:Process)
            OPTIONAL MATCH (domain)-[:hasAttachment]->(doc:Attachment:ProcessDocument)
            OPTIONAL MATCH (product)-[:hasAttachment]->(model:Attachment:DigitalModel)
            RETURN task.node_id AS task_id, task.label AS task_label, task.progress AS progress,
                   task.status AS task_status, task.updated_at AS task_updated_at,
                   product.node_id AS product_id, product.label AS product_label,
                   domain.node_id AS task_domain_id, domain.label AS task_domain_label,
                   domain.domain_code AS task_domain_code,
                   domain.hole_count AS hole_count,
                   eq.node_id AS equipment_id, eq.label AS equipment_label, eq.status AS equipment_status,
                   proc.node_id AS process_id, proc.label AS process_label,
                   doc.node_id AS doc_id, doc.label AS doc_label, doc.bucket AS doc_bucket,
                   doc.object_key AS doc_object_key, doc.content_type AS doc_content_type,
                   doc.size_bytes AS doc_size_bytes,
                   model.node_id AS model_id, model.label AS model_label, model.bucket AS model_bucket,
                   model.object_key AS model_object_key, model.content_type AS model_content_type,
                   model.size_bytes AS model_size_bytes
            """,
            task_id=task_id,
        ),
        lambda exc: [],
    )
    holes = safe_call(
        lambda: run_cypher(
            """
            MATCH (:Task {node_id:$task_id})<-[:belongsTo]-(domain:TaskDomain)-[:contains]->(hole:HoleFeature)
            OPTIONAL MATCH (hole)-[:hasAttachment]->(img:Image)
            RETURN hole.node_id AS hole_id, hole.label AS label, hole.diameter_mm AS diameter_mm,
                   hole.x AS x, hole.y AS y, hole.z AS z,
                   img.node_id AS image_id, img.bucket AS image_bucket, img.object_key AS image_object_key
            ORDER BY hole.node_id
            """,
            task_id=task_id,
        ),
        lambda exc: [],
    )
    context = context_rows[0] if context_rows else {
        "task_id": task_id,
        "task_label": "任务",
        "progress": 0,
        "task_status": "PLANNED",
        "equipment_status": "-",
        "task_domain_id": None,
        "product_id": None,
    }
    return {"context": context, "holes": holes}


def image_object_bytes(object_id: str) -> tuple[bytes, str, str]:
    rows = mysql_rows(
        """
        SELECT object_id, bucket, object_key, content_type
        FROM minio_objects
        WHERE object_id=%s
        LIMIT 1
        """,
        (object_id,),
    )
    if not rows:
        raise RuntimeError(f"未找到图片对象：{object_id}")
    row = rows[0]
    client = minio_client()
    response = client.get_object(row["bucket"], row["object_key"])
    try:
        data = response.read()
    finally:
        response.close()
        response.release_conn()
    return data, row.get("content_type") or "application/octet-stream", row["object_key"]
