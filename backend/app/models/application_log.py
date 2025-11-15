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
    status = Column(String(50), nullable=False, default="submitted")
    message = Column(Text, nullable=True)
    job_url = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
