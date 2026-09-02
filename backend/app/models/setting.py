from sqlalchemy import Column, Integer, String, Text
from app.db.base import Base


class Setting(Base):
    """Simple key/value store for user preferences (e.g. target locations)."""
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(60), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=True)
