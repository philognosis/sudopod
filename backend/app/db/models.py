"""
SQLAlchemy ORM models for metadata storage.

These models persist data source configurations, generation jobs,
and their results to the PostgreSQL metadata database.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column, String, Boolean, Integer, Float, DateTime, Text, JSON,
    Enum as SAEnum, ForeignKey
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


def generate_uuid() -> str:
    return str(uuid.uuid4())


class DataSourceModel(Base):
    """Persistent storage for data source configurations."""

    __tablename__ = "data_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # postgresql, mysql, sqlite, etc.
    status = Column(String(50), default="disconnected")  # connected, disconnected, error

    # Connection details (encrypted in production)
    host = Column(String(255))
    port = Column(Integer)
    database = Column(String(255))
    username = Column(String(255))
    password = Column(Text)  # Should be encrypted
    connection_string = Column(Text)
    ssl_enabled = Column(Boolean, default=False)

    # File source details
    file_type = Column(String(50))
    file_path = Column(Text)

    # Discovered schema metadata
    tables_json = Column(JSON, default=list)  # List of table names
    schema_json = Column(JSON)  # Full schema analysis result

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_connected_at = Column(DateTime)

    # Metadata
    metadata_json = Column(JSON, default=dict)

    # Relationships
    jobs = relationship("GenerationJobModel", back_populates="source")

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "id": self.id,
            "name": self.name,
            "type": self.type,
            "status": self.status,
            "connection": {
                "host": self.host,
                "port": self.port,
                "database": self.database,
                "username": self.username,
                "ssl_enabled": self.ssl_enabled,
            },
            "tables": self.tables_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_connected_at": self.last_connected_at.isoformat() if self.last_connected_at else None,
        }


class GenerationJobModel(Base):
    """Persistent storage for generation jobs."""

    __tablename__ = "generation_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    source_id = Column(String(36), ForeignKey("data_sources.id"), nullable=False)
    status = Column(String(50), default="queued")  # queued, running, completed, failed, cancelled
    view_type = Column(String(50), default="dev_test")

    # Configuration
    tables_json = Column(JSON, default=list)  # Target tables
    row_multiplier = Column(Float, default=1.0)
    privacy_config_json = Column(JSON)  # PrivacyProfile as JSON

    # Progress tracking
    current_stage = Column(String(100))
    progress = Column(Float, default=0.0)
    stages_json = Column(JSON)  # Full stage progress
    table_statuses_json = Column(JSON)  # Per-table progress

    # Results
    rows_generated = Column(Integer, default=0)
    output_location = Column(Text)
    result_json = Column(JSON)  # Summary of generated data
    error_message = Column(Text)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)

    # Relationships
    source = relationship("DataSourceModel", back_populates="jobs")

    def to_dict(self) -> dict:
        """Convert to dictionary for API response."""
        return {
            "id": self.id,
            "source_id": self.source_id,
            "source_name": self.source.name if self.source else None,
            "status": self.status,
            "view_type": self.view_type,
            "tables": self.tables_json or [],
            "row_multiplier": self.row_multiplier,
            "current_stage": self.current_stage,
            "progress": self.progress,
            "stages": self.stages_json,
            "table_statuses": self.table_statuses_json,
            "rows_generated": self.rows_generated,
            "output_location": self.output_location,
            "result": self.result_json,
            "error_message": self.error_message,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
