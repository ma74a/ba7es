"""Application settings loader backed by environment variables and `.env`.

Responsibility:
    Centralize typed configuration for LLM and search provider credentials and
    default model settings via Settings and get_settings().
Inputs / Outputs:
    Reads environment variables and .env (UTF-8, ignoring unknown keys);
    produces a Settings instance with SecretStr API keys and string
    model/host defaults.
Interactions:
    Uses pydantic.SecretStr and pydantic_settings.BaseSettings; called
    by CLI entry-point scripts in scripts/.
Out of scope:
    Does not cache settings (each call instantiates Settings), validate
    credentials against remote APIs, or instantiate LLM/search clients.
"""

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