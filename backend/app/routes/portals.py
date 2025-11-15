from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.db.session import get_db
from app.models import Portal, PortalAccount
from app.schemas.portals import PortalRead, PortalAccountRead

router = APIRouter(prefix="/portals", tags=["portals"])

@router.get("/", response_model=List[PortalRead])
def list_portals(db: Session = Depends(get_db)):
    portals = db.query(Portal).all()
    if not portals:
        dummy = Portal(name="dummy", display_name="Dummy Portal", enabled=True, integration_type="dummy")
        remotive = Portal(name="remotive", display_name="Remotive (Remote Jobs)", enabled=True, integration_type="api")
        db.add(dummy)
        db.add(remotive)
        db.commit()
        portals = [dummy, remotive]
    return portals

@router.get("/accounts", response_model=List[PortalAccountRead])
def list_accounts(db: Session = Depends(get_db)):
    return db.query(PortalAccount).all()
