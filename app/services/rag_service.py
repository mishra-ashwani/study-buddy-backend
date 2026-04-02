"""
RAG Service using ChromaDB for semantic search
Stores educational content, Q&A pairs, and NCERT material
Supports multiple embedding providers: Gemini, OpenAI, Sentence Transformers
"""
import chromadb
from chromadb.utils import embedding_functions
from app.core.config import settings
from typing import List, Dict, Optional
from uuid import uuid4
from datetime import datetime
import json
import os


class RAGService:
    """
    Retrieval-Augmented Generation service using ChromaDB
    Provides semantic search over educational content
    Supports multiple embedding providers
    """

    def __init__(self, embedding_provider: str = None):
        """
        Initialize RAG service with chosen embedding provider

        Args:
            embedding_provider: 'openai', 'gemini', or 'sentence-transformers'
                               Defaults to environment variable or 'openai'
        """
        # Initialize ChromaDB with persistent storage
        self.client = chromadb.PersistentClient(path="./chroma_db")

        # Determine which embedding provider to use
        self.embedding_provider = embedding_provider or os.getenv('EMBEDDING_PROVIDER', 'openai')

        # Initialize embedding function based on provider
        self.embedding_fn = self._get_embedding_function()

        print(f"🔧 RAG Service initialized with {self.embedding_provider.upper()} embeddings")

        # Create separate collections for different content types
        self._init_collections()

    def _get_embedding_function(self):
        """Get the appropriate embedding function based on provider"""

        if self.embedding_provider == 'openai':
            if not settings.OPENAI_API_KEY:
                raise ValueError("OpenAI API key not configured")
            return embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.OPENAI_API_KEY,
                model_name="text-embedding-3-small"  # Cost-effective, good quality
            )

        elif self.embedding_provider == 'gemini':
            if not settings.GEMINI_API_KEY:
                raise ValueError("Gemini API key not configured")
            return embedding_functions.GoogleGenerativeAiEmbeddingFunction(
                api_key=settings.GEMINI_API_KEY,
                model_name="models/embedding-001"
            )

        elif self.embedding_provider == 'sentence-transformers':
            # Local embeddings - no API key needed, runs on your machine
            return embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"  # Fast, lightweight
            )

        else:
            raise ValueError(f"Unknown embedding provider: {self.embedding_provider}")

    def _init_collections(self):
        """Initialize vector collections"""

        # Collection for NCERT textbook content
        self.ncert_collection = self.client.get_or_create_collection(
            name="ncert_textbooks",
            embedding_function=self.embedding_fn,
            metadata={"description": "NCERT textbook content for classes 1-12"}
        )

        # Collection for successful Q&A pairs from student interactions
        self.qa_collection = self.client.get_or_create_collection(
            name="successful_qa_pairs",
            embedding_function=self.embedding_fn,
            metadata={"description": "High-quality Q&A pairs from tutoring sessions"}
        )

        # Collection for concept explanations
        self.concepts_collection = self.client.get_or_create_collection(
            name="concept_explanations",
            embedding_function=self.embedding_fn,
            metadata={"description": "Educational concept explanations"}
        )

    def search_knowledge(
        self,
        query: str,
        grade: int,
        subject: str,
        language: str = "en",
        n_results: int = 3
    ) -> Dict[str, List[str]]:
        """
        Search for relevant educational content across all collections

        Args:
            query: Student's question
            grade: Student's grade level (1-12)
            subject: Subject (Math, Science, English, etc.)
            language: Preferred language (en/hi)
            n_results: Number of results to retrieve

        Returns:
            Dictionary with retrieved content from each collection
        """

        results = {}

        # Search NCERT content
        try:
            ncert_results = self.ncert_collection.query(
                query_texts=[query],
                n_results=n_results,
                where={
                    "$and": [
                        {"grade": {"$lte": grade + 1}},  # Allow content from grade+1
                        {"grade": {"$gte": max(1, grade - 1)}},  # And grade-1
                        {"subject": subject}
                    ]
                }
            )
            results['ncert'] = ncert_results['documents'][0] if ncert_results['documents'] else []
        except Exception as e:
            print(f"Error searching NCERT: {e}")
            results['ncert'] = []

        # Search previous Q&A pairs
        try:
            qa_results = self.qa_collection.query(
                query_texts=[query],
                n_results=n_results,
                where={
                    "grade": grade,
                    "subject": subject,
                    "language": language
                }
            )
            results['qa'] = qa_results['documents'][0] if qa_results['documents'] else []
        except Exception as e:
            print(f"Error searching Q&A: {e}")
            results['qa'] = []

        # Search concept explanations
        try:
            concept_results = self.concepts_collection.query(
                query_texts=[query],
                n_results=n_results,
                where={
                    "subject": subject,
                    "language": language
                }
            )
            results['concepts'] = concept_results['documents'][0] if concept_results['documents'] else []
        except Exception as e:
            print(f"Error searching concepts: {e}")
            results['concepts'] = []

        return results

    def index_qa_pair(
        self,
        question: str,
        answer: str,
        subject: str,
        grade: int,
        topic: str,
        language: str = "en",
        min_answer_length: int = 50
    ) -> bool:
        """
        Index a successful Q&A pair for future retrieval

        Args:
            question: Student's question
            answer: Tutor's answer
            subject: Subject area
            grade: Grade level
            topic: Homework topic
            language: Language of interaction
            min_answer_length: Minimum answer length to index (avoid short/error responses)

        Returns:
            True if indexed successfully
        """

        # Quality checks - only index good answers
        if len(answer) < min_answer_length:
            return False

        if "Error" in answer or "error" in answer.lower():
            return False

        if "Sorry" in answer and len(answer) < 100:
            return False

        try:
            doc_id = f"qa_{uuid4()}"

            # Format Q&A pair for storage
            content = f"Question: {question}\n\nAnswer: {answer}"

            self.qa_collection.add(
                ids=[doc_id],
                documents=[content],
                metadatas=[{
                    "subject": subject,
                    "grade": grade,
                    "topic": topic,
                    "language": language,
                    "question": question[:200],  # Store truncated question for metadata
                    "created_at": datetime.utcnow().isoformat(),
                    "type": "qa_pair"
                }]
            )

            print(f"✅ Indexed Q&A pair: {question[:50]}...")
            return True

        except Exception as e:
            print(f"❌ Error indexing Q&A: {e}")
            return False

    def index_ncert_content(
        self,
        content: str,
        subject: str,
        grade: int,
        chapter: str,
        topic: str,
        language: str = "en"
    ) -> bool:
        """
        Index NCERT textbook content

        Args:
            content: Educational content text
            subject: Subject (Math, Science, etc.)
            grade: Grade level (1-12)
            chapter: Chapter name/number
            topic: Specific topic
            language: Content language

        Returns:
            True if indexed successfully
        """

        try:
            doc_id = f"ncert_{subject}_{grade}_{uuid4()}"

            self.ncert_collection.add(
                ids=[doc_id],
                documents=[content],
                metadatas=[{
                    "subject": subject,
                    "grade": grade,
                    "chapter": chapter,
                    "topic": topic,
                    "language": language,
                    "source": f"NCERT Class {grade} {subject}",
                    "created_at": datetime.utcnow().isoformat()
                }]
            )

            print(f"✅ Indexed NCERT content: Class {grade} {subject} - {topic}")
            return True

        except Exception as e:
            print(f"❌ Error indexing NCERT content: {e}")
            return False

    def index_concept(
        self,
        concept_name: str,
        explanation: str,
        subject: str,
        grade_range: List[int],  # e.g., [1, 3] for classes 1-3
        language: str = "en",
        examples: Optional[List[str]] = None
    ) -> bool:
        """
        Index a concept explanation

        Args:
            concept_name: Name of the concept (e.g., "Addition")
            explanation: Clear explanation of the concept
            subject: Subject area
            grade_range: Applicable grade levels [min, max]
            language: Language of explanation
            examples: Optional list of examples

        Returns:
            True if indexed successfully
        """

        try:
            doc_id = f"concept_{concept_name.lower().replace(' ', '_')}_{uuid4()}"

            # Build content with examples
            content = f"Concept: {concept_name}\n\n{explanation}"
            if examples:
                content += "\n\nExamples:\n" + "\n".join(f"- {ex}" for ex in examples)

            self.concepts_collection.add(
                ids=[doc_id],
                documents=[content],
                metadatas=[{
                    "concept": concept_name,
                    "subject": subject,
                    "grade_min": grade_range[0],
                    "grade_max": grade_range[1],
                    "language": language,
                    "created_at": datetime.utcnow().isoformat()
                }]
            )

            print(f"✅ Indexed concept: {concept_name} ({subject})")
            return True

        except Exception as e:
            print(f"❌ Error indexing concept: {e}")
            return False

    def has_relevant_answer(self, query: str, grade: int, subject: str) -> Optional[str]:
        """
        Check if we have a relevant answer in the knowledge base
        Returns the answer if found, None otherwise

        This can help avoid LLM calls for common questions
        """

        results = self.search_knowledge(query, grade, subject, n_results=1)

        # Check Q&A collection first (most relevant)
        if results.get('qa') and len(results['qa']) > 0:
            # Extract answer from Q&A format
            qa_text = results['qa'][0]
            if "Answer:" in qa_text:
                answer = qa_text.split("Answer:")[1].strip()
                # Return if highly similar (would need similarity score from ChromaDB)
                return answer

        return None

    def get_stats(self) -> Dict:
        """Get statistics about indexed content"""

        return {
            "ncert_documents": self.ncert_collection.count(),
            "qa_pairs": self.qa_collection.count(),
            "concepts": self.concepts_collection.count(),
            "total_documents": (
                self.ncert_collection.count() +
                self.qa_collection.count() +
                self.concepts_collection.count()
            )
        }


# Global instance
rag_service = RAGService()
