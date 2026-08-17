from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    PROJECT_NAME: str = "FastAPI App"
    VERSION: str = "0.1.0"
    DESCRIPTION: str = "fast api"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False

    SECRET_KEY: str = Field(..., min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    OAUTH2_TOKEN_URL: str = "/api/v1/auth/login"

    DATABASE_URL: str = Field(..., description="Async SQLAlchemy database URL")
    DB_ECHO_SQL: bool = False

    VALKEY_HOST: str = "localhost"
    VALKEY_PORT: int = 6379
    VALKEY_URL: str = "redis://localhost:6379/0"
    CACHE_DEFAULT_TTL: int = 300

    RATE_LIMIT_LOGIN: str = "5/minute"
    RATE_LIMIT_DEFAULT: str = "60/minute"

    # Cloudinary Configuration
    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""
    CLOUDINARY_URL: str = ""




    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings: Settings = get_settings()