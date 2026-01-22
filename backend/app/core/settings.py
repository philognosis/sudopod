"""
Application settings loaded from environment variables.

This module provides a centralized configuration system using Pydantic Settings.
All configuration is loaded from environment variables or .env file.
"""

from functools import lru_cache
from pathlib import Path
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings with environment variable support.

    All settings can be overridden via environment variables.
    Prefix: SUDOPOD_ (e.g., SUDOPOD_DEBUG=true)
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="SUDOPOD_",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "Synthetix Foundry"
    app_version: str = "1.0.0"
    environment: str = Field(default="development", description="Environment: development, staging, production")
    debug: bool = Field(default=False, description="Enable debug mode")

    # Server
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, ge=1, le=65535, description="Server port")
    workers: int = Field(default=4, ge=1, le=32, description="Number of workers")

    # Security
    secret_key: str = Field(
        default="change-me-in-production-use-secure-random-string",
        min_length=32,
        description="Secret key for signing"
    )
    api_key_header: str = Field(default="X-API-Key", description="API key header name")
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"],
        description="Allowed CORS origins"
    )

    # Database (metadata storage - PostgreSQL)
    database_url: str = Field(
        default="postgresql://sudopod:sudopod_secret@localhost:5432/sudopod",
        description="Database connection URL for metadata storage"
    )

    # Redis (job queue and caching)
    redis_url: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )

    # Demo mode
    demo_mode: bool = Field(
        default=False,
        description="Enable demo mode with mock data (no real DB connections)"
    )

    # Privacy defaults
    default_epsilon: float = Field(default=1.0, ge=0.01, le=10.0, description="Default DP epsilon")
    default_delta: float = Field(default=1e-5, ge=1e-9, le=1e-3, description="Default DP delta")
    k_anonymity_threshold: int = Field(default=5, ge=2, le=100, description="k-anonymity threshold")
    l_diversity_threshold: int = Field(default=3, ge=2, le=50, description="l-diversity threshold")

    # Processing
    max_workers: int = Field(default=8, ge=1, le=64, description="Max processing workers")
    chunk_size: int = Field(default=10000, ge=100, le=1000000, description="Data chunk size")
    batch_size: int = Field(default=1000, ge=10, le=100000, description="Batch size for generation")
    max_sample_size: int = Field(default=10000, ge=100, le=100000, description="Max sample size for analysis")

    # File storage
    upload_dir: Path = Field(default=Path("./uploads"), description="Upload directory")
    output_dir: Path = Field(default=Path("./outputs"), description="Output directory")
    temp_dir: Path = Field(default=Path("./temp"), description="Temp directory")

    # Secure enclave
    enclave_enabled: bool = Field(default=True, description="Enable secure enclave")
    enclave_isolation_mode: str = Field(default="strict", description="Enclave isolation mode")

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        """Validate environment value."""
        allowed = {"development", "staging", "production", "test"}
        if v.lower() not in allowed:
            raise ValueError(f"environment must be one of: {allowed}")
        return v.lower()

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from comma-separated string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment == "development"

    @property
    def is_test(self) -> bool:
        """Check if running in test mode."""
        return self.environment == "test"

    def ensure_directories(self) -> None:
        """Create required directories if they don't exist."""
        for directory in [self.upload_dir, self.output_dir, self.temp_dir]:
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: Application settings
    """
    return Settings()


# Convenience alias
settings = get_settings()
