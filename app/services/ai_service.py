"""
AI Service with multi-LLM provider support (Gemini, OpenAI, Claude)
Enhanced with RAG (Retrieval-Augmented Generation) for cost optimization
"""
from app.core.config import settings
from app.services.llm_provider import llm, LLMProvider
from typing import List, Dict, Optional
import os

# Import RAG service (will be available after ChromaDB installation)
try:
    from app.services.rag_service import rag_service
    RAG_ENABLED = True
    print("✅ RAG service loaded successfully!")
except ImportError:
    RAG_ENABLED = False
    print("⚠️  RAG service not available. Install ChromaDB to enable RAG.")
    rag_service = None

# Display available LLM providers
available_providers = LLMProvider.get_available_providers()
current_provider = LLMProvider.get_current_provider()
print(f"🤖 LLM Providers: {available_providers}")
print(f"✅ Current provider: {current_provider.upper()}")


async def analyze_homework_photos(photo_paths: List[str], grade_level: int = 3) -> Dict:
    """
    Analyze uploaded homework photos using Gemini Vision

    Args:
        photo_paths: List of file paths to homework photos
        grade_level: Student's grade level (1-12)

    Returns:
        Dict containing:
        - extracted_text: Full text extracted from images
        - detected_subject: Math, Science, English, Hindi, etc.
        - detected_language: 'en', 'hi', or 'mixed'
        - chapter_topic: Chapter or topic name
        - questions_detected: List of detected questions
    """

    if not photo_paths:
        return {
            "extracted_text": "",
            "detected_subject": "Unknown",
            "detected_language": "en",
            "chapter_topic": "",
            "questions_detected": []
        }

    try:
        # Validate image files
        import mimetypes
        for photo_path in photo_paths:
            mime_type, _ = mimetypes.guess_type(photo_path)
            if not mime_type or not mime_type.startswith('image/'):
                return {
                    "extracted_text": f"Error: Invalid file type. Please upload actual image files (JPG, PNG, etc.), not {os.path.splitext(photo_path)[1]} files.",
                    "detected_subject": "Unknown",
                    "detected_language": "en",
                    "chapter_topic": "",
                    "questions_detected": []
                }

        num_photos = len(photo_paths)
        prompt = f"""
You are analyzing homework for a Class {grade_level} student in India.

{"This student has uploaded " + str(num_photos) + " homework photo(s)." if num_photos > 1 else ""}

Carefully examine {"these homework images" if num_photos > 1 else "this homework image"} and extract:
1. **Subject**: What subject is this? (Math, Science, English, Hindi, Social Studies, etc.)
2. **Language**: Is the text in English, Hindi, or Mixed?
3. **Chapter/Topic**: What is the main topic or chapter?
4. **Questions**: List all questions or problems you can see from ALL the images
5. **Full Text**: Extract all visible text from {"all the images" if num_photos > 1 else "the image"}

{"IMPORTANT: Analyze ALL " + str(num_photos) + " images carefully and include information from each one." if num_photos > 1 else ""}

Provide a detailed analysis of what you see in the homework.
"""

        # Use LLM provider to analyze images
        print(f"🔍 Analyzing {num_photos} photo(s) with {current_provider.upper()}...")
        result = llm.analyze_image(photo_paths, prompt)

        # Try to extract structured information from the response
        detected_subject = "Math"  # Default
        detected_lang = "en"
        chapter = ""

        # Simple parsing - look for keywords in response
        result_lower = result.lower()
        if "math" in result_lower or "multiplication" in result_lower or "addition" in result_lower:
            detected_subject = "Math"
        elif "science" in result_lower:
            detected_subject = "Science"
        elif "english" in result_lower:
            detected_subject = "English"
        elif "hindi" in result_lower or "हिंदी" in result:
            detected_subject = "Hindi"

        if "hindi" in result_lower or any(ord(c) > 2304 and ord(c) < 2432 for c in result):
            detected_lang = "hi"

        # For now, return a structured response
        return {
            "extracted_text": result,
            "detected_subject": detected_subject,
            "detected_language": detected_lang,
            "chapter_topic": chapter or "Homework exercises",
            "questions_detected": []
        }

    except Exception as e:
        print(f"Error analyzing photos: {e}")
        error_msg = str(e)

        # Provide helpful error messages
        if "Unable to process input image" in error_msg or "400" in error_msg:
            error_msg = "Unable to analyze this file. Please upload actual photos (JPG, PNG) of your homework, not text files."

        return {
            "extracted_text": f"Error: {error_msg}",
            "detected_subject": "Unknown",
            "detected_language": "en",
            "chapter_topic": "",
            "questions_detected": []
        }


