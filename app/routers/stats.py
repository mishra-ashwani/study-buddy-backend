from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.homework import Homework
from app.models.badge import Badge, StudentBadge
from typing import Dict, Any, List

router = APIRouter()

@router.get("")
def get_study_stats(db: Session = Depends(get_db)) -> Dict[str, Any]:
    # Get homework stats
    total_homework = db.query(Homework).count()
    completed_homework = db.query(Homework).filter(Homework.status == 'completed').count()
    pending_homework = db.query(Homework).filter(Homework.status == 'pending').count()

    # Calculate completion rate
    completion_rate = (completed_homework / total_homework * 100) if total_homework > 0 else 0

    # Get subject-wise stats
    subject_stats = {}
    subjects = db.query(Homework.subject).distinct().all()

    for (subject,) in subjects:
        total = db.query(Homework).filter(Homework.subject == subject).count()
        completed = db.query(Homework).filter(
            Homework.subject == subject,
            Homework.status == 'completed'
        ).count()

        subject_stats[subject] = {
            "total": total,
            "completed": completed
        }

    return {
        "total_homework": total_homework,
        "completed_homework": completed_homework,
        "pending_homework": pending_homework,
        "completion_rate": round(completion_rate, 2),
        "current_streak": 3,  # Simplified - calculate actual streak
        "total_study_time": 120,  # Simplified - track actual study time
        "subject_stats": subject_stats
    }

@router.get("/badges")
def get_badges(db: Session = Depends(get_db)):
    # Get student badges (simplified - use actual user ID)
    badges = db.query(StudentBadge).filter(StudentBadge.student_id == 1).all()
    return badges
