"""Location filter — keep only jobs in the user's target locations.

Locations are a USER preference (Setting key='locations'); falls back to the
JOBFINDER_LOCATIONS config default if the user hasn't set any. Substring match
on the job's location text; empty location is kept (remote boards omit it).
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Setting

settings = get_settings()
SETTING_KEY = "locations"


def get_allowed_locations(db: Session) -> list[str]:
    """User's selected locations. Default is UNSELECTED (empty) — the user picks."""
    row = db.query(Setting).filter(Setting.key == SETTING_KEY).first()
    if row and row.value:
        return [t.strip().lower() for t in row.value.split(",") if t.strip()]
    return []  # nothing selected → no location filter (see location_filter)


def preset_locations() -> list[str]:
    """Preset chip options shown in the UI."""
    return settings.JOBFINDER_LOCATIONS


def location_allowed(loc: str | None, tokens: list[str]) -> bool:
    if not loc or not loc.strip():
        return True  # remote/unspecified — don't over-filter
    text = loc.lower()
    return any(tok in text for tok in tokens)


def location_filter(jobs: list, tokens: list[str]) -> list:
    if not tokens:
        return jobs  # nothing selected → no location filter (all locations)
    return [j for j in jobs if location_allowed(j.get("location"), tokens)]
