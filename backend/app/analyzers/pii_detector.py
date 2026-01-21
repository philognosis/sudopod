"""
PII Detector - Detects personally identifiable information in data
"""

import re
import logging
from typing import List, Any, Optional, Set
from dataclasses import dataclass, field

from ..models.schemas import SemanticType

logger = logging.getLogger(__name__)


@dataclass
class PIIDetectionResult:
    """Result of PII detection"""
    is_pii: bool
    pii_type: Optional[SemanticType]
    confidence: float
    matched_patterns: List[str] = field(default_factory=list)
    sample_matches: List[str] = field(default_factory=list)


class PIIDetector:
    """
    Detects PII in column names and values.
    Uses pattern matching and heuristics.
    """

    # PII patterns with their types
    PII_PATTERNS = {
        # Email
        'email': (
            r'^[\w\.-]+@[\w\.-]+\.\w{2,}$',
            SemanticType.EMAIL
        ),

        # Phone numbers (various formats)
        'phone_us': (
            r'^(\+1)?[\s\.-]?\(?\d{3}\)?[\s\.-]?\d{3}[\s\.-]?\d{4}$',
            SemanticType.PHONE
        ),
        'phone_intl': (
            r'^\+\d{1,3}[\s\.-]?\d{1,4}[\s\.-]?\d{1,4}[\s\.-]?\d{1,9}$',
            SemanticType.PHONE
        ),

        # SSN
        'ssn': (
            r'^\d{3}[-\s]?\d{2}[-\s]?\d{4}$',
            SemanticType.SSN
        ),

        # Credit Card
        'credit_card_visa': (
            r'^4\d{3}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}$',
            SemanticType.CREDIT_CARD
        ),
        'credit_card_mc': (
            r'^5[1-5]\d{2}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}$',
            SemanticType.CREDIT_CARD
        ),
        'credit_card_amex': (
            r'^3[47]\d{2}[\s-]?\d{6}[\s-]?\d{5}$',
            SemanticType.CREDIT_CARD
        ),

        # IP Address
        'ip_v4': (
            r'^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$',
            SemanticType.IP_ADDRESS
        ),

        # Date of Birth (various formats)
        'dob_us': (
            r'^(0[1-9]|1[0-2])/(0[1-9]|[12]\d|3[01])/(19|20)\d{2}$',
            SemanticType.DATE_OF_BIRTH
        ),
        'dob_iso': (
            r'^(19|20)\d{2}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$',
            SemanticType.DATE_OF_BIRTH
        ),

        # ZIP Code
        'zip_us': (
            r'^\d{5}(-\d{4})?$',
            SemanticType.ZIP_CODE
        ),
        'zip_uk': (
            r'^[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}$',
            SemanticType.ZIP_CODE
        ),

        # Bank Account (basic patterns)
        'iban': (
            r'^[A-Z]{2}\d{2}[A-Z0-9]{4}\d{7}([A-Z0-9]?){0,16}$',
            SemanticType.BANK_ACCOUNT
        ),
        'routing_number': (
            r'^\d{9}$',
            SemanticType.BANK_ACCOUNT
        ),
    }

    # Column name patterns that suggest PII
    PII_COLUMN_PATTERNS = {
        r'(first.?name|fname|given.?name)': SemanticType.FIRST_NAME,
        r'(last.?name|lname|surname)': SemanticType.LAST_NAME,
        r'(^name$|full.?name)': SemanticType.NAME,
        r'(email|e.?mail)': SemanticType.EMAIL,
        r'(phone|mobile|cell|telephone)': SemanticType.PHONE,
        r'(ssn|social.?security)': SemanticType.SSN,
        r'(credit.?card|cc.?num)': SemanticType.CREDIT_CARD,
        r'(address|street|addr)': SemanticType.ADDRESS,
        r'(dob|birth.?date|date.?of.?birth)': SemanticType.DATE_OF_BIRTH,
        r'(passport)': SemanticType.TAX_ID,
        r'(driver.?license|dl.?num)': SemanticType.TAX_ID,
    }

    def __init__(self):
        # Compile patterns
        self._compiled_patterns = {
            name: (re.compile(pattern, re.IGNORECASE), pii_type)
            for name, (pattern, pii_type) in self.PII_PATTERNS.items()
        }
        self._compiled_column_patterns = {
            re.compile(pattern, re.IGNORECASE): pii_type
            for pattern, pii_type in self.PII_COLUMN_PATTERNS.items()
        }

    def detect(
        self,
        column_name: str,
        values: List[Any],
        threshold: float = 0.3
    ) -> PIIDetectionResult:
        """
        Detect PII in a column based on name and values.

        Args:
            column_name: Name of the column
            values: Sample values from the column
            threshold: Minimum ratio of matches to consider PII

        Returns:
            PIIDetectionResult with detection details
        """
        matched_patterns = []
        detected_types: Set[SemanticType] = set()

        # 1. Check column name
        name_type = self._detect_by_name(column_name)
        if name_type:
            matched_patterns.append(f"column_name:{column_name}")
            detected_types.add(name_type)

        # 2. Check values
        if values:
            value_result = self._detect_by_values(values, threshold)
            if value_result:
                matched_patterns.extend(value_result['patterns'])
                detected_types.add(value_result['type'])

        # Determine result
        if detected_types:
            # Prioritize most sensitive type
            priority_order = [
                SemanticType.SSN,
                SemanticType.CREDIT_CARD,
                SemanticType.BANK_ACCOUNT,
                SemanticType.TAX_ID,
                SemanticType.DATE_OF_BIRTH,
                SemanticType.EMAIL,
                SemanticType.PHONE,
                SemanticType.ADDRESS,
                SemanticType.NAME,
                SemanticType.FIRST_NAME,
                SemanticType.LAST_NAME,
                SemanticType.IP_ADDRESS,
                SemanticType.ZIP_CODE,
            ]

            primary_type = None
            for ptype in priority_order:
                if ptype in detected_types:
                    primary_type = ptype
                    break

            if not primary_type:
                primary_type = list(detected_types)[0]

            confidence = 0.9 if len(detected_types) > 1 or name_type else 0.7

            return PIIDetectionResult(
                is_pii=True,
                pii_type=primary_type,
                confidence=confidence,
                matched_patterns=matched_patterns
            )

        return PIIDetectionResult(
            is_pii=False,
            pii_type=None,
            confidence=0.0,
            matched_patterns=[]
        )

    def _detect_by_name(self, column_name: str) -> Optional[SemanticType]:
        """Detect PII type from column name"""
        normalized = column_name.lower().replace('-', '_')

        for pattern, pii_type in self._compiled_column_patterns.items():
            if pattern.search(normalized):
                return pii_type

        return None

    def _detect_by_values(
        self,
        values: List[Any],
        threshold: float
    ) -> Optional[dict]:
        """Detect PII type from values"""
        if not values:
            return None

        # Convert to strings
        string_values = [
            str(v).strip()
            for v in values
            if v is not None and str(v).strip()
        ]

        if not string_values:
            return None

        # Test each pattern
        best_match = None
        best_match_ratio = 0.0

        for pattern_name, (pattern, pii_type) in self._compiled_patterns.items():
            match_count = sum(
                1 for v in string_values[:100]
                if pattern.match(v)
            )

            match_ratio = match_count / len(string_values[:100])

            if match_ratio > threshold and match_ratio > best_match_ratio:
                best_match = {
                    'type': pii_type,
                    'patterns': [f"value_pattern:{pattern_name}"],
                    'ratio': match_ratio
                }
                best_match_ratio = match_ratio

        return best_match

    def detect_in_text(self, text: str) -> List[PIIDetectionResult]:
        """
        Detect PII in free-form text.
        Returns list of all PII found.
        """
        results = []

        for pattern_name, (pattern, pii_type) in self._compiled_patterns.items():
            matches = pattern.findall(text)
            if matches:
                results.append(PIIDetectionResult(
                    is_pii=True,
                    pii_type=pii_type,
                    confidence=0.85,
                    matched_patterns=[pattern_name],
                    sample_matches=matches[:5]
                ))

        return results

    def mask_pii(self, value: str, pii_type: SemanticType) -> str:
        """
        Mask PII value based on its type.
        Returns masked version of the value.
        """
        if not value:
            return value

        masking_rules = {
            SemanticType.EMAIL: lambda v: v.split('@')[0][:2] + '***@' + v.split('@')[1] if '@' in v else '***',
            SemanticType.PHONE: lambda v: v[:3] + '-***-' + v[-4:] if len(v) >= 10 else '***',
            SemanticType.SSN: lambda v: '***-**-' + v[-4:] if len(v) >= 4 else '***',
            SemanticType.CREDIT_CARD: lambda v: '**** **** **** ' + v[-4:] if len(v) >= 4 else '****',
            SemanticType.NAME: lambda v: v[0] + '***' if v else '***',
            SemanticType.FIRST_NAME: lambda v: v[0] + '***' if v else '***',
            SemanticType.LAST_NAME: lambda v: v[0] + '***' if v else '***',
            SemanticType.ADDRESS: lambda v: '*** ' + v.split()[-1] if v.split() else '***',
            SemanticType.IP_ADDRESS: lambda v: '.'.join(v.split('.')[:2] + ['*', '*']) if '.' in v else '***',
        }

        mask_func = masking_rules.get(pii_type, lambda v: '***')
        try:
            return mask_func(value)
        except:
            return '***'
