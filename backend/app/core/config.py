from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    # PostgreSQL database connection URL
    DATABASE_URL: str

    # Secret key used for JWT authentication
    SECRET_KEY: str

    # Algorithm used to create JWT tokens
    ALGORITHM: str = "HS256"

    # JWT token expiry time in minutes
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
