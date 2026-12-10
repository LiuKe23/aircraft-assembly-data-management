# 飞机装配数据统一 JSON-LD 输入契约

正式输入直接描述产品、工序、设备状态和文件版本。产品 Excel 和设备原始记录由上游整理为 JSON-LD；平台不直接读取 Excel，也不解析 PDF 正文或 STEP 几何。

## 1. 文档结构

- `@context` 定义术语、对象标识前缀和引用类型。新格式必须使用本地完整上下文，可从 `GET /api/ingest/events/context` 取得上下文对象。下方两份示例已内嵌，不接受远程上下文。
- 根 `@id` 是提交标识，例如 `submission:OBJECT-ASSEMBLY-001`。相同标识与相同内容（包括文件字节）重试时返回已有结果；同一标识换内容返回 `409`。
- `ontologyVersion` 固定为 `DMO-V4`。这是术语版本。`@graph` 是非空节点数组，节点顺序不决定写入顺序。
- 每个节点必须有 `@id` 和表中的单个 `@type`。对象编号用对应前缀表达；也可用上下文展开后的完整 IRI。对象引用用 `{ "@id": "part:DEMO-PART-01" }` 。引用的节点须在同一份 `@graph` 声明。对象标识要稳定，不用显示名称作标识。

## 2. 节点字段

| `@type` | `@id` 前缀 | 必填字段（除 `@id`、`@type`） | 说明 |
| --- | --- | --- | --- |
| `Product` | `product:` | `name`、`rootAssembly` | 指向本产品装配体根节点。 |
| `Assembly` | `assembly:` | `name` | 可选 `hasPart`，是子装配体或零件引用数组。 |
| `Part` | `part:` | `name` | 应位于恰好一棵产品结构中。 |
| `ProcessOperation` | `operation:` | `name`、`operationType`、`operatesOn`、`requiresResource` | 后两项分别是同一产品的零件引用数组、设备引用数组。 |
| `Equipment` | `eq:` | `name` | 声明设备身份，不代表当前状态。 |
| `ResourceStatusSnapshot` | `snapshot:` | `equipment`、`status`、`observedAt`、`expiresAt` | `equipment` 引用设备；时间使用带时区的日期时间，`expiresAt` 晚于 `observedAt`。每次新观测使用新的快照 ID。 |
| `EngineeringAssetVersion` | `asset:` | `assetKind`、`assetId`、`assetVersionCode`、`about`、`applicableTo`、`fileField`、`contentType` | `name` 可选；`assetId` 表示哪份文件，`assetVersionCode` 表示工程版本。节点 ID 标识具体版本，不能用另一个节点 ID 覆盖已登记的同一资产版本。 |

- 工艺 PDF：`assetKind` 为 `PROCESS_DOCUMENT`、`contentType` 为 `application/pdf`，`about` 指向归属工序，`applicableTo` 指向适用零件。
- 产品 STEP 数模：`assetKind` 为 `DIGITAL_MODEL`、`contentType` 为 `model/step`，`about` 和 `applicableTo` 指向产品或零件。同一文件版本内部的适用范围与归属应在同一产品内。
- `applicableTo` 是非空数组；`fileField` 是该文档中唯一的上传文件字段名。只向平台提供 `assetVersionCode`；上下文仍复用已有术语 IRI。

## 3. 只提交设备状态

向 `POST /api/ingest/events` 发送 `Content-Type: application/ld+json`。状态文档不需要产品、工序或文件。示例使用固定观测时间，以便重复验证；实际采集应传真实时间。

