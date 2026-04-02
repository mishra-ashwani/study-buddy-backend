from pydantic_settings import BaseSettings
from typing import Literal

class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080

    # LLM Provider Settings
    LLM_PROVIDER: Literal["gemini", "openai", "claude"] = "gemini"  # Default provider

    # Embedding Provider for RAG
    EMBEDDING_PROVIDER: Literal["gemini", "openai", "sentence-transformers"] = "openai"

    # API Keys for different providers
    GEMINI_API_KEY: str = ""  # Google Gemini API key
    OPENAI_API_KEY: str = ""  # OpenAI API key
    ANTHROPIC_API_KEY: str = ""  # Anthropic Claude API key

    # Model configurations
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_MODEL: str = "gpt-4o-mini"  # Cost-effective, fast
    CLAUDE_MODEL: str = "claude-3-5-haiku-20241022"  # Fast and affordable

    class Config:
        env_file = ".env"

settings = Settings()
