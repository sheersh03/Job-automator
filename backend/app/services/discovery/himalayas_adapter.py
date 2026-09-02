"""Himalayas remote-jobs adapter. No API key. Keyword search + client-side
recency filter (the API sorts by recent but has no max-age param).
"""
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional

import httpx

from app.models import PortalAccount, Filter
from app.core.config import get_settings

SEARCH_URL = "https://himalayas.app/jobs/api"

settings = get_settings()


def _parse_date(value) -> Optional[datetime]:
    if value is None:
        return None
    # Himalayas uses epoch seconds (pubDate) or ISO strings depending on field.
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, tz=timezone.utc)
        s = str(value).replace("Z", "+00:00")
        return datetime.fromisoformat(s)
    except Exception:
        return None


class HimalayasDiscoveryAdapter:
    name = "himalayas"

    async def fetch_jobs(self, account: Optional[PortalAccount], flt: Filter) -> List[Dict]:
        q = flt.job_title or (flt.keyword_list()[0] if flt.keyword_list() else "engineer")
        cutoff = datetime.now(timezone.utc) - timedelta(days=settings.JOBFINDER_RECENCY_DAYS)
        params = {"q": q, "limit": 50}
        try:
            async with httpx.AsyncClient(timeout=20.0, headers={"User-Agent": "job-finder/1.0"}) as client:
                resp = await client.get(SEARCH_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            return []

        items = data.get("jobs") or data.get("data") or []
        out: List[Dict] = []
        for it in items:
            posted = _parse_date(it.get("pubDate") or it.get("publicationDate") or it.get("publication_date"))
            if posted and posted < cutoff:
                continue  # older than the recency window
            title = it.get("title") or ""
            company = it.get("companyName") or it.get("company_name") or it.get("company") or ""
            locs = it.get("locationRestrictions") or it.get("locations") or []
            location = ", ".join(locs) if isinstance(locs, list) else (locs or "Remote")
            url = it.get("applicationLink") or it.get("applyUrl") or it.get("url") or ""
            ext = str(it.get("guid") or it.get("id") or url)
            out.append({
                "portal": "himalayas",
                "external_id": ext,
                "title": title,
                "company": company,
                "location": location or "Remote",
                "description": it.get("description") or it.get("excerpt") or "",
                "url": url,
                "source": "himalayas",
                "posted_at": posted.isoformat() if posted else None,
            })
        return out
