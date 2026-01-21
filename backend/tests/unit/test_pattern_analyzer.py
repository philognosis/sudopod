"""
Unit tests for the Pattern Analyzer.

Tests pattern learning and distribution detection.
"""

import pytest
from datetime import datetime, timedelta

from app.analyzers.pattern_analyzer import PatternAnalyzer, PatternProfile
from app.models.schemas import DataType, SemanticType


class TestPatternAnalyzer:
    """Test suite for PatternAnalyzer."""

    @pytest.fixture
    def analyzer(self) -> PatternAnalyzer:
        """Create analyzer instance."""
        return PatternAnalyzer()

    # =========================================================================
    # Numeric Pattern Tests
    # =========================================================================

    def test_analyze_numeric_distribution(self, analyzer: PatternAnalyzer):
        """Test numeric distribution analysis."""
        values = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]

        profile = analyzer.analyze(
            column_name="score",
            values=values,
            data_type=DataType.INTEGER,
        )

        assert profile.min_value == 10
        assert profile.max_value == 100
        assert profile.mean == 55
        assert profile.std_dev is not None

    def test_analyze_uniform_distribution(self, analyzer: PatternAnalyzer):
        """Test detection of uniform distribution."""
        import random
        random.seed(42)
        values = [random.uniform(0, 100) for _ in range(1000)]

        profile = analyzer.analyze(
            column_name="random_uniform",
            values=values,
            data_type=DataType.FLOAT,
        )

        assert profile.distribution_type in ["uniform", "unknown"]

    def test_analyze_normal_distribution(self, analyzer: PatternAnalyzer):
        """Test detection of normal distribution."""
        import random
        random.seed(42)
        values = [random.gauss(50, 10) for _ in range(1000)]

        profile = analyzer.analyze(
            column_name="random_normal",
            values=values,
            data_type=DataType.FLOAT,
        )

        # Should detect normal or at least compute statistics
        assert profile.mean is not None
        assert abs(profile.mean - 50) < 5  # Should be close to 50
        assert profile.std_dev is not None

    def test_analyze_percentiles(self, analyzer: PatternAnalyzer):
        """Test percentile calculation."""
        values = list(range(1, 101))  # 1 to 100

        profile = analyzer.analyze(
            column_name="sequential",
            values=values,
            data_type=DataType.INTEGER,
        )

        assert 50 in profile.percentiles
        assert profile.percentiles[50] == 50  # Median

    # =========================================================================
    # String Pattern Tests
    # =========================================================================

    def test_analyze_string_lengths(self, analyzer: PatternAnalyzer):
        """Test string length analysis."""
        values = ["abc", "defgh", "ij", "klmnop", "q"]

        profile = analyzer.analyze(
            column_name="text",
            values=values,
            data_type=DataType.STRING,
        )

        assert profile.min_length == 1
        assert profile.max_length == 6
        assert profile.avg_length is not None

    def test_analyze_email_pattern(self, analyzer: PatternAnalyzer):
        """Test email pattern detection."""
        values = [f"user{i}@example.com" for i in range(100)]

        profile = analyzer.analyze(
            column_name="email",
            values=values,
            data_type=DataType.STRING,
        )

        assert "email" in profile.regex_patterns

    def test_analyze_uuid_pattern(self, analyzer: PatternAnalyzer):
        """Test UUID pattern detection."""
        import uuid
        values = [str(uuid.uuid4()) for _ in range(100)]

        profile = analyzer.analyze(
            column_name="identifier",
            values=values,
            data_type=DataType.STRING,
        )

        assert "uuid" in profile.regex_patterns

    def test_analyze_code_pattern(self, analyzer: PatternAnalyzer):
        """Test code pattern detection (e.g., EMP-12345)."""
        values = [f"EMP-{i:05d}" for i in range(100)]

        profile = analyzer.analyze(
            column_name="employee_code",
            values=values,
            data_type=DataType.STRING,
        )

        assert "code_pattern" in profile.regex_patterns

    def test_analyze_common_prefixes(self, analyzer: PatternAnalyzer):
        """Test common prefix detection."""
        values = [f"PREFIX_{i}" for i in range(100)]

        profile = analyzer.analyze(
            column_name="codes",
            values=values,
            data_type=DataType.STRING,
        )

        assert len(profile.common_prefixes) > 0
        assert any("PREFIX" in p for p in profile.common_prefixes)

    # =========================================================================
    # Categorical Pattern Tests
    # =========================================================================

    def test_analyze_categorical(self, analyzer: PatternAnalyzer):
        """Test categorical distribution analysis."""
        values = ["A"] * 50 + ["B"] * 30 + ["C"] * 20

        profile = analyzer.analyze(
            column_name="category",
            values=values,
            data_type=DataType.STRING,
        )

        assert profile.is_categorical is True
        assert "A" in profile.value_frequencies
        assert abs(profile.value_frequencies["A"] - 50) < 5  # ~50%

    def test_analyze_high_cardinality_not_categorical(self, analyzer: PatternAnalyzer):
        """Test high cardinality columns are not marked categorical."""
        values = [f"unique_{i}" for i in range(500)]

        profile = analyzer.analyze(
            column_name="unique_id",
            values=values,
            data_type=DataType.STRING,
        )

        assert profile.is_categorical is False

    def test_analyze_top_values(self, analyzer: PatternAnalyzer):
        """Test top values extraction."""
        values = ["A"] * 100 + ["B"] * 50 + ["C"] * 25 + ["D"] * 10

        profile = analyzer.analyze(
            column_name="status",
            values=values,
            data_type=DataType.STRING,
        )

        assert len(profile.top_values) > 0
        # A should be first
        assert profile.top_values[0][0] == "A"

    # =========================================================================
    # Temporal Pattern Tests
    # =========================================================================

    def test_analyze_temporal_range(self, analyzer: PatternAnalyzer):
        """Test temporal range calculation."""
        base_date = datetime(2023, 1, 1)
        values = [base_date + timedelta(days=i) for i in range(365)]

        profile = analyzer.analyze(
            column_name="created_at",
            values=values,
            data_type=DataType.DATETIME,
        )

        assert profile.time_range_days is not None
        assert profile.time_range_days >= 364

    # =========================================================================
    # Null Pattern Tests
    # =========================================================================

    def test_analyze_null_percentage(self, analyzer: PatternAnalyzer):
        """Test null percentage calculation."""
        values = [1, 2, 3, None, None, 6, None, 8, 9, 10]

        profile = analyzer.analyze(
            column_name="nullable_col",
            values=values,
            data_type=DataType.INTEGER,
        )

        assert profile.null_percentage == 30.0

    def test_analyze_default_value(self, analyzer: PatternAnalyzer):
        """Test default value detection."""
        values = ["N/A"] * 60 + ["Value1"] * 20 + ["Value2"] * 20

        profile = analyzer.analyze(
            column_name="optional_field",
            values=values,
            data_type=DataType.STRING,
        )

        assert profile.has_default_value is True
        assert profile.default_value == "N/A"

    # =========================================================================
    # Correlation Tests
    # =========================================================================

    def test_learn_correlations(self, analyzer: PatternAnalyzer):
        """Test correlation learning between columns."""
        # Create correlated data
        data = [
            {"x": i, "y": i * 2, "z": 100 - i}
            for i in range(100)
        ]

        correlations = analyzer.learn_correlations(data, ["x", "y", "z"])

        # x and y should be positively correlated
        assert ("x", "y") in correlations or ("y", "x") in correlations

        # Get correlation value
        corr_xy = correlations.get(("x", "y")) or correlations.get(("y", "x"))
        assert corr_xy is not None
        assert corr_xy > 0.9  # Strong positive correlation

    # =========================================================================
    # Edge Cases
    # =========================================================================

    def test_analyze_empty_values(self, analyzer: PatternAnalyzer):
        """Test analysis with empty values."""
        profile = analyzer.analyze(
            column_name="empty",
            values=[],
            data_type=DataType.STRING,
        )

        assert isinstance(profile, PatternProfile)
        assert profile.cardinality == 0

    def test_analyze_single_value(self, analyzer: PatternAnalyzer):
        """Test analysis with single value."""
        profile = analyzer.analyze(
            column_name="single",
            values=[42],
            data_type=DataType.INTEGER,
        )

        assert profile.min_value == 42
        assert profile.max_value == 42
        assert profile.mean == 42

    def test_analyze_all_null(self, analyzer: PatternAnalyzer):
        """Test analysis with all null values."""
        profile = analyzer.analyze(
            column_name="all_null",
            values=[None, None, None],
            data_type=DataType.STRING,
        )

        assert profile.null_percentage == 100.0

    def test_analyze_cardinality_ratio(self, analyzer: PatternAnalyzer):
        """Test cardinality ratio calculation."""
        values = ["A", "A", "B", "B", "C"]

        profile = analyzer.analyze(
            column_name="low_cardinality",
            values=values,
            data_type=DataType.STRING,
        )

        assert profile.cardinality == 3
        assert profile.cardinality_ratio == 3 / 5  # 3 unique out of 5
