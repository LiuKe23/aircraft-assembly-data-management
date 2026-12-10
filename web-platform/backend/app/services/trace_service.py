from __future__ import annotations

from app.services.legacy.data_access import minio_client, mysql_rows, run_cypher, safe_call
from app.services.ontology_version_service import resolve_version


def _property_rows(rows: list[dict], key: str = "properties") -> list[dict]:
    result: list[dict] = []
    for row in rows:
        value = row.get(key)
        if isinstance(value, dict):
            result.append(dict(value))
    return result


def _unique_rows(rows: list[dict], *keys: str) -> list[dict]:
    result: list[dict] = []
    seen: set[tuple] = set()
    for row in rows:
        identity = tuple(row.get(key) for key in keys)
        if not any(value is not None for value in identity):
            continue
        if identity in seen:
            continue
        seen.add(identity)
        result.append(row)
    return result


def task_options() -> list[dict]:
    version_id = resolve_version()
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (t:Task {ontology_version_id:$version_id})
            RETURN t.node_id AS task_id, t.label AS label, t.progress AS progress, t.status AS status
            ORDER BY t.node_id
            """,
            version_id=version_id,
        ),
        lambda exc: [{"task_id": "TASK-SRC-003", "label": "任务来源003", "progress": 0, "status": "PLANNED"}],
    )


def task_trace(task_id: str) -> dict:
    version_id = resolve_version()
    context_rows = safe_call(
        lambda: run_cypher(
            """
            MATCH (task:Task {node_id:$task_id, ontology_version_id:$version_id})
            OPTIONAL MATCH (task)-[:operatesOn {ontology_version_id:$version_id}]->(product:Product {ontology_version_id:$version_id})
            OPTIONAL MATCH (domain:TaskDomain {ontology_version_id:$version_id})-[:belongsTo {ontology_version_id:$version_id}]->(task)
            OPTIONAL MATCH (domain)-[:allocatedTo {ontology_version_id:$version_id}]->(eq:Equipment {ontology_version_id:$version_id})
            OPTIONAL MATCH (domain)-[:requiresProcess {ontology_version_id:$version_id}]->(proc:Process {ontology_version_id:$version_id})
            OPTIONAL MATCH (domain)-[:hasAttachment {ontology_version_id:$version_id}]->(doc:Attachment:ProcessDocument {ontology_version_id:$version_id})
            OPTIONAL MATCH (product)-[:hasAttachment {ontology_version_id:$version_id}]->(model:Attachment:DigitalModel {ontology_version_id:$version_id})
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
            version_id=version_id,
        ),
        lambda exc: [],
    )
    holes = safe_call(
        lambda: run_cypher(
            """
            MATCH (:Task {node_id:$task_id, ontology_version_id:$version_id})<-[:belongsTo {ontology_version_id:$version_id}]-(domain:TaskDomain {ontology_version_id:$version_id})-[:contains {ontology_version_id:$version_id}]->(hole:HoleFeature {ontology_version_id:$version_id})
            OPTIONAL MATCH (hole)-[:hasAttachment {ontology_version_id:$version_id}]->(img:Image {ontology_version_id:$version_id})
            RETURN hole.node_id AS hole_id, hole.label AS label, hole.diameter_mm AS diameter_mm,
                   hole.x AS x, hole.y AS y, hole.z AS z,
                   img.node_id AS image_id, img.bucket AS image_bucket, img.object_key AS image_object_key
            ORDER BY hole.node_id
            """,
            task_id=task_id,
            version_id=version_id,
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


def product_options(version_id: str | None = None) -> dict:
    resolved_version = resolve_version(version_id)
    rows = run_cypher(
        """
        MATCH (p:Product {ontology_version_id:$version_id})
        OPTIONAL MATCH (t:Task {ontology_version_id:$version_id})-[:operatesOn {ontology_version_id:$version_id}]->(p)
        OPTIONAL MATCH (d:TaskDomain {ontology_version_id:$version_id})-[:belongsTo {ontology_version_id:$version_id}]->(t)
        RETURN p.node_id AS product_id, coalesce(p.label, p.node_id) AS label,
               count(DISTINCT t) AS task_count, count(DISTINCT d) AS domain_count
        ORDER BY product_id
        """,
        version_id=resolved_version,
    )
    return {"version_id": resolved_version, "items": rows}


def product_trace(product_id: str, version_id: str | None = None) -> dict:
    resolved_version = resolve_version(version_id)
    product_rows = run_cypher(
        """
        MATCH (p:Product {node_id:$product_id, ontology_version_id:$version_id})
        RETURN properties(p) AS properties
        """,
        product_id=product_id,
        version_id=resolved_version,
    )
    if not product_rows:
        raise LookupError(f"产品 {product_id} 不存在于本体版本 {resolved_version}。")

    tasks = _property_rows(
        run_cypher(
            """
            MATCH (t:Task {ontology_version_id:$version_id})-[:operatesOn {ontology_version_id:$version_id}]->
                  (p:Product {node_id:$product_id, ontology_version_id:$version_id})
            RETURN properties(t) AS properties
            ORDER BY t.node_id
            """,
            product_id=product_id,
            version_id=resolved_version,
        )
    )
    domain_rows = run_cypher(
        """
        MATCH (d:TaskDomain {ontology_version_id:$version_id})-[:belongsTo {ontology_version_id:$version_id}]->
              (t:Task {ontology_version_id:$version_id})-[:operatesOn {ontology_version_id:$version_id}]->
              (p:Product {node_id:$product_id, ontology_version_id:$version_id})
        OPTIONAL MATCH (d)-[:allocatedTo {ontology_version_id:$version_id}]->(e:Equipment {ontology_version_id:$version_id})
        OPTIONAL MATCH (d)-[:requiresProcess {ontology_version_id:$version_id}]->(proc:Process {ontology_version_id:$version_id})
        RETURN properties(d) AS domain_properties,
               collect(DISTINCT properties(e)) AS equipment_properties,
               collect(DISTINCT properties(proc)) AS process_properties
        """,
        product_id=product_id,
        version_id=resolved_version,
    )
    domains: list[dict] = []
    equipment: list[dict] = []
    processes: list[dict] = []
    for row in domain_rows:
        if isinstance(row.get("domain_properties"), dict):
            domains.append(row["domain_properties"])
        equipment.extend(item for item in row.get("equipment_properties", []) if isinstance(item, dict) and item)
        processes.extend(item for item in row.get("process_properties", []) if isinstance(item, dict) and item)

    hole_rows = run_cypher(
        """
        MATCH (d:TaskDomain {ontology_version_id:$version_id})-[:contains {ontology_version_id:$version_id}]->
              (h:HoleFeature {ontology_version_id:$version_id})
        WHERE EXISTS {
          MATCH (d)-[:belongsTo {ontology_version_id:$version_id}]->
                (:Task {ontology_version_id:$version_id})-[:operatesOn {ontology_version_id:$version_id}]->
                (:Product {node_id:$product_id, ontology_version_id:$version_id})
        }
        OPTIONAL MATCH (h)-[:hasAttachment {ontology_version_id:$version_id}]->(img:Image {ontology_version_id:$version_id})
        RETURN properties(h) AS properties, collect(properties(img)) AS image_properties
        """,
        product_id=product_id,
        version_id=resolved_version,
    )
    holes: list[dict] = []
    attachments: list[dict] = []
    for row in hole_rows:
        hole = row.get("properties")
        if isinstance(hole, dict):
            holes.append(dict(hole))
        attachments.extend(item for item in row.get("image_properties", []) if isinstance(item, dict) and item)

    attachment_queries = [
        """
        MATCH (p:Product {node_id:$product_id, ontology_version_id:$version_id})-
              [:hasAttachment {ontology_version_id:$version_id}]->(a:Attachment {ontology_version_id:$version_id})
        RETURN properties(a) AS properties
        """,
        """
        MATCH (d:TaskDomain {ontology_version_id:$version_id})-
              [:hasAttachment {ontology_version_id:$version_id}]->(a:Attachment {ontology_version_id:$version_id})
        WHERE EXISTS {
          MATCH (d)-[:belongsTo {ontology_version_id:$version_id}]->
                (:Task {ontology_version_id:$version_id})-[:operatesOn {ontology_version_id:$version_id}]->
                (:Product {node_id:$product_id, ontology_version_id:$version_id})
        }
        RETURN properties(a) AS properties
        """,
    ]
    for query in attachment_queries:
        attachments.extend(_property_rows(run_cypher(query, product_id=product_id, version_id=resolved_version)))

    mysql_process_parameters = mysql_rows(
        """
        SELECT pp.*
        FROM process_parameters pp
        JOIN task_domain td ON td.domain_id=pp.domain_id
        WHERE td.product_id=%s
        ORDER BY pp.created_at DESC, pp.param_id
        """,
        (product_id,),
    )
    mysql_layer_parameters = mysql_rows(
        """
        SELECT lp.*
        FROM process_layer_parameters lp
        JOIN process_parameters pp ON pp.param_id=lp.param_id
        JOIN task_domain td ON td.domain_id=pp.domain_id
        WHERE td.product_id=%s
        ORDER BY lp.param_id, lp.layer_no
        """,
        (product_id,),
    )
    latest_samples = mysql_rows(
        """
        SELECT sample.*
        FROM (
          SELECT s.*, ROW_NUMBER() OVER (
            PARTITION BY s.domain_id ORDER BY s.sample_time DESC, s.sample_id DESC
          ) AS rn
          FROM equipment_process_samples s
          JOIN task_domain td ON td.domain_id=s.domain_id
          WHERE td.product_id=%s
        ) sample
        WHERE sample.rn=1
        ORDER BY sample.domain_id
        """,
        (product_id,),
    )

    return {
        "version_id": resolved_version,
        "product": _property_rows(product_rows)[0],
        "tasks": _unique_rows(tasks, "node_id"),
        "domains": _unique_rows(domains, "node_id"),
        "holes": _unique_rows(holes, "node_id"),
        "equipment": _unique_rows(equipment, "node_id"),
        "processes": _unique_rows(processes, "node_id"),
        "process_parameters": mysql_process_parameters,
        "layer_parameters": mysql_layer_parameters,
        "attachments": _unique_rows(attachments, "node_id"),
        "latest_samples": latest_samples,
    }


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
