from __future__ import annotations

import re

from app.core.config import settings
from app.services.legacy.data_access import neo4j_session, run_cypher, safe_call


def safe_name(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", value or ""))


def next_relation_rule_id(version_id: str) -> str:
    rows = run_cypher(
        """
        MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
        RETURN r.rule_id AS rule_id
        """,
        version_id=version_id,
    )
    max_no = 0
    for row in rows:
        rule_id = str(row.get("rule_id") or "")
        match = re.fullmatch(r"RULE-(\d+)", rule_id) or re.fullmatch(r"(\d+)", rule_id)
        if match:
            max_no = max(max_no, int(match.group(1)))
    return f"RULE-{max_no + 1:03d}"


def versions() -> list[dict]:
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (v:OntologyVersion)
            RETURN v.version_id AS version_id, v.status AS status, v.description AS description
            ORDER BY v.created_at DESC, v.version_id
            """
        ),
        lambda exc: [{"version_id": settings.ontology_version_id, "status": "ERROR", "description": f"接口接入失败：{exc}"}],
    )


def classes(version_id: str) -> list[dict]:
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
            WHERE coalesce(c.deleted,false)=false
            RETURN c.name AS name, c.label AS label, c.comment AS comment, coalesce(c.active,true) AS active
            ORDER BY c.active DESC, c.name
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )


def relations(version_id: str) -> list[dict]:
    return safe_call(
        lambda: run_cypher(
            """
            MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
            WHERE coalesce(r.deleted,false)=false
            OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
            OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
            RETURN r.rule_id AS rule_id, r.name AS name, r.label AS label,
                   d.name AS domain, g.name AS range, r.comment AS comment, coalesce(r.active,true) AS active
            ORDER BY r.active DESC, r.rule_id
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )


def validation(version_id: str) -> dict:
    rows = safe_call(
        lambda: run_cypher(
            """
            MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_CLASS]->(c:OntologyClass)
            WHERE coalesce(c.active,true)=true AND coalesce(c.deleted,false)=false
            OPTIONAL MATCH (c)-[:HAS_CLASS_MAPPING]->(m:ClassMapping {active:true})
            WITH collect(CASE WHEN m IS NULL THEN c.name END) AS missing_class_mappings
            MATCH (:OntologyVersion {version_id:$version_id})-[:HAS_RELATION]->(r:OntologyRelation)
            WHERE coalesce(r.active,true)=true AND coalesce(r.deleted,false)=false
            OPTIONAL MATCH (r)-[:DOMAIN]->(d:OntologyClass)
            OPTIONAL MATCH (r)-[:RANGE]->(g:OntologyClass)
            OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(rm:RelationMapping {active:true})
            RETURN missing_class_mappings,
                   collect(CASE WHEN rm IS NULL THEN r.rule_id END) AS missing_relation_mappings,
                   collect(CASE WHEN d IS NULL OR g IS NULL THEN r.rule_id END) AS missing_domain_range
            """,
            version_id=version_id,
        ),
        lambda exc: [],
    )
    return rows[0] if rows else {"missing_class_mappings": [], "missing_relation_mappings": [], "missing_domain_range": []}


