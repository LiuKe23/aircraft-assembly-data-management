from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


RecordType = Literal[
    "task_status",
    "equipment_status",
    "equipment_profile",
    "hole_quality",
    "equipment_process_sample",
    "assembly_object",
    "assembly_object_relation",
    "process_operation",
    "operation_target",
    "operation_dependency",
    "operation_resource",
    "process_parameter_set",
    "resource_capability",
    "resource_status_snapshot",
    "extracted_fact",
]
AttachmentUsage = Literal[
    "geometry_model",
    "process_document",
    "quality_image",
    "ontology_file",
]


class BusinessKey(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: str | None = None
    task_id: str | None = None
    domain_id: str | None = None
    equipment_id: str | None = None
    hole_id: str | None = None
    process_id: str | None = None


class SourceRef(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_system: str = Field(min_length=1, max_length=64)
    source_record_id: str = Field(min_length=1, max_length=128)
    source_version: str = Field(default="", max_length=64)
    source_locator: str | None = Field(default=None, max_length=768)


class TaskStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(min_length=1, max_length=32)
    progress: int = Field(ge=0, le=100)
    product_label: str | None = Field(default=None, max_length=128)
    domain_name: str | None = Field(default=None, max_length=128)
    process_id: str | None = Field(default=None, max_length=64)
    fixture_id: str | None = Field(default=None, max_length=64)
    material_profile: str | None = Field(default=None, max_length=255)


class EquipmentStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(min_length=1, max_length=32)
    equipment_name: str = Field(min_length=1, max_length=128)
    capability: str | None = Field(default=None, max_length=255)


class EquipmentProfilePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    equipment_id: str = Field(min_length=1, max_length=64)
    equipment_name: str = Field(min_length=1, max_length=128)


class HoleQualityPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    diameter_mm: float
    diameter_measured: float
    countersink_depth: float
    quality_status: str = Field(min_length=1, max_length=32)
    x: float
    y: float
    z: float
    measurement_id: str | None = Field(default=None, max_length=96)


class ProcessSamplePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    coord_x: float
    coord_y: float
    coord_z: float
    spindle_speed: float
    feed_speed: float
    temperature: float
    load_value: float
    current_value: float
    spindle_torque: float
    cutting_power: float
    current_param_id: str = Field(min_length=1, max_length=64)


class AssemblyObjectPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object_id: str = Field(min_length=1, max_length=96)
    object_code: str = Field(min_length=1, max_length=128)
    object_name: str = Field(min_length=1, max_length=255)
    object_type: Literal["PRODUCT", "ASSEMBLY", "PART", "CONNECTION_FEATURE"]
    parent_object_id: str | None = Field(default=None, max_length=96)
    description: str | None = Field(default=None, max_length=500)


class AssemblyObjectRelationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relation_id: str = Field(min_length=1, max_length=96)
    source_object_id: str = Field(min_length=1, max_length=96)
    target_object_id: str = Field(min_length=1, max_length=96)
    relation_type: Literal["COMPOSED_OF", "CONNECTED_TO", "MATES_WITH"]
    description: str | None = Field(default=None, max_length=500)


class ProcessOperationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation_id: str = Field(min_length=1, max_length=96)
    operation_code: str = Field(min_length=1, max_length=128)
    operation_name: str = Field(min_length=1, max_length=255)
    operation_type: str = Field(min_length=1, max_length=64)
    sequence_no: int | None = Field(default=None, ge=0)
    description: str | None = Field(default=None, max_length=500)


class OperationTargetPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_id: str = Field(min_length=1, max_length=128)
    operation_id: str = Field(min_length=1, max_length=96)
    object_id: str = Field(min_length=1, max_length=96)
    target_role: str = Field(min_length=1, max_length=64)


class OperationDependencyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dependency_id: str = Field(min_length=1, max_length=128)
    predecessor_operation_id: str = Field(min_length=1, max_length=96)
    successor_operation_id: str = Field(min_length=1, max_length=96)
    dependency_type: str = Field(default="FINISH_TO_START", min_length=1, max_length=64)


class OperationResourcePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    binding_id: str = Field(min_length=1, max_length=128)
    operation_id: str = Field(min_length=1, max_length=96)
    equipment_id: str = Field(min_length=1, max_length=64)
    equipment_name: str = Field(min_length=1, max_length=128)
    requirement: dict[str, Any] = Field(default_factory=dict)


class ProcessParameterSetPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    parameter_set_id: str = Field(min_length=1, max_length=128)
    parameter_code: str = Field(min_length=1, max_length=128)
    version_code: str = Field(min_length=1, max_length=64)
    values: dict[str, Any]
    operation_ids: list[str] = Field(default_factory=list)


class ResourceCapabilityPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    capability_id: str = Field(min_length=1, max_length=128)
    equipment_id: str = Field(min_length=1, max_length=64)
    equipment_name: str = Field(min_length=1, max_length=128)
    capability_type: str = Field(min_length=1, max_length=64)
    version_code: str = Field(min_length=1, max_length=64)
    values: dict[str, Any]
    valid_from: datetime | None = None
    valid_to: datetime | None = None


class ResourceStatusSnapshotPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: str = Field(min_length=1, max_length=128)
    equipment_id: str = Field(min_length=1, max_length=64)
    equipment_name: str = Field(min_length=1, max_length=128)
    status: str = Field(min_length=1, max_length=64)
    observed_at: datetime
    expires_at: datetime
    fetch_status: Literal["SUCCESS", "FAILED"] = "SUCCESS"
    error_message: str | None = None

    @model_validator(mode="after")
    def validate_window(self) -> "ResourceStatusSnapshotPayload":
        if self.observed_at.tzinfo is None or self.expires_at.tzinfo is None:
            raise ValueError("resource status timestamps must include timezone offsets")
        if self.expires_at <= self.observed_at:
            raise ValueError("expires_at must be later than observed_at")
        return self


class ExtractedFactPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fact_id: str = Field(min_length=1, max_length=128)
    fact_type: str = Field(min_length=1, max_length=64)
    subject_object_id: str = Field(min_length=1, max_length=96)
    predicate: str = Field(min_length=1, max_length=128)
    value: Any
    source_asset_version_id: str | None = Field(default=None, max_length=128)
    source_locator: str | None = Field(default=None, max_length=768)
    confidence: float | None = Field(default=None, ge=0, le=1)
    applicability: dict[str, Any] = Field(default_factory=dict)


PAYLOAD_MODELS: dict[str, type[BaseModel]] = {
    "task_status": TaskStatusPayload,
    "equipment_status": EquipmentStatusPayload,
    "equipment_profile": EquipmentProfilePayload,
    "hole_quality": HoleQualityPayload,
    "equipment_process_sample": ProcessSamplePayload,
    "assembly_object": AssemblyObjectPayload,
    "assembly_object_relation": AssemblyObjectRelationPayload,
    "process_operation": ProcessOperationPayload,
    "operation_target": OperationTargetPayload,
    "operation_dependency": OperationDependencyPayload,
    "operation_resource": OperationResourcePayload,
    "process_parameter_set": ProcessParameterSetPayload,
    "resource_capability": ResourceCapabilityPayload,
    "resource_status_snapshot": ResourceStatusSnapshotPayload,
    "extracted_fact": ExtractedFactPayload,
}


class IngestRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=128)
    record_type: RecordType
    event_time: datetime | None = None
    business_key: BusinessKey
    payload: dict[str, Any]
    source_ref: SourceRef | None = None
    input_iri: str | None = Field(default=None, max_length=512)
    input_type_iri: str | None = Field(default=None, max_length=512)
    ontology_version_id: str | None = Field(default=None, max_length=64)
    event_relations: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_business_key(self) -> "IngestRecord":
        if self.event_time is None:
            if not (self.input_type_iri or "").startswith("http://example.org/aircraft-assembly#") or self.record_type not in {
                "assembly_object", "process_operation", "operation_target", "operation_resource", "equipment_profile",
            }:
                raise ValueError("event_time is required")
        elif self.event_time.tzinfo is None or self.event_time.utcoffset() is None:
            raise ValueError("event_time must include a timezone offset")
        if not self.business_key.product_id and self.record_type not in {"equipment_profile", "resource_status_snapshot"}:
            raise ValueError(f"business_key.product_id is required for {self.record_type}")
        legacy_types = {"task_status", "equipment_status", "hole_quality", "equipment_process_sample"}
        if self.record_type in legacy_types:
            missing = [
                name
                for name in ("task_id", "domain_id", "equipment_id")
                if not getattr(self.business_key, name)
            ]
            if missing:
                raise ValueError(f"business_key.{missing[0]} is required for {self.record_type}")
        if self.record_type in {"hole_quality", "equipment_process_sample"} and not self.business_key.hole_id:
            raise ValueError(f"business_key.hole_id is required for {self.record_type}")
        self.payload = PAYLOAD_MODELS[self.record_type].model_validate(self.payload).model_dump(exclude_none=True)
        return self


class IngestAttachment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=128)
    object_id: str = Field(min_length=1, max_length=64)
    file_field: str = Field(min_length=1, max_length=128)
    usage: AttachmentUsage
    business_object_kind: str = Field(min_length=1, max_length=64)
    business_object_id: str = Field(min_length=1, max_length=96)
    bucket: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")
    object_key: str = Field(min_length=1, max_length=512)
    content_type: str = Field(min_length=1, max_length=128)
    binding_id: str | None = Field(default=None, max_length=96)
    description: str | None = Field(default=None, max_length=255)
    asset_id: str | None = Field(default=None, max_length=96)
    asset_version_id: str | None = Field(default=None, max_length=128)
    version_code: str | None = Field(default=None, max_length=64)
    asset_name: str | None = Field(default=None, max_length=255)
    applicable_object_ids: list[str] = Field(default_factory=list)
    effective_from: datetime | None = None
    effective_to: datetime | None = None
    source_ref: SourceRef | None = None
    input_iri: str | None = Field(default=None, max_length=512)
    input_type_iri: str | None = Field(default=None, max_length=512)
    ontology_version_id: str | None = Field(default=None, max_length=64)
    event_time: datetime | None = None
    event_relations: dict[str, Any] = Field(default_factory=dict)
    content_json: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def reject_reserved_object_key(self) -> "IngestAttachment":
        if self.object_key.startswith(".staging/"):
            raise ValueError("attachment.object_key cannot use the reserved .staging/ prefix")
        if self.event_time and (self.event_time.tzinfo is None or self.event_time.utcoffset() is None):
            raise ValueError("attachment.event_time must include a timezone offset")
        return self


class IngestManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0", "2.0", "3.0", "4.0"] = "1.0"
    batch_id: str = Field(min_length=1, max_length=96)
    source: str = Field(default="simulator", min_length=1, max_length=64)
    records: list[IngestRecord] = Field(default_factory=list)
    attachments: list[IngestAttachment] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_uniqueness(self) -> "IngestManifest":
        if not self.records and not self.attachments:
            raise ValueError("manifest must contain at least one record or attachment")
        if not self.records and self.schema_version != "4.0":
            raise ValueError("records may be empty only for schema_version 4.0 attachment events")
        legacy_types = {"task_status", "equipment_status", "hole_quality", "equipment_process_sample"}
        if self.schema_version == "1.0":
            unsupported = [record.record_type for record in self.records if record.record_type not in legacy_types]
            if unsupported:
                raise ValueError(f"record_type {unsupported[0]} requires schema_version 2.0, 3.0, or 4.0")
        else:
            source_refs = [
                (ref.source_system, ref.source_record_id, ref.source_version)
                for ref in [record.source_ref for record in self.records]
                + [attachment.source_ref for attachment in self.attachments]
                if ref is not None
            ]
            if len(source_refs) != len(set(source_refs)):
                raise ValueError("source_ref identity values must be unique within a batch")
            missing_source = [record.record_id for record in self.records if record.source_ref is None]
            if missing_source:
                raise ValueError(f"source_ref is required for schema {self.schema_version} record {missing_source[0]}")
            for attachment in self.attachments:
                if self.schema_version == "4.0":
                    has_asset_version = any((
                        attachment.asset_id, attachment.asset_version_id,
                        attachment.version_code, attachment.asset_name,
                    ))
                    if has_asset_version:
                        required = {
                            "asset_id": attachment.asset_id,
                            "asset_version_id": attachment.asset_version_id,
                            "version_code": attachment.version_code,
                            "asset_name": attachment.asset_name,
                        }
                        missing = [name for name, value in required.items() if value is None or value == ""]
                        if missing:
                            raise ValueError(
                                f"attachment.{missing[0]} is required when an asset version is declared"
                            )
                        if not attachment.applicable_object_ids:
                            raise ValueError("versioned attachment requires applicable assembly objects")
                    continue
                required = {
                    "asset_id": attachment.asset_id,
                    "asset_version_id": attachment.asset_version_id,
                    "version_code": attachment.version_code,
                    "asset_name": attachment.asset_name,
                    "source_ref": attachment.source_ref,
                }
                missing = [name for name, value in required.items() if value is None or value == ""]
                if missing:
                    raise ValueError(
                        f"attachment.{missing[0]} is required for schema {self.schema_version} attachment {attachment.record_id}"
                    )
                if not attachment.applicable_object_ids:
                    raise ValueError(
                        f"attachment.applicable_object_ids is required for schema {self.schema_version} attachment {attachment.record_id}"
                    )
            asset_versions = [
                (item.asset_id, item.version_code)
                for item in self.attachments
                if item.asset_id is not None and item.version_code is not None
            ]
            if len(asset_versions) != len(set(asset_versions)):
                raise ValueError("asset_id/version_code values must be unique within a batch")
        record_ids = [record.record_id for record in self.records]
        record_ids.extend(attachment.record_id for attachment in self.attachments)
        if len(record_ids) != len(set(record_ids)):
            raise ValueError("record_id values must be unique within a batch")
        object_ids = [attachment.object_id for attachment in self.attachments]
        if len(object_ids) != len(set(object_ids)):
            raise ValueError("attachment.object_id values must be unique within a batch")
        file_fields = [attachment.file_field for attachment in self.attachments]
        if len(file_fields) != len(set(file_fields)):
            raise ValueError("attachment.file_field values must be unique within a batch")
        object_locations = [(attachment.bucket, attachment.object_key) for attachment in self.attachments]
        if len(object_locations) != len(set(object_locations)):
            raise ValueError("attachment bucket/object_key values must be unique within a batch")
        return self


class ConfirmedBatchAction(BaseModel):
    confirm: bool = False
