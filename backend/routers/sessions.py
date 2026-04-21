from fastapi import APIRouter
import httpx
from backend.config import settings

router = APIRouter(prefix="/api", tags=["sessions"])


@router.get("/sessions")
async def list_sessions(year: int = 2024):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{settings.openf1_base_url}/sessions",
            params={"year": year},
        )
        resp.raise_for_status()
        return resp.json()
