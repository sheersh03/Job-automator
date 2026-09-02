import asyncio
from typing import List, Dict
from sqlalchemy.orm import Session
from app.models import Portal, PortalAccount, Filter
from .registry import DISCOVERY_ADAPTERS

# Fresh-job-finder sources (Phase 4). Adzuna needs keys (degrades to [] if unset).
DESIRED_PORTALS = [
    ("adzuna", "Adzuna (India + Remote)"),
    ("himalayas", "Himalayas (Remote)"),
    ("ats", "ATS boards (Greenhouse/Lever/Ashby)"),
    ("braintrust", "Braintrust"),
    ("remotive", "Remotive (Remote)"),
]

# Sheersh's target queries, aligned to the CV archetypes.
DEFAULT_FILTERS = [
    ("AI Engineer", "AI engineer", "India"),
    ("Generative AI", "generative AI", "Remote"),
    ("Backend Engineer", "backend engineer", "India"),
    ("Python Engineer", "python engineer", "Remote"),
    ("Founding Engineer", "founding engineer", "Remote"),
]


def _ensure_seed(db: Session) -> None:
    existing = {p.name for p in db.query(Portal).all()}
    changed = False
    for name, display in DESIRED_PORTALS:
        if name not in existing:
            db.add(Portal(name=name, display_name=display, enabled=True, integration_type="api"))
            changed = True
    if db.query(Filter).count() == 0:
        for name, title, loc in DEFAULT_FILTERS:
            db.add(Filter(name=name, job_title=title, location=loc, active=True))
        changed = True
    if changed:
        db.commit()


async def gather(db: Session, filters: List[Filter]) -> List[Dict]:
    """Run every enabled portal adapter for the given filter(s) CONCURRENTLY and
    merge results. Wall-time ≈ the slowest single platform, not the sum."""
    _ensure_seed(db)
    portals = db.query(Portal).filter(Portal.enabled == True).all()

    accounts = db.query(PortalAccount).filter(PortalAccount.is_active == True).all()
    accounts_by_portal = {}
    for acc in accounts:
        accounts_by_portal.setdefault(acc.portal_id, []).append(acc)

    tasks = []
    for portal in portals:
        adapter = DISCOVERY_ADAPTERS.get(portal.name)
        if not adapter:
            continue
        for acc in (accounts_by_portal.get(portal.id) or [None]):
            for flt in filters:
                tasks.append(adapter.fetch_jobs(acc, flt))

    results = await asyncio.gather(*tasks, return_exceptions=True)
    jobs: List[Dict] = []
    for r in results:
        if isinstance(r, list):
            jobs.extend(r)
        # exceptions from a single adapter are ignored so one bad source can't
        # sink the whole search
    return jobs


async def discover_for_all(db: Session) -> List[Dict]:
    filters = db.query(Filter).filter(Filter.active == True).all()
    return await gather(db, filters)
