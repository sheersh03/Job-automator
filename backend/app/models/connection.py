from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime
from app.db.base import Base


class Connection(Base):
    """Login/connection status for a browser-login platform (LinkedIn/Wellfound).
    Set by the agent after a browser check; read by the dashboard checkpoints.
    API sources (Adzuna/Himalayas/…) are computed live, not stored here.
    """
    __tablename__ = "connections"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String(50), unique=True, index=True, nullable=False)
    connected = Column(Boolean, default=False, nullable=False)
    detail = Column(Text, nullable=True)
    checked_at = Column(DateTime, default=datetime.utcnow, nullable=False)
