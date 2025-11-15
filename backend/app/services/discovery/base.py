from typing import List, Dict
from sqlalchemy.orm import Session
from app.models import Portal, PortalAccount, Filter
from .registry import DISCOVERY_ADAPTERS

async def discover_for_all(db: Session) -> List[Dict]:
    jobs: List[Dict] = []

    portals = db.query(Portal).filter(Portal.enabled == True).all()
    if not portals:
        remotive = Portal(
            name="remotive",
            display_name="Remotive (Remote Jobs)",
            enabled=True,
            integration_type="api",
        )
        db.add(remotive)
        db.commit()
        portals = [remotive]

    filters = db.query(Filter).filter(Filter.active == True).all()
    if not filters:
        f = Filter(name="Backend Remote", job_title="Backend", location="Remote", active=True)
        db.add(f)
        db.commit()
        db.refresh(f)
        filters = [f]

    accounts = db.query(PortalAccount).filter(PortalAccount.is_active == True).all()
    accounts_by_portal = {}
    for acc in accounts:
        accounts_by_portal.setdefault(acc.portal_id, []).append(acc)

    for portal in portals:
        adapter = DISCOVERY_ADAPTERS.get(portal.name)
        if not adapter:
            continue
        portal_accounts = accounts_by_portal.get(portal.id) or [None]
        for acc in portal_accounts:
            for flt in filters:
                part = await adapter.fetch_jobs(acc, flt)
                jobs.extend(part)

    return jobs