async def chat_with_tutor(
    message: str,
    homework_context: Optional[Dict] = None,
    chat_history: Optional[List[Dict]] = None,
    grade_level: int = 3,
    language_preference: str = "en"
) -> str:
    """
    Chat with AI tutor about homework
    Enhanced with RAG for cost optimization

    Args:
        message: User's question
        homework_context: Context from homework analysis
        chat_history: Previous chat messages
        grade_level: Student's grade level
        language_preference: 'en', 'hi', or 'mixed'

    Returns:
        AI tutor's response
    """

    try:
        # STEP 1: Try RAG search first (if enabled)
        rag_results = None
        if RAG_ENABLED and rag_service:
            try:
                subject = homework_context.get('detected_subject', 'General') if homework_context else 'General'

                rag_results = rag_service.search_knowledge(
                    query=message,
                    grade=grade_level,
                    subject=subject,
                    language=language_preference,
                    n_results=3
                )

                print(f"🔍 RAG Search: Found {len(rag_results.get('concepts', []))} concepts, "
                      f"{len(rag_results.get('qa', []))} Q&A pairs, "
                      f"{len(rag_results.get('ncert', []))} NCERT docs")

            except Exception as e:
                print(f"⚠️  RAG search failed: {e}")
                rag_results = None

        # STEP 2: Build context prompt with RAG results
        context = f"""
You are a helpful homework tutor for Class {grade_level} students in India.

IMPORTANT INSTRUCTIONS:
- Explain concepts in simple, age-appropriate language
- If user asks in Hindi, respond in Hindi
- If user asks in English, respond in English
- Use examples relatable to Indian students
- For math problems, show step-by-step solutions
- Be encouraging and patient
- Use emojis occasionally to make it friendly 😊

"""

        # Add RAG retrieved knowledge
        if rag_results:
            has_content = False
            rag_context = "RETRIEVED KNOWLEDGE FROM DATABASE:\n"

            # Add concept explanations
            if rag_results.get('concepts'):
                rag_context += "\n📚 Concept Explanations:\n"
                for i, concept in enumerate(rag_results['concepts'][:2], 1):
                    rag_context += f"{i}. {concept}\n\n"
                has_content = True

            # Add previous Q&A pairs
            if rag_results.get('qa'):
                rag_context += "\n💬 Similar Questions & Answers:\n"
                for i, qa in enumerate(rag_results['qa'][:2], 1):
                    rag_context += f"{i}. {qa}\n\n"
                has_content = True

            # Add NCERT content
            if rag_results.get('ncert'):
                rag_context += "\n📖 NCERT Textbook Content:\n"
                for i, ncert in enumerate(rag_results['ncert'][:1], 1):
                    rag_context += f"{i}. {ncert}\n\n"
                has_content = True

            if has_content:
                context += rag_context
                context += "Use the above RETRIEVED KNOWLEDGE to help answer the student's question.\n\n"

        # Add homework context
        if homework_context:
            context += f"""
HOMEWORK CONTEXT:
- Subject: {homework_context.get('detected_subject', 'Unknown')}
- Topic: {homework_context.get('chapter_topic', 'General')}
- Content: {homework_context.get('extracted_text', '')[:500]}...

"""

        # Add chat history
        if chat_history:
            context += "PREVIOUS CONVERSATION:\n"
            for msg in chat_history[-5:]:  # Last 5 messages for context
                role = "Student" if msg['role'] == 'user' else "You"
                context += f"{role}: {msg['message']}\n"

        context += f"\nStudent's Question: {message}\n\nYour Response:"

        # STEP 3: Generate response with selected LLM provider
        print(f"💬 Chat with {current_provider.upper()}...")
        response = llm.chat_with_context(context)

        return response

    except Exception as e:
        print(f"Error in chat: {e}")
        if language_preference == 'hi':
            return f"माफ़ करें, मुझे कुछ समस्या हो रही है। कृपया फिर से प्रयास करें। Error: {str(e)}"
        else:
            return f"Sorry, I'm having some trouble. Please try again. Error: {str(e)}"


async def explain_concept(
    concept: str,
    subject: str,
    grade_level: int = 3,
    language: str = "en"
) -> str:
    """
    Explain a concept in simple terms

    Args:
        concept: The concept to explain (e.g., "multiplication")
        subject: Subject context (Math, Science, etc.)
        grade_level: Student's grade level
        language: Response language ('en' or 'hi')

    Returns:
        Simple explanation with examples
    """

    lang_instruction = "in Hindi" if language == 'hi' else "in English"

    prompt = f"""
Explain the concept of "{concept}" in {subject} to a Class {grade_level} student {lang_instruction}.

Requirements:
- Use very simple words
- Give 2-3 examples with everyday objects
- Make it interesting and relatable
- Keep it under 200 words
"""

    try:
        response = llm.chat_with_context(prompt)
        return response
    except Exception as e:
        return f"Error explaining concept: {str(e)}"


async def generate_step_by_step_solution(
    question: str,
    subject: str,
    grade_level: int = 3,
    language: str = "en"
) -> str:
    """
    Generate step-by-step solution for a problem

    Args:
        question: The question to solve
        subject: Subject (Math, Science, etc.)
        grade_level: Student's grade
        language: Response language

    Returns:
        Step-by-step solution
    """

    lang_instruction = "in Hindi" if language == 'hi' else "in English"

    prompt = f"""
Solve this Class {grade_level} {subject} problem step-by-step {lang_instruction}:

Question: {question}

Provide:
1. Understanding the question
2. Step-by-step solution with explanation
3. Final answer
4. (Optional) Alternative method if applicable

Use simple language suitable for Class {grade_level} student.
"""

    try:
        response = llm.chat_with_context(prompt)
        return response
    except Exception as e:
        return f"Error generating solution: {str(e)}"
