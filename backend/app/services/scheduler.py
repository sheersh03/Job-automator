import asyncio
import re
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.core.config import get_settings
from app.models import ApplicationLog
from .discovery.base import discover_for_all
from .matcher import match
from .location import location_filter, get_allowed_locations

settings = get_settings()

GENERATED_DIR = Path(__file__).resolve().parents[2] / "generated"


def _parse_posted(value) -> Optional[datetime]:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)  # store naive (SQLite/Postgres DateTime)
    except Exception:
        return None


def _load_master():
    """Load master CV once per cycle for matching + auto-CV. None if unavailable."""
    try:
        from app.services.cv.loader import load_master_cv
        return load_master_cv(None)
    except SystemExit:
        return None
    except Exception:
        return None


def _auto_cv(log_id: int, archetype: str, description: str) -> Optional[str]:
    """Render a tailored CV for one job; return the PDF path or None on failure."""
    try:
        from app.services.cv.loader import load_master_cv
        from app.services.cv.tailor import build_model
        from app.services.cv.render import render_pdf
        cv = load_master_cv(None)
        model, _excluded = build_model(cv, archetype, jd_text=description)
        out_dir = GENERATED_DIR / str(log_id)
        pdf = render_pdf(model, out_dir)
        return str(pdf)
    except Exception:
        return None
_scheduler: Optional[AsyncIOScheduler] = None
_last_run: Optional[datetime] = None
_last_summary: Optional[Dict[str, Any]] = None


def _job_has_required_fields(job: Dict[str, Any]) -> bool:
    url = job.get("url") or job.get("job_url")
    job_id = job.get("external_id") or job.get("job_id")
    portal = job.get("portal") or job.get("source")
    return bool(url and job_id and portal)


def _already_seen(db: Session, job: Dict[str, Any]) -> bool:
    # Dedupe on ANY existing row for (portal, job_id), not just submitted ones,
    # so re-running discovery never creates duplicate 'discovered' rows.
    job_id = job.get("external_id") or job.get("job_id")
    portal = job.get("portal") or job.get("source")
    if not job_id or not portal:
        return False
    exists = (
        db.query(ApplicationLog.id)
        .filter(
            ApplicationLog.portal == portal,
            ApplicationLog.job_id == job_id,
        )
        .first()
    )
    return exists is not None

def _process_jobs(db: Session, jobs, cv, origin: str = "recommended") -> Dict[str, Any]:
    """Match + insert (deduped, as 'discovered'). CVs are NOT generated here —
    they're produced on demand per job via the Upgrade-CV endpoint. Shared by
    the scheduled cycle and on-demand search; fast (no Chrome rendering)."""
    discovered = duplicates = invalid = 0

    for job in jobs:
        if not _job_has_required_fields(job):
            invalid += 1
            continue
        if _already_seen(db, job):
            duplicates += 1
            continue

        description = job.get("description") or ""
        score, archetype, terms = (0, None, [])
        if cv:
            score, archetype, terms = match(job.get("title", ""), description, cv)

        log = ApplicationLog(
            portal=job.get("portal") or job.get("source") or "",
            source=job.get("source") or job.get("portal") or "",
            job_id=job.get("external_id") or job.get("job_id") or "",
            job_title=job.get("title") or "",
            company=job.get("company") or "",
            location=job.get("location") or "",
            job_url=job.get("url") or job.get("job_url") or "",
            status="discovered",
            message="discovered (not applied)",
            origin=origin,
            posted_at=_parse_posted(job.get("posted_at")),
            match_score=score,
            archetype=archetype,
            match_terms=", ".join(terms[:12]) or None,
            jd_text=(description[:8000] or None),
        )
        db.add(log)
        db.commit()
        db.refresh(log)
        discovered += 1

    return {"discovered": discovered, "duplicates": duplicates, "invalid": invalid,
            "cvs_generated": 0, "total": len(jobs)}


def _query_scoped(jobs, query: str):
    """Keep jobs whose title/description contains a query token (scopes broad
    sources like ATS boards to the user's search)."""
    toks = [t for t in re.findall(r"[a-z0-9+#.]+", (query or "").lower()) if len(t) >= 3]
    if not toks:
        return jobs
    out = []
    for j in jobs:
        hay = f"{j.get('title','')} {j.get('description','')}".lower()
        if any(t in hay for t in toks):
            out.append(j)
    return out


async def run_search(query: str, location: str | None = None) -> Dict[str, Any]:
    """On-demand: search all integrations for a user query, insert + auto-CV matches."""
    from app.models import Filter
    from app.services.discovery.base import gather
    db: Session = SessionLocal()
    try:
        adhoc = Filter(name="search", job_title=query, keywords=query,
                       location=location or "", active=True)
        jobs = await gather(db, [adhoc])
        jobs = _query_scoped(jobs, query)
        jobs = location_filter(jobs, get_allowed_locations(db))  # user's target locations
        summary = _process_jobs(db, jobs, _load_master(), origin="searched")
        _mark_origin(db, jobs, "searched")  # claim matches into the Searched bucket
        summary["query"] = query
        summary["results"] = _lookup_results(db, jobs)
        return summary
    finally:
        db.close()


def _mark_origin(db: Session, jobs, origin: str) -> None:
    """Set origin on all matched jobs (so an explicit search claims them, even
    if they were already in the pipeline as 'recommended')."""
    for j in jobs:
        portal = j.get("portal") or j.get("source")
        ext = j.get("external_id") or j.get("job_id")
        if portal and ext:
            db.query(ApplicationLog).filter(
                ApplicationLog.portal == portal, ApplicationLog.job_id == ext
            ).update({"origin": origin})
    db.commit()


def _lookup_results(db: Session, jobs) -> list:
    """Return the DB rows for the matched jobs (new + already-tracked), so the
    UI can show search results ranked by relevance."""
    seen = set()
    rows = []
    for j in jobs:
        portal = j.get("portal") or j.get("source")
        ext = j.get("external_id") or j.get("job_id")
        if not portal or not ext or (portal, ext) in seen:
            continue
        seen.add((portal, ext))
        row = (
            db.query(ApplicationLog)
            .filter(ApplicationLog.portal == portal, ApplicationLog.job_id == ext)
            .first()
        )
        if not row:
            continue
        rows.append({
            "id": row.id,
            "job_title": row.job_title,
            "company": row.company,
            "portal": row.portal,
            "posted_at": row.posted_at.isoformat() if row.posted_at else None,
            "match_score": row.match_score,
            "archetype": row.archetype,
            "match_terms": row.match_terms,
            "cv_pdf_path": row.cv_pdf_path,
            "job_url": row.job_url,
            "status": row.status,
            "origin": row.origin,
        })
    rows.sort(key=lambda r: (r["match_score"] or 0, r["posted_at"] or ""), reverse=True)
    return rows[:60]


async def _run_cycle():
    global _last_run, _last_summary
    db: Session = SessionLocal()
    try:
        jobs = await discover_for_all(db)
        jobs = location_filter(jobs, get_allowed_locations(db))  # user's target locations
        summary = _process_jobs(db, jobs, _load_master())
        _last_run = datetime.utcnow()
        _last_summary = summary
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
