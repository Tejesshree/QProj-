"""
Configuration module using Pydantic Settings.
Loads environment variables from .env file.
"""
from pydantic_settings import BaseSettings
from typing import Optional
import logging


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # MongoDB Configuration
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "qml_simulator"
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_workers: int = 4
    
    # Data Folder
    data_folder: str = "data"
    plots_folder: str = "plots"
    
    # Logging Configuration
    log_level: str = "INFO"
    log_format: str = "json"  # "json" or "text"
    
    # Security
    max_upload_size_mb: int = 100
    allowed_csv_mimetypes: list = ["text/csv", "application/vnd.ms-excel"]
    
    # Training Configuration
    max_concurrent_jobs: int = 2
    job_timeout_minutes: int = 60
    
    # OpenTelemetry (optional, for observability)
    enable_otel: bool = False
    otel_exporter_otlp_endpoint: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # Ignore extra env vars


def get_settings() -> Settings:
    """Get singleton settings instance."""
    return Settings()


def configure_logging(settings: Settings) -> logging.Logger:
    """
    Configure structured logging.
    Returns logger configured with level and format from settings.
    """
    logger = logging.getLogger("qml_backend")
    logger.setLevel(getattr(logging, settings.log_level.upper()))
    
    # Remove existing handlers
    logger.handlers.clear()
    
    if settings.log_format == "json":
        try:
            import json_logging
            json_logging.ENABLE_JSON_LOGGING = True
            json_logging.init_non_web(enable_json=True)
        except ImportError:
            # Fallback to standard format if json_logging not available
            _configure_text_logging(logger, settings)
    else:
        _configure_text_logging(logger, settings)
    
    return logger


def _configure_text_logging(logger: logging.Logger, settings: Settings) -> None:
    """Configure standard text logging format."""
    handler = logging.StreamHandler()
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
