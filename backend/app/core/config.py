from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Auto Video Generator"
    APP_ENV: str = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite:///./storage/app.db"

    # Redis & Queue
    REDIS_URL: str = "redis://localhost:6379/0"
    QUEUE_MODE: str = "auto"  # 'auto' | 'redis' | 'disabled'
    QUEUE_NAME: str = "video-jobs"

    # Storage
    STORAGE_DIR: str = "./storage"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Security (Phase 4)
    JWT_SECRET_KEY: str = "change-me-in-production"

    # External APIs (Phase 2)
    GEMINI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""
    PEXELS_API_KEY: str = ""
    PIXABAY_API_KEY: str = ""
    ELEVENLABS_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        if not self.CORS_ORIGINS:
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
