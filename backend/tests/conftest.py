"""
Pytest configuration and fixtures for Sudopod tests.

This module provides shared fixtures and configuration for all tests.
"""

import os
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Dict, Generator, List, Any
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

# Set test environment before importing app modules
os.environ["SUDOPOD_ENVIRONMENT"] = "test"
os.environ["SUDOPOD_DEBUG"] = "false"
os.environ["SUDOPOD_SECRET_KEY"] = "test-secret-key-for-testing-only-32chars"

from app.main import app
from app.core.settings import Settings, get_settings
from app.models.schemas import (
    DataSource,
    DataSourceType,
    ConnectionConfig,
    TableSchema,
    ColumnSchema,
    DataType,
    SemanticType,
    SensitivityLevel,
    PrivacyProfile,
    SyntheticProfile,
)


# =============================================================================
# Settings Fixtures
# =============================================================================

@pytest.fixture
def test_settings() -> Settings:
    """Create test settings instance."""
    return Settings(
        environment="test",
        debug=False,
        secret_key="test-secret-key-for-testing-only-32chars",
        database_url="sqlite:///:memory:",
        upload_dir=Path(tempfile.mkdtemp()),
        output_dir=Path(tempfile.mkdtemp()),
        temp_dir=Path(tempfile.mkdtemp()),
    )


# =============================================================================
# API Client Fixtures
# =============================================================================

