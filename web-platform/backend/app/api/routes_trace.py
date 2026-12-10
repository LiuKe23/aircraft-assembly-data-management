from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.services.trace_service import image_object_bytes, product_options, product_trace, task_options, task_trace

router = APIRouter(prefix="/api/trace", tags=["trace"])


@router.get("/task/{task_id}")
def get_task_trace(task_id: str):
    return task_trace(task_id)


@router.get("/tasks")
def get_tasks():
    return task_options()


@router.get("/products")
def get_products(version_id: str | None = None):
    return product_options(version_id)


@router.get("/product/{product_id}")
def get_product_trace(product_id: str, version_id: str | None = None):
    try:
        return product_trace(product_id, version_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/image/{object_id}")
def get_trace_image(object_id: str):
    try:
        data, content_type, object_key = image_object_bytes(object_id)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f'inline; filename="{object_key.split("/")[-1]}"'},
    )
