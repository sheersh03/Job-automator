from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from app.db.base import Base

class Portal(Base):
    __tablename__ = "portals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, index=True, nullable=False)
    display_name = Column(String(100), nullable=False)
    enabled = Column(Boolean, default=True)
    integration_type = Column(String(20), default="dummy")  # dummy, api, scrape

    accounts = relationship("PortalAccount", back_populates="portal")

class PortalAccount(Base):
    __tablename__ = "portal_accounts"

    id = Column(Integer, primary_key=True, index=True)
    portal_id = Column(Integer, ForeignKey("portals.id"), nullable=False)
    username = Column(String(120), nullable=True)
    email = Column(String(255), nullable=True)
    password = Column(Text, nullable=True)
    api_key = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)

    portal = relationship("Portal", back_populates="accounts")
