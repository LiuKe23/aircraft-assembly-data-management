from __future__ import annotations

from fastapi import APIRouter

from app.services.assembly_data_service import append_equipment_process_samples, get_assembly_dashboard


router = APIRouter(prefix="/api/assembly", tags=["assembly-data"])


@router.get("/dashboard")
def assembly_dashboard():
    return get_assembly_dashboard()


@router.post("/refresh-samples")
def refresh_samples():
    result = append_equipment_process_samples()
    dashboard = get_assembly_dashboard()
    return {
        "ok": True,
        "message": f"已新增 {result['inserted']} 条 MySQL 过程采样数据",
        "result": result,
        "dashboard": dashboard,
    }
