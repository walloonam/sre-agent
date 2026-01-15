from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field("ai-sre-agent", description="Service name")
    prom_url: str = Field("http://localhost:9090", description="Prometheus base URL")
    loki_url: str = Field("http://localhost:3100", description="Loki base URL")
    slack_webhook: str | None = Field(default=None, description="Slack incoming webhook URL")
    enable_gemini: bool = Field(False, description="Toggle Gemini usage")
    gemini_api_key: str | None = Field(default=None, description="Gemini API key")
    gemini_model: str = Field("gemini-1.5-flash-latest", description="Gemini model name")
    dry_run: bool = Field(True, description="Global dry-run mode")
    enable_remediation: bool = Field(False, description="Allow remediation actions when True")
    history_dir: str = Field("./data/incidents", description="Incident history directory")
    request_timeout: float = Field(8.0, description="HTTP client timeout in seconds")
    request_retries: int = Field(2, description="Number of HTTP retry attempts")
    environment: str = Field("local", description="Deployment environment name")
    cors_origins: str = Field("*", description="Comma-separated CORS origins")


def get_settings() -> Settings:
    """Load and return settings."""
    return Settings()
