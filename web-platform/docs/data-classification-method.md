# 当前数据分类与路由方法

## 1. 文档目的

本文档说明系统当前已经实现的数据分类方法：数据如何声明类别、如何校验、如何关联业务对象、如何进入 MySQL/MinIO，以及如何投影到 Neo4j。

当前采用的是**显式类型 + 固定契约 + 规则路由**，不是根据内容自动猜测类别。

## 2. 分类维度

当前正式输入是 JSON-LD 事件文档：

| 维度 | 输入字段 | 作用 |
| --- | --- | --- |
| 事件类别 | `@type` | 声明事实或变化事件的语义 |
| 业务归属 | `product`、`task`、`equipment` 等关系 IRI | 指向稳定的业务对象标识 |
| 事实内容 | `status`、`diameterMm` 等直接属性 | 保存本次事件的实际值 |
| 来源与时间 | `eventTime`、`sourceSystem`、`sourceRecordId` | 记录发生时间与来源依据 |
| 文件用途 | `usage`、`fileField` | 声明附件语义并匹配 multipart 文件 |
| 后端路由 | 内部 `record_type`、`entity_type` | 转换后用于选择 MySQL 写入和图投影逻辑，调用方不提交 |

`@type` 声明事件类别 → 关系 IRI 定位业务对象 → 事件直接属性提供事实值 → 后端白名单映射到内部 Pydantic 模型和 MySQL 写入函数 → 生成 Outbox → 更新 Neo4j 语义实体。

```mermaid
flowchart LR
    A["模拟采集器生成 JSON-LD 事件文档"] --> B["本地上下文与事件校验"]
    B --> C{"事件类别"}
    C -->|结构化事实| D["映射到内部 record_type"]
    C -->|附件事件| E["按 usage 和 fileField 匹配文件"]
    D --> F["MySQL 业务表"]
    E --> G["MinIO 文件内容"]
    E --> H["MySQL 文件指针"]
    F --> I["sync_outbox"]
    H --> I
    I --> J["Neo4j 语义实体与关系"]
```

## 3. 兼容批次字段与内部规范化模型

当前调用方使用上一节所述 JSON-LD 事件字段。以下 `IngestManifest`、`record_type`、`business_key` 和 `payload` 展示旧普通 JSON `/api/ingest/batches` 兼容结构及后端规范化模型，不是新事件文档要求调用方提交的字段。旧 JSON-LD V3 批次外壳已移除。

该文件的模型层级为：

```text
IngestManifest                     一个采集批次
├─ records: list[IngestRecord]     多条结构化记录
│  ├─ business_key: BusinessKey    业务归属
│  └─ payload                      按 record_type 选择具体 Payload 模型
└─ attachments: list[IngestAttachment]
                                   多个附件的元数据，不含文件二进制
```

所有主要模型都设置了：

```python
model_config = ConfigDict(extra="forbid")
```

它表示只接收模型明确声明的字段。例如把 `equipment_id` 错写成 `equipmentId`，后端不会忽略错误继续写库，而是在 API 层返回 422。

### 3.1 普通 JSON 兼容批次 manifest

采集器提交的完整字段形状如下。示例使用一条过程采样和一个数模附件，目的是把记录字段和附件字段一次展示完整：

```json
{
  "schema_version": "1.0",
  "batch_id": "INGEST-DEMO-001",
  "source": "simulator",
  "records": [
    {
      "record_id": "INGEST-DEMO-001-SAMPLE-001",
      "record_type": "equipment_process_sample",
      "event_time": "2026-08-18T10:00:00+08:00",
      "business_key": {
        "product_id": "PANEL-001",
        "task_id": "TASK-PANEL-001",
        "domain_id": "DOMAIN-001",
        "equipment_id": "E-DRILL-02",
        "hole_id": "1001",
        "process_id": "PROC-DRILL"
      },
      "payload": {
        "coord_x": 1200.8,
        "coord_y": 450.5,
        "coord_z": 861.2,
        "spindle_speed": 2480.0,
        "feed_speed": 600.0,
        "temperature": 43.2,
        "load_value": 68.0,
        "current_value": 11.5,
        "spindle_torque": 18.4,
        "cutting_power": 1.9,
        "current_param_id": "PARAM-DEMO-001"
      }
    }
  ],
  "attachments": [
    {
      "record_id": "INGEST-DEMO-001-ATT-GEOM",
      "object_id": "OBJ-INGEST-DEMO-001-GEOM",
      "file_field": "geometry_model_001",
      "usage": "geometry_model",
      "business_object_kind": "product_batch",
      "business_object_id": "PANEL-001",
      "bucket": "aero-geometry",
      "object_key": "geometry/INGEST-DEMO-001/panel-model.stp",
      "content_type": "application/octet-stream",
      "binding_id": "BIND-INGEST-DEMO-001-GEOM",
      "description": "PANEL-001 geometry model"
    }
  ]
}
```

