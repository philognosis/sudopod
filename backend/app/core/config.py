"""
Application configuration with security-first defaults
"""

import os
from typing import Optional, List
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from enum import Enum


class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"


class SecurityLevel(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class DataViewType(str, Enum):
    DEV_TEST = "dev_test"  # Low sensitivity - banded/noisy values
    ANALYTICS = "analytics"  # High sensitivity - DP-protected
    FULL_FIDELITY = "full_fidelity"  # Requires special clearance


class Settings(BaseSettings):
    """Application settings with secure defaults"""
    model_config = SettingsConfigDict(env_prefix="SUDOPOD_")

    # Application
    app_name: str = "Synthetix Foundry"
    app_version: str = "1.0.0"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 4

    # Security
    secret_key: str = os.getenv("SECRET_KEY", "change-me-in-production")
    api_key_header: str = "X-API-Key"
    cors_origins: str = "http://localhost:3000,http://localhost:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # Database (metadata storage - PostgreSQL)
    database_url: str = "postgresql://sudopod:sudopod_secret@localhost:5432/sudopod"

    # Redis (job queue and caching)
    redis_url: str = "redis://localhost:6379/0"

    # Demo mode
    demo_mode: bool = False

    # Privacy defaults
    default_epsilon: float = 1.0  # Differential privacy budget
    default_delta: float = 1e-5
    k_anonymity_threshold: int = 5

    # Processing
    max_workers: int = 8
    chunk_size: int = 10000
    batch_size: int = 1000

    # Secure enclave simulation
    enclave_enabled: bool = True
    enclave_isolation_mode: str = "strict"

    # File storage
    upload_dir: str = "./uploads"
    output_dir: str = "./outputs"
    temp_dir: str = "./temp"

    # class Config:
    #     env_file = ".env"
    #     case_sensitive = False


class PrivacyConfig(BaseModel):
    """Privacy configuration for data generation"""
    epsilon: float = 1.0
    delta: float = 1e-5
    k_anonymity: int = 5
    l_diversity: int = 3
    enable_stylometry_protection: bool = True
    enable_attribute_inference_protection: bool = True
    max_unique_combinations: int = 100


class GeneratorConfig(BaseModel):
    """Configuration for synthetic data generators"""
    preserve_relationships: bool = True
    preserve_hierarchies: bool = True
    preserve_temporal_consistency: bool = True
    generate_edge_cases: bool = True
    edge_case_ratio: float = 0.05
    anomaly_types: List[str] = ["outliers", "rare_combinations", "edge_values"]


settings = Settings()
