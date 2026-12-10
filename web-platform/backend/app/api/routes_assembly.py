from __future__ import annotations

from fastapi import APIRouter

from app.services.assembly_data_service import get_assembly_dashboard


router = APIRouter(prefix="/api/assembly", tags=["assembly-data"])


@router.get("/dashboard")
def assembly_dashboard():
    return get_assembly_dashboard()