JSON 中的 `attachments` 只描述文件。真正的 `panel-model.stp` 二进制内容放在同一个 multipart 请求的文件部分，并通过 `file_field="geometry_model_001"` 与这段附件元数据对应。

对应的顶层模型是：

```python
class IngestManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0", "2.0", "3.0", "4.0"] = "1.0"
    batch_id: str = Field(min_length=1, max_length=96)
    source: str = Field(default="simulator", min_length=1, max_length=64)
    records: list[IngestRecord] = Field(min_length=1)
    attachments: list[IngestAttachment] = Field(default_factory=list)
```

含义如下：

- `schema_version` 是旧普通 JSON 批次契约的内部模型版本。当前 JSON-LD 事件文档不要求单独的输入格式版本字段。
- `batch_id` 标识一次完整提交，也是批次幂等判断的入口。
- `source` 标识数据来源，当前模拟器填写 `simulator`。
- `records` 至少包含一条结构化记录。
- `attachments` 可以为空；有附件时这里只保存附件说明，真实字节在 multipart 的文件部分。

实现位置：`backend/app/models/ingest.py`。

### 3.2 允许的数据类别

代码使用 `Literal` 固定允许的类别：

```python
RecordType = Literal[
    "task_status", "equipment_status", "hole_quality", "equipment_process_sample",
    "assembly_object", "assembly_object_relation", "process_operation",
    "operation_target", "operation_dependency", "operation_resource",
    "process_parameter_set", "resource_capability", "resource_status_snapshot",
    "extracted_fact",
]

AttachmentUsage = Literal[
    "geometry_model",
    "process_document",
    "quality_image",
    "ontology_file",
]
```

`record_type="alarm"` 或 `usage="unknown_file"` 当前都会在 Pydantic 校验阶段被拒绝，不会落入默认数据库分支。

当前事件文档的 `@type` 由服务端白名单映射为这些内部类别；未知事件类型不会自动变成数据库写入类型。

### 3.3 `BusinessKey`：说明数据属于谁

```python
class BusinessKey(BaseModel):
    model_config = ConfigDict(extra="forbid")

    product_id: str
    task_id: str | None = None
    domain_id: str | None = None
    equipment_id: str | None = None
    hole_id: str | None = None
    process_id: str | None = None
```

`BusinessKey` 不描述设备状态值或孔径值，它只保存稳定 ID。后端用这些 ID 建立或查找产品、任务、任务域、孔和设备上下文。

例如 `equipment_status` 的真正状态放在 `payload.status`，状态属于哪台设备则由 `business_key.equipment_id` 决定。

### 3.4 Payload 类型：说明具体发生了什么

每个 payload 模型与一个 `record_type` 一一对应。前四类是既有装配采集记录，其余类别承载 V4 工艺规划数据：

| `record_type` | Pydantic 模型 | `payload` 字段 |
| --- | --- | --- |
| `task_status` | `TaskStatusPayload` | `status`、`progress`；可选 `product_label`、`domain_name`、`process_id`、`fixture_id`、`material_profile` |
| `equipment_status` | `EquipmentStatusPayload` | `status`、`equipment_name`；可选 `capability` |
| `hole_quality` | `HoleQualityPayload` | `diameter_mm`、`diameter_measured`、`countersink_depth`、`quality_status`、`x`、`y`、`z`；可选 `measurement_id` |
| `equipment_process_sample` | `ProcessSamplePayload` | `coord_x`、`coord_y`、`coord_z`、`spindle_speed`、`feed_speed`、`temperature`、`load_value`、`current_value`、`spindle_torque`、`cutting_power`、`current_param_id` |
| `assembly_object` | `AssemblyObjectPayload` | 装配对象 ID、编码、名称、对象类型和父对象 |
| `assembly_object_relation` | `AssemblyObjectRelationPayload` | 关系 ID、两端对象 ID 和关系类型 |
| `process_operation` | `ProcessOperationPayload` | 操作 ID、编码、名称、类型和顺序 |
| `operation_target` | `OperationTargetPayload` | 操作作用的对象及对象角色 |
| `operation_dependency` | `OperationDependencyPayload` | 前序、后序操作及依赖类型 |
| `operation_resource` | `OperationResourcePayload` | 操作需要的设备及能力要求 |
| `process_parameter_set` | `ProcessParameterSetPayload` | 参数集版本、参数值及适用操作 |
| `resource_capability` | `ResourceCapabilityPayload` | 设备能力版本和能力属性 |
| `resource_status_snapshot` | `ResourceStatusSnapshotPayload` | 设备状态、观测时间、过期时间和获取结果 |
| `extracted_fact` | `ExtractedFactPayload` | 候选事实、来源位置、置信度和适用条件 |

