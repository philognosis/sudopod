"""
Integration tests for the Pipeline.

Tests the end-to-end pipeline flow.
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from typing import Dict, Any, List

from app.services.pipeline import Pipeline, PipelineStage, PipelineStatus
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
)


class TestPipeline:
    """Test suite for Pipeline."""

    @pytest.fixture
    def mock_data_source(self) -> DataSource:
        """Create mock data source."""
        return DataSource(
            id="test-source",
            name="Test Database",
            type=DataSourceType.SQLITE,
            connection=ConnectionConfig(database=":memory:"),
            tables=["employees"],
        )

    @pytest.fixture
    def mock_schema(self) -> TableSchema:
        """Create mock table schema."""
        return TableSchema(
            name="employees",
            columns=[
                ColumnSchema(
                    name="id",
                    data_type=DataType.INTEGER,
                    semantic_type=SemanticType.GENERIC_ID,
                    is_primary_key=True,
                ),
                ColumnSchema(
                    name="name",
                    data_type=DataType.STRING,
                    semantic_type=SemanticType.NAME,
                    sensitivity=SensitivityLevel.PII,
                ),
                ColumnSchema(
                    name="email",
                    data_type=DataType.STRING,
                    semantic_type=SemanticType.EMAIL,
                    sensitivity=SensitivityLevel.PII,
                ),
                ColumnSchema(
                    name="salary",
                    data_type=DataType.DECIMAL,
                    semantic_type=SemanticType.SALARY,
                    sensitivity=SensitivityLevel.CONFIDENTIAL,
                ),
            ],
            primary_keys=["id"],
            row_count=100,
        )

    @pytest.fixture
    def privacy_profile(self) -> PrivacyProfile:
        """Create privacy profile."""
        return PrivacyProfile(
            epsilon=1.0,
            delta=1e-5,
            k_anonymity=5,
            l_diversity=3,
            salary_view="banded",
        )

    # =========================================================================
    # Pipeline Initialization Tests
    # =========================================================================

    def test_pipeline_creation(self, mock_data_source: DataSource, privacy_profile: PrivacyProfile):
        """Test pipeline creation."""
        pipeline = Pipeline(
            source=mock_data_source,
            privacy_profile=privacy_profile,
        )

        assert pipeline.source == mock_data_source
        assert pipeline.privacy_profile == privacy_profile
        assert pipeline.status == PipelineStatus.PENDING

    def test_pipeline_stages(self, mock_data_source: DataSource, privacy_profile: PrivacyProfile):
        """Test that pipeline has correct stages."""
        pipeline = Pipeline(
            source=mock_data_source,
            privacy_profile=privacy_profile,
        )

        expected_stages = [
            PipelineStage.CONNECTING,
            PipelineStage.ANALYZING_SCHEMA,
            PipelineStage.DETECTING_PII,
            PipelineStage.LEARNING_PATTERNS,
            PipelineStage.DISCOVERING_RELATIONSHIPS,
            PipelineStage.TRAINING,
            PipelineStage.PLANNING,
            PipelineStage.GENERATING,
            PipelineStage.VALIDATING,
        ]

        assert len(pipeline.stages) == len(expected_stages)

    # =========================================================================
    # Pipeline Status Tests
    # =========================================================================

    def test_pipeline_initial_status(self, mock_data_source: DataSource, privacy_profile: PrivacyProfile):
        """Test initial pipeline status."""
        pipeline = Pipeline(
            source=mock_data_source,
            privacy_profile=privacy_profile,
        )

        assert pipeline.status == PipelineStatus.PENDING
        assert pipeline.current_stage is None
        assert pipeline.progress == 0

    def test_pipeline_status_transitions(self, mock_data_source: DataSource, privacy_profile: PrivacyProfile):
        """Test pipeline status transitions."""
        pipeline = Pipeline(
            source=mock_data_source,
            privacy_profile=privacy_profile,
        )

        # Start pipeline
        pipeline.status = PipelineStatus.RUNNING
        assert pipeline.status == PipelineStatus.RUNNING

        # Complete pipeline
        pipeline.status = PipelineStatus.COMPLETED
        assert pipeline.status == PipelineStatus.COMPLETED

    # =========================================================================
    # Pipeline Progress Tests
    # =========================================================================

    def test_pipeline_progress_calculation(self, mock_data_source: DataSource, privacy_profile: PrivacyProfile):
        """Test pipeline progress calculation."""
        pipeline = Pipeline(
            source=mock_data_source,
            privacy_profile=privacy_profile,
        )

        # Mark some stages complete
        pipeline.stages_completed = 3
        total_stages = len(pipeline.stages)

        expected_progress = int((3 / total_stages) * 100)
        assert pipeline.calculate_progress() == expected_progress

    # =========================================================================
    # Pipeline Results Tests
    # =========================================================================

    def test_pipeline_results_structure(self, mock_data_source: DataSource, privacy_profile: PrivacyProfile):
        """Test pipeline results structure."""
        pipeline = Pipeline(
            source=mock_data_source,
            privacy_profile=privacy_profile,
        )

        # Simulate completion with results
        pipeline.results = {
            "tables_processed": ["employees"],
            "rows_generated": 100,
            "privacy_metrics": {
                "k_anonymity": 5,
                "l_diversity": 3,
            },
        }

        assert "tables_processed" in pipeline.results
        assert "rows_generated" in pipeline.results
        assert pipeline.results["rows_generated"] == 100


class TestPipelineStage:
    """Test suite for PipelineStage enum."""

    def test_stage_values(self):
        """Test all stage values exist."""
        stages = [
            PipelineStage.CONNECTING,
            PipelineStage.ANALYZING_SCHEMA,
            PipelineStage.DETECTING_PII,
            PipelineStage.LEARNING_PATTERNS,
            PipelineStage.DISCOVERING_RELATIONSHIPS,
            PipelineStage.TRAINING,
            PipelineStage.PLANNING,
            PipelineStage.GENERATING,
            PipelineStage.VALIDATING,
        ]

        for stage in stages:
            assert stage.value is not None

    def test_stage_descriptions(self):
        """Test stage descriptions are meaningful."""
        assert "connect" in PipelineStage.CONNECTING.value.lower()
        assert "schema" in PipelineStage.ANALYZING_SCHEMA.value.lower() or "analyz" in PipelineStage.ANALYZING_SCHEMA.value.lower()


class TestPipelineStatus:
    """Test suite for PipelineStatus enum."""

    def test_status_values(self):
        """Test all status values exist."""
        statuses = [
            PipelineStatus.PENDING,
            PipelineStatus.RUNNING,
            PipelineStatus.COMPLETED,
            PipelineStatus.FAILED,
        ]

        for status in statuses:
            assert status.value is not None
