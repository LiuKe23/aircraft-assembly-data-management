from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

from app.services.ontology_service import activate_version  # noqa: E402
from app.services.ontology_v4_release_service import prepare_dmo_v4  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Preflight and rebuild DMO-V4 without changing DMO-V3.")
    parser.add_argument("--confirm", action="store_true", help="显式确认创建/重建 DMO-V4")
    parser.add_argument("--activate", action="store_true", help="仅在预检、投影和 Outbox 检查均通过后激活")
    args = parser.parse_args()
    if not args.confirm:
        parser.error("--confirm is required")
    result = prepare_dmo_v4(confirm=True)
    if args.activate and result.get("activation_readiness", {}).get("ok"):
        result["activation"] = activate_version("DMO-V4", confirm=True)
        result["activated"] = bool(result["activation"].get("ok"))
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
