from typing import List, Dict, Optional
import httpx
from app.models import PortalAccount, Filter

REMOTIVE_API_URL = "https://remotive.com/api/remote-jobs"

class RemotiveDiscoveryAdapter:
    name = "remotive"

    async def fetch_jobs(self, account: Optional[PortalAccount], flt: Filter) -> List[Dict]:
        params = {}
        if flt.job_title:
            params["search"] = flt.job_title
        if flt.location:
            params["location"] = flt.location

        jobs: List[Dict] = []
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(REMOTIVE_API_URL, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            return jobs

        for item in data.get("jobs", []):
            jobs.append({
                "portal": "remotive",
                "external_id": str(item.get("id")),
                "title": item.get("title") or "",
                "company": item.get("company_name") or "",
                "location": item.get("candidate_required_location") or "",
                "description": item.get("description") or "",
                "url": item.get("url") or "",
                "source": "remotive"
            })

        return jobs
