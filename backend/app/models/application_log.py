from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from app.db.base import Base

class ApplicationLog(Base):
    __tablename__ = "application_logs"

    id = Column(Integer, primary_key=True, index=True)
    portal = Column(String(50), nullable=False)
    source = Column(String(50), nullable=True)
    job_id = Column(String(120), nullable=False)
    job_title = Column(String(255), nullable=True)
    company = Column(String(255), nullable=True)
    location = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="discovered")
    message = Column(Text, nullable=True)
    job_url = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Fresh-job finder (Phase 4)
    origin = Column(String(20), nullable=False, default="recommended")  # recommended | searched
    posted_at = Column(DateTime, nullable=True)      # when the role was posted
    archetype = Column(String(50), nullable=True)    # matched CV archetype
    match_score = Column(Integer, nullable=True)     # relevance score
    match_terms = Column(Text, nullable=True)        # CV keywords found in the JD (evidence)
    jd_text = Column(Text, nullable=True)            # stored JD (for gap analysis / regen)
    cv_pdf_path = Column(Text, nullable=True)        # path to auto-generated tailored CV
