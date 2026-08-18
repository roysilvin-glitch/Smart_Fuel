"""
Application configuration via Pydantic BaseSettings.
Loads from environment variables / .env file.
"""

from typing import Optional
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

    # Environment & Data Source
    env: str = "dev"  # "dev", "staging", "production"
    use_synthetic_data: bool = False
    fuel_api_key: Optional[str] = None  # RapidAPI key (fallback data source)
    fuel_api_host: str = "daily-petrol-diesel-lpg-cng-fuel-prices-in-india.p.rapidapi.com"

    # Alerts
    alert_webhook_url: Optional[str] = None  # Slack/Discord/generic webhook

    # Cache
    redis_url: Optional[str] = None  # Optional Redis backend

    # Auth
    secret_key: str = "dev-secret-change-in-production"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Monitoring
    sentry_dsn: Optional[str] = None

    model_config = {"env_file": env_path, "extra": "ignore"}

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def is_production(self) -> bool:
        return self.env.lower() == "production"


settings = Settings()
