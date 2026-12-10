from __future__ import annotations

from app.db.migrations import apply_migrations, migration_status


if __name__ == "__main__":
    applied = apply_migrations()
    print({"applied": applied, "status": migration_status()})
