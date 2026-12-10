# EvoOntology subset

Source: https://github.com/ruc-datalab/EvoOntology
Commit: 4c33f9b39a77fdc49391dddaabb299e4de8212f8 (MIT).

- models.py: unmodified evoontology/ontology/models.py.
- reference_validation.py: adapted reference-checking portion of evoontology/validate.py;
  takes in-memory records and instantiates upstream record models instead of reading
  a filesystem store. No publisher, active-version file, workflow or MCP tools copied.
- LICENSE: original MIT license, retained with the subset.

The checks validate serialized record references, not OWL semantics or engineering
correctness. Platform Pydantic, grounding checks and SHACL remain separate gates.

Design reference only (no NVIDIA code copied): NVIDIA/auto-ontology at
c96048c4aefd7a9355647fec2c2518b1d436a536, Apache-2.0. Its metadata-first term proposals
and verify-before-link workflow informed discovery. Its PostgreSQL/pgvector application
and dependency stack are not installed or used.
