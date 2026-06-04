from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime
from pathlib import Path

from minio import Minio


ROOT = Path(__file__).resolve().parent
OBJECT_ROOT = ROOT / "minio_objects"
INDEX_OUT = ROOT / "minio_objects_index.json"

ENDPOINT = os.getenv("DEMO_MINIO_ENDPOINT", "localhost:9000")
ACCESS_KEY = os.getenv("DEMO_MINIO_ACCESS_KEY", "minio")
SECRET_KEY = os.getenv("DEMO_MINIO_SECRET_KEY", "12345678")
BUCKETS = os.getenv("DEMO_MINIO_BUCKETS", "aero-images,aero-docs,aero-geometry,aero-ontology").split(",")


def safe_name(value: str) -> str:
    cleaned = re.sub(r'[<>:"\\|?*\x00-\x1f]+', "_", value).strip(" .")
    return cleaned[:120] or "object"


def object_backup_path(bucket: str, object_key: str) -> Path:
    digest = hashlib.sha256(f"{bucket}/{object_key}".encode("utf-8")).hexdigest()[:16]
    basename = safe_name(Path(object_key).name)
    return OBJECT_ROOT / safe_name(bucket) / f"{digest}_{basename}"


def main() -> None:
    client = Minio(ENDPOINT, access_key=ACCESS_KEY, secret_key=SECRET_KEY, secure=False)
    OBJECT_ROOT.mkdir(parents=True, exist_ok=True)

    index = {
        "snapshot": "v0.2_demo",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "endpoint": ENDPOINT,
        "objects": [],
    }

    for raw_bucket in BUCKETS:
        bucket = raw_bucket.strip()
        if not bucket or not client.bucket_exists(bucket):
            continue
        for item in client.list_objects(bucket, recursive=True):
            target = object_backup_path(bucket, item.object_name)
            target.parent.mkdir(parents=True, exist_ok=True)
            client.fget_object(bucket, item.object_name, str(target))
            stat = client.stat_object(bucket, item.object_name)
            index["objects"].append(
                {
                    "bucket": bucket,
                    "object_key": item.object_name,
                    "local_path": target.relative_to(ROOT).as_posix(),
                    "size": stat.size,
                    "etag": stat.etag,
                    "content_type": stat.content_type,
                    "last_modified": stat.last_modified.isoformat() if stat.last_modified else None,
                }
            )

    INDEX_OUT.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"downloaded {len(index['objects'])} objects into {OBJECT_ROOT}")
    print(f"wrote {INDEX_OUT}")


if __name__ == "__main__":
    main()
