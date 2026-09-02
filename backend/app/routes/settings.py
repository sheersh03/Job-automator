"""User preferences — currently the target-location filter."""
from typing import List, Union

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Setting
from app.services.location import get_allowed_locations, SETTING_KEY
from app.core.config import get_settings

router = APIRouter(prefix="/settings", tags=["settings"])
cfg = get_settings()


class LocationsUpdate(BaseModel):
    locations: Union[List[str], str]  # list or comma-separated string


@router.get("/locations")
def get_locations(db: Session = Depends(get_db)):
    row = db.query(Setting).filter(Setting.key == SETTING_KEY).first()
    return {
        "locations": get_allowed_locations(db),
        "is_default": not (row and row.value),
        "default": cfg.JOBFINDER_LOCATIONS,
    }


@router.put("/locations")
def set_locations(payload: LocationsUpdate, db: Session = Depends(get_db)):
    raw = payload.locations
    toks = raw if isinstance(raw, list) else raw.split(",")
    cleaned = [t.strip().lower() for t in toks if t and t.strip()]
    row = db.query(Setting).filter(Setting.key == SETTING_KEY).first()
    if not row:
        row = Setting(key=SETTING_KEY)
        db.add(row)
    row.value = ", ".join(cleaned)  # empty string → falls back to default
    db.commit()
    return {"ok": True, "locations": get_allowed_locations(db), "is_default": not cleaned}