以设备状态为例：

```python
class EquipmentStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str = Field(min_length=1, max_length=32)
    equipment_name: str = Field(min_length=1, max_length=128)
    capability: str | None = Field(default=None, max_length=255)
```

这意味着 `{"status": "BUSY"}` 缺少 `equipment_name`，不能写入 MySQL。

### 3.5 `IngestRecord`：把类别、归属和内容接起来

完整记录 JSON 已在 3.1 中展示。它对应的关键校验代码是：

```python
class IngestRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str = Field(min_length=1, max_length=128)
    record_type: RecordType
    event_time: datetime
    business_key: BusinessKey
    payload: dict[str, Any]

    @model_validator(mode="after")
    def validate_business_key(self) -> "IngestRecord":
        if self.event_time.tzinfo is None or self.event_time.utcoffset() is None:
            raise ValueError("event_time must include a timezone offset")
        if self.record_type in {"hole_quality", "equipment_process_sample"} and not self.business_key.hole_id:
            raise ValueError(f"business_key.hole_id is required for {self.record_type}")
        self.payload = PAYLOAD_MODELS[self.record_type].model_validate(self.payload).model_dump(exclude_none=True)
        return self
```

这段代码完成三件事：

1. 检查 `event_time` 是否带时区，避免不同机器把同一时刻解释成不同时间。
2. 孔质量和过程采样必须带 `hole_id`，因为这两类数据需要落到具体孔。
3. 用 `record_type` 从 `PAYLOAD_MODELS` 中选择对应模型，再校验 `payload`。

所以 `payload` 虽然在外层声明为字典，但并不是任意字典。它会在同一条记录中被 `record_type` 选中的模型再次校验。这就是 `record_type` 和 `payload` 的实际衔接点。

### 3.6 `IngestAttachment`：只约定文件元数据

```python
class IngestAttachment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str
    object_id: str
    file_field: str
    usage: AttachmentUsage
    business_object_kind: str
    business_object_id: str
    bucket: str
    object_key: str
    content_type: str
    binding_id: str | None = None
    description: str | None = None
```

这里没有 `content` 字段，因为二进制文件不放进 JSON。几个容易混淆的字段分别表示：

| 字段 | 含义 | 示例 |
| --- | --- | --- |
| `object_id` | 平台内部的文件对象 ID | `OBJ-INGEST-DEMO-001-GEOM` |
| `file_field` | 在 multipart 中寻找哪一个文件 | `geometry_model_001` |
| `usage` | 文件的业务类别 | `geometry_model` |
| `business_object_id` | 文件属于哪个业务对象 | `PANEL-001` |
| `bucket/object_key` | 文件在 MinIO 的物理位置 | `aero-geometry/geometry/...` |
| `content_type` | 文件媒体类型 | `application/octet-stream` |

`object_key` 不能以 `.staging/` 开头，因为这个前缀被后端保留给临时上传对象。

### 3.7 批次级唯一性校验

`IngestManifest.validate_uniqueness()` 在写库前检查：

```text
records 和 attachments 中的 record_id 不能重复
attachment.object_id 不能重复
attachment.file_field 不能重复
attachment 的 bucket + object_key 不能重复
```

这里检查的是“同一个请求内部是否重复”。进入 `ingest_service._prepare_batch()` 后，还会查询 MySQL，检查这些 ID 或 MinIO 地址是否已经被其他批次占用。

`validate_uniqueness()` 的实现位置是 `backend/app/models/ingest.py` 中的 `IngestManifest` 类。

### 3.8 采集接口如何得到 `IngestManifest`

当前模拟器默认调用 `POST /api/ingest/events`，先解析 JSON-LD 事件；以下 V1/V2 普通 JSON 示例描述仍保留的 `/api/ingest/batches` 兼容入口。

