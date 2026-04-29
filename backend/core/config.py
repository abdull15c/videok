from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "AI Video Processing Platform"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    allowed_hosts: str = "localhost,127.0.0.1,api,proxy,testserver"
    cors_origins: str = "http://localhost,http://localhost:3000,http://localhost:8080"

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"
    database_url: str = "postgresql+psycopg2://vidom:vidom@localhost:5432/vidom"
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 120
    api_token_user: str = "admin"
    api_token_password: str = "admin"
    rate_limit_per_minute: int = 60
    max_upload_size_mb: int = 1024
    celery_task_max_retries: int = 3
    jwt_secret_file: str | None = None
    api_token_password_file: str | None = None

    storage_root: Path = Field(default=Path("storage"))
    input_dir: Path = Field(default=Path("storage/input"))
    temp_dir: Path = Field(default=Path("storage/temp"))
    proxy_dir: Path = Field(default=Path("storage/proxy"))
    timelines_dir: Path = Field(default=Path("storage/timelines"))
    renders_dir: Path = Field(default=Path("storage/renders"))
    output_dir: Path = Field(default=Path("storage/output"))

    max_workers: int = 7
    default_quality: str = "max"
    default_zoom: bool = True
    default_ads: bool = True
    default_style: str = "cinematic"

    def model_post_init(self, __context) -> None:
        if self.jwt_secret_file:
            self.jwt_secret = Path(self.jwt_secret_file).read_text(encoding="utf-8").strip()
        if self.api_token_password_file:
            self.api_token_password = (
                Path(self.api_token_password_file).read_text(encoding="utf-8").strip()
            )
        if self.app_env.lower() == "production":
            if self.jwt_secret == "change-me-in-production":
                raise ValueError("JWT_SECRET must be set in production")
            if self.api_token_password == "admin":
                raise ValueError("API_TOKEN_PASSWORD must be set in production")

    @property
    def allowed_hosts_list(self) -> list[str]:
        return [item.strip() for item in self.allowed_hosts.split(",") if item.strip()]

    @property
    def cors_origins_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
