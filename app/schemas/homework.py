from pydantic import BaseModel, field_validator
from typing import Optional, List, Union
from datetime import datetime

class HomeworkBase(BaseModel):
    subject: str
    title: str
    description: Optional[str] = None
    due_date: datetime
    priority: str = 'medium'
    status: str = 'pending'

class HomeworkCreate(HomeworkBase):
    pass

class HomeworkUpdate(BaseModel):
    subject: Optional[str] = None
    title: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: Optional[str] = None
    status: Optional[str] = None

class HomeworkResponse(HomeworkBase):
    id: int
    student_id: int
    photos: Optional[Union[str, List[str]]] = None
    created_at: datetime
    updated_at: datetime

    @field_validator('photos', mode='before')
    @classmethod
    def convert_photos(cls, v):
        """Convert comma-separated string to list of photo URLs"""
        if v is None or v == '':
            return []
        if isinstance(v, str):
            # Split by comma and add /uploads/ prefix
            return [f"/uploads/{p.strip()}" for p in v.split(',') if p.strip()]
        return v

    class Config:
        from_attributes = True