#### 兼容普通 JSON：没有附件

采集器只发送 manifest JSON，请求类型是 `application/json`：

```text
HTTP JSON 请求
└─ manifest
   ├─ batch_id
   ├─ records
   └─ attachments = []
```

API 直接把整个 JSON 校验为 `IngestManifest`，文件字典保持为空：

```python
payload = IngestManifest.model_validate(await request.json())
file_payloads = {}
```

#### 兼容普通 JSON：带 3 个模拟附件

使用 `--with-files` 时，模拟器固定生成 3 个真实附件：

```text
quality_image_001       质量图片
process_document_001    工艺文档
geometry_model_001      产品数模
```

请求类型改为 `multipart/form-data`。一个请求中包含一段 manifest JSON 和 3 个文件部分：

```text
HTTP multipart 请求
├─ manifest                  JSON 文本，不是文件
├─ quality_image_001         文件二进制
├─ process_document_001      文件二进制
└─ geometry_model_001        文件二进制
```

`python-multipart` 在 `request.form()` 执行时拆开这四个部分。API 先取出 manifest 并校验：

```python
form = await request.form()
manifest_value = form.get("manifest")
payload = IngestManifest.model_validate_json(manifest_value)
```

然后遍历 3 个 `UploadFile`，读取文件内容并建立 `file_payloads`：

```python
for field_name, value in form.multi_items():
    if not isinstance(value, UploadFile):
        continue
    key = field_name if field_name != "files" else value.filename
    file_payloads[key] = {
        "filename": value.filename,
        "content_type": value.content_type or "application/octet-stream",
        "content": await value.read(),
    }
```

模拟器发送文件时使用统一字段名 `files`，并把 `file_field` 放在 filename 位置。例如：

```text
manifest 中：file_field = geometry_model_001
文件部分中：filename   = geometry_model_001
```

两者相等，后端才能确定这段二进制属于哪条附件元数据。`_validate_files()` 会拒绝缺少文件、额外文件、同名文件或空文件。

#### 转换后的共同业务处理

解析结束后，API 都调用同一个业务函数：

```python
ingest_batch(payload, file_payloads)
```

区别只在第二个参数：

```text
没有附件 → file_payloads = {}
带附件   → file_payloads 中有 3 个文件
```

当前代码使用 `await value.read()` 一次读完文件，适合模拟小文件。后续接入大型 STEP 数模时，应改为分块流式上传，避免整个文件同时占用 FastAPI 进程内存。

#### 当前正式入口：JSON-LD 事件文档

上下文从 `GET /api/ingest/events/context` 获取。提交根节点包含 `@id`、`@context`、`@type`、`ontologyVersion` 和 `@graph`。`@type` 使用完整 IRI，不使用 `ingest:` 简称。根 `@id` 用于标识整次提交和重试，不是业务批次编号。

`@graph` 中每项是一条事实或变化事件：`@id` 标识事件，`@type` 声明事件类别，`eventTime` 和来源字段记录发生时间及来源，`product`、`equipment`、`domain` 等 IRI 关系指向业务对象，`status`、`equipmentName` 等属性直接表达事实值。调用方不再提交 `records[]`、`record_type`、`business_key` 或 `payload`。

```json
{
  "@id": "urn:aircraft-assembly:ingest:submission:SUB-001",
  "@type": "urn:aircraft-assembly:ingest:EventDocument",
  "ontologyVersion": "DMO-V4",
  "@graph": [{
    "@id": "urn:aircraft-assembly:ingest:event:EVT-001",
    "@type": "urn:aircraft-assembly:ingest:EquipmentStatusEvent",
    "eventTime": "2026-11-12T10:00:00+08:00",
    "sourceSystem": "simulator",
    "sourceRecordId": "SRC-EQUIP-001",
    "product": {"@id": "urn:aircraft-assembly:ingest:entity:product:PANEL-001"},
    "equipment": {"@id": "urn:aircraft-assembly:ingest:entity:equipment:E-DRILL-02"},
    "status": "BUSY",
    "equipmentName": "Drilling Robot E-DRILL-02"
  }]
}
```

为便于阅读，示例省略了 `@context` 内容；真实请求必须放入上下文接口返回的完整对象。无附件时使用 `application/ld+json`；有附件时外层使用 `multipart/form-data`，`document` 字段放 JSON-LD 文本，二进制文件字段名与附件事件中的 `fileField` 相同。后端由 `jsonld_event_ingest_service.py` 展开本地上下文、校验事件类型/属性/对象关系，再映射到内部 Pydantic 模型和 MySQL 写入路由。旧 JSON-LD 批次外壳和解析器已移除；旧普通 JSON 批次接口仍保留。

