from typing import Dict
from sqlalchemy.orm import Session
from app.models import ApplicationLog
from app.services.notifications import notify_submission_via_email

def log_application(db: Session, job: Dict, status: str, message: str):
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
    if log.status.lower() == "submitted":
        notify_submission_via_email(log)
    return log

def simulate_apply(db: Session, job: Dict):
    return log_application(db, job, status="submitted", message="submitted successfully (simulated)")
