from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: SecretStr
    gemini_model: str

    ollama_model: str = "granite4:latest"
    ollama_host: str = "http://localhost:11434"

    tavily_api_key: SecretStr


def get_settings():
    """get settings"""
    return Settings()