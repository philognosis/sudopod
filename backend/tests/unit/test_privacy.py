"""
Unit tests for Privacy and Differential Privacy modules.

Tests differential privacy mechanisms and privacy guards.
"""

import pytest
import math
from typing import Dict, List

from app.generators.privacy import (
    DifferentialPrivacyEngine,
    PrivacyGuard,
    PrivacyBudget,
)
from app.models.schemas import (
    ColumnSchema,
    DataType,
    SemanticType,
    SensitivityLevel,
    PrivacyProfile,
)


class TestPrivacyBudget:
    """Test suite for PrivacyBudget tracking."""

    def test_initial_budget(self):
        """Test initial budget state."""
        budget = PrivacyBudget(epsilon_total=5.0)

        assert budget.epsilon_total == 5.0
        assert budget.epsilon_used == 0.0
        assert budget.epsilon_remaining == 5.0
        assert budget.queries_made == 0

    def test_consume_budget(self):
        """Test budget consumption."""
        budget = PrivacyBudget(epsilon_total=5.0)

        budget.consume(1.0, "column1")

        assert budget.epsilon_used == 1.0
        assert budget.epsilon_remaining == 4.0
        assert budget.queries_made == 1
        assert "column1" in budget.columns_processed

    def test_can_query(self):
        """Test query permission check."""
        budget = PrivacyBudget(epsilon_total=2.0)

        assert budget.can_query(1.0) is True
        assert budget.can_query(2.0) is True
        assert budget.can_query(2.5) is False

    def test_multiple_consumptions(self):
        """Test multiple budget consumptions."""
        budget = PrivacyBudget(epsilon_total=5.0)

        budget.consume(1.0, "col1")
        budget.consume(1.5, "col2")
        budget.consume(0.5, "col3")

        assert budget.epsilon_used == 3.0
        assert budget.epsilon_remaining == 2.0
        assert budget.queries_made == 3
        assert len(budget.columns_processed) == 3


