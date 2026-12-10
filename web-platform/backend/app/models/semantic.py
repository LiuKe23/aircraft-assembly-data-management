from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SemanticJobRequest(StrictModel):
    document: dict[str, Any]
    goal: str = Field(min_length=1, max_length=1000)
    parent_version_id: str = Field(default="DMO-V4", min_length=1, max_length=64)


class EvidenceClaim(StrictModel):
    evidence: list[str] = Field(min_length=1, max_length=16)
    confidence: float = Field(default=0.5, ge=0, le=1)


class ClassProposal(EvidenceClaim):
    iri: str
    label: str


class PropertyProposal(EvidenceClaim):
    iri: str
    domain: str
    datatype: str


class RelationProposal(EvidenceClaim):
    iri: str
    domain: str
    range: str


class HierarchyProposal(EvidenceClaim):
    child: str
    parent: str


class ConstraintProposal(EvidenceClaim):
    target_class: str
    path: str
    datatype: str | None = None
    min_count: int | None = Field(default=None, ge=0, le=1000)
    max_count: int | None = Field(default=None, ge=0, le=1000)

    @model_validator(mode="after")
    def valid_bounds(self):
        if self.min_count is not None and self.max_count is not None and self.min_count > self.max_count:
            raise ValueError("min_count exceeds max_count")
        return self


class OntologyProposal(StrictModel):
    classes: list[ClassProposal] = Field(default_factory=list, max_length=128)
    properties: list[PropertyProposal] = Field(default_factory=list, max_length=256)
    relations: list[RelationProposal] = Field(default_factory=list, max_length=256)
    hierarchies: list[HierarchyProposal] = Field(default_factory=list, max_length=128)
    constraints: list[ConstraintProposal] = Field(default_factory=list, max_length=128)


class CandidateReview(StrictModel):
    decision: Literal["APPROVED", "REJECTED"]
    reviewer: str = Field(min_length=1, max_length=128)
    reason: str | None = Field(default=None, max_length=2000)
    confirm: bool = False

    @model_validator(mode="after")
    def rejection_reason(self):
        if not self.reviewer.strip():
            raise ValueError("reviewer cannot be blank")
        if self.decision == "REJECTED" and not (self.reason or "").strip():
            raise ValueError("A rejection reason is required")
        return self
