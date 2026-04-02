from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    homework_id = Column(Integer, ForeignKey('homework.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    message = Column(Text, nullable=False)
    language = Column(String(10), nullable=True)  # 'en', 'hi', 'mixed'
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    homework = relationship("Homework", back_populates="chat_messages")
    user = relationship("User")


class HomeworkAnalysis(Base):
    __tablename__ = "homework_analysis"

    id = Column(Integer, primary_key=True, index=True)
    homework_id = Column(Integer, ForeignKey('homework.id'), unique=True, nullable=False)
    extracted_text = Column(Text, nullable=True)
    detected_subject = Column(String(50), nullable=True)
    detected_language = Column(String(10), nullable=True)
    chapter_topic = Column(String(200), nullable=True)
    questions_detected = Column(Text, nullable=True)  # JSON string of detected questions
    processed_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    homework = relationship("Homework", back_populates="analysis")
