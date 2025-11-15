from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.models import Filter
from app.schemas.filters import FilterRead, FilterCreate

router = APIRouter(prefix="/filters", tags=["filters"])

@router.get("/", response_model=List[FilterRead])
def list_filters(db: Session = Depends(get_db)):
    return db.query(Filter).all()

@router.post("/", response_model=FilterRead)
def create_filter(payload: FilterCreate, db: Session = Depends(get_db)):
    f = Filter(
        name=payload.name,
        job_title=payload.job_title,
        location=payload.location,
        work_type=payload.work_type,
        keywords=payload.keywords,
        active=payload.active,
    )
    db.add(f)
    db.commit()
    db.refresh(f)
    return f
