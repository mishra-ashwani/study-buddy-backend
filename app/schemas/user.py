from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class UserBase(BaseModel):
    username: str
    full_name: str
    role: str

class UserCreate(UserBase):
    password: str
    grade_level: Optional[int] = None
    subjects: Optional[str] = None  # Changed from List[str] to str (comma-separated)
    parent_id: Optional[int] = None

class UserLogin(BaseModel):
    username: str
    password: str

class UserResponse(UserBase):
    id: int
    grade_level: Optional[int] = None
    subjects: Optional[str] = None  # Changed from List[str] to str (comma-separated)
    parent_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class TokenData(BaseModel):
    username: Optional[str] = None