### 3.9 从解析、路由到写入的完整过程

当前分类与路由不是一次判断完成，而是连续经过以下阶段。正式事件文档先在 `jsonld_event_ingest_service.py` 展开本地上下文并映射为内部模型；旧普通 JSON 则直接校验：

```mermaid
flowchart TD
    A["生成 HTTP 请求<br/>tools/simulate_ingest.py"] --> B["解析 JSON-LD 事件、兼容 JSON 或 multipart<br/>api/routes_ingest.py"]
    B -->|JSON-LD 事件| C["上下文展开与事件映射<br/>services/jsonld_event_ingest_service.py"]
    B -->|兼容 JSON| C2["Pydantic 契约校验<br/>models/ingest.py"]
    C --> C2
    C2 --> D["检查批次与记录幂等<br/>services/ingest_service.py"]
    D --> E["附件暂存并提交 MinIO<br/>services/ingest_service.py"]
    E --> F["按 record_type 路由并写 MySQL<br/>services/ingest_service.py"]
    F --> G["生成 entity_type、entity_id 和 Outbox<br/>services/ingest_service.py"]
    G --> H["领取 Outbox 并路由投影函数<br/>services/outbox_service.py"]
    H --> I["写入 Neo4j 实体与关系<br/>services/outbox_service.py"]
```

核心路由代码是：

```python
if record_type == "task_status":
    entity_type, entity_id, event_payload = _write_task_status(cursor, record)
elif record_type == "equipment_status":
    entity_type, entity_id, event_payload = _write_equipment_status(cursor, record)
elif record_type == "hole_quality":
    entity_type, entity_id, event_payload = _write_hole_quality(cursor, record)
elif record_type == "equipment_process_sample":
    entity_type, entity_id, event_payload = _write_process_sample(cursor, record)
else:
    entity_type, entity_id, event_payload = _write_planning_record(cursor, batch_id, record)

_insert_outbox(cursor, batch_id, record_id, entity_type, entity_id, "UPDATE", event_payload)
```

`_route_record()` 的实现位置是 `backend/app/services/ingest_service.py`。API 层完成请求解析后调用同一文件中的 `ingest_batch()`，再由 `ingest_batch()` 遍历 `records` 并调用 `_route_record()`。

四个基础类别由专用写入函数处理；其他十个 V4 规划类别由 `_write_planning_record()` 处理。Pydantic 已把输入限制为 14 个固定类别，未知类型在写库前就会被拒绝。

写入函数还负责把“输入分类”转换成“图投影分类”：

| 输入 `record_type` | MySQL 写入函数 | 返回 `entity_type` | 返回 `entity_id` 来源 |
| --- | --- | --- | --- |
| `task_status` | `_write_task_status()` | `Task` | `business_key.task_id` |
| `equipment_status` | `_write_equipment_status()` | `Equipment` | `business_key.equipment_id` |
| `hole_quality` | `_write_hole_quality()` | `HoleFeature` | `domain_id:hole_id` |
| `equipment_process_sample` | `_write_process_sample()` | `ProcessSampleSummary` | `business_key.domain_id` |

例如过程采样会完整写入 MySQL 的 `equipment_process_samples`，但是返回 `ProcessSampleSummary + domain_id`。因此 Neo4j 更新的是任务域上的最新采样摘要，而不是为每个采样点创建节点。

Outbox 同步器领取事件以后，在 `backend/app/services/outbox_service.py` 的 `_apply_event_transaction()` 中根据 `entity_type` 选择 Neo4j 投影函数：

```python
entity_type = event["entity_type"]
if entity_type == "Task":
    _project_task(tx, event, payload, version_id)
elif entity_type == "Equipment":
    _project_equipment(tx, event, payload, version_id)
elif entity_type == "HoleFeature":
    _project_hole(tx, event, payload, version_id)
elif entity_type == "ProcessSampleSummary":
    _project_sample_summary(tx, event, payload, version_id)
else:
    if entity_type == "AttachmentBinding":
        _project_attachment(tx, event, payload, version_id)

mapping_result = project_event_from_mappings(
    tx,
    event,
    version_id,
    mapping_bundle,
)
```

前半部分是当前五类核心实体的固定投影路由，`project_event_from_mappings()` 则继续执行当前本体版本中与该事件匹配的配置化类映射和关系映射。

