from pathlib import Path

from pydantic import field_validator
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

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def normalize_postgres_driver(cls, value: str) -> str:
        """Use the installed psycopg v3 driver for standard hosted Postgres URLs."""
        if isinstance(value, str):
            if value.startswith("postgres://"):
                return "postgresql+psycopg://" + value.removeprefix("postgres://")
            if value.startswith("postgresql://"):
                return "postgresql+psycopg://" + value.removeprefix("postgresql://")
        return value

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        # The backend and frontend share this local .env file. Ignore frontend
        # settings such as VITE_API_URL when loading backend configuration.
        extra="ignore",
    )


settings = Settings()
