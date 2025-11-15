from sqlalchemy import Column, Integer, String, Boolean, Text
from app.db.base import Base

class Filter(Base):
    __tablename__ = "filters"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)

    job_title = Column(String(100), nullable=True)
    location = Column(String(100), nullable=True)
    work_type = Column(String(50), nullable=True)  # remote, hybrid, onsite, etc.
    keywords = Column(Text, nullable=True)  # comma-separated keywords

    active = Column(Boolean, default=True)

    def keyword_list(self):
        if not self.keywords:
            return []
        return [k.strip().lower() for k in self.keywords.split(",") if k.strip()]
