"""ATS board adapter — pulls fresh jobs directly from companies' public
Greenhouse / Lever / Ashby boards (no login), the sources Brian's Job Search
points people at. Each board is per-company, so we poll a seeded company list,
keep only jobs posted within the recency window, and return full descriptions
(so the matcher + auto-CV work).

Extend ATS_COMPANIES to widen coverage. Bad/renamed tokens just no-op.
"""
from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timezone, timedelta
from typing import List, Dict, Optional

import httpx

from app.models import PortalAccount, Filter
from app.core.config import get_settings

settings = get_settings()

# (ats_kind, board_token, display_name) — all verified public, no login.
ATS_COMPANIES = [
    ("greenhouse", "anthropic", "Anthropic"),
    ("greenhouse", "stripe", "Stripe"),
    ("greenhouse", "databricks", "Databricks"),
    ("greenhouse", "figma", "Figma"),
    ("ashby", "openai", "OpenAI"),
    ("ashby", "ramp", "Ramp"),
    ("ashby", "perplexityai", "Perplexity"),
    ("lever", "mistral", "Mistral"),
    ("lever", "gopuff", "Gopuff"),
]

_TAG = re.compile(r"<[^>]+>")
_cache: Dict[str, tuple] = {}   # token -> (monotonic_ts, jobs)
_CACHE_TTL = 300


def _detag(html: str) -> str:
    return _TAG.sub(" ", html or "").replace("&nbsp;", " ").strip()


def _cutoff() -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=settings.JOBFINDER_RECENCY_DAYS)


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(tzinfo=None).isoformat()


async def _greenhouse(client: httpx.AsyncClient, token: str, cutoff: datetime) -> List[Dict]:
    # content=true returns descriptions inline (one request), so no per-job fetch.
    r = await client.get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true")
    if r.status_code != 200:
        return []
    out = []
    for j in r.json().get("jobs", []):
        # first_published is the true post date; updated_at is last-touched (noisy).
        raw = j.get("first_published") or j.get("updated_at")
        try:
            posted = datetime.fromisoformat(str(raw))
        except Exception:
            posted = None
        if posted is None or posted < cutoff:
            continue  # require a real, recent post date
        out.append({
            "portal": "ats", "external_id": f"greenhouse:{token}:{j.get('id')}",
            "title": j.get("title", ""), "company": j.get("company_name") or token,
            "location": (j.get("location") or {}).get("name", ""),
            "description": _detag(j.get("content", "")), "url": j.get("absolute_url", ""),
            "source": "greenhouse",
            "posted_at": _iso(posted) if posted else None,
        })
    return out


async def _lever(client: httpx.AsyncClient, token: str, cutoff: datetime) -> List[Dict]:
    r = await client.get(f"https://api.lever.co/v0/postings/{token}?mode=json")
    if r.status_code != 200:
        return []
    out = []
    for j in r.json():
        ms = j.get("createdAt")
        posted = datetime.fromtimestamp(ms / 1000, tz=timezone.utc) if ms else None
        if posted is None or posted < cutoff:
            continue
        cats = j.get("categories") or {}
        out.append({
            "portal": "ats", "external_id": f"lever:{token}:{j.get('id')}",
            "title": j.get("text", ""), "company": token.title(),
            "location": cats.get("location", ""),
            "description": j.get("descriptionPlain") or j.get("additionalPlain") or "",
            "url": j.get("hostedUrl") or j.get("applyUrl") or "", "source": "lever",
            "posted_at": _iso(posted) if posted else None,
        })
    return out


async def _ashby(client: httpx.AsyncClient, token: str, cutoff: datetime) -> List[Dict]:
    r = await client.get(f"https://api.ashbyhq.com/posting-api/job-board/{token}")
    if r.status_code != 200:
        return []
    out = []
    for j in r.json().get("jobs", []):
        if not j.get("isListed", True):
            continue
        try:
            posted = datetime.fromisoformat(str(j.get("publishedAt")).replace("Z", "+00:00"))
        except Exception:
            posted = None
        if posted is None or posted < cutoff:
            continue
        out.append({
            "portal": "ats", "external_id": f"ashby:{token}:{j.get('id')}",
            "title": j.get("title", ""), "company": token.title(),
            "location": j.get("location", ""),
            "description": j.get("descriptionPlain") or _detag(j.get("descriptionHtml", "")),
            "url": j.get("jobUrl") or j.get("applyUrl") or "", "source": "ashby",
            "posted_at": _iso(posted) if posted else None,
        })
    return out


_FETCHERS = {"greenhouse": _greenhouse, "lever": _lever, "ashby": _ashby}


class AtsDiscoveryAdapter:
    name = "ats"

    async def fetch_jobs(self, account: Optional[PortalAccount], flt: Filter) -> List[Dict]:
        cutoff = _cutoff()
        out: List[Dict] = []
        stale = []  # companies needing a fresh fetch
        for kind, token, _display in ATS_COMPANIES:
            cached = _cache.get(f"{kind}:{token}")
            if cached and (time.monotonic() - cached[0]) < _CACHE_TTL:
                out.extend(cached[1])
            else:
                stale.append((kind, token))
        if not stale:
            return out

        async with httpx.AsyncClient(timeout=25.0, headers={"User-Agent": "job-finder/1.0"}) as client:
            async def one(kind, token):
                try:
                    return kind, token, await _FETCHERS[kind](client, token, cutoff)
                except Exception:
                    return kind, token, []
            results = await asyncio.gather(*[one(k, t) for k, t in stale])
        for kind, token, jobs in results:
            _cache[f"{kind}:{token}"] = (time.monotonic(), jobs)
            out.extend(jobs)
        return out
