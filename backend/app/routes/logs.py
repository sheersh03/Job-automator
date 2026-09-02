from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

import hashlib
from typing import List as _List

from app.db.session import get_db
from app.models import ApplicationLog
from app.schemas.logs import ApplicationLogBase, LogSummary, LogUpdate, IngestItem, IngestResult

router = APIRouter(prefix="/logs", tags=["logs"])


def _stable_id(item: IngestItem) -> str:
    """Derive a stable dedupe id when the source gives no explicit one."""
    if item.external_id:
        return item.external_id
    if item.url:
        return item.url
    seed = f"{item.title or ''}|{item.company or ''}".lower()
    return "h:" + hashlib.sha1(seed.encode()).hexdigest()[:16]


@router.post("/ingest", response_model=IngestResult)
def ingest(items: _List[IngestItem], db: Session = Depends(get_db)):
    """Bridge for inbox-driven discovery: insert jobs found in email alerts.

    Deduped on (portal, job_id) against ANY existing row. Prep-only — rows land
    as 'discovered' unless the caller marks an already-applied role 'submitted'.
    """
    # Load master CV once so browser-fetched jobs (with a JD) get scored like
    # discovered ones. Optional — ingestion still works if it's unavailable.
    cv = None
    try:
        from app.services.cv.loader import load_master_cv
        cv = load_master_cv(None)
    except Exception:
        cv = None

    inserted = 0
    duplicates = 0
    for item in items:
        job_id = _stable_id(item)
        exists = (
            db.query(ApplicationLog.id)
            .filter(ApplicationLog.portal == item.portal, ApplicationLog.job_id == job_id)
            .first()
        )
        if exists:
            duplicates += 1
            continue

        score, archetype, terms = (None, None, None)
        if cv and item.jd_text:
            from app.services.matcher import match
            s, a, t = match(item.title or "", item.jd_text, cv)
            score, archetype, terms = s, a, ", ".join(t[:12]) or None

        db.add(ApplicationLog(
            portal=item.portal,
            source=item.portal,
            job_id=job_id,
            job_title=item.title or "",
            company=item.company or "",
            location=item.location or "",
            job_url=item.url or "",
            status=item.status,
            message=item.message or "ingested",
            jd_text=(item.jd_text[:8000] if item.jd_text else None),
            match_score=score,
            archetype=archetype,
            match_terms=terms,
        ))
        inserted += 1
    db.commit()
    return {"inserted": inserted, "duplicates": duplicates}

@router.get("/", response_model=List[ApplicationLogBase])
def list_logs(db: Session = Depends(get_db), limit: int = 200, status: Optional[str] = None):
    q = db.query(ApplicationLog)
    if status:
        q = q.filter(ApplicationLog.status == status)
    q = q.order_by(ApplicationLog.created_at.desc()).limit(limit)
    return q.all()

@router.patch("/{log_id}", response_model=ApplicationLogBase)
def update_log(log_id: int, payload: LogUpdate, db: Session = Depends(get_db)):
    log = db.get(ApplicationLog, log_id)
    if not log:
        raise HTTPException(status_code=404, detail="log not found")
    if payload.status is not None:
        log.status = payload.status
    if payload.message is not None:
        log.message = payload.message
    db.commit()
    db.refresh(log)
    return log

@router.get("/{log_id}/match")
def match_detail(log_id: int, db: Session = Depends(get_db)):
    """Gap analysis for one job: what the JD requires, what the CV has/misses,
    and how the tailored CV handled it. Read-only — never modifies the CV."""
    row = db.get(ApplicationLog, log_id)
    if not row:
        raise HTTPException(status_code=404, detail="job not found")
    if not row.jd_text:
        return {"has_jd": False, "note": "No job description was stored for this row "
                "(e.g. ingested from an email alert), so gap analysis isn't available."}

    from app.services.cv.loader import load_master_cv
    from app.services.matcher import match
    from app.services.skills_vocab import extract_required, cv_coverage

    try:
        cv = load_master_cv(None)
    except SystemExit:
        cv = None

    score, archetype, matched = (row.match_score or 0, row.archetype, [])
    required, have, missing = [], [], []
    if cv:
        score, archetype, matched = match(row.job_title or "", row.jd_text, cv)
        covered = cv_coverage(cv)
        required = extract_required(row.jd_text)
        have = [t for t in required if t in covered]
        missing = [t for t in required if t not in covered]

    how_handled = (
        f"Your tailored CV used the '{archetype}' angle and surfaced your matching skills "
        f"to the top. The JD also asks for {', '.join(missing) if missing else 'nothing beyond what you have'}"
        + (" — these were NOT added to your CV (skills are never fabricated). "
           "Add any you genuinely have to master-cv.yaml, then regenerate." if missing else ".")
    )
    return {
        "has_jd": True,
        "job_title": row.job_title,
        "company": row.company,
        "score": score,
        "archetype": archetype,
        "matched": matched,      # your CV skills found in the JD
        "required": required,    # skills the JD names
        "have": have,            # required ∩ your CV
        "missing": missing,      # required − your CV (the gap)
        "how_handled": how_handled,
    }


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
