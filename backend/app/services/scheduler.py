import asyncio
from datetime import datetime
from typing import Optional, Dict, Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.core.config import get_settings
from app.models import ApplicationLog
from .discovery.base import discover_for_all
from .applier import simulate_apply

settings = get_settings()
_scheduler: Optional[AsyncIOScheduler] = None
_last_run: Optional[datetime] = None
_last_summary: Optional[Dict[str, Any]] = None


def _job_has_required_fields(job: Dict[str, Any]) -> bool:
    url = job.get("url") or job.get("job_url")
    job_id = job.get("external_id") or job.get("job_id")
    portal = job.get("portal") or job.get("source")
    return bool(url and job_id and portal)


def _already_applied(db: Session, job: Dict[str, Any]) -> bool:
    job_id = job.get("external_id") or job.get("job_id")
    portal = job.get("portal") or job.get("source")
    if not job_id or not portal:
        return False
    exists = (
        db.query(ApplicationLog.id)
        .filter(
            ApplicationLog.portal == portal,
            ApplicationLog.job_id == job_id,
            ApplicationLog.status == "submitted",
        )
        .first()
    )
    return exists is not None

async def _run_cycle():
    global _last_run, _last_summary
    db: Session = SessionLocal()
    try:
        jobs = await discover_for_all(db)

        applied = 0
        duplicates = 0
        invalid = 0

        for job in jobs:
            if not _job_has_required_fields(job):
                invalid += 1
                continue
            if _already_applied(db, job):
                duplicates += 1
                continue
            simulate_apply(db, job)
            applied += 1

        _last_run = datetime.utcnow()
        _last_summary = {
            "applied": applied,
            "duplicates": duplicates,
            "invalid": invalid,
            "total": len(jobs),
        }
    finally:
        db.close()

def start_scheduler():
    global _scheduler
    if _scheduler:
        return _scheduler

    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(
        _run_cycle,
        "interval",
        seconds=settings.SCHEDULER_INTERVAL_SECONDS,
        id="jobagent-cycle",
    )
    scheduler.start()
    _scheduler = scheduler
    return scheduler

async def run_once_now():
    await _run_cycle()

def get_scheduler_status() -> Dict[str, Any]:
    return {
        "running": bool(_scheduler and _scheduler.running),
        "interval_seconds": settings.SCHEDULER_INTERVAL_SECONDS,
        "interval_minutes": settings.SCHEDULER_INTERVAL_SECONDS // 60,
        "last_run": _last_run,
        "last_summary": _last_summary,
    }

def set_scheduler_interval(seconds: int):
    global _scheduler
    seconds = max(60, seconds)
    settings.SCHEDULER_INTERVAL_SECONDS = seconds
    if _scheduler:
        job = _scheduler.get_job("jobagent-cycle")
        if job:
            job.reschedule(trigger="interval", seconds=seconds)
