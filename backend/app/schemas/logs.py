from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class ApplicationLogBase(BaseModel):
    id: int
    portal: str
    source: Optional[str] = None
    job_id: str
    job_title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    status: str
    message: Optional[str] = None
    created_at: datetime
    origin: Optional[str] = None
    posted_at: Optional[datetime] = None
    archetype: Optional[str] = None
    match_score: Optional[int] = None
    match_terms: Optional[str] = None
    cv_pdf_path: Optional[str] = None

    class Config:
        from_attributes = True

class LogUpdate(BaseModel):
    status: Optional[str] = None
    message: Optional[str] = None

class IngestItem(BaseModel):
    portal: str                      # e.g. "linkedin", "wellfound"
    title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    url: Optional[str] = None
    external_id: Optional[str] = None
    status: str = "discovered"       # allow "submitted" for already-applied roles
    message: Optional[str] = None
    jd_text: Optional[str] = None    # full JD (browser-fetched) → enables scoring + gap analysis

class IngestResult(BaseModel):
    inserted: int
    duplicates: int

class LogSummary(BaseModel):
    total: int
    counts: dict
    by_portal: dict
