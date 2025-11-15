from typing import Optional
from pydantic import BaseModel

class FilterBase(BaseModel):
    name: str
    job_title: Optional[str] = None
    location: Optional[str] = None
    work_type: Optional[str] = None
    keywords: Optional[str] = None
    active: bool = True

    class Config:
        from_attributes = True

class FilterCreate(FilterBase):
    pass

class FilterRead(FilterBase):
    id: int
