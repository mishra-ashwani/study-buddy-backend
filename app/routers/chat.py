from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.homework import Homework
from app.models.chat import ChatMessage, HomeworkAnalysis
from app.models.user import User
from app.schemas.chat import ChatMessageCreate, ChatMessageResponse, HomeworkAnalysisResponse
from app.services.ai_service import chat_with_tutor, analyze_homework_photos
from app.routers.homework import get_current_user_id
import os

# Import RAG service for auto-indexing Q&A pairs
try:
    from app.services.rag_service import rag_service
    RAG_ENABLED = True
except ImportError:
    RAG_ENABLED = False
    rag_service = None

router = APIRouter()


@router.post("/homework/{homework_id}/analyze", response_model=HomeworkAnalysisResponse)
async def analyze_homework(
    homework_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    Analyze homework photos using AI vision
    Extracts text, detects subject, language, and questions
    """
    # Get homework
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check ownership
    if homework.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Check if already analyzed
    existing_analysis = db.query(HomeworkAnalysis).filter(
        HomeworkAnalysis.homework_id == homework_id
    ).first()

    if existing_analysis:
        return existing_analysis

    # Get photo paths
    if not homework.photos:
        raise HTTPException(status_code=400, detail="No photos uploaded")

    photo_filenames = homework.photos.split(',')
    photo_paths = [f"uploads/{filename.strip()}" for filename in photo_filenames]

    # Get user's grade level
    user = db.query(User).filter(User.id == current_user_id).first()
    grade_level = user.grade_level or 3

    # Analyze photos with AI
    analysis_result = await analyze_homework_photos(photo_paths, grade_level)

    # Save analysis to database
    analysis = HomeworkAnalysis(
        homework_id=homework_id,
        extracted_text=analysis_result.get('extracted_text'),
        detected_subject=analysis_result.get('detected_subject'),
        detected_language=analysis_result.get('detected_language'),
        chapter_topic=analysis_result.get('chapter_topic'),
        questions_detected=str(analysis_result.get('questions_detected', []))
    )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return analysis


@router.post("/homework/{homework_id}/chat", response_model=ChatMessageResponse)
async def send_message(
    homework_id: int,
    message_data: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    Send a message to AI tutor about specific homework
    AI responds based on homework context and chat history
    """
    # Get homework
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check ownership
    if homework.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Save user message
    user_message = ChatMessage(
        homework_id=homework_id,
        user_id=current_user_id,
        role='user',
        message=message_data.message,
        language=message_data.language
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    # Get homework analysis (context)
    analysis = db.query(HomeworkAnalysis).filter(
        HomeworkAnalysis.homework_id == homework_id
    ).first()

    homework_context = None
    if analysis:
        homework_context = {
            'detected_subject': analysis.detected_subject,
            'chapter_topic': analysis.chapter_topic,
            'extracted_text': analysis.extracted_text,
            'detected_language': analysis.detected_language
        }

    # Get chat history (last 10 messages)
    chat_history = db.query(ChatMessage).filter(
        ChatMessage.homework_id == homework_id
    ).order_by(ChatMessage.created_at.desc()).limit(10).all()

    chat_history_list = [
        {'role': msg.role, 'message': msg.message}
        for msg in reversed(chat_history)
    ]

    # Get user's grade level
    user = db.query(User).filter(User.id == current_user_id).first()
    grade_level = user.grade_level or 3

    # Get AI response
    ai_response = await chat_with_tutor(
        message=message_data.message,
        homework_context=homework_context,
        chat_history=chat_history_list,
        grade_level=grade_level,
        language_preference=message_data.language
    )

    # Save AI response
    assistant_message = ChatMessage(
        homework_id=homework_id,
        user_id=current_user_id,
        role='assistant',
        message=ai_response,
        language=message_data.language
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    # STEP 4: Auto-index successful Q&A pairs in RAG database
    if RAG_ENABLED and rag_service and homework_context:
        try:
            # Only index educational Q&A (not meta questions like "how many photos?")
            if len(ai_response) > 50 and "Error" not in ai_response:
                rag_service.index_qa_pair(
                    question=message_data.message,
                    answer=ai_response,
                    subject=homework_context.get('detected_subject', 'General'),
                    grade=grade_level,
                    topic=homework_context.get('chapter_topic', ''),
                    language=message_data.language
                )
                print(f"✅ Indexed Q&A pair to RAG database")
        except Exception as e:
            # Don't fail the request if indexing fails
            print(f"⚠️  Failed to index Q&A to RAG: {e}")

    return assistant_message


@router.get("/homework/{homework_id}/chat", response_model=List[ChatMessageResponse])
async def get_chat_history(
    homework_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    Get chat history for a specific homework
    """
    # Get homework
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check ownership
    if homework.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Get chat messages
    messages = db.query(ChatMessage).filter(
        ChatMessage.homework_id == homework_id
    ).order_by(ChatMessage.created_at).all()

    return messages


@router.get("/homework/{homework_id}/analysis", response_model=HomeworkAnalysisResponse)
async def get_homework_analysis(
    homework_id: int,
    db: Session = Depends(get_db),
    current_user_id: int = Depends(get_current_user_id)
):
    """
    Get analysis of homework (if already analyzed)
    """
    # Get homework
    homework = db.query(Homework).filter(Homework.id == homework_id).first()
    if not homework:
        raise HTTPException(status_code=404, detail="Homework not found")

    # Check ownership
    if homework.student_id != current_user_id:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Get analysis
    analysis = db.query(HomeworkAnalysis).filter(
        HomeworkAnalysis.homework_id == homework_id
    ).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="Homework not analyzed yet. Call /analyze endpoint first.")

    return analysis