## 4. Neo4j 语义分类

当前 outbox 支持：

```text
Task
Equipment
HoleFeature
ProcessSampleSummary
AttachmentBinding
以及由 DMO-V4 当前版本类/关系映射配置的规划实体
```

投影位置：`backend/app/services/outbox_service.py`。

## 5. 分类校验与幂等

写入前检查：

- `record_type` 是否属于允许集合。
- `payload` 是否符合对应模型。
- `event_time` 是否包含时区。
- 孔质量和过程采样是否提供 `hole_id`。
- 批次内 `record_id` 是否唯一。
- 附件 `object_id`、`file_field` 和 `bucket/object_key` 是否唯一。
- multipart 文件是否与 manifest 一一对应。

主要幂等键：

| 对象 | 幂等依据 |
| --- | --- |
| 记录 | `record_id` |
| 批次 | `batch_id + manifest_sha256` |
| outbox | `event_key` |
| MinIO 位置 | `bucket + object_key` |

## 6. 模拟器当前生成的分类

`tools/simulate_ingest.py` 每批生成：

```text
1 条 task_status
1 条 equipment_status
N 条 hole_quality
N 条 equipment_process_sample
```

使用 `--with-files` 时再生成：

```text
1 个 quality_image，绑定到孔
1 个 process_document，绑定到任务域
1 个 geometry_model，绑定到产品批次
```

例如 `--records 3 --with-files` 会得到 8 条结构化记录和 3 条附件记录，共 11 条采集记录。

使用 `--planning` 时，模拟器会生成固定的 DMO-V4 规划事件文档；它包含装配对象、对象关系、多对象操作、工序依赖、参数/资源数据、候选事实，以及数模和工艺文档两个二进制附件。

## 7. 当前边界

### 7.1 已实现

- 固定 `record_type` 分类和强字段校验。
- 稳定业务键和业务归属。
- 结构化记录与文件分流。
- 文件用途与存储位置解耦。
- MySQL 到 Neo4j 的明确语义投影。
- 分类级幂等和一致性检查。

### 7.2 尚未实现

- `record_type` 到存储策略的配置化注册表。
- `business_object_kind` 的受控枚举或分类字典。
- 敏感等级、保密等级和访问级别。
- 数据保留期限、归档和删除策略。
- 基于文件内容的自动分类或内容解析。
- 独立 Schema Registry 和多版本兼容策略。
- 字段级数据质量等级和质量规则配置。

当前方法应准确描述为：

> 系统采用由采集端显式声明类别、由 Pydantic 固定字段契约、由后端规则路由三库、由 outbox 生成 Neo4j 语义投影的数据分类方法。该方法分类确定、校验严格、路由可追踪，但分类规则目前仍主要固化在代码中，尚未升级为完整的数据治理分类中心。

## 8. 后续完善方向

下一阶段可增加统一的数据类型注册表：

```text
data_type_registry
├─ record_type
├─ schema_version
├─ payload_schema
├─ business_category
├─ mysql_target
├─ neo4j_entity_type
├─ retention_policy
├─ index_policy
├─ sensitivity_level
└─ enabled
```

分类流程可从 Python `if/elif` 逐步升级为“分类注册表 + Schema Registry + 策略执行器”，同时保留当前确定 JSON 和强校验的优点。

### 8.1 本体驱动采集契约的设想

当前的 `RecordType`、`BusinessKey` 和 14 种 Payload 都固定写在 `models/ingest.py` 中。未来可以让本体和映射配置共同描述这些内容：

```text
本体类及采集映射
├─ 可采集的数据类别 → 生成允许的 record_type
├─ 标识属性          → 生成 business_key 字段
├─ 数据属性与约束     → 生成 payload 字段、类型和必填规则
├─ MySQL 映射         → 选择目标表和字段
└─ 图映射            → 生成 entity_type 和关系投影规则
```

例如，本体中的 `Equipment` 类可以声明 `equipment_id` 是标识属性，`status`、`equipment_name` 和 `capability` 是可采集数据属性。系统读取本体及采集映射后，可以生成对应的 JSON Schema 或 Pydantic 模型，不再手工修改 `RecordType` 和 `EquipmentStatusPayload`。

本体本身主要表达“有哪些类、属性和关系”，目标表、字段名和写入方式仍需要配套的采集映射配置。最终目标是：新增一个本体类并补充映射后，系统自动生成输入校验、业务键要求、MySQL 路由和 Neo4j 增量投影规则。
