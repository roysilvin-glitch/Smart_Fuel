"""
Application configuration via Pydantic BaseSettings.
Loads from environment variables / .env file.
"""

from pydantic import field_validator
from pydantic_settings import BaseSettings


import os
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), ".env")

class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://smartfuel:smartfuel_secret_2024@localhost:5432/smartfuel"

    @field_validator("database_url")
    @classmethod
    def assemble_db_connection(cls, v: str) -> str:
        if v and v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql://", 1)
        return v

    # Server
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173"

    # App
    app_name: str = "SmartFuel"
    debug: bool = True

    model_config = {"env_file": env_path, "extra": "ignore"}

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


settings = Settings()
