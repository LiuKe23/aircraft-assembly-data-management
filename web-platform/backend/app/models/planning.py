from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class FactReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["CONFIRMED", "REJECTED"]
    corrected_value: Any | None = None
    applicability: dict[str, Any] | None = None
    reviewer: str = Field(min_length=1, max_length=128)
    rejection_reason: str | None = Field(default=None, max_length=500)
    confirm: bool = False


class ResourceRefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirm: bool = False
    ttl_seconds: int = Field(default=300, ge=30, le=86400)
    simulate_failure: bool = False


class PlanningSnapshotCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_code: str = Field(min_length=1, max_length=128)
    object_id: str = Field(min_length=1, max_length=96)
    operation_ids: list[str] = Field(min_length=1)
    asset_version_ids: list[str] = Field(default_factory=list)
    parameter_set_ids: list[str] = Field(default_factory=list)
    fact_ids: list[str] = Field(default_factory=list)
    resource_snapshot_ids: list[str] = Field(default_factory=list)
    confirmed_by: str = Field(min_length=1, max_length=128)
    note: str | None = Field(default=None, max_length=500)
    confirm: bool = False
