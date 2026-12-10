"""Adapted from EvoOntology validate.py at 4c33f9b39a77fdc49391dddaabb299e4de8212f8.

Copyright (c) 2026 Meiduo Chong. MIT; see adjacent LICENSE.
Modification: validate in-memory records, without filesystem stores or active.json.
"""
from .models import Constraint, Evidence, Mapping, Relation, Term


def validate_records(records: dict) -> dict:
    errors = []
    indexed = {}
    types = {"terms": Term, "mappings": Mapping, "relations": Relation, "constraints": Constraint, "evidence": Evidence}
    for kind, cls in types.items():
        indexed[kind] = {}
        for item in records.get(kind, []):
            key = item.get("id")
            if not key or key in indexed[kind]:
                errors.append(f"{kind}: missing or duplicate id {key}")
                continue
            indexed[kind][key] = item
            try:
                cls.from_dict(item)
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"{kind}/{key}: {exc}")
    terms = indexed["terms"]
    mappings = indexed["mappings"]
    evidence = indexed["evidence"]
    for kind in ("terms", "mappings", "relations", "constraints"):
        for key, item in indexed[kind].items():
            refs = item.get("evidence_refs", item.get("evidence", []))
            if isinstance(refs, dict):
                refs = refs.get("source_refs", [])
            for ref in refs:
                if ref not in evidence:
                    errors.append(f"{kind}/{key}: unresolved evidence {ref}")
            if kind == "relations":
                for endpoint in ("source", "target"):
                    if item.get(endpoint) not in terms:
                        errors.append(f"relation {key}: unresolved {endpoint}")
            if kind == "mappings" and item.get("term_id") not in terms:
                errors.append(f"mapping {key}: unresolved term_id")
            if kind == "constraints" and item.get("target") not in terms and item.get("target") not in mappings:
                errors.append(f"constraint {key}: unresolved target")
    return {"passed": not errors, "errors": errors}
