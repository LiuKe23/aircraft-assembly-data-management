from __future__ import annotations

import base64
import json
import urllib.request


NEO4J_URL = "http://localhost:7474/db/data/transaction/commit"
AUTH = ("neo4j", "123456")


def run(statements: list[dict]) -> dict:
    data = json.dumps({"statements": statements}, ensure_ascii=False).encode("utf-8")
    token = base64.b64encode(f"{AUTH[0]}:{AUTH[1]}".encode()).decode()
    req = urllib.request.Request(
        NEO4J_URL,
        data=data,
        headers={"Content-Type": "application/json; charset=utf-8", "Authorization": f"Basic {token}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        result = json.loads(resp.read().decode("utf-8"))
    if result.get("errors"):
        raise RuntimeError(result["errors"])
    return result


def main() -> None:
    statements = [
        {
            "statement": """
            MERGE (top:DemoEntity {node_id:'Equipment'})
            SET top.node_type='Concept', top.label='设备', top.source='本体顶层概念'
            MERGE (cls:DemoEntity {node_id:'MODEL-XX-DRILL-A'})
            SET cls.node_type='EquipmentClass', cls.label='XX型制孔机器人', cls.source='new_drill_robot_extension.sql'
            MERGE (dm:DemoEntity {node_id:'DM-XX-DRILL-A'})
            SET dm.node_type='DigitalModel', dm.label='XX-DrillRobot-A.CATPart', dm.source='MinIO://digital-models/XX-DrillRobot-A.CATPart'
            MERGE (inst:DemoEntity {node_id:'E-DRILL-02'})
            SET inst.node_type='EquipmentInstance', inst.label='XX-DrillRobot-A-001', inst.source='equipment'
            MERGE (cap:DemoEntity {node_id:'CAP-DRILL-02'})
            SET cap.node_type='Capability', cap.label='制孔能力: diameter<=12mm, rpm<=12000, feed<=18000', cap.source='equipment_capability'
            MERGE (stat:DemoEntity {node_id:'STAT-DRILL-02'})
            SET stat.node_type='RealtimeStatus', stat.label='Idle / health=96', stat.source='equipment_realtime_status'
            MERGE (proc:DemoEntity {node_id:'PROC-DRILL'})
            SET proc.node_type=coalesce(proc.node_type,'Process'), proc.label=coalesce(proc.label,'DrillingStep')
            MERGE (top)-[:hasSubtype {relation:'hasSubtype', source:'ontology extension'}]->(cls)
            MERGE (cls)-[:hasModel {relation:'hasModel', source:'equipment_models'}]->(dm)
            MERGE (cls)-[:hasIndividual {relation:'hasIndividual', source:'equipment'}]->(inst)
            MERGE (inst)-[:hasCapability {relation:'hasCapability', source:'equipment_capability'}]->(cap)
            MERGE (inst)-[:hasStatus {relation:'hasStatus', source:'equipment_realtime_status'}]->(stat)
            MERGE (proc)-[:requiresResource {relation:'requiresResource', source:'task allocation'}]->(cap)
            """
        },
        {
            "statement": """
            MATCH (top:DemoEntity {node_id:'Equipment'})-[:hasSubtype]->(cls)-[:hasIndividual]->(inst)-[:hasCapability]->(cap)
            MATCH (cls)-[:hasModel]->(dm)
            OPTIONAL MATCH (inst)-[:hasStatus]->(stat)
            RETURN top.label AS top_concept, cls.label AS equipment_class, dm.source AS digital_model,
                   inst.node_id AS equipment_id, inst.label AS equipment_instance,
                   cap.label AS capability, stat.label AS realtime_status
            """
        },
        {
            "statement": """
            MATCH (proc:DemoEntity {node_id:'PROC-DRILL'})-[:requiresResource]->(cap:DemoEntity)
            MATCH (inst:DemoEntity)-[:hasCapability]->(cap)
            OPTIONAL MATCH (inst)-[:hasStatus]->(stat)
            RETURN proc.node_id AS required_process, inst.node_id AS candidate_equipment,
                   inst.label AS equipment_name, cap.label AS capability, stat.label AS realtime_status
            """
        },
    ]
    print(json.dumps(run(statements), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
