from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class ApplicationLogBase(BaseModel):
    portal: str
    source: Optional[str] = None
    job_id: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    status: str
    message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class LogSummary(BaseModel):
    total: int
    counts: dict
    by_portal: dict
