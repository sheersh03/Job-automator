from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.models import ApplicationLog
from app.schemas.logs import ApplicationLogBase, LogSummary

router = APIRouter(prefix="/logs", tags=["logs"])

@router.get("/", response_model=List[ApplicationLogBase])
def list_logs(db: Session = Depends(get_db), limit: int = 100):
    q = db.query(ApplicationLog).order_by(ApplicationLog.created_at.desc()).limit(limit)
    return q.all()

@router.get("/summary", response_model=LogSummary)
def logs_summary(db: Session = Depends(get_db)):
    from sqlalchemy import func
    total = db.query(func.count(ApplicationLog.id)).scalar() or 0

    counts = dict(
        db.query(ApplicationLog.status, func.count(ApplicationLog.id))
        .group_by(ApplicationLog.status)
        .all()
    )

    by_portal = dict(
        db.query(ApplicationLog.portal, func.count(ApplicationLog.id))
        .group_by(ApplicationLog.portal)
        .all()
    )

    return {"total": total, "counts": counts, "by_portal": by_portal}
