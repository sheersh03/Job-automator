from fastapi import APIRouter, Query
from app.services.scheduler import (
    get_scheduler_status,
    set_scheduler_interval,
    run_once_now,
)

router = APIRouter(prefix="/scheduler", tags=["scheduler"])

@router.get("/status")
def status():
    return get_scheduler_status()

@router.post("/interval")
def update_interval(seconds: int = Query(..., ge=60)):
    set_scheduler_interval(seconds)
    return {"ok": True, "interval_seconds": seconds}

@router.post("/run-once")
async def run_once():
    await run_once_now()
    return {"ok": True}