@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Create synchronous test client."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
async def async_client() -> AsyncGenerator[AsyncClient, None]:
    """Create async test client."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


# =============================================================================
# Data Source Fixtures
# =============================================================================

@pytest.fixture
def sample_connection_config() -> ConnectionConfig:
    """Create sample connection config."""
    return ConnectionConfig(
        host="localhost",
        port=5432,
        database="test_db",
        username="test_user",
        password="test_pass",
    )


@pytest.fixture
def sample_data_source(sample_connection_config: ConnectionConfig) -> DataSource:
    """Create sample data source."""
    return DataSource(
        id="test-source-id",
        name="Test HR Database",
        type=DataSourceType.POSTGRESQL,
        connection=sample_connection_config,
        tables=["employees", "departments", "salaries"],
    )


@pytest.fixture
def sample_sqlite_source() -> DataSource:
    """Create sample SQLite data source."""
    return DataSource(
        id="sqlite-source-id",
        name="Test SQLite DB",
        type=DataSourceType.SQLITE,
        connection=ConnectionConfig(database=":memory:"),
    )


# =============================================================================
# Schema Fixtures
# =============================================================================

@pytest.fixture
def sample_column_schemas() -> List[ColumnSchema]:
    """Create sample column schemas."""
    return [
        ColumnSchema(
            name="id",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.GENERIC_ID,
            sensitivity=SensitivityLevel.INTERNAL,
            is_primary_key=True,
            nullable=False,
        ),
        ColumnSchema(
            name="first_name",
            data_type=DataType.STRING,
            semantic_type=SemanticType.FIRST_NAME,
            sensitivity=SensitivityLevel.PII,
            nullable=False,
        ),
        ColumnSchema(
            name="last_name",
            data_type=DataType.STRING,
            semantic_type=SemanticType.LAST_NAME,
            sensitivity=SensitivityLevel.PII,
            nullable=False,
        ),
        ColumnSchema(
            name="email",
            data_type=DataType.STRING,
            semantic_type=SemanticType.EMAIL,
            sensitivity=SensitivityLevel.PII,
            nullable=False,
        ),
        ColumnSchema(
            name="salary",
            data_type=DataType.DECIMAL,
            semantic_type=SemanticType.SALARY,
            sensitivity=SensitivityLevel.CONFIDENTIAL,
            nullable=True,
        ),
        ColumnSchema(
            name="department_id",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.GENERIC_ID,
            sensitivity=SensitivityLevel.INTERNAL,
            is_foreign_key=True,
            references_table="departments",
            references_column="id",
        ),
        ColumnSchema(
            name="manager_id",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.MANAGER_ID,
            sensitivity=SensitivityLevel.INTERNAL,
            is_foreign_key=True,
            references_table="employees",
            references_column="id",
            nullable=True,
        ),
    ]


@pytest.fixture
def sample_table_schema(sample_column_schemas: List[ColumnSchema]) -> TableSchema:
    """Create sample table schema."""
    return TableSchema(
        name="employees",
        columns=sample_column_schemas,
        primary_keys=["id"],
        foreign_keys=["department_id", "manager_id"],
        row_count=1000,
        is_hierarchical=True,
        hierarchy_column="manager_id",
    )


# =============================================================================
# Privacy & Generation Fixtures
# =============================================================================

@pytest.fixture
def sample_privacy_profile() -> PrivacyProfile:
    """Create sample privacy profile."""
    return PrivacyProfile(
        epsilon=1.0,
        delta=1e-5,
        k_anonymity=5,
        l_diversity=3,
        salary_view="banded",
        feedback_personas=True,
    )


@pytest.fixture
def sample_synthetic_profile(sample_privacy_profile: PrivacyProfile) -> SyntheticProfile:
    """Create sample synthetic profile."""
    return SyntheticProfile(
        name="Test Profile",
        description="Test synthetic data profile",
        privacy=sample_privacy_profile,
        view_type="dev_test",
    )


# =============================================================================
# Sample Data Fixtures
# =============================================================================

@pytest.fixture
def sample_employee_data() -> List[Dict[str, Any]]:
    """Create sample employee data for testing."""
    return [
        {
            "id": 1,
            "first_name": "John",
            "last_name": "Doe",
            "email": "john.doe@example.com",
            "salary": 75000.00,
            "department_id": 1,
            "manager_id": None,
        },
        {
            "id": 2,
            "first_name": "Jane",
            "last_name": "Smith",
            "email": "jane.smith@example.com",
            "salary": 85000.00,
            "department_id": 1,
            "manager_id": 1,
        },
        {
            "id": 3,
            "first_name": "Bob",
            "last_name": "Johnson",
            "email": "bob.johnson@example.com",
            "salary": 65000.00,
            "department_id": 2,
            "manager_id": 1,
        },
        {
            "id": 4,
            "first_name": "Alice",
            "last_name": "Williams",
            "email": "alice.williams@example.com",
            "salary": 95000.00,
            "department_id": 1,
            "manager_id": 2,
        },
        {
            "id": 5,
            "first_name": "Charlie",
            "last_name": "Brown",
            "email": "charlie.brown@example.com",
            "salary": 55000.00,
            "department_id": 3,
            "manager_id": 3,
        },
    ]


@pytest.fixture
def sample_feedback_data() -> List[Dict[str, Any]]:
    """Create sample feedback data for testing."""
    return [
        {
            "id": 1,
            "employee_id": 2,
            "reviewer_id": 1,
            "feedback": "Excellent performance this quarter. Jane consistently exceeded expectations.",
            "rating": 5,
        },
        {
            "id": 2,
            "employee_id": 3,
            "reviewer_id": 1,
            "feedback": "Good work overall. Some areas need improvement in communication.",
            "rating": 3,
        },
        {
            "id": 3,
            "employee_id": 4,
            "reviewer_id": 2,
            "feedback": "Outstanding leadership skills. Alice is ready for promotion.",
            "rating": 5,
        },
    ]


# =============================================================================
# Mock Fixtures
# =============================================================================

@pytest.fixture
def mock_connector():
    """Create mock connector."""
    connector = MagicMock()
    connector.connect.return_value = True
    connector.disconnect.return_value = True
    connector.is_connected = True
    connector.get_tables.return_value = ["employees", "departments", "salaries"]
    return connector


# =============================================================================
# Temporary Files Fixtures
# =============================================================================

@pytest.fixture
def temp_csv_file(tmp_path: Path) -> Path:
    """Create temporary CSV file for testing."""
    csv_content = """id,first_name,last_name,email,salary
1,John,Doe,john@example.com,75000
2,Jane,Smith,jane@example.com,85000
3,Bob,Johnson,bob@example.com,65000
"""
    csv_path = tmp_path / "test_data.csv"
    csv_path.write_text(csv_content)
    return csv_path


@pytest.fixture
def temp_json_file(tmp_path: Path) -> Path:
    """Create temporary JSON file for testing."""
    import json

    json_content = [
        {"id": 1, "name": "John", "email": "john@example.com"},
        {"id": 2, "name": "Jane", "email": "jane@example.com"},
    ]
    json_path = tmp_path / "test_data.json"
    json_path.write_text(json.dumps(json_content))
    return json_path