def publish_version(source_version: str, new_version: str, description: str) -> dict:
    try:
        new_version = new_version.strip()
        if not new_version:
            return {"ok": False, "message": "新版本号不能为空。"}
        source = run_cypher(
            "MATCH (v:OntologyVersion {version_id:$source_version}) RETURN v.version_id AS version_id",
            source_version=source_version,
        )
        if not source:
            return {"ok": False, "message": f"来源版本 {source_version} 不存在。"}
        existing = run_cypher(
            "MATCH (v:OntologyVersion {version_id:$new_version}) RETURN v",
            new_version=new_version,
        )
        if existing:
            return {"ok": False, "message": f"版本 {new_version} 已存在。"}

        params = {
            "source_version": source_version,
            "new_version": new_version,
            "description": description,
        }
        with neo4j_session() as session:
            tx = session.begin_transaction()
            try:
                tx.run(
                    """
                    CREATE (:OntologyVersion {
                      version_id:$new_version,
                      status:'REVISING',
                      description:$description,
                      created_at:datetime(),
                      updated_at:datetime()
                    })
                    """,
                    **params,
                ).consume()
                tx.run(
                    """
                    MATCH (src:OntologyVersion {version_id:$source_version})
                    MATCH (src)-[:HAS_CLASS]->(c:OntologyClass)
                    MATCH (dst:OntologyVersion {version_id:$new_version})
                    CREATE (nc:OntologyClass {
                        version_id:$new_version,
                        name:c.name
                    })
                    SET nc.uri=c.uri,
                        nc.label=c.label,
                        nc.comment=c.comment,
                        nc.active=coalesce(c.active,true),
                        nc.deleted=coalesce(c.deleted,false),
                        nc.created_at=datetime(),
                        nc.updated_at=datetime()
                    CREATE (dst)-[:HAS_CLASS]->(nc)
                    """,
                    **params,
                ).consume()
                tx.run(
                    """
                    MATCH (src:OntologyVersion {version_id:$source_version})
                    MATCH (src)-[:HAS_CLASS]->(c:OntologyClass)-[:HAS_CLASS_MAPPING]->(cm:ClassMapping)
                    MATCH (dst:OntologyVersion {version_id:$new_version})-[:HAS_CLASS]->(nc:OntologyClass {name:c.name})
                    CREATE (ncm:ClassMapping {
                        version_id:$new_version,
                        class_name:coalesce(cm.class_name,c.name)
                    })
                    SET ncm.source_type=cm.source_type,
                        ncm.source_table=cm.source_table,
                        ncm.source_alias=cm.source_alias,
                        ncm.id_field=cm.id_field,
                        ncm.label_field=cm.label_field,
                        ncm.join_clause=cm.join_clause,
                        ncm.where_clause=cm.where_clause,
                        ncm.property_fields_json=cm.property_fields_json,
                        ncm.event_entity_types=cm.event_entity_types,
                        ncm.event_filter_field=cm.event_filter_field,
                        ncm.active=coalesce(cm.active,true),
                        ncm.deleted=coalesce(cm.deleted,false),
                        ncm.created_at=datetime(),
                        ncm.updated_at=datetime()
                    CREATE (nc)-[:HAS_CLASS_MAPPING]->(ncm)
                    """,
                    **params,
                ).consume()
                tx.run(
                    """
                    MATCH (src:OntologyVersion {version_id:$source_version})
                    MATCH (src)-[:HAS_RELATION]->(r:OntologyRelation)
                    MATCH (dst:OntologyVersion {version_id:$new_version})
                    CREATE (nr:OntologyRelation {
                        version_id:$new_version,
                        rule_id:r.rule_id
                    })
                    SET nr.uri=r.uri,
                        nr.name=r.name,
                        nr.label=r.label,
                        nr.comment=r.comment,
                        nr.active=coalesce(r.active,true),
                        nr.deleted=coalesce(r.deleted,false),
                        nr.created_at=datetime(),
                        nr.updated_at=datetime()
                    CREATE (dst)-[:HAS_RELATION]->(nr)
                    """,
                    **params,
                ).consume()
                tx.run(
                    """
                    MATCH (src:OntologyVersion {version_id:$source_version})
                    MATCH (src)-[:HAS_RELATION]->(r:OntologyRelation)-[:DOMAIN]->(d:OntologyClass)
                    MATCH (dst:OntologyVersion {version_id:$new_version})-[:HAS_RELATION]->(nr:OntologyRelation {rule_id:r.rule_id})
                    MATCH (dst)-[:HAS_CLASS]->(nd:OntologyClass {name:d.name})
                    MERGE (nr)-[:DOMAIN]->(nd)
                    """,
                    **params,
                ).consume()
                tx.run(
                    """
                    MATCH (src:OntologyVersion {version_id:$source_version})
                    MATCH (src)-[:HAS_RELATION]->(r:OntologyRelation)-[:RANGE]->(g:OntologyClass)
                    MATCH (dst:OntologyVersion {version_id:$new_version})-[:HAS_RELATION]->(nr:OntologyRelation {rule_id:r.rule_id})
                    MATCH (dst)-[:HAS_CLASS]->(ng:OntologyClass {name:g.name})
                    MERGE (nr)-[:RANGE]->(ng)
                    """,
                    **params,
                ).consume()
                tx.run(
                    """
                    MATCH (src:OntologyVersion {version_id:$source_version})
                    MATCH (src)-[:HAS_RELATION]->(r:OntologyRelation)-[:HAS_RELATION_MAPPING]->(rm:RelationMapping)
                    MATCH (dst:OntologyVersion {version_id:$new_version})-[:HAS_RELATION]->(nr:OntologyRelation {rule_id:r.rule_id})
                    CREATE (nrm:RelationMapping {
                        version_id:$new_version,
                        relation_rule_id:coalesce(rm.relation_rule_id,r.rule_id)
                    })
                    SET nrm.source_type=rm.source_type,
                        nrm.source_table=rm.source_table,
                        nrm.source_alias=rm.source_alias,
                        nrm.join_clause=rm.join_clause,
                        nrm.where_clause=rm.where_clause,
                        nrm.from_field=rm.from_field,
                        nrm.to_field=rm.to_field,
                        nrm.property_fields_json=rm.property_fields_json,
                        nrm.event_entity_types=rm.event_entity_types,
                        nrm.event_filter_field=rm.event_filter_field,
                        nrm.active=coalesce(rm.active,true),
                        nrm.deleted=coalesce(rm.deleted,false),
                        nrm.created_at=datetime(),
                        nrm.updated_at=datetime()
                    CREATE (nr)-[:HAS_RELATION_MAPPING]->(nrm)
                    """,
                    **params,
                ).consume()
                tx.commit()
            except Exception:
                tx.rollback()
                raise
        return {"ok": True, "message": f"已进入版本修订：{new_version}", "version_id": new_version}
    except Exception as exc:
        return {"ok": False, "message": f"发布失败：{exc}"}


