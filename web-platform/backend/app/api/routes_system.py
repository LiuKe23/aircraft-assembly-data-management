from fastapi import APIRouter

from app.services.system_service import status

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/status")
def get_status():
    return status()
