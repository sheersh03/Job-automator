from typing import List, Dict
from app.models import Filter

def passes_basic_filters(job: Dict, filters: List[Filter]) -> bool:
    """Filtering disabled – always apply to every job."""
    return True