def activate_version(version_id: str, confirm: bool = False) -> dict:
    if confirm is not True:
        return {"ok": False, "executed": False, "message": "启用本体版本需要显式确认。"}
    rows = run_cypher(
        "MATCH (v:OntologyVersion {version_id:$version_id}) RETURN v.version_id AS version_id, v.status AS status",
        version_id=version_id,
    )
    if not rows:
        return {"ok": False, "message": f"未找到版本 {version_id}。"}
    if rows[0].get("status") == "REVISING":
        return {"ok": False, "message": f"版本 {version_id} 仍在修订中，请先完成修订。"}
    from app.services.projection_service import activation_readiness

    readiness = activation_readiness(version_id)
    if not readiness["ok"]:
        return {
            "ok": False,
            "executed": False,
            "message": f"版本 {version_id} 尚未达到启用条件。",
            "readiness": readiness,
        }
    with neo4j_session() as session:
        tx = session.begin_transaction()
        try:
            tx.run(
                """
                MATCH (v:OntologyVersion)
                SET v.status = CASE WHEN v.version_id=$version_id THEN 'ACTIVE' ELSE 'INACTIVE' END,
                    v.updated_at = datetime()
                """,
                version_id=version_id,
            ).consume()
            tx.commit()
        except Exception:
            tx.rollback()
            raise
    return {
        "ok": True,
        "executed": True,
        "message": f"已启用版本 {version_id}。",
        "version_id": version_id,
        "readiness": readiness,
    }


