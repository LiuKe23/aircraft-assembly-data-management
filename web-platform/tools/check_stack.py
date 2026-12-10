from __future__ import annotations

import argparse
import json
import socket
import sys
from pathlib import Path
from urllib import request
from urllib.error import URLError
from urllib.parse import urlparse


BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings


def configured_targets() -> list[tuple[str, str, int]]:
    neo4j = urlparse(settings.neo4j_uri)
    minio_parts = settings.minio_endpoint.rsplit(":", 1)
    return [
        ("MySQL", settings.mysql_host, settings.mysql_port),
        ("Neo4j", neo4j.hostname or "localhost", neo4j.port or 7687),
        (
            "MinIO",
            minio_parts[0],
            int(minio_parts[1]) if len(minio_parts) == 2 and minio_parts[1].isdigit() else 9000,
        ),
    ]


def tcp_ready(host: str, port: int, timeout: float) -> tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True, "listening"
    except OSError as exc:
        return False, str(exc)


def http_ready(url: str, timeout: float) -> tuple[bool, str]:
    try:
        with request.urlopen(url, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            return 200 <= response.status < 400, body[:200]
    except (OSError, URLError) as exc:
        return False, str(exc)


def main() -> None:
    parser = argparse.ArgumentParser(description="Check local data-platform dependencies and application services.")
    parser.add_argument("--backend-url", default="http://127.0.0.1:8010")
    parser.add_argument("--frontend-url", default="http://127.0.0.1:5173")
    parser.add_argument("--require-apps", action="store_true", help="Fail when backend or frontend is not running.")
    parser.add_argument("--timeout", type=float, default=1.5)
    args = parser.parse_args()

    results: list[dict[str, object]] = []
    for name, host, port in configured_targets():
        ok, detail = tcp_ready(host, port, args.timeout)
        results.append({"name": name, "target": f"{host}:{port}", "ok": ok, "detail": detail})

    for name, url in (("FastAPI", f"{args.backend_url.rstrip('/')}/"), ("Vue", args.frontend_url)):
        ok, detail = http_ready(url, args.timeout)
        results.append({"name": name, "target": url, "ok": ok, "detail": detail})

    print(json.dumps(results, ensure_ascii=False, indent=2))
    infrastructure_ok = all(bool(item["ok"]) for item in results[:3])
    applications_ok = all(bool(item["ok"]) for item in results[3:])
    if not infrastructure_ok or (args.require_apps and not applications_ok):
        sys.exit(1)


if __name__ == "__main__":
    main()
