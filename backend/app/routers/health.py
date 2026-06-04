"""Health-check endpoint."""

import httpx
from fastapi import APIRouter

from app.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Check health of all dependent services."""
    services = {}

    # Check LibreTranslate
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{settings.LIBRE_TRANSLATE_URL}/languages")
            services["libretranslate"] = "healthy" if resp.status_code == 200 else "unhealthy"
    except Exception:
        services["libretranslate"] = "unhealthy"

    # Check PaddleOCR
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{settings.PADDLEOCR_URL}/health")
            services["paddleocr"] = "healthy" if resp.status_code == 200 else "unhealthy"
    except Exception:
        services["paddleocr"] = "unhealthy"

    # Check MinIO
    try:
        from app.services.storage import get_storage
        storage = get_storage()
        storage.client.list_buckets()
        services["minio"] = "healthy"
    except Exception:
        services["minio"] = "unhealthy"

    overall = all(v == "healthy" for v in services.values())

    return {
        "status": "ok" if overall else "degraded",
        "services": services,
    }