def complete_revision(version_id: str) -> dict:
    from app.services.projection_service import mapping_preflight

    preflight = mapping_preflight(version_id)
    if not preflight.get("ok"):
        return {
            "ok": False,
            "message": f"版本 {version_id} 的映射预检未通过，不能完成修订。",
            "preflight": preflight,
        }
    rows = run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        WHERE v.status='REVISING'
        SET v.status='INACTIVE', v.updated_at=datetime()
        RETURN v.version_id AS version_id
        """,
        version_id=version_id,
    )
    if not rows:
        return {"ok": False, "message": f"未找到修订中的版本 {version_id}。"}
    return {
        "ok": True,
        "message": f"已完成修订：{version_id}",
        "version_id": version_id,
        "preflight": preflight,
    }


def discard_revision(version_id: str) -> dict:
    rows = run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        WHERE v.status='REVISING'
        WITH v
        OPTIONAL MATCH (v)-[:HAS_CLASS|HAS_RELATION]->(x)
        WITH v, collect(x) AS xs
        UNWIND (xs + [v]) AS n
        OPTIONAL MATCH (n)-[:HAS_CLASS_MAPPING|HAS_RELATION_MAPPING]->(m)
        WITH collect(n) + collect(m) AS nodes
        UNWIND nodes AS node
        WITH DISTINCT node WHERE node IS NOT NULL
        DETACH DELETE node
        RETURN count(node) AS deleted
        """,
        version_id=version_id,
    )
    deleted = rows[0]["deleted"] if rows else 0
    if not deleted:
        return {"ok": False, "message": f"未找到可放弃的修订版本 {version_id}。"}
    return {"ok": True, "message": f"已放弃修订：{version_id}"}


def add_class(version_id: str, name: str, label: str, comment: str) -> dict:
    if not safe_name(name):
        return {"ok": False, "message": "类名只能使用英文、数字、下划线，并以字母开头。"}
    existing = run_cypher(
        "MATCH (c:OntologyClass {version_id:$version_id, name:$name}) WHERE coalesce(c.deleted,false)=false RETURN c",
        version_id=version_id,
        name=name,
    )
    if existing:
        return {"ok": False, "message": f"类 {name} 已存在。"}
    run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        CREATE (c:OntologyClass {
          version_id:$version_id, name:$name, uri:$uri, label:$label, comment:$comment,
          active:true, deleted:false, created_at:datetime(), updated_at:datetime()
        })
        CREATE (v)-[:HAS_CLASS]->(c)
        """,
        version_id=version_id,
        name=name,
        uri=f"http://example.org/data-management-demo#{name}",
        label=label,
        comment=comment,
    )
    return {"ok": True, "message": "已新增本体类。"}


def update_class(version_id: str, name: str, label: str, comment: str, active: bool | None = None) -> dict:
    if not safe_name(name):
        return {"ok": False, "message": "类名只能使用英文、数字、下划线，并以字母开头。"}
    rows = run_cypher(
        """
        MATCH (c:OntologyClass {version_id:$version_id, name:$name})
        WHERE coalesce(c.deleted,false)=false
        SET c.label=$label,
            c.comment=$comment,
            c.active=coalesce($active,c.active),
            c.updated_at=datetime()
        RETURN c.name AS name
        """,
        version_id=version_id,
        name=name,
        label=label,
        comment=comment,
        active=active,
    )
    if not rows:
        return {"ok": False, "message": f"未找到本体类 {name}。"}
    return {"ok": True, "message": f"已更新本体类 {name}。"}


def add_relation(version_id: str, rule_id: str, name: str, label: str, domain: str, range_: str, comment: str) -> dict:
    if not safe_name(name):
        return {"ok": False, "message": "关系名只能使用英文、数字、下划线，并以字母开头。"}
    rule_id = rule_id or next_relation_rule_id(version_id)
    existing = run_cypher(
        """
        MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
        WHERE coalesce(r.deleted,false)=false
        RETURN r
        """,
        version_id=version_id,
        rule_id=rule_id,
    )
    if existing:
        return {"ok": False, "message": f"规则 {rule_id} 已存在。"}
    run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        MATCH (d:OntologyClass {version_id:$version_id, name:$domain})
        MATCH (g:OntologyClass {version_id:$version_id, name:$range})
        CREATE (r:OntologyRelation {
          version_id:$version_id, rule_id:$rule_id, uri:$uri, name:$name, label:$label,
          comment:$comment, active:true, deleted:false, created_at:datetime(), updated_at:datetime()
        })
        CREATE (v)-[:HAS_RELATION]->(r)
        CREATE (r)-[:DOMAIN]->(d)
        CREATE (r)-[:RANGE]->(g)
        """,
        version_id=version_id,
        rule_id=rule_id,
        uri=f"http://example.org/data-management-demo#{name}",
        name=name,
        label=label,
        domain=domain,
        range=range_,
        comment=comment,
    )
    return {"ok": True, "message": "已新增本体关系。"}


