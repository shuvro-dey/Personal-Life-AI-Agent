from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Personal Life AI Agent"
    APP_ENV: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "127.0.0.1"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database
    DATABASE_URL: str = "sqlite:///./app.db"

    # Authentication
    JWT_SECRET: str = "development_super_secret_jwt_key_change_in_production_32chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # AI Configuration (Google GenAI)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"

    # Timezone
    DEFAULT_TIMEZONE: str = "Asia/Dhaka"

    # Personal Cloud Storage
    STORAGE_UPLOAD_DIR: str = "uploads/storage"
    STORAGE_QUOTA_BYTES: int = 5 * 1024 * 1024 * 1024  # 5 GB soft quota per user
    STORAGE_MAX_FILE_BYTES: int = 50 * 1024 * 1024     # 50 MB max single file upload

    # Social & Media (Feed, Videos, Music)
    SOCIAL_UPLOAD_DIR: str = "uploads/social"
    MUSIC_UPLOAD_DIR: str = "uploads/music"
    SOCIAL_MAX_IMAGE_BYTES: int = 5 * 1024 * 1024      # 5 MB max image upload
    SOCIAL_MAX_VIDEO_BYTES: int = 100 * 1024 * 1024    # 100 MB max video upload
    MUSIC_MAX_AUDIO_BYTES: int = 50 * 1024 * 1024      # 50 MB max audio upload

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