class TestDifferentialPrivacyEngine:
    """Test suite for DifferentialPrivacyEngine."""

    @pytest.fixture
    def dp_engine(self) -> DifferentialPrivacyEngine:
        """Create DP engine instance."""
        return DifferentialPrivacyEngine(epsilon=1.0, delta=1e-5)

    # =========================================================================
    # Laplace Noise Tests
    # =========================================================================

    def test_laplace_noise_preserves_expected_value(self, dp_engine: DifferentialPrivacyEngine):
        """Test that Laplace noise preserves expected value over many samples."""
        original_value = 100.0
        sensitivity = 10.0
        samples = [dp_engine.add_laplace_noise(original_value, sensitivity) for _ in range(1000)]

        mean = sum(samples) / len(samples)
        # Mean should be close to original value
        assert abs(mean - original_value) < 5  # Allow some variance

    def test_laplace_noise_scale(self, dp_engine: DifferentialPrivacyEngine):
        """Test that noise scale depends on sensitivity/epsilon."""
        sensitivity = 10.0

        # With epsilon=1, scale = 10
        samples = [dp_engine.add_laplace_noise(0, sensitivity, epsilon=1.0) for _ in range(1000)]
        std_1 = (sum(x**2 for x in samples) / len(samples)) ** 0.5

        # With epsilon=0.1, scale = 100 (more noise)
        samples = [dp_engine.add_laplace_noise(0, sensitivity, epsilon=0.1) for _ in range(1000)]
        std_01 = (sum(x**2 for x in samples) / len(samples)) ** 0.5

        # Lower epsilon should give more noise
        assert std_01 > std_1

    def test_laplace_noise_value_changes(self, dp_engine: DifferentialPrivacyEngine):
        """Test that noise actually changes value."""
        original_value = 100.0
        noisy_values = [dp_engine.add_laplace_noise(original_value, 10.0) for _ in range(10)]

        # All values should be different
        unique_values = set(noisy_values)
        assert len(unique_values) > 5  # Most should be unique

    # =========================================================================
    # Gaussian Noise Tests
    # =========================================================================

    def test_gaussian_noise_preserves_expected_value(self, dp_engine: DifferentialPrivacyEngine):
        """Test that Gaussian noise preserves expected value."""
        original_value = 100.0
        sensitivity = 10.0
        samples = [dp_engine.add_gaussian_noise(original_value, sensitivity) for _ in range(1000)]

        mean = sum(samples) / len(samples)
        assert abs(mean - original_value) < 5

    def test_gaussian_noise_scale_with_delta(self, dp_engine: DifferentialPrivacyEngine):
        """Test Gaussian noise scale with different delta values."""
        sensitivity = 10.0

        # Smaller delta = more noise needed
        samples_small_delta = [dp_engine.add_gaussian_noise(0, sensitivity, delta=1e-7) for _ in range(500)]
        samples_large_delta = [dp_engine.add_gaussian_noise(0, sensitivity, delta=1e-3) for _ in range(500)]

        std_small = (sum(x**2 for x in samples_small_delta) / len(samples_small_delta)) ** 0.5
        std_large = (sum(x**2 for x in samples_large_delta) / len(samples_large_delta)) ** 0.5

        assert std_small > std_large

    # =========================================================================
    # Histogram Privatization Tests
    # =========================================================================

    def test_privatize_histogram(self, dp_engine: DifferentialPrivacyEngine):
        """Test histogram privatization."""
        counts = {"A": 100, "B": 50, "C": 25}

        noisy_counts = dp_engine.privatize_histogram(counts)

        assert "A" in noisy_counts
        assert "B" in noisy_counts
        assert "C" in noisy_counts

        # All counts should be non-negative
        for count in noisy_counts.values():
            assert count >= 0

    def test_privatize_histogram_preserves_order(self, dp_engine: DifferentialPrivacyEngine):
        """Test that histogram roughly preserves relative ordering."""
        counts = {"A": 1000, "B": 500, "C": 100}

        # Over many trials, A > B > C should hold most of the time
        correct_order = 0
        for _ in range(100):
            noisy = dp_engine.privatize_histogram(counts)
            if noisy["A"] > noisy["B"] > noisy["C"]:
                correct_order += 1

        # Should preserve order most of the time
        assert correct_order > 60

    # =========================================================================
    # Mean Privatization Tests
    # =========================================================================

    def test_privatize_mean(self, dp_engine: DifferentialPrivacyEngine):
        """Test mean privatization."""
        values = [50, 60, 70, 80, 90]
        true_mean = 70

        noisy_mean = dp_engine.privatize_mean(
            values,
            lower_bound=0,
            upper_bound=100,
        )

        # Noisy mean should be in reasonable range
        assert 0 < noisy_mean < 140

    def test_privatize_mean_clamping(self, dp_engine: DifferentialPrivacyEngine):
        """Test that values are clamped to bounds."""
        values = [-100, 200, 70]  # Out of bounds values

        noisy_mean = dp_engine.privatize_mean(
            values,
            lower_bound=0,
            upper_bound=100,
        )

        # Clamped values would be [0, 100, 70], mean = 56.67
        # Should be somewhere reasonable
        assert isinstance(noisy_mean, float)

    def test_privatize_mean_empty(self, dp_engine: DifferentialPrivacyEngine):
        """Test mean privatization with empty list."""
        result = dp_engine.privatize_mean([], 0, 100)
        assert result == 0.0

    # =========================================================================
    # Quantile Privatization Tests
    # =========================================================================

    def test_privatize_quantile_median(self, dp_engine: DifferentialPrivacyEngine):
        """Test quantile privatization for median."""
        values = list(range(1, 101))  # 1 to 100

        medians = [dp_engine.privatize_quantile(values, 0.5) for _ in range(100)]

        # Most medians should be around 50
        mean_median = sum(medians) / len(medians)
        assert 30 < mean_median < 70

    def test_privatize_quantile_empty(self, dp_engine: DifferentialPrivacyEngine):
        """Test quantile with empty list."""
        result = dp_engine.privatize_quantile([], 0.5)
        assert result == 0.0