def update_relation(
    version_id: str,
    rule_id: str,
    name: str,
    label: str,
    domain: str,
    range_: str,
    comment: str,
    active: bool | None = None,
) -> dict:
    if not safe_name(name):
        return {"ok": False, "message": "关系名只能使用英文、数字、下划线，并以字母开头。"}
    rows = run_cypher(
        """
        MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
        WHERE coalesce(r.deleted,false)=false
        MATCH (d:OntologyClass {version_id:$version_id, name:$domain})
        MATCH (g:OntologyClass {version_id:$version_id, name:$range})
        OPTIONAL MATCH (r)-[oldDomain:DOMAIN]->()
        OPTIONAL MATCH (r)-[oldRange:RANGE]->()
        DELETE oldDomain, oldRange
        SET r.name=$name,
            r.label=$label,
            r.comment=$comment,
            r.active=coalesce($active,r.active),
            r.updated_at=datetime()
        MERGE (r)-[:DOMAIN]->(d)
        MERGE (r)-[:RANGE]->(g)
        RETURN r.rule_id AS rule_id
        """,
        version_id=version_id,
        rule_id=rule_id,
        name=name,
        label=label,
        domain=domain,
        range=range_,
        comment=comment,
        active=active,
    )
    if not rows:
        return {"ok": False, "message": f"未找到本体关系 {rule_id}，或 Domain/Range 不存在。"}
    return {"ok": True, "message": f"已更新本体关系 {rule_id}。"}


def set_class_active(version_id: str, name: str, active: bool) -> dict:
    run_cypher(
        "MATCH (c:OntologyClass {version_id:$version_id, name:$name}) SET c.active=$active, c.updated_at=datetime()",
        version_id=version_id,
        name=name,
        active=active,
    )
    return {"ok": True, "message": "已更新本体类 active 状态。"}


def set_relation_active(version_id: str, rule_id: str, active: bool) -> dict:
    run_cypher(
        "MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id}) SET r.active=$active, r.updated_at=datetime()",
        version_id=version_id,
        rule_id=rule_id,
        active=active,
    )
    return {"ok": True, "message": "已更新本体关系 active 状态。"}


def soft_delete_class(version_id: str, name: str) -> dict:
    run_cypher(
        """
        MATCH (c:OntologyClass {version_id:$version_id, name:$name})
        SET c.active=false, c.deleted=true, c.deleted_at=datetime(), c.updated_at=datetime()
        """,
        version_id=version_id,
        name=name,
    )
    return {"ok": True, "message": f"已删除本体类 {name}。"}


def soft_delete_relation(version_id: str, rule_id: str) -> dict:
    run_cypher(
        """
        MATCH (r:OntologyRelation {version_id:$version_id, rule_id:$rule_id})
        OPTIONAL MATCH (r)-[:HAS_RELATION_MAPPING]->(m:RelationMapping)
        DETACH DELETE m, r
        """,
        version_id=version_id,
        rule_id=rule_id,
    )
    return {"ok": True, "message": f"已物理删除本体关系 {rule_id}。"}
