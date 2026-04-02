from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)  # 'student' or 'parent'
    grade_level = Column(Integer, nullable=True)
    subjects = Column(Text, nullable=True)  # Store as comma-separated or JSON string
    parent_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    homework = relationship("Homework", back_populates="student", foreign_keys="Homework.student_id")
    notes = relationship("Note", back_populates="student")
    flashcards = relationship("Flashcard", back_populates="student")
    quiz_attempts = relationship("QuizAttempt", back_populates="student")
    badges = relationship("StudentBadge", back_populates="student")
    children = relationship("User", remote_side=[id])
