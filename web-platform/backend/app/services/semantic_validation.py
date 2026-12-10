from __future__ import annotations

from collections import defaultdict
import json
from typing import Any

from pyshacl import validate as shacl_validate
from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, URIRef, XSD
from rdflib.collection import Collection
from rdflib.namespace import OWL

from app.models.semantic import OntologyProposal
from app.services.semantic_document import absolute_iri, digest, dumps, inspect_document, pointer
from app.services.legacy.data_access import run_cypher
from app.vendor.evoontology.reference_validation import validate_records


SH = Namespace("http://www.w3.org/ns/shacl#")


def parent_snapshot(version_id: str) -> dict:
    versions = run_cypher("MATCH (v:OntologyVersion {version_id:$v}) RETURN v.version_id AS id", v=version_id)
    if not versions:
        raise LookupError(f"Ontology parent version not found: {version_id}")
    classes = run_cypher("""MATCH (:OntologyVersion {version_id:$v})-[:HAS_CLASS]->(c)
        RETURN c.name AS name,c.uri AS iri,c.label AS label,c.comment AS comment,
               c.active AS active,c.deleted AS deleted ORDER BY c.name""", v=version_id)
    relations = run_cypher("""MATCH (:OntologyVersion {version_id:$v})-[:HAS_RELATION]->(r)
        OPTIONAL MATCH (r)-[:DOMAIN]->(d) OPTIONAL MATCH (r)-[:RANGE]->(g)
        RETURN r.rule_id AS id,r.name AS name,r.uri AS iri,d.uri AS domain,g.uri AS range,
               r.active AS active,r.deleted AS deleted ORDER BY r.rule_id""", v=version_id)
    mappings = run_cypher("""MATCH (m) WHERE (m:ClassMapping OR m:RelationMapping) AND m.version_id=$v
        RETURN properties(m) AS mapping ORDER BY coalesce(m.class_name,m.relation_rule_id)""", v=version_id)
    for row in mappings:
        for key in ("updated_at", "created_at"):
            row["mapping"].pop(key, None)
    return {"version_id": version_id, "classes": classes, "relations": relations, "mappings": mappings}


def _union(graph: Graph, owner, predicate, values):
    values = sorted(set(values))
    if len(values) == 1:
        graph.add((owner, predicate, URIRef(values[0])))
    elif values:
        node, members = BNode(), BNode()
        graph.add((owner, predicate, node))
        graph.add((node, RDF.type, OWL.Class))
        graph.add((node, OWL.unionOf, members))
        Collection(graph, members, [URIRef(v) for v in values])