```json
{
  "@context": {
    "@version": 1.1,
    "@vocab": "http://example.org/aircraft-assembly#",
    "product": {"@id": "urn:aircraft-assembly:ingest:object:product:", "@prefix": true},
    "assembly": {"@id": "urn:aircraft-assembly:ingest:object:assembly:", "@prefix": true},
    "part": {"@id": "urn:aircraft-assembly:ingest:object:part:", "@prefix": true},
    "operation": {"@id": "urn:aircraft-assembly:ingest:object:operation:", "@prefix": true},
    "eq": {"@id": "urn:aircraft-assembly:ingest:object:equipment:", "@prefix": true},
    "snapshot": {"@id": "urn:aircraft-assembly:ingest:object:snapshot:", "@prefix": true},
    "asset": {"@id": "urn:aircraft-assembly:ingest:object:asset:", "@prefix": true},
    "submission": {"@id": "urn:aircraft-assembly:ingest:submission:", "@prefix": true},
    "ontologyVersion": {"@id": "urn:aircraft-assembly:ingest:ontologyVersion"},
    "fileField": {"@id": "urn:aircraft-assembly:ingest:fileField"},
    "contentType": {"@id": "urn:aircraft-assembly:ingest:contentType"},
    "assetVersionCode": {"@id": "urn:aircraft-assembly:ingest:versionCode"},
    "about": {"@id": "http://example.org/aircraft-assembly#about", "@type": "@id"},
    "applicableTo": {"@id": "http://example.org/aircraft-assembly#applicableTo", "@type": "@id", "@container": "@set"},
    "equipment": {"@id": "http://example.org/aircraft-assembly#equipment", "@type": "@id"},
    "hasPart": {"@id": "http://example.org/aircraft-assembly#hasPart", "@type": "@id", "@container": "@set"},
    "operatesOn": {"@id": "http://example.org/aircraft-assembly#operatesOn", "@type": "@id", "@container": "@set"},
    "requiresResource": {"@id": "http://example.org/aircraft-assembly#requiresResource", "@type": "@id", "@container": "@set"},
    "rootAssembly": {"@id": "http://example.org/aircraft-assembly#rootAssembly", "@type": "@id"},
    "observedAt": {"@id": "http://example.org/aircraft-assembly#observedAt", "@type": "http://www.w3.org/2001/XMLSchema#dateTime"},
    "expiresAt": {"@id": "http://example.org/aircraft-assembly#expiresAt", "@type": "http://www.w3.org/2001/XMLSchema#dateTime"}
  },
  "@id": "submission:OBJECT-STATUS-001",
  "ontologyVersion": "DMO-V4",
  "@graph": [
    {
      "@id": "eq:DEMO-DRILL-02",
      "@type": "Equipment",
      "name": "制孔设备"
    },
    {
      "@id": "snapshot:OBJECT-DRILL-STATE-001",
      "@type": "ResourceStatusSnapshot",
      "equipment": {
        "@id": "eq:DEMO-DRILL-02"
      },
      "status": "FAULT",
      "observedAt": "2026-11-15T10:15:00+08:00",
      "expiresAt": "2026-11-15T11:15:00+08:00"
    }
  ]
}
```

## 4. 同一装配对象关联四类输入

下例把产品 Excel 中的编号组织成产品、装配体、零件和工序。工序关联设备，工艺 PDF 归属工序且适用于该零件，STEP 数模描述该零件。

