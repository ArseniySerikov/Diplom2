from fastapi import APIRouter

from app.config import get_settings
from app.services.qdrant_service import get_client, ensure_collection

router = APIRouter()


@router.get("/healthz")
async def healthz() -> dict:
    s = get_settings()
    client = get_client()
    try:
        ensure_collection(client)
        return {"ok": True, "qdrant": "up", "collection": s.qdrant_collection}
    except Exception as e:
        return {"ok": False, "error": str(e)}
