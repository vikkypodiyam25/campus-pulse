# Import required classes from pydantic-settings
from pydantic_settings import BaseSettings, SettingsConfigDict


# Settings class manages all project configuration
class Settings(BaseSettings):

    # PostgreSQL database connection URL
    DATABASE_URL: str

    # Secret key used for JWT authentication
    SECRET_KEY: str

    # Algorithm used to create JWT tokens
    ALGORITHM: str = "HS256"

    # JWT token expiry time in minutes
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Read environment variables from the .env file
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8"
    )


# Create a settings object that other files can use
settings = Settings()