from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.db.session import get_db
from app.models import ApplicationLog

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/applications-per-day")
def applications_per_day(db: Session = Depends(get_db)):
    rows = (
        db.query(func.date_trunc("day", ApplicationLog.created_at).label("day"),
                 func.count(ApplicationLog.id))
        .group_by("day")
        .order_by("day")
        .all()
    )
    return [{"day": str(day.date()), "count": count} for day, count in rows]
