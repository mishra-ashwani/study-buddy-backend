from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class Homework(Base):
    __tablename__ = "homework"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    subject = Column(String(100), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    due_date = Column(DateTime, nullable=False)
    priority = Column(String(20), default='medium')  # 'low', 'medium', 'high'
    status = Column(String(20), default='pending')  # 'pending', 'in_progress', 'completed'
    photos = Column(Text, nullable=True)  # Store as comma-separated filenames
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student = relationship("User", back_populates="homework", foreign_keys=[student_id])
    chat_messages = relationship("ChatMessage", back_populates="homework", cascade="all, delete-orphan")
    analysis = relationship("HomeworkAnalysis", back_populates="homework", uselist=False, cascade="all, delete-orphan")
