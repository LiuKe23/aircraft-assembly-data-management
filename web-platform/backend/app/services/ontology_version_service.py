from __future__ import annotations

from typing import Any

from app.services.legacy.data_access import run_cypher


def active_version() -> dict[str, Any]:
    rows = run_cypher(
        """
        MATCH (v:OntologyVersion {status:'ACTIVE'})
        RETURN v.version_id AS version_id, v.status AS status,
               v.description AS description, toString(v.updated_at) AS updated_at
        ORDER BY v.version_id
        """
    )
    if len(rows) != 1:
        raise RuntimeError(f"本体活动版本数量必须为 1，当前为 {len(rows)}。")
    return {"ok": True, **rows[0]}


def resolve_version(version_id: str | None = None) -> str:
    requested = str(version_id or "").strip()
    if not requested:
        return str(active_version()["version_id"])
    rows = run_cypher(
        """
        MATCH (v:OntologyVersion {version_id:$version_id})
        RETURN v.version_id AS version_id
        """,
        version_id=requested,
    )
    if not rows:
        raise ValueError(f"本体版本 {requested} 不存在。")
    return requested
