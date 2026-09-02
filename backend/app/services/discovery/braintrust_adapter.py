"""Braintrust adapter — public no-login JSON API (app.usebraintrust.com/api/jobs).
The list endpoint has no free-text description, so we synthesize one from the
title, role, and skills for matching + CV tailoring.
"""
from __future__ import annotations

from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional

import httpx

from app.models import PortalAccount, Filter
from app.core.config import get_settings

settings = get_settings()
API = "https://app.usebraintrust.com/api/jobs/?page_size=100"


def _names(items) -> list[str]:
    out = []
    for it in items or []:
        if isinstance(it, dict):
            n = it.get("name") or it.get("skill") or it.get("title")
            if n:
                out.append(str(n))
        elif it:
            out.append(str(it))
    return out


class BraintrustDiscoveryAdapter:
    name = "braintrust"

    async def fetch_jobs(self, account: Optional[PortalAccount], flt: Filter) -> List[Dict]:
        cutoff = datetime.now(timezone.utc) - timedelta(days=settings.JOBFINDER_RECENCY_DAYS)
        try:
            async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "job-finder/1.0"}) as client:
                r = await client.get(API)
                r.raise_for_status()
                results = r.json().get("results", [])
        except Exception:
            return []

        out: List[Dict] = []
        for j in results:
            try:
                posted = datetime.fromisoformat(str(j.get("created")).replace("Z", "+00:00"))
            except Exception:
                posted = None
            if posted and posted < cutoff:
                continue
            role = (j.get("role") or {}).get("name", "") if isinstance(j.get("role"), dict) else ""
            skills = _names(j.get("main_skills")) + _names(j.get("job_skills"))
            locs = _names(j.get("locations")) or _names(j.get("timezones"))
            title = j.get("title", "")
            synth_desc = f"{title}. {role}. Skills: {', '.join(skills)}." if skills else f"{title}. {role}."
            out.append({
                "portal": "braintrust",
                "external_id": f"braintrust:{j.get('id')}",
                "title": title,
                "company": (j.get("employer") or {}).get("name", "") if isinstance(j.get("employer"), dict) else "",
                "location": ", ".join(locs) if locs else "Remote",
                "description": synth_desc,
                "url": f"https://app.usebraintrust.com/jobs/{j.get('id')}/",
                "source": "braintrust",
                "posted_at": posted.astimezone(timezone.utc).replace(tzinfo=None).isoformat() if posted else None,
            })
        return out