def validate_candidate(document: dict, raw: dict, parent: dict) -> dict:
    proposal = OntologyProposal.model_validate(raw).model_dump()
    source = inspect_document(document)
    errors: list[str] = []
    evidence = {}
    duplicates = []
    # Collapse only identical claims (apart from evidence/confidence), never different IRIs.
    for kind, claims in proposal.items():
        unique = {}
        for claim in claims:
            key = dumps({k: v for k, v in claim.items() if k not in {"evidence", "confidence"}})
            if key in unique:
                duplicates.append({"kind": kind, "claim": key})
                unique[key]["evidence"] = sorted(set(unique[key]["evidence"] + claim["evidence"]))
            else:
                unique[key] = claim
        proposal[kind] = list(unique.values())
    if not any(proposal[k] for k in ("classes", "properties", "relations")):
        errors.append("Model produced no evidenced ontology claims")
    names = {c["iri"] for c in parent["classes"] if c.get("iri")}
    names.update(c["iri"] for c in proposal["classes"])
    for kind, claims in proposal.items():
        for claim in claims:
            for key in ("iri", "domain", "range", "child", "parent", "target_class", "path", "datatype"):
                if claim.get(key) is not None and not absolute_iri(claim[key]):
                    errors.append(f"{kind}: invalid {key} IRI")
            for key in ("domain", "range", "child", "parent", "target_class"):
                if claim.get(key) and claim[key] not in names:
                    errors.append(f"{kind}: unresolved class {claim[key]}")
            for ref in claim["evidence"]:
                try:
                    value = pointer(document, ref)
                    evidence[ref] = {"pointer": ref, "value": value, "sha256": digest(value)}
                except (KeyError, ValueError, TypeError, IndexError):
                    errors.append(f"Invalid evidence JSON Pointer: {ref}")
                    continue
                if kind in {"classes", "properties", "relations"}:
                    expected = {k: v for k, v in claim.items() if k in {"iri", "domain", "range", "datatype"}}
                    fact_kind = {"classes": "class", "properties": "property", "relations": "relation"}[kind]
                    if not any(f["kind"] == fact_kind and f["evidence"] == ref and all(f.get(k) == v for k, v in expected.items()) for f in source.facts):
                        errors.append(f"Evidence does not support {kind} claim {claim.get('iri')}: {ref}")
                elif kind == "hierarchies":
                    if (URIRef(claim["child"]), RDFS.subClassOf, URIRef(claim["parent"])) not in source.graph:
                        errors.append("Hierarchy lacks an explicit source subClassOf assertion")
                else:
                    # Cardinality must be an explicit source rule, not inferred from sample frequency.
                    if not isinstance(value, dict) or any(value.get(k) != v for k, v in claim.items() if k not in {"evidence", "confidence"} and v is not None):
                        errors.append("Constraint lacks an explicit matching source rule")
    graph, shapes = Graph(), Graph()
    graph.bind("owl", OWL)
    graph.bind("rdfs", RDFS)
    graph.bind("xsd", XSD)
    shapes.bind("sh", SH)
    for cls in proposal["classes"]:
        graph.add((URIRef(cls["iri"]), RDF.type, OWL.Class))
        graph.add((URIRef(cls["iri"]), RDFS.label, Literal(cls["label"])))
    properties = defaultdict(list)
    for kind in ("properties", "relations"):
        for item in proposal[kind]:
            properties[(kind, item["iri"])].append(item)
            shape, prop = BNode(), BNode()
            shapes.add((shape, RDF.type, SH.NodeShape))
            shapes.add((shape, SH.targetClass, URIRef(item["domain"])))
            shapes.add((shape, SH.property, prop))
            shapes.add((prop, SH.path, URIRef(item["iri"])))
            shapes.add((prop, SH.datatype if kind == "properties" else SH["class"], URIRef(item["datatype"] if kind == "properties" else item["range"])))
    both = {iri for kind, iri in properties if kind == "properties"} & {iri for kind, iri in properties if kind == "relations"}
    if both:
        errors.append(f"IRIs used as both datatype and object properties: {sorted(both)}")
    for (kind, iri), items in properties.items():
        node = URIRef(iri)
        graph.add((node, RDF.type, OWL.DatatypeProperty if kind == "properties" else OWL.ObjectProperty))
        _union(graph, node, RDFS.domain, [i["domain"] for i in items])
        if kind == "properties":
            types = {i["datatype"] for i in items}
            if len(types) != 1:
                errors.append(f"Conflicting datatypes for {iri}")
            for t in types:
                graph.add((node, RDFS.range, URIRef(t)))
        else:
            _union(graph, node, RDFS.range, [i["range"] for i in items])
    for item in proposal["hierarchies"]:
        graph.add((URIRef(item["child"]), RDFS.subClassOf, URIRef(item["parent"])))
    for item in proposal["constraints"]:
        shape, prop = BNode(), BNode()
        shapes.add((shape, RDF.type, SH.NodeShape))
        shapes.add((shape, SH.targetClass, URIRef(item["target_class"])))
        shapes.add((shape, SH.property, prop))
        shapes.add((prop, SH.path, URIRef(item["path"])))
        for key, predicate in (("min_count", SH.minCount), ("max_count", SH.maxCount), ("datatype", SH.datatype)):
            if item.get(key) is not None:
                shapes.add((prop, predicate, URIRef(item[key]) if key == "datatype" else Literal(item[key])))
    conforms, _, report = shacl_validate(source.graph, shacl_graph=shapes, inference="none", advanced=False, meta_shacl=True, do_owl_imports=False)
    if not conforms:
        errors.append("SHACL validation failed")
    diff = {"added": [], "reused": [], "modified": [], "conflicts": [], "possible_duplicates": [], "duplicate_claims": duplicates}
    known = {c["iri"]: c for c in parent["classes"] if c.get("iri")}
    for item in proposal["classes"]:
        existing = known.get(item["iri"])
        diff["reused" if existing else "added"].append({"kind": "class", "iri": item["iri"]})
        if existing and item["label"] != existing.get("label"):
            diff["modified"].append({"iri": item["iri"], "field": "label", "before": existing.get("label"), "after": item["label"]})
        for other in known.values():
            if other["iri"] != item["iri"] and str(other.get("name", "")).casefold() == item["iri"].rsplit("#", 1)[-1].casefold():
                diff["possible_duplicates"].append({"iri": item["iri"], "existing_iri": other["iri"], "automatic_merge": False})
    known_relations = {r["iri"]: r for r in parent["relations"] if r.get("iri")}
    for kind in ("properties", "relations"):
        for item in proposal[kind]:
            existing = known_relations.get(item["iri"]) if kind == "relations" else None
            diff["reused" if existing else "added"].append({"kind": kind, "iri": item["iri"]})
            if existing and any(item[k] != existing.get(k) for k in ("domain", "range")):
                diff["conflicts"].append({"iri": item["iri"], "reason": "Existing relation domain/range differs",
                    "before": {k: existing.get(k) for k in ("domain", "range")}, "after": {k: item[k] for k in ("domain", "range")}})
    if diff["conflicts"]:
        errors.append("Candidate conflicts with the parent ontology")
    records = {k: [] for k in ("terms", "mappings", "relations", "constraints", "evidence")}
    for ref, item in evidence.items():
        records["evidence"].append({"id": "E-" + digest(ref), "source": ref, "result": dumps(item["value"]), "validation_method": "source-pointer-and-typed-fact"})
    for iri in sorted(names):
        claims = [c for c in proposal["classes"] if c["iri"] == iri]
        refs = sorted({"E-" + digest(ref) for c in claims for ref in c["evidence"]})
        records["terms"].append({"id": iri, "name": iri, "evidence": refs})
    for kind in ("properties", "relations"):
        for item in proposal[kind]:
            refs = ["E-" + digest(ref) for ref in item["evidence"] if ref in evidence]
            record = {"id": digest(item), "evidence": refs}
            if kind == "properties":
                records["mappings"].append({**record, "term_id": item["domain"], "column": item["iri"]})
            else:
                records["relations"].append({**record, "source": item["domain"], "target": item["range"], "relation_type": "association"})
    for item in proposal["hierarchies"]:
        records["relations"].append({"id": digest(item), "source": item["child"], "target": item["parent"], "relation_type": "hierarchy",
            "evidence": ["E-" + digest(ref) for ref in item["evidence"] if ref in evidence]})
    for item in proposal["constraints"]:
        records["constraints"].append({"id": digest(item), "target": item["target_class"], "constraint_type": "explicit-source-rule",
            "description": dumps(item), "evidence": ["E-" + digest(ref) for ref in item["evidence"] if ref in evidence]})
    evo = validate_records(records)
    errors.extend(evo["errors"])
    provenance = Namespace("urn:aircraft:semantic-evidence:")
    for kind in ("classes", "properties", "relations"):
        for item in proposal[kind]:
            for ref in item["evidence"]:
                if ref not in evidence:
                    continue
                evidence_iri = URIRef(str(provenance) + digest(ref))
                graph.add((URIRef(item["iri"]), URIRef("http://www.w3.org/ns/prov#wasDerivedFrom"), evidence_iri))
                graph.add((evidence_iri, provenance.pointer, Literal(ref)))
                graph.add((evidence_iri, RDF.value, Literal(dumps(evidence[ref]["value"]))))
    owl = graph.serialize(format="turtle")
    Graph().parse(data=owl, format="turtle")
    report_data = {"ok": not errors, "errors": sorted(set(errors)), "shacl_conforms": bool(conforms), "shacl_report": str(report), "evoontology": evo,
        "input_observations": len(source.facts), "proposed_claims": sum(len(v) for v in proposal.values()),
        "warnings": ["Sample observations do not establish mandatory cardinality or engineering correctness", "Parent datatype properties are not independently versioned; their reuse cannot be fully assessed", "Proposal omission is not a request to delete parent concepts"], "engineering_review_required": True}
    jsonld_artifact = {"@context": {"owl": str(OWL), "rdfs": str(RDFS)}, "@id": "urn:aircraft:ontology-candidate:" + digest(proposal), "@graph": json.loads(graph.serialize(format="json-ld"))}
    return {"proposal": proposal, "evidence": list(evidence.values()), "diff": diff, "validation": report_data,
        "artifacts": {"jsonld": (dumps(jsonld_artifact).encode(), "application/ld+json"), "owl": (owl.encode(), "text/turtle"), "report": (dumps(report_data).encode(), "application/json"), "shapes": (shapes.serialize(format="turtle").encode(), "text/turtle")}}
