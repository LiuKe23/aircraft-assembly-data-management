from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_ROOT))

from app.db.migrations import apply_migrations  # noqa: E402
from app.services.ontology_release_service import prepare_dmo_v3  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish and validate the DMO-V3 ontology revision.")
    parser.add_argument("--confirm", action="store_true", help="Confirm creation or update of DMO-V3.")
    args = parser.parse_args()
    if not args.confirm:
        parser.error("--confirm is required")
    migrations = apply_migrations()
    result = prepare_dmo_v3(confirm=True)
    print(json.dumps({"migrations": migrations, **result}, ensure_ascii=False, indent=2, default=str))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
