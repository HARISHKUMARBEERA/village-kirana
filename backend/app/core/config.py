from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Settings(BaseSettings):
    app_name: str = "Village Kirana API"
    api_v1_prefix: str = "/api/v1"
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_database: str = "village_kirana"
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 10080
    backend_cors_origins: str = "http://localhost:5173"
    admin_email: str = ""
    admin_password: str = ""
    delivery_email: str = ""
    delivery_password: str = ""

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_secret(cls, value: str) -> str:
        if len(value) < 32 or value in {"change-me-before-production", "replace-with-a-long-random-secret"}:
            raise ValueError("JWT_SECRET_KEY must be a random secret of at least 32 characters")
        return value

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
