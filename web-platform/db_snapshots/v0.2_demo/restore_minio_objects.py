from __future__ import annotations

import json
import os
from pathlib import Path

from minio import Minio


ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "minio_objects_index.json"

ENDPOINT = os.getenv("DEMO_MINIO_ENDPOINT", "localhost:9000")
ACCESS_KEY = os.getenv("DEMO_MINIO_ACCESS_KEY", "minio")
SECRET_KEY = os.getenv("DEMO_MINIO_SECRET_KEY", "12345678")


def main() -> None:
    data = json.loads(INDEX.read_text(encoding="utf-8"))
    client = Minio(ENDPOINT, access_key=ACCESS_KEY, secret_key=SECRET_KEY, secure=False)

    restored = 0
    for item in data.get("objects", []):
        bucket = item["bucket"]
        object_key = item["object_key"]
        source = ROOT / item["local_path"]
        if not source.exists():
            raise FileNotFoundError(source)
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)
        client.fput_object(
            bucket,
            object_key,
            str(source),
            content_type=item.get("content_type") or "application/octet-stream",
        )
        restored += 1

    print(f"restored {restored} MinIO objects to {ENDPOINT}")


if __name__ == "__main__":
    main()
