"""Fetch-only: log discovered jobs. This tool NEVER applies, submits, or emails.
The email path was removed deliberately — there is no outward-action code here."""
from typing import Dict
from sqlalchemy.orm import Session
from app.models import ApplicationLog


def log_application(db: Session, job: Dict, status: str = "discovered", message: str = ""):
    log = ApplicationLog(
        portal=job.get("portal") or "",
        source=job.get("source") or job.get("portal") or "",
        job_id=job.get("external_id") or "",
        job_title=job.get("title") or "",
        company=job.get("company") or "",
        location=job.get("location") or "",
        job_url=job.get("url") or job.get("job_url") or "",
        status=status,
        message=message,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log  # no email, no apply — purely records the fetched job


def record_discovery(db: Session, job: Dict):
    """Record a fetched job as 'discovered'. Never applied, never emailed."""
    return log_application(db, job, status="discovered", message="discovered (not applied)")
