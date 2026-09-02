"""Connection checkpoints — which integrations are live.

- Browser logins (LinkedIn/Wellfound): stored, set by the agent after a browser
  check (backend can't drive the MCP browser itself).
- API sources (Adzuna/Himalayas/ATS/Braintrust/Remotive): computed live.
"""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Connection
from app.core.config import get_settings

router = APIRouter(prefix="/connections", tags=["connections"])
settings = get_settings()

# Wellfound is browser-unfetchable (DataDome) → it's an EMAIL source, not a browser login.
BROWSER_PLATFORMS = ["linkedin"]
LOGIN_URLS = {"linkedin": "https://www.linkedin.com/login"}
BLOCKED = {}


class ConnUpdate(BaseModel):
    connected: bool
    detail: Optional[str] = None


@router.get("/")
def list_connections(db: Session = Depends(get_db)):
    rows = {c.platform: c for c in db.query(Connection).all()}
    out = []

    # Browser logins (agent-checked, stored)
    for p in BROWSER_PLATFORMS:
        c = rows.get(p)
        blocked = p in BLOCKED
        out.append({
            "platform": p,
            "category": "browser (logged-in)",
            "connected": bool(c.connected) if c else False,
            "blocked": blocked,
            "detail": (BLOCKED[p] if blocked else (c.detail if c else "not checked yet — log in via the browser flow")),
            "checked_at": (c.checked_at.isoformat() if c else None),
        })

    # API sources (computed live)
    adzuna_ok = bool(settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY)
    api = [
        ("adzuna", adzuna_ok, "keys set" if adzuna_ok else "needs ADZUNA_APP_ID/APP_KEY"),
        ("himalayas", True, "public API, no key"),
        ("ats (greenhouse/lever/ashby)", True, "public boards, no key"),
        ("braintrust", True, "public API, no key"),
        ("remotive", True, "public API (rate-limited)"),
    ]
    for name, ok, detail in api:
        out.append({"platform": name, "category": "api", "connected": ok,
                    "detail": detail, "checked_at": None})

    # Email-alert ingestion (external local MCP)
    out.append({"platform": "gmail-multi (email alerts)", "category": "email",
                "connected": True, "detail": "notify + personal via local MCP", "checked_at": None})
    out.append({"platform": "wellfound (email alerts)", "category": "email",
                "connected": True,
                "detail": "browser blocked by DataDome → fetched via Wellfound job emails (gmail-multi)",
                "checked_at": None})
    out.append({"platform": "linkedin (email alerts)", "category": "email",
                "connected": True,
                "detail": "job-alert + application emails via gmail-multi (fallback to browser login)",
                "checked_at": None})
    return out


@router.post("/{platform}/request-login")
def request_login(platform: str, db: Session = Depends(get_db)):
    """Record a login request for a browser platform. The agent opens this
    platform's login in the MCP Chrome window (sessions persist in that profile),
    where the user authenticates. Returns the login URL."""
    from fastapi import HTTPException
    if platform not in LOGIN_URLS:
        raise HTTPException(status_code=400, detail=f"no login flow for '{platform}'")
    c = db.query(Connection).filter(Connection.platform == platform).first()
    if not c:
        c = Connection(platform=platform); db.add(c)
    c.detail = "login requested — authenticate in the automation Chrome window"
    c.checked_at = datetime.utcnow()
    db.commit()
    return {"platform": platform, "login_url": LOGIN_URLS[platform],
            "note": "Log in inside the automation Chrome window Claude opened; the session persists."}


@router.post("/{platform}")
def set_connection(platform: str, payload: ConnUpdate, db: Session = Depends(get_db)):
    c = db.query(Connection).filter(Connection.platform == platform).first()
    if not c:
        c = Connection(platform=platform)
        db.add(c)
    c.connected = payload.connected
    c.detail = payload.detail
    c.checked_at = datetime.utcnow()
    db.commit()
    return {"ok": True, "platform": platform, "connected": c.connected}
