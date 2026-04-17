from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "AI Document & Multimedia Q&A"
    API_PREFIX: str = "/api"
    DEBUG: bool = False

    SECRET_KEY: str = "change-me-in-production-use-a-long-random-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

    DATABASE_URL: str = "sqlite:///./qa_app.db"

    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    OPENAI_API_KEY: Optional[str] = None

    REDIS_URL: str = "redis://localhost:6379"
    RATE_LIMIT_REQUESTS: int = 30
    RATE_LIMIT_WINDOW: int = 60

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE: int = 500 * 1024 * 1024

    FAISS_INDEX_DIR: str = "./faiss_indexes"
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200

    WHISPER_MODEL: str = "base"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
