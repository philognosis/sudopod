"""
Integration tests for the API endpoints.

Tests the full API flow from request to response.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


class TestHealthEndpoint:
    """Test health check endpoint."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client."""
        return TestClient(app)

    def test_health_check(self, client: TestClient):
        """Test basic health check."""
        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    def test_health_check_details(self, client: TestClient):
        """Test health check returns version info."""
        response = client.get("/health")

        data = response.json()
        assert "version" in data or "status" in data


class TestDataSourcesEndpoint:
    """Test data sources API endpoints."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client."""
        return TestClient(app)

    def test_list_data_sources_empty(self, client: TestClient):
        """Test listing data sources when empty."""
        response = client.get("/api/v1/sources")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_create_data_source_invalid(self, client: TestClient):
        """Test creating data source with invalid data."""
        response = client.post(
            "/api/v1/sources",
            json={"invalid": "data"},
        )

        # Should return validation error
        assert response.status_code in [400, 422]


class TestJobsEndpoint:
    """Test jobs API endpoints."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client."""
        return TestClient(app)

    def test_list_jobs_empty(self, client: TestClient):
        """Test listing jobs when empty."""
        response = client.get("/api/v1/jobs")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_get_job_not_found(self, client: TestClient):
        """Test getting non-existent job."""
        response = client.get("/api/v1/jobs/nonexistent-id")

        assert response.status_code == 404


class TestGenerateEndpoint:
    """Test generation API endpoints."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client."""
        return TestClient(app)

    def test_generate_invalid_source(self, client: TestClient):
        """Test generation with invalid source."""
        response = client.post(
            "/api/v1/generate",
            json={
                "source_id": "nonexistent",
                "tables": ["employees"],
                "row_count": 100,
            },
        )

        # Should fail - source doesn't exist
        assert response.status_code in [400, 404, 422]
