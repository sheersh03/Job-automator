from typing import List, Dict, Optional
from app.models import PortalAccount, Filter

class DummyDiscoveryAdapter:
    name = "dummy"

    async def fetch_jobs(self, account: Optional[PortalAccount], flt: Filter) -> List[Dict]:
        title_base = flt.job_title or "Backend Engineer"
        jobs = []
        for i in range(3):
            jobs.append({
                "portal": "dummy",
                "external_id": f"dummy-{i}",
                "title": f"{title_base} (Dummy Portal)",
                "company": "ExampleCorp",
                "location": flt.location or "Remote",
                "description": "Dummy job used for testing the JobAgent pipeline.",
                "url": "https://example.com/dummy-job",
                "source": "dummy"
            })
        return jobs