class TestPrivacyGuard:
    """Test suite for PrivacyGuard."""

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

    @pytest.fixture
    def guard(self, privacy_profile: PrivacyProfile) -> PrivacyGuard:
        """Create privacy guard instance."""
        return PrivacyGuard(privacy_profile)

    # =========================================================================
    # k-Anonymity Tests
    # =========================================================================

    def test_check_k_anonymity(self, guard: PrivacyGuard):
        """Test k-anonymity check."""
        quasi_ids = {"age": 30, "zip": "12345"}

        is_valid, message = guard.check_k_anonymity(quasi_ids)

        assert isinstance(is_valid, bool)
        assert isinstance(message, str)

    def test_check_k_anonymity_custom_k(self, guard: PrivacyGuard):
        """Test k-anonymity with custom k value."""
        quasi_ids = {"age": 30}

        is_valid, _ = guard.check_k_anonymity(quasi_ids, k=10)

        assert isinstance(is_valid, bool)

    # =========================================================================
    # l-Diversity Tests
    # =========================================================================

    def test_check_l_diversity(self, guard: PrivacyGuard):
        """Test l-diversity check."""
        quasi_ids = {"age": 30, "zip": "12345"}

        is_valid, message = guard.check_l_diversity(
            quasi_ids,
            sensitive_column="salary",
            sensitive_value="75000",
        )

        assert isinstance(is_valid, bool)
        assert isinstance(message, str)

    def test_l_diversity_accumulates(self, guard: PrivacyGuard):
        """Test that l-diversity tracks diverse values."""
        quasi_ids = {"age": 30}

        # Add multiple diverse values
        for salary in [50000, 60000, 70000, 80000]:
            guard.check_l_diversity(quasi_ids, "salary", salary)

        # Group should have 4 distinct values now
        combo_key = guard._make_combo_key(quasi_ids)
        group_key = f"{combo_key}:salary"
        assert len(guard._sensitive_value_groups[group_key]) == 4

    # =========================================================================
    # Attribute Inference Tests
    # =========================================================================

    def test_check_attribute_inference(self, guard: PrivacyGuard):
        """Test attribute inference risk check."""
        record = {
            "age": 35,
            "department": "Engineering",
            "salary": 85000,
        }

        columns = [
            ColumnSchema(
                name="age",
                data_type=DataType.INTEGER,
                sensitivity=SensitivityLevel.INTERNAL,
            ),
            ColumnSchema(
                name="department",
                data_type=DataType.STRING,
                sensitivity=SensitivityLevel.INTERNAL,
            ),
            ColumnSchema(
                name="salary",
                data_type=DataType.DECIMAL,
                sensitivity=SensitivityLevel.CONFIDENTIAL,
            ),
        ]

        is_safe, warnings = guard.check_attribute_inference(record, columns)

        assert isinstance(is_safe, bool)
        assert isinstance(warnings, list)

    def test_attribute_inference_senior_role_warning(self, guard: PrivacyGuard):
        """Test warning for senior roles with specific locations."""
        record = {
            "title": "VP of Engineering",
            "city": "San Francisco",
            "salary": 300000,
        }

        columns = [
            ColumnSchema(
                name="title",
                data_type=DataType.STRING,
                semantic_type=SemanticType.TITLE,
                sensitivity=SensitivityLevel.PUBLIC,
            ),
            ColumnSchema(
                name="city",
                data_type=DataType.STRING,
                semantic_type=SemanticType.CITY,
                sensitivity=SensitivityLevel.PUBLIC,
            ),
            ColumnSchema(
                name="salary",
                data_type=DataType.DECIMAL,
                sensitivity=SensitivityLevel.CONFIDENTIAL,
            ),
        ]

        is_safe, warnings = guard.check_attribute_inference(record, columns)

        # Should generate a warning for VP with specific city
        assert len(warnings) > 0

    # =========================================================================
    # Salary Banding Tests
    # =========================================================================

    def test_salary_banding_band_a(self, guard: PrivacyGuard):
        """Test salary banding for low salary."""
        band = guard.apply_salary_banding(40000)
        assert band == "Band A"

    def test_salary_banding_band_e(self, guard: PrivacyGuard):
        """Test salary banding for high salary."""
        band = guard.apply_salary_banding(450000)
        assert band == "Band E"

    def test_salary_banding_custom_bands(self, guard: PrivacyGuard):
        """Test salary banding with custom number of bands."""
        band = guard.apply_salary_banding(100000, num_bands=3)
        assert band in ["Band A", "Band B", "Band C"]

    def test_salary_banding_zero(self, guard: PrivacyGuard):
        """Test salary banding for zero salary."""
        band = guard.apply_salary_banding(0)
        assert band == "Band A"

    def test_salary_banding_negative(self, guard: PrivacyGuard):
        """Test salary banding for negative salary."""
        band = guard.apply_salary_banding(-1000)
        assert band == "Band A"

    # =========================================================================
    # DP Noise for Salary Tests
    # =========================================================================

    def test_dp_noise_salary(self, guard: PrivacyGuard):
        """Test DP noise addition to salary."""
        original = 100000

        noisy_salaries = [guard.add_dp_noise_to_salary(original) for _ in range(100)]

        # All should be non-negative
        assert all(s >= 0 for s in noisy_salaries)

        # Should be rounded to nearest 1000
        assert all(s % 1000 == 0 for s in noisy_salaries)

    def test_dp_noise_salary_variance(self, guard: PrivacyGuard):
        """Test that DP noise adds variance."""
        original = 100000

        noisy_salaries = [guard.add_dp_noise_to_salary(original) for _ in range(50)]

        # Should have variety
        unique_values = set(noisy_salaries)
        assert len(unique_values) > 5

    # =========================================================================
    # Generalization Tests
    # =========================================================================

    def test_generalize_age_level_1(self, guard: PrivacyGuard):
        """Test age generalization level 1."""
        col = ColumnSchema(
            name="age",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.AGE,
        )

        result = guard.generalize_value(32, col, level=1)
        assert result == "30-34"

    def test_generalize_age_level_2(self, guard: PrivacyGuard):
        """Test age generalization level 2."""
        col = ColumnSchema(
            name="age",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.AGE,
        )

        result = guard.generalize_value(32, col, level=2)
        assert result == "30-39"

    def test_generalize_age_level_3(self, guard: PrivacyGuard):
        """Test age generalization level 3."""
        col = ColumnSchema(
            name="age",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.AGE,
        )

        result = guard.generalize_value(32, col, level=3)
        assert result == "Adult"

    def test_generalize_zip_level_1(self, guard: PrivacyGuard):
        """Test ZIP code generalization level 1."""
        col = ColumnSchema(
            name="zip",
            data_type=DataType.STRING,
            semantic_type=SemanticType.ZIP_CODE,
        )

        result = guard.generalize_value("12345", col, level=1)
        assert result == "1234*"

    def test_generalize_zip_level_2(self, guard: PrivacyGuard):
        """Test ZIP code generalization level 2."""
        col = ColumnSchema(
            name="zip",
            data_type=DataType.STRING,
            semantic_type=SemanticType.ZIP_CODE,
        )

        result = guard.generalize_value("12345", col, level=2)
        assert result == "123**"

    def test_generalize_none_value(self, guard: PrivacyGuard):
        """Test generalization of None value."""
        col = ColumnSchema(
            name="age",
            data_type=DataType.INTEGER,
            semantic_type=SemanticType.AGE,
        )

        result = guard.generalize_value(None, col, level=1)
        assert result is None

    # =========================================================================
    # Reset Tests
    # =========================================================================

    def test_reset(self, guard: PrivacyGuard):
        """Test guard state reset."""
        # Add some state
        guard._combination_counts["test"] = 10
        guard._sensitive_value_groups["test"] = {1, 2, 3}

        guard.reset()

        assert len(guard._combination_counts) == 0
        assert len(guard._sensitive_value_groups) == 0
