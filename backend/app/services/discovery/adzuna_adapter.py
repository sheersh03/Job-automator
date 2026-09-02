"""Adzuna adapter. Free app_id/app_key (no login). Native keyword + recency
(max_days_old) + full descriptions. Covers India and remote.

If keys are absent it returns [] quietly, so the pipeline degrades to
Himalayas/Remotive rather than erroring.
"""
from typing import List, Dict, Optional

import httpx

from app.models import PortalAccount, Filter
from app.core.config import get_settings

settings = get_settings()


def _base_url(country: str, page: int = 1) -> str:
    return f"https://api.adzuna.com/v1/api/jobs/{country}/search/{page}"


class AdzunaDiscoveryAdapter:
    name = "adzuna"

    async def fetch_jobs(self, account: Optional[PortalAccount], flt: Filter) -> List[Dict]:
        if not (settings.ADZUNA_APP_ID and settings.ADZUNA_APP_KEY):
            return []  # not configured — skip silently

        q = flt.job_title or (flt.keyword_list()[0] if flt.keyword_list() else "engineer")
        base_params = {
            "app_id": settings.ADZUNA_APP_ID,
            "app_key": settings.ADZUNA_APP_KEY,
            "what_phrase": q,
            "max_days_old": settings.JOBFINDER_RECENCY_DAYS,
            "sort_by": "date",
            "results_per_page": 50,
            "content-type": "application/json",
        }
        country = settings.ADZUNA_COUNTRY or "in"
        out: List[Dict] = []
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                # Pass 1: country (e.g. India). Pass 2: remote roles in the same country.
                for extra in ({}, {"what_or": "remote"}):
                    params = {**base_params, **extra}
                    resp = await client.get(_base_url(country), params=params)
                    if resp.status_code != 200:
                        continue
                    for it in resp.json().get("results", []):
                        out.append(self._map(it))
        except Exception:
            return out
        # de-dupe within this call by external id
        seen = set()
        uniq = []
        for j in out:
            if j["external_id"] in seen:
                continue
            seen.add(j["external_id"])
            uniq.append(j)
        return uniq

    def _map(self, it: Dict) -> Dict:
        company = (it.get("company") or {}).get("display_name", "") if isinstance(it.get("company"), dict) else (it.get("company") or "")
        location = (it.get("location") or {}).get("display_name", "") if isinstance(it.get("location"), dict) else (it.get("location") or "")
        return {
            "portal": "adzuna",
            "external_id": str(it.get("id") or it.get("redirect_url") or ""),
            "title": it.get("title") or "",
            "company": company,
            "location": location,
            "description": it.get("description") or "",
            "url": it.get("redirect_url") or "",
            "source": "adzuna",
            "posted_at": it.get("created"),  # ISO 8601
        }