```json
{
  "@context": {
    "@version": 1.1,
    "@vocab": "http://example.org/aircraft-assembly#",
    "product": {"@id": "urn:aircraft-assembly:ingest:object:product:", "@prefix": true},
    "assembly": {"@id": "urn:aircraft-assembly:ingest:object:assembly:", "@prefix": true},
    "part": {"@id": "urn:aircraft-assembly:ingest:object:part:", "@prefix": true},
    "operation": {"@id": "urn:aircraft-assembly:ingest:object:operation:", "@prefix": true},
    "eq": {"@id": "urn:aircraft-assembly:ingest:object:equipment:", "@prefix": true},
    "snapshot": {"@id": "urn:aircraft-assembly:ingest:object:snapshot:", "@prefix": true},
    "asset": {"@id": "urn:aircraft-assembly:ingest:object:asset:", "@prefix": true},
    "submission": {"@id": "urn:aircraft-assembly:ingest:submission:", "@prefix": true},
    "ontologyVersion": {"@id": "urn:aircraft-assembly:ingest:ontologyVersion"},
    "fileField": {"@id": "urn:aircraft-assembly:ingest:fileField"},
    "contentType": {"@id": "urn:aircraft-assembly:ingest:contentType"},
    "assetVersionCode": {"@id": "urn:aircraft-assembly:ingest:versionCode"},
    "about": {"@id": "http://example.org/aircraft-assembly#about", "@type": "@id"},
    "applicableTo": {"@id": "http://example.org/aircraft-assembly#applicableTo", "@type": "@id", "@container": "@set"},
    "equipment": {"@id": "http://example.org/aircraft-assembly#equipment", "@type": "@id"},
    "hasPart": {"@id": "http://example.org/aircraft-assembly#hasPart", "@type": "@id", "@container": "@set"},
    "operatesOn": {"@id": "http://example.org/aircraft-assembly#operatesOn", "@type": "@id", "@container": "@set"},
    "requiresResource": {"@id": "http://example.org/aircraft-assembly#requiresResource", "@type": "@id", "@container": "@set"},
    "rootAssembly": {"@id": "http://example.org/aircraft-assembly#rootAssembly", "@type": "@id"},
    "observedAt": {"@id": "http://example.org/aircraft-assembly#observedAt", "@type": "http://www.w3.org/2001/XMLSchema#dateTime"},
    "expiresAt": {"@id": "http://example.org/aircraft-assembly#expiresAt", "@type": "http://www.w3.org/2001/XMLSchema#dateTime"}
  },
  "@id": "submission:OBJECT-ASSEMBLY-001",
  "ontologyVersion": "DMO-V4",
  "@graph": [
    {
      "@id": "product:DEMO-PANEL-001",
      "@type": "Product",
      "name": "壁板产品",
      "rootAssembly": {
        "@id": "assembly:DEMO-ASSY-001"
      }
    },
    {
      "@id": "assembly:DEMO-ASSY-001",
      "@type": "Assembly",
      "name": "壁板装配体",
      "hasPart": [
        {
          "@id": "part:DEMO-PART-01"
        }
      ]
    },
    {
      "@id": "part:DEMO-PART-01",
      "@type": "Part",
      "name": "壁板零件"
    },
    {
      "@id": "operation:DEMO-OP-DRILL-01",
      "@type": "ProcessOperation",
      "name": "制孔",
      "operationType": "DRILL",
      "operatesOn": [
        {
          "@id": "part:DEMO-PART-01"
        }
      ],
      "requiresResource": [
        {
          "@id": "eq:DEMO-DRILL-02"
        }
      ]
    },
    {
      "@id": "eq:DEMO-DRILL-02",
      "@type": "Equipment",
      "name": "制孔设备"
    },
    {
      "@id": "snapshot:OBJECT-ASSEMBLY-DRILL-STATE-001",
      "@type": "ResourceStatusSnapshot",
      "equipment": {
        "@id": "eq:DEMO-DRILL-02"
      },
      "status": "FAULT",
      "observedAt": "2026-11-15T10:15:00+08:00",
      "expiresAt": "2026-11-15T11:15:00+08:00"
    },
    {
      "@id": "asset:DEMO-DRILL-DOC-V2",
      "@type": "EngineeringAssetVersion",
      "assetKind": "PROCESS_DOCUMENT",
      "assetId": "DEMO-DRILL-DOC",
      "assetVersionCode": "V2",
      "name": "制孔工艺文件",
      "about": {
        "@id": "operation:DEMO-OP-DRILL-01"
      },
      "applicableTo": [
        {
          "@id": "part:DEMO-PART-01"
        }
      ],
      "fileField": "process_pdf",
      "contentType": "application/pdf"
    },
    {
      "@id": "asset:DEMO-PART-MODEL-V1",
      "@type": "EngineeringAssetVersion",
      "assetKind": "DIGITAL_MODEL",
      "assetId": "DEMO-PART-MODEL",
      "assetVersionCode": "V1",
      "name": "壁板零件数模",
      "about": {
        "@id": "part:DEMO-PART-01"
      },
      "applicableTo": [
        {
          "@id": "part:DEMO-PART-01"
        }
      ],
      "fileField": "digital_model",
      "contentType": "model/step"
    }
  ]
}
```

向同一接口发送 `multipart/form-data`。一个请求包含三部分：

| 字段名 | 内容 |
| --- | --- |
| `document` | 上面的完整 JSON-LD 文本。 |
| `process_pdf` | `drill.pdf` 原始字节，媒体类型 `application/pdf`。 |
| `digital_model` | `part-01.step` 原始字节，媒体类型 `model/step`。 |

例如将 JSON-LD 放在 `assembly.json`，PDF 和 STEP 放在同一目录后，使用 PowerShell：

```powershell
curl.exe "http://127.0.0.1:8010/api/ingest/events" `
  --form "document=<assembly.json;type=application/ld+json" `
  --form "process_pdf=@drill.pdf;type=application/pdf" `
  --form "digital_model=@part-01.step;type=model/step"
```

统一的是结构化描述，不是传输方法。带文件时由 `fileField` 配对文件原件，不使用 Base64，也不在文档中指定 MinIO 地址。[multipart/form-data 规范](https://www.rfc-editor.org/rfc/rfc7578.html)

## 5. 当前实现与兼容

- 外部文档校验后，后端把对象、关系、观测和文件转换为现有写入记录，沿用 MySQL 事务、MinIO 补偿和 Outbox；外部不必组织内部同步事件。Neo4j 仍按活动本体的已有映射投影，不保证输入中的每种关系都成为一条同名图边。
- 旧模拟器内嵌的 `EventDocument` 和普通 JSON 批次接口仍可使用。新接入使用本文档格式；上下文接口只返回新版对象格式的本地上下文。
