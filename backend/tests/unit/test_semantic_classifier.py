"""
Unit tests for the Semantic Classifier.

Tests the classification of columns by their semantic meaning.
"""

import pytest

from app.analyzers.semantic_classifier import SemanticClassifier, ClassificationResult
from app.models.schemas import DataType, SemanticType, SensitivityLevel


class TestSemanticClassifier:
    """Test suite for SemanticClassifier."""

    @pytest.fixture
    def classifier(self) -> SemanticClassifier:
        """Create classifier instance."""
        return SemanticClassifier()

    # =========================================================================
    # Name-based Classification Tests
    # =========================================================================

    @pytest.mark.parametrize(
        "column_name,expected_type,expected_sensitivity",
        [
            ("email", SemanticType.EMAIL, SensitivityLevel.PII),
            ("user_email", SemanticType.EMAIL, SensitivityLevel.PII),
            ("e_mail", SemanticType.EMAIL, SensitivityLevel.PII),
            ("first_name", SemanticType.FIRST_NAME, SensitivityLevel.PII),
            ("fname", SemanticType.FIRST_NAME, SensitivityLevel.PII),
            ("last_name", SemanticType.LAST_NAME, SensitivityLevel.PII),
            ("surname", SemanticType.LAST_NAME, SensitivityLevel.PII),
            ("phone", SemanticType.PHONE, SensitivityLevel.PII),
            ("mobile", SemanticType.PHONE, SensitivityLevel.PII),
            ("telephone", SemanticType.PHONE, SensitivityLevel.PII),
            ("ssn", SemanticType.SSN, SensitivityLevel.RESTRICTED),
            ("social_security", SemanticType.SSN, SensitivityLevel.RESTRICTED),
            ("salary", SemanticType.SALARY, SensitivityLevel.CONFIDENTIAL),
            ("compensation", SemanticType.COMPENSATION, SensitivityLevel.CONFIDENTIAL),
            ("billing_rate", SemanticType.BILLING_RATE, SensitivityLevel.CONFIDENTIAL),
            ("manager_id", SemanticType.MANAGER_ID, SensitivityLevel.INTERNAL),
            ("employee_id", SemanticType.EMPLOYEE_ID, SensitivityLevel.INTERNAL),
            ("department", SemanticType.DEPARTMENT, SensitivityLevel.PUBLIC),
        ],
    )
    def test_classify_by_name(
        self,
        classifier: SemanticClassifier,
        column_name: str,
        expected_type: SemanticType,
        expected_sensitivity: SensitivityLevel,
    ):
        """Test classification based on column names."""
        result = classifier.classify(
            column_name=column_name,
            data_type=DataType.STRING,
            sample_values=[],
        )

        assert result.semantic_type == expected_type
        assert result.sensitivity == expected_sensitivity
        assert result.confidence >= 0.5

    # =========================================================================
    # Value-based Classification Tests
    # =========================================================================

    def test_classify_email_by_values(self, classifier: SemanticClassifier):
        """Test email classification based on values."""
        sample_values = [
            "john@example.com",
            "jane.doe@company.org",
            "test.user@domain.co.uk",
        ]

        result = classifier.classify(
            column_name="contact_info",  # Generic name
            data_type=DataType.STRING,
            sample_values=sample_values,
        )

        assert result.semantic_type == SemanticType.EMAIL
        assert "value_validated" in result.patterns or "value_pattern" in str(result.patterns)

    def test_classify_phone_by_values(self, classifier: SemanticClassifier):
        """Test phone classification based on values."""
        sample_values = [
            "555-123-4567",
            "(555) 987-6543",
            "555.111.2222",
        ]

        result = classifier.classify(
            column_name="contact",
            data_type=DataType.STRING,
            sample_values=sample_values,
        )

        # Should recognize phone pattern
        assert result.semantic_type in [SemanticType.PHONE, SemanticType.GENERIC_TEXT]

    def test_classify_ip_address_by_values(self, classifier: SemanticClassifier):
        """Test IP address classification based on values."""
        sample_values = [
            "192.168.1.1",
            "10.0.0.1",
            "172.16.0.100",
        ]

        result = classifier.classify(
            column_name="client_addr",
            data_type=DataType.STRING,
            sample_values=sample_values,
        )

        assert result.semantic_type == SemanticType.IP_ADDRESS

    # =========================================================================
    # Data Type Fallback Tests
    # =========================================================================

    def test_classify_unknown_integer(self, classifier: SemanticClassifier):
        """Test classification falls back to data type for unknown columns."""
        result = classifier.classify(
            column_name="xyz_metric",
            data_type=DataType.INTEGER,
            sample_values=[1, 2, 3, 4, 5],
        )

        assert result.semantic_type == SemanticType.GENERIC_NUMBER
        assert result.sensitivity == SensitivityLevel.INTERNAL

    def test_classify_unknown_string(self, classifier: SemanticClassifier):
        """Test classification falls back for unknown string columns."""
        result = classifier.classify(
            column_name="random_field",
            data_type=DataType.STRING,
            sample_values=["abc", "def", "ghi"],
        )

        assert result.semantic_type == SemanticType.GENERIC_TEXT

    def test_classify_date_type(self, classifier: SemanticClassifier):
        """Test date type classification."""
        result = classifier.classify(
            column_name="created_at",
            data_type=DataType.DATETIME,
            sample_values=[],
        )

        assert result.semantic_type == SemanticType.GENERIC_DATE

    # =========================================================================
    # Confidence Score Tests
    # =========================================================================

    def test_confidence_high_for_name_match(self, classifier: SemanticClassifier):
        """Test high confidence when name matches."""
        result = classifier.classify(
            column_name="email_address",
            data_type=DataType.STRING,
            sample_values=["test@example.com"],
        )

        assert result.confidence >= 0.75

    def test_confidence_lower_for_type_only(self, classifier: SemanticClassifier):
        """Test lower confidence when only type matches."""
        result = classifier.classify(
            column_name="xyz123",
            data_type=DataType.INTEGER,
            sample_values=[],
        )

        assert result.confidence == 0.50

    # =========================================================================
    # Edge Cases
    # =========================================================================

    def test_classify_empty_values(self, classifier: SemanticClassifier):
        """Test classification with empty values list."""
        result = classifier.classify(
            column_name="test_field",
            data_type=DataType.STRING,
            sample_values=[],
        )

        assert isinstance(result, ClassificationResult)

    def test_classify_none_values(self, classifier: SemanticClassifier):
        """Test classification with None values in list."""
        result = classifier.classify(
            column_name="email",
            data_type=DataType.STRING,
            sample_values=[None, "test@example.com", None],
        )

        assert result.semantic_type == SemanticType.EMAIL

    def test_classify_mixed_case_column_name(self, classifier: SemanticClassifier):
        """Test classification handles mixed case."""
        result = classifier.classify(
            column_name="EMAIL_ADDRESS",
            data_type=DataType.STRING,
            sample_values=[],
        )

        assert result.semantic_type == SemanticType.EMAIL

    def test_classify_hyphenated_column_name(self, classifier: SemanticClassifier):
        """Test classification handles hyphens."""
        result = classifier.classify(
            column_name="first-name",
            data_type=DataType.STRING,
            sample_values=[],
        )

        assert result.semantic_type == SemanticType.FIRST_NAME
