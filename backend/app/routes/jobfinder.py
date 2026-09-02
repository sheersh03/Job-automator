"""On-demand job search across all integrations (Adzuna/Himalayas/ATS/Braintrust/…).
Prep-only: inserts discovered rows + auto-CVs the top matches. Nothing applied.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.services.scheduler import run_search

router = APIRouter(prefix="/jobfinder", tags=["jobfinder"])


class SearchRequest(BaseModel):
    query: str
    location: str | None = None


@router.post("/search")
async def search(req: SearchRequest):
    q = (req.query or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="query is required")
    return await run_search(q, req.location)
