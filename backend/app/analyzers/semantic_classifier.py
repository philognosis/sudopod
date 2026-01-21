"""
Semantic Classifier - Classifies columns by their semantic meaning
"""

import re
import logging
from typing import List, Any, Optional
from dataclasses import dataclass

from ..models.schemas import DataType, SemanticType, SensitivityLevel

logger = logging.getLogger(__name__)


@dataclass
class ClassificationResult:
    """Result of semantic classification"""
    semantic_type: SemanticType
    sensitivity: SensitivityLevel
    confidence: float
    patterns: List[str]


class SemanticClassifier:
    """
    Classifies database columns by their semantic meaning.
    Uses column names, data types, and sample values.
    """

    # Column name patterns -> (SemanticType, SensitivityLevel)
    NAME_PATTERNS = {
        # Personal identifiers
        r'(^id$|_id$|^pk$)': (SemanticType.GENERIC_ID, SensitivityLevel.INTERNAL),
        r'(first.?name|fname|given.?name)': (SemanticType.FIRST_NAME, SensitivityLevel.PII),
        r'(last.?name|lname|surname|family.?name)': (SemanticType.LAST_NAME, SensitivityLevel.PII),
        r'(^name$|full.?name|display.?name)': (SemanticType.NAME, SensitivityLevel.PII),
        r'(email|e.?mail)': (SemanticType.EMAIL, SensitivityLevel.PII),
        r'(phone|telephone|mobile|cell)': (SemanticType.PHONE, SensitivityLevel.PII),

        # Address
        r'(address|street|addr)': (SemanticType.ADDRESS, SensitivityLevel.PII),
        r'(^city$|city.?name)': (SemanticType.CITY, SensitivityLevel.INTERNAL),
        r'(^state$|state.?code|province)': (SemanticType.STATE, SensitivityLevel.INTERNAL),
        r'(country|nation)': (SemanticType.COUNTRY, SensitivityLevel.PUBLIC),
        r'(zip|postal|postcode)': (SemanticType.ZIP_CODE, SensitivityLevel.PII),

        # Government IDs
        r'(ssn|social.?security)': (SemanticType.SSN, SensitivityLevel.RESTRICTED),
        r'(tax.?id|tin|ein)': (SemanticType.TAX_ID, SensitivityLevel.RESTRICTED),

        # Financial
        r'(credit.?card|cc.?number|card.?number)': (SemanticType.CREDIT_CARD, SensitivityLevel.RESTRICTED),
        r'(bank.?account|account.?number|iban)': (SemanticType.BANK_ACCOUNT, SensitivityLevel.RESTRICTED),
        r'(salary|wage|pay|income|earning)': (SemanticType.SALARY, SensitivityLevel.CONFIDENTIAL),
        r'(compensation|comp|total.?comp)': (SemanticType.COMPENSATION, SensitivityLevel.CONFIDENTIAL),
        r'(bill.?rate|billing.?rate|hourly.?rate|rate)': (SemanticType.BILLING_RATE, SensitivityLevel.CONFIDENTIAL),

        # Demographics
        r'(dob|birth.?date|date.?of.?birth|birthday)': (SemanticType.DATE_OF_BIRTH, SensitivityLevel.PII),
        r'(^age$|age.?years)': (SemanticType.AGE, SensitivityLevel.PII),
        r'(gender|sex)': (SemanticType.GENDER, SensitivityLevel.PII),
        r'(ethnicity|race)': (SemanticType.ETHNICITY, SensitivityLevel.RESTRICTED),

        # Employment
        r'(employee.?id|emp.?id|staff.?id|worker.?id)': (SemanticType.EMPLOYEE_ID, SensitivityLevel.INTERNAL),
        r'(manager.?id|supervisor.?id|reports.?to)': (SemanticType.MANAGER_ID, SensitivityLevel.INTERNAL),
        r'(department|dept|division)': (SemanticType.DEPARTMENT, SensitivityLevel.PUBLIC),
        r'(title|job.?title|position)': (SemanticType.TITLE, SensitivityLevel.PUBLIC),
        r'(^role$|role.?name|job.?role)': (SemanticType.ROLE, SensitivityLevel.PUBLIC),

        # Performance
        r'(evaluation|review|assessment)': (SemanticType.EVALUATION, SensitivityLevel.CONFIDENTIAL),
        r'(feedback|comment|note)': (SemanticType.FEEDBACK, SensitivityLevel.CONFIDENTIAL),
        r'(rating|score|rank)': (SemanticType.RATING, SensitivityLevel.CONFIDENTIAL),
        r'(performance|perf.?score|kpi)': (SemanticType.PERFORMANCE_SCORE, SensitivityLevel.CONFIDENTIAL),

        # Projects
        r'(project.?id|proj.?id)': (SemanticType.PROJECT_ID, SensitivityLevel.INTERNAL),
        r'(skill|competency|expertise)': (SemanticType.SKILL, SensitivityLevel.INTERNAL),

        # Technical
        r'(ip.?address|ip.?addr|client.?ip)': (SemanticType.IP_ADDRESS, SensitivityLevel.PII),
        r'(url|uri|link|endpoint)': (SemanticType.URL, SensitivityLevel.INTERNAL),
        r'(username|user.?name|login)': (SemanticType.USERNAME, SensitivityLevel.PII),
        r'(password|passwd|pwd|secret)': (SemanticType.PASSWORD, SensitivityLevel.RESTRICTED),
        r'(api.?key|access.?key|token)': (SemanticType.API_KEY, SensitivityLevel.RESTRICTED),
    }

    # Value patterns for validation
    VALUE_PATTERNS = {
        SemanticType.EMAIL: r'^[\w\.-]+@[\w\.-]+\.\w+$',
        SemanticType.PHONE: r'^[\+]?[(]?[0-9]{3}[)]?[-\s\.]?[0-9]{3}[-\s\.]?[0-9]{4,6}$',
        SemanticType.SSN: r'^\d{3}-?\d{2}-?\d{4}$',
        SemanticType.ZIP_CODE: r'^\d{5}(-\d{4})?$',
        SemanticType.IP_ADDRESS: r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$',
        SemanticType.CREDIT_CARD: r'^\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}$',
        SemanticType.URL: r'^https?://[\w\-\.]+(:\d+)?(/[\w\-\./?%&=]*)?$',
    }

    def __init__(self):
        # Compile regex patterns for efficiency
        self._compiled_name_patterns = {
            re.compile(pattern, re.IGNORECASE): result
            for pattern, result in self.NAME_PATTERNS.items()
        }
        self._compiled_value_patterns = {
            sem_type: re.compile(pattern)
            for sem_type, pattern in self.VALUE_PATTERNS.items()
        }

    def classify(
        self,
        column_name: str,
        data_type: DataType,
        sample_values: List[Any],
        table_name: Optional[str] = None
    ) -> ClassificationResult:
        """
        Classify a column by its semantic meaning.

        Args:
            column_name: Name of the column
            data_type: Data type of the column
            sample_values: Sample values from the column
            table_name: Optional table name for context

        Returns:
            ClassificationResult with semantic type and sensitivity
        """
        detected_patterns = []

        # 1. Try name-based classification first
        name_result = self._classify_by_name(column_name)
        if name_result:
            detected_patterns.append(f"name:{column_name}")

            # Validate with values if possible
            if self._validate_with_values(name_result[0], sample_values):
                detected_patterns.append("value_validated")
                return ClassificationResult(
                    semantic_type=name_result[0],
                    sensitivity=name_result[1],
                    confidence=0.95,
                    patterns=detected_patterns
                )
            else:
                # Name matched but values don't validate - still use name result
                return ClassificationResult(
                    semantic_type=name_result[0],
                    sensitivity=name_result[1],
                    confidence=0.75,
                    patterns=detected_patterns
                )

        # 2. Try value-based classification
        value_result = self._classify_by_values(sample_values, data_type)
        if value_result:
            detected_patterns.append(f"value_pattern:{value_result[0].value}")
            return ClassificationResult(
                semantic_type=value_result[0],
                sensitivity=value_result[1],
                confidence=0.80,
                patterns=detected_patterns
            )

        # 3. Classify by data type alone
        type_result = self._classify_by_type(data_type)
        detected_patterns.append(f"data_type:{data_type.value}")

        return ClassificationResult(
            semantic_type=type_result[0],
            sensitivity=type_result[1],
            confidence=0.50,
            patterns=detected_patterns
        )

    def _classify_by_name(self, column_name: str) -> Optional[tuple]:
        """Classify based on column name patterns"""
        normalized = column_name.lower().replace('-', '_')

        for pattern, result in self._compiled_name_patterns.items():
            if pattern.search(normalized):
                return result

        return None

    def _classify_by_values(
        self,
        values: List[Any],
        data_type: DataType
    ) -> Optional[tuple]:
        """Classify based on value patterns"""
        if not values or data_type not in [DataType.STRING, DataType.TEXT]:
            return None

        string_values = [str(v) for v in values if v is not None]
        if not string_values:
            return None

        # Try each value pattern
        for sem_type, pattern in self._compiled_value_patterns.items():
            match_count = sum(
                1 for v in string_values[:50]
                if pattern.match(str(v))
            )

            # If >70% match, classify as this type
            if match_count / len(string_values[:50]) > 0.7:
                sensitivity = self._get_sensitivity_for_type(sem_type)
                return (sem_type, sensitivity)

        return None

    def _validate_with_values(
        self,
        semantic_type: SemanticType,
        values: List[Any]
    ) -> bool:
        """Validate semantic type against sample values"""
        if semantic_type not in self._compiled_value_patterns:
            return True  # No pattern to validate against

        if not values:
            return False

        pattern = self._compiled_value_patterns[semantic_type]
        string_values = [str(v) for v in values if v is not None]

        if not string_values:
            return False

        # Check if at least 50% of values match the pattern
        match_count = sum(1 for v in string_values[:20] if pattern.match(v))
        return match_count / len(string_values[:20]) > 0.5

    def _classify_by_type(self, data_type: DataType) -> tuple:
        """Fallback classification by data type"""
        type_map = {
            DataType.INTEGER: (SemanticType.GENERIC_NUMBER, SensitivityLevel.INTERNAL),
            DataType.FLOAT: (SemanticType.GENERIC_NUMBER, SensitivityLevel.INTERNAL),
            DataType.DECIMAL: (SemanticType.GENERIC_NUMBER, SensitivityLevel.INTERNAL),
            DataType.STRING: (SemanticType.GENERIC_TEXT, SensitivityLevel.INTERNAL),
            DataType.TEXT: (SemanticType.GENERIC_TEXT, SensitivityLevel.INTERNAL),
            DataType.DATE: (SemanticType.GENERIC_DATE, SensitivityLevel.INTERNAL),
            DataType.DATETIME: (SemanticType.GENERIC_DATE, SensitivityLevel.INTERNAL),
            DataType.TIMESTAMP: (SemanticType.GENERIC_DATE, SensitivityLevel.INTERNAL),
            DataType.BOOLEAN: (SemanticType.UNKNOWN, SensitivityLevel.PUBLIC),
            DataType.UUID: (SemanticType.GENERIC_ID, SensitivityLevel.INTERNAL),
        }

        return type_map.get(data_type, (SemanticType.UNKNOWN, SensitivityLevel.INTERNAL))

    def _get_sensitivity_for_type(self, semantic_type: SemanticType) -> SensitivityLevel:
        """Get default sensitivity for a semantic type"""
        sensitivity_map = {
            SemanticType.SSN: SensitivityLevel.RESTRICTED,
            SemanticType.TAX_ID: SensitivityLevel.RESTRICTED,
            SemanticType.CREDIT_CARD: SensitivityLevel.RESTRICTED,
            SemanticType.BANK_ACCOUNT: SensitivityLevel.RESTRICTED,
            SemanticType.PASSWORD: SensitivityLevel.RESTRICTED,
            SemanticType.API_KEY: SensitivityLevel.RESTRICTED,
            SemanticType.ETHNICITY: SensitivityLevel.RESTRICTED,

            SemanticType.SALARY: SensitivityLevel.CONFIDENTIAL,
            SemanticType.COMPENSATION: SensitivityLevel.CONFIDENTIAL,
            SemanticType.BILLING_RATE: SensitivityLevel.CONFIDENTIAL,
            SemanticType.EVALUATION: SensitivityLevel.CONFIDENTIAL,
            SemanticType.FEEDBACK: SensitivityLevel.CONFIDENTIAL,
            SemanticType.RATING: SensitivityLevel.CONFIDENTIAL,
            SemanticType.PERFORMANCE_SCORE: SensitivityLevel.CONFIDENTIAL,

            SemanticType.EMAIL: SensitivityLevel.PII,
            SemanticType.PHONE: SensitivityLevel.PII,
            SemanticType.ADDRESS: SensitivityLevel.PII,
            SemanticType.NAME: SensitivityLevel.PII,
            SemanticType.FIRST_NAME: SensitivityLevel.PII,
            SemanticType.LAST_NAME: SensitivityLevel.PII,
            SemanticType.DATE_OF_BIRTH: SensitivityLevel.PII,
            SemanticType.AGE: SensitivityLevel.PII,
            SemanticType.GENDER: SensitivityLevel.PII,
            SemanticType.IP_ADDRESS: SensitivityLevel.PII,
            SemanticType.USERNAME: SensitivityLevel.PII,
            SemanticType.ZIP_CODE: SensitivityLevel.PII,
        }

        return sensitivity_map.get(semantic_type, SensitivityLevel.INTERNAL)
