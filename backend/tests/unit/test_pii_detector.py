"""
Unit tests for the PII Detector.

Tests detection of personally identifiable information in data.
"""

import pytest

from app.analyzers.pii_detector import PIIDetector, PIIDetectionResult
from app.models.schemas import SemanticType


class TestPIIDetector:
    """Test suite for PIIDetector."""

    @pytest.fixture
    def detector(self) -> PIIDetector:
        """Create detector instance."""
        return PIIDetector()

    # =========================================================================
    # Column Name Detection Tests
    # =========================================================================

    @pytest.mark.parametrize(
        "column_name,expected_pii,expected_type",
        [
            ("ssn", True, SemanticType.SSN),
            ("social_security_number", True, SemanticType.SSN),
            ("email", True, SemanticType.EMAIL),
            ("phone_number", True, SemanticType.PHONE),
            ("first_name", True, SemanticType.FIRST_NAME),
            ("last_name", True, SemanticType.LAST_NAME),
            ("full_name", True, SemanticType.NAME),
            ("credit_card", True, SemanticType.CREDIT_CARD),
            ("date_of_birth", True, SemanticType.DATE_OF_BIRTH),
            ("dob", True, SemanticType.DATE_OF_BIRTH),
            ("address", True, SemanticType.ADDRESS),
            ("id", False, None),  # Generic ID is not PII
            ("department", False, None),
            ("status", False, None),
        ],
    )
    def test_detect_by_column_name(
        self,
        detector: PIIDetector,
        column_name: str,
        expected_pii: bool,
        expected_type,
    ):
        """Test PII detection based on column names."""
        result = detector.detect(column_name=column_name, values=[])

        assert result.is_pii == expected_pii
        if expected_pii:
            assert result.pii_type == expected_type

    # =========================================================================
    # Value Pattern Detection Tests
    # =========================================================================

    def test_detect_email_pattern(self, detector: PIIDetector):
        """Test email pattern detection."""
        values = [
            "john.doe@example.com",
            "jane@company.org",
            "test.user+tag@domain.co.uk",
        ]

        result = detector.detect(column_name="contact", values=values)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.EMAIL

    def test_detect_ssn_pattern(self, detector: PIIDetector):
        """Test SSN pattern detection."""
        values = [
            "123-45-6789",
            "987-65-4321",
            "111-22-3333",
        ]

        result = detector.detect(column_name="tax_info", values=values)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.SSN

    def test_detect_phone_pattern_us(self, detector: PIIDetector):
        """Test US phone pattern detection."""
        values = [
            "555-123-4567",
            "(555) 987-6543",
            "+1 555 111 2222",
        ]

        result = detector.detect(column_name="contact_num", values=values)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.PHONE

    def test_detect_credit_card_visa(self, detector: PIIDetector):
        """Test Visa credit card pattern detection."""
        values = [
            "4111-1111-1111-1111",
            "4000 1234 5678 9012",
        ]

        result = detector.detect(column_name="payment_info", values=values)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.CREDIT_CARD

    def test_detect_ip_address(self, detector: PIIDetector):
        """Test IP address pattern detection."""
        values = [
            "192.168.1.1",
            "10.0.0.1",
            "172.16.254.1",
        ]

        result = detector.detect(column_name="client_ip", values=values)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.IP_ADDRESS

    def test_detect_zip_code_us(self, detector: PIIDetector):
        """Test US ZIP code pattern detection."""
        values = [
            "12345",
            "98765-4321",
            "10001",
        ]

        result = detector.detect(column_name="postal", values=values)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.ZIP_CODE

    # =========================================================================
    # Threshold Tests
    # =========================================================================

    def test_detect_below_threshold(self, detector: PIIDetector):
        """Test that detection fails when below threshold."""
        values = [
            "not-an-email",
            "also-not-email",
            "definitely-not@",
            "john@example.com",  # Only 1 valid email out of 4
        ]

        # With 25% match rate, should not trigger (threshold is 30%)
        result = detector.detect(column_name="text_field", values=values, threshold=0.3)

        # Name doesn't match, values don't meet threshold
        assert result.is_pii is False

    def test_detect_above_threshold(self, detector: PIIDetector):
        """Test detection succeeds above threshold."""
        values = [
            "john@example.com",
            "jane@company.org",
            "test@domain.com",
            "user@site.io",
            "not-an-email",
        ]

        # With 80% match rate, should trigger
        result = detector.detect(column_name="text_field", values=values, threshold=0.3)

        assert result.is_pii is True
        assert result.pii_type == SemanticType.EMAIL

    # =========================================================================
    # Free Text Detection Tests
    # =========================================================================

    def test_detect_in_text_email(self, detector: PIIDetector):
        """Test PII detection in free-form text."""
        text = "Please contact john.doe@example.com for more information."

        results = detector.detect_in_text(text)

        assert len(results) >= 1
        email_result = next((r for r in results if r.pii_type == SemanticType.EMAIL), None)
        assert email_result is not None
        assert "john.doe@example.com" in email_result.sample_matches

    def test_detect_in_text_multiple(self, detector: PIIDetector):
        """Test detection of multiple PII types in text."""
        text = """
        Employee: John Doe
        SSN: 123-45-6789
        Email: john.doe@company.com
        Phone: 555-123-4567
        """

        results = detector.detect_in_text(text)

        pii_types = [r.pii_type for r in results]
        assert SemanticType.EMAIL in pii_types
        assert SemanticType.SSN in pii_types
        assert SemanticType.PHONE in pii_types

    # =========================================================================
    # Masking Tests
    # =========================================================================

    def test_mask_email(self, detector: PIIDetector):
        """Test email masking."""
        masked = detector.mask_pii("john.doe@example.com", SemanticType.EMAIL)

        assert masked.startswith("jo")
        assert "***@" in masked
        assert masked.endswith("example.com")

    def test_mask_ssn(self, detector: PIIDetector):
        """Test SSN masking."""
        masked = detector.mask_pii("123-45-6789", SemanticType.SSN)

        assert masked == "***-**-6789"

    def test_mask_credit_card(self, detector: PIIDetector):
        """Test credit card masking."""
        masked = detector.mask_pii("4111111111111111", SemanticType.CREDIT_CARD)

        assert masked.endswith("1111")
        assert "****" in masked

    def test_mask_name(self, detector: PIIDetector):
        """Test name masking."""
        masked = detector.mask_pii("John", SemanticType.FIRST_NAME)

        assert masked == "J***"

    def test_mask_phone(self, detector: PIIDetector):
        """Test phone masking."""
        masked = detector.mask_pii("555-123-4567", SemanticType.PHONE)

        assert "***" in masked
        assert masked.endswith("4567")

    # =========================================================================
    # Edge Cases
    # =========================================================================

    def test_detect_empty_values(self, detector: PIIDetector):
        """Test detection with empty values."""
        result = detector.detect(column_name="field", values=[])

        assert isinstance(result, PIIDetectionResult)

    def test_detect_none_values(self, detector: PIIDetector):
        """Test detection with None values."""
        result = detector.detect(column_name="email", values=[None, None])

        # Should still detect based on column name
        assert result.is_pii is True

    def test_detect_whitespace_values(self, detector: PIIDetector):
        """Test detection with whitespace values."""
        result = detector.detect(column_name="field", values=["", "  ", "\t"])

        assert result.is_pii is False

    def test_mask_empty_value(self, detector: PIIDetector):
        """Test masking empty value."""
        masked = detector.mask_pii("", SemanticType.EMAIL)

        assert masked == ""

    def test_mask_none_value(self, detector: PIIDetector):
        """Test masking None value."""
        masked = detector.mask_pii(None, SemanticType.EMAIL)

        assert masked is None
