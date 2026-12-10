from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from pyld import jsonld
from rdflib import Dataset, Graph


PROMPT_VERSION = "assembly-candidate-1"


def dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def digest(value: Any) -> str:
    return hashlib.sha256(dumps(value).encode("utf-8")).hexdigest()


def absolute_iri(value: str) -> bool:
    return isinstance(value, str) and urlsplit(value).scheme in {"http", "https", "urn"} and not any(c.isspace() for c in value)


def pointer(document: Any, path: str) -> Any:
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError("Evidence must be an absolute JSON Pointer")
    current = document
    for raw in path[1:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        current = current[int(part)] if isinstance(current, list) else current[part]
    return current


def _escape(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _no_remote(url: str, options=None):
    raise ValueError("Remote JSON-LD context loading is forbidden")


@dataclass
class DocumentFacts:
    facts: list[dict[str, Any]]
    graph: Graph


def inspect_document(document: dict[str, Any]) -> DocumentFacts:
    if len(dumps(document).encode("utf-8")) > 1024 * 1024:
        raise ValueError("Discovery document exceeds 1 MiB")
    context = document.get("@context")
    nodes = document.get("@graph")
    if not isinstance(context, dict) or not isinstance(nodes, list) or not 1 <= len(nodes) <= 128:
        raise ValueError("Provide an inline local @context and 1..128 @graph nodes")
    if document.keys() - {"@context", "@id", "@graph", "ontologyVersion"}:
        raise ValueError("Put discovery data in @graph; unsupported root fields would be lost")

    def contexts(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key == "@import" or (key == "@context" and not isinstance(item, dict)):
                    raise ValueError("Remote or list contexts are not accepted")
                contexts(item)
        elif isinstance(value, list):
            for item in value:
                contexts(item)

    contexts(document)
    if any("@context" in node for node in nodes if isinstance(node, dict)):
        raise ValueError("Use one document-level local context")
    options = {"documentLoader": _no_remote}
    expanded = []
    identifiers = set()
    for node in nodes:
        if not isinstance(node, dict) or not node.get("@id") or not node.get("@type"):
            raise ValueError("Each discovery node needs @id and @type")
        if any(key.startswith("@") and key not in {"@id", "@type"} for key in node):
            raise ValueError("Discovery accepts flat nodes, direct properties and object references only")
        items = jsonld.expand({"@context": context, **node}, options=options)
        if len(items) != 1 or not absolute_iri(items[0].get("@id", "")):
            raise ValueError("Nodes need absolute or context-expanded IRI identities")
        item = items[0]
        if item["@id"] in identifiers:
            raise ValueError("Duplicate discovery node IRI")
        identifiers.add(item["@id"])
        expanded.append(item)
    by_id = {item["@id"]: item for item in expanded}
    facts = []
    for index, (node, item) in enumerate(zip(nodes, expanded)):
        path = f"/@graph/{index}"
        types = item.get("@type", [])
        if not types or not all(absolute_iri(t) for t in types):
            raise ValueError("All node types need absolute IRIs")
        for kind in types:
            facts.append({"kind": "class", "iri": kind, "evidence": path + "/@type"})
        for field in node:
            if field.startswith("@"):
                continue
            probe = jsonld.expand({"@context": context, "@id": "urn:semantic:probe", field: {"@id": "urn:semantic:value"}}, options=options)
            keys = [k for k in (probe[0] if probe else {}) if not k.startswith("@")]
            if len(keys) != 1 or keys[0] not in item:
                raise ValueError(f"Unmapped or dropped property {field}")
            iri = keys[0]
            if not absolute_iri(iri):
                raise ValueError("Property IRI is not absolute")
            values = item[iri]
            evidence = path + "/" + _escape(field)
            for value in values:
                for domain in types:
                    if "@id" in value:
                        target = by_id.get(value["@id"])
                        if not target:
                            raise ValueError(f"Object reference not declared in @graph: {value['@id']}")
                        for range_ in target.get("@type", []):
                            facts.append({"kind": "relation", "iri": iri, "domain": domain, "range": range_, "evidence": evidence})
                    elif "@value" in value:
                        raw = value["@value"]
                        # JSON-LD canonicalizes integral JSON numbers (including 6.0) as xsd:integer.
                        integral = isinstance(raw, int) or (isinstance(raw, float) and raw.is_integer())
                        dtype = "boolean" if isinstance(raw, bool) else "integer" if integral else "double" if isinstance(raw, float) else "string"
                        datatype = value.get("@type") or "http://www.w3.org/2001/XMLSchema#" + dtype
                        facts.append({"kind": "property", "iri": iri, "domain": domain, "datatype": datatype, "evidence": evidence})
                    else:
                        raise ValueError("Only literal properties and declared object references are supported")
    nquads = jsonld.to_rdf({"@context": context, "@graph": nodes}, options={**options, "format": "application/n-quads"})
    dataset = Dataset()
    dataset.parse(data=nquads, format="nquads")
    graph = Graph()
    for s, p, o, _ in dataset.quads():
        graph.add((s, p, o))
    return DocumentFacts(facts, graph)
