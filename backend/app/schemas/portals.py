from typing import Optional
from pydantic import BaseModel

class PortalBase(BaseModel):
    name: str
    display_name: str
    enabled: bool = True
    integration_type: str = "dummy"

    class Config:
        from_attributes = True

class PortalRead(PortalBase):
    id: int

class PortalAccountRead(BaseModel):
    id: int
    portal_id: int
    username: Optional[str] = None
    email: Optional[str] = None
    is_active: bool = True

    class Config:
        from_attributes = True
