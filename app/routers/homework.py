from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Header
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.homework import Homework
from app.models.user import User
from app.schemas.homework import HomeworkResponse, HomeworkUpdate
from app.core.security import decode_access_token
import os
import shutil
from uuid import uuid4

router = APIRouter()

def get_current_user_id(authorization: Optional[str] = Header(None), db: Session = Depends(get_db)) -> int:
    """Extract user ID from JWT token"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated")

    token = authorization.replace("Bearer ", "")
    payload = decode_access_token(token)

    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    username = payload["sub"]
    user = db.query(User).filter(User.username == username).first()

    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return user.id

@router.get("", response_model=List[HomeworkResponse])
def get_homework(
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Homework)
    if status:
        query = query.filter(Homework.status == status)
    return query.all()

@router.get("/{homework_id}", response_model=HomeworkResponse)
def get_homework_by_id(homework_id: int, db: Session = Depends(get_db)):
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")
    return homework

@router.post("", response_model=HomeworkResponse)
async def create_homework(
    title: str = Form(...),
    subject: str = Form(...),
    description: str = Form(""),
    due_date: str = Form(...),
    priority: str = Form("medium"),
    photos: List[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    # Handle file uploads
    photo_paths = []
    if photos:
        for photo in photos:
            file_ext = os.path.splitext(photo.filename)[1]
            file_name = f"{uuid4()}{file_ext}"
            file_path = f"uploads/{file_name}"

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(photo.file, buffer)

            photo_paths.append(file_name)

    # Create homework with authenticated user's ID
    new_homework = Homework(
        student_id=current_user_id,
        title=title,
        subject=subject,
        description=description,
        due_date=datetime.fromisoformat(due_date.replace('Z', '+00:00')),
        priority=priority,
        status='pending',
        photos=','.join(photo_paths) if photo_paths else None
    )

    db.add(new_homework)
    db.commit()
    db.refresh(new_homework)
    return new_homework

@router.put("/{homework_id}", response_model=HomeworkResponse)
def update_homework(
    homework_id: int,
    homework_data: HomeworkUpdate,
    db: Session = Depends(get_db)
):
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Update fields
    for key, value in homework_data.model_dump(exclude_unset=True).items():
        setattr(homework, key, value)

    homework.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(homework)
    return homework

@router.post("/{homework_id}/photos", response_model=HomeworkResponse)
async def upload_photos(
    homework_id: int,
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """Upload photos to existing homework"""
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check ownership
    if homework.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not authorized to modify this homework")

    # Handle file uploads
    photo_paths = []
    for photo in files:
        file_ext = os.path.splitext(photo.filename)[1]
        file_name = f"{uuid4()}{file_ext}"
        file_path = f"uploads/{file_name}"

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)

        photo_paths.append(file_name)

    # Append to existing photos
    existing_photos = homework.photos.split(',') if homework.photos else []
    all_photos = existing_photos + photo_paths
    homework.photos = ','.join(all_photos)
    homework.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(homework)
    return homework

@router.delete("/{homework_id}/photos/{photo_filename}", response_model=HomeworkResponse)
def delete_photo(
    homework_id: int,
    photo_filename: str,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """Delete a specific photo from homework"""
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check ownership
    if homework.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not authorized to modify this homework")

    if not homework.photos:
        raise HTTPException(status_code=404, detail="No photos found")

    # Get current photos
    photo_list = homework.photos.split(',')

    # Remove the specified photo
    if photo_filename not in photo_list:
        raise HTTPException(status_code=404, detail="Photo not found")

    photo_list.remove(photo_filename)

    # Delete physical file
    photo_path = f"uploads/{photo_filename}"
    if os.path.exists(photo_path):
        os.remove(photo_path)

    # Update homework
    homework.photos = ','.join(photo_list) if photo_list else None
    homework.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(homework)
    return homework

@router.delete("/{homework_id}")
def delete_homework(homework_id: int, db: Session = Depends(get_db)):
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Delete associated photos
    if homework.photos:
        photo_list = homework.photos.split(',')
        for photo in photo_list:
            photo_path = f"uploads/{photo.strip()}"
            if os.path.exists(photo_path):
                os.remove(photo_path)

    db.delete(homework)
    db.commit()
    return {"message": "Homework deleted successfully"}
