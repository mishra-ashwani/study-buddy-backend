from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class ChatMessageCreate(BaseModel):
    message: str
    language: Optional[str] = "en"

class ChatMessageResponse(BaseModel):
    id: int
    homework_id: int
    user_id: int
    role: str  # 'user' or 'assistant'
    message: str
    language: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class HomeworkAnalysisResponse(BaseModel):
    id: int
    homework_id: int
    extracted_text: Optional[str]
    detected_subject: Optional[str]
    detected_language: Optional[str]
    chapter_topic: Optional[str]
    questions_detected: Optional[str]
    processed_at: datetime

    class Config:
        from_attributes = True
