from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

from minio import Minio


OUT = Path(__file__).with_name("minio_manifest.json")
ENDPOINT = os.getenv("DEMO_MINIO_ENDPOINT", "localhost:9000")
ACCESS_KEY = os.getenv("DEMO_MINIO_ACCESS_KEY", "minio")
SECRET_KEY = os.getenv("DEMO_MINIO_SECRET_KEY", "12345678")
BUCKETS = os.getenv("DEMO_MINIO_BUCKETS", "aero-images,aero-docs,aero-geometry,aero-ontology").split(",")


def main() -> None:
    client = Minio(ENDPOINT, access_key=ACCESS_KEY, secret_key=SECRET_KEY, secure=False)
    result = {
        "snapshot": "v0.2_demo",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "endpoint": ENDPOINT,
        "buckets": [],
    }
    for bucket in BUCKETS:
        bucket = bucket.strip()
        if not bucket:
            continue
        if not client.bucket_exists(bucket):
            result["buckets"].append({"bucket": bucket, "exists": False, "objects": []})
            continue
        objects = []
        for item in client.list_objects(bucket, recursive=True):
            stat = client.stat_object(bucket, item.object_name)
            objects.append(
                {
                    "object_key": item.object_name,
                    "size": stat.size,
                    "etag": stat.etag,
                    "content_type": stat.content_type,
                    "last_modified": stat.last_modified.isoformat() if stat.last_modified else None,
                }
            )
        result["buckets"].append({"bucket": bucket, "exists": True, "objects": objects})
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
