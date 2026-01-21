"""
Tabular data generator - generates realistic structured data
"""

import random
import logging
import math
from typing import Dict, List, Any, Optional, Iterator
from datetime import datetime, timedelta
from collections import Counter

from faker import Faker

from .base import BaseGenerator, register_generator
from ..models.schemas import (
    TableSchema,
    ColumnSchema,
    DataType,
    SemanticType,
    SensitivityLevel,
    PrivacyProfile
)
from ..analyzers.pattern_analyzer import PatternProfile

logger = logging.getLogger(__name__)


@register_generator("tabular")
class TabularGenerator(BaseGenerator):
    """
    Generates synthetic tabular data based on learned patterns.
    Supports multiple view types (dev, analytics) with different privacy levels.
    """

    def __init__(
        self,
        schema: TableSchema,
        patterns: Dict[str, PatternProfile],
        privacy: PrivacyProfile,
        locale: str = "en_US"
    ):
        super().__init__(schema, patterns, privacy)
        self.locale = locale
        self.faker = Faker(locale)
        Faker.seed(random.randint(0, 999999))

        # Learned distributions
        self._categorical_distributions: Dict[str, Dict[str, float]] = {}
        self._numeric_distributions: Dict[str, Dict[str, float]] = {}
        self._correlations: Dict[tuple, float] = {}

        # Reference data for relationships
        self._reference_values: Dict[str, List[Any]] = {}

        # Generated primary keys for referential integrity
        self._generated_pks: List[Any] = []

    def train(self, data: List[Dict[str, Any]]) -> bool:
        """Train on real data to learn distributions"""
        if not data:
            logger.warning("No training data provided")
            return False

        logger.info(f"Training tabular generator on {len(data)} records")

        for column in self.schema.columns:
            col_name = column.name
            values = [row.get(col_name) for row in data if row.get(col_name) is not None]

            if not values:
                continue

            pattern = self.patterns.get(col_name)

            if pattern and pattern.is_categorical:
                # Learn categorical distribution
                value_counts = Counter(str(v) for v in values)
                total = sum(value_counts.values())
                self._categorical_distributions[col_name] = {
                    k: v / total for k, v in value_counts.items()
                }
            elif column.data_type in [DataType.INTEGER, DataType.FLOAT, DataType.DECIMAL]:
                # Learn numeric distribution parameters
                numeric_values = [float(v) for v in values if self._is_numeric(v)]
                if numeric_values:
                    self._numeric_distributions[col_name] = {
                        "min": min(numeric_values),
                        "max": max(numeric_values),
                        "mean": sum(numeric_values) / len(numeric_values),
                        "std": self._calculate_std(numeric_values),
                        "distribution": pattern.distribution_type if pattern else "normal"
                    }

        self._is_trained = True
        logger.info("Tabular generator training complete")
        return True

    def set_reference_values(self, column: str, values: List[Any]):
        """Set reference values for foreign key columns"""
        self._reference_values[column] = values

    def generate(self, count: int) -> Iterator[Dict[str, Any]]:
        """Generate synthetic records as iterator"""
        for i in range(count):
            record = self._generate_record()
            self._generation_count += 1
            yield record

    def generate_batch(self, count: int) -> List[Dict[str, Any]]:
        """Generate a batch of records"""
        return list(self.generate(count))

    def _generate_record(self) -> Dict[str, Any]:
        """Generate a single synthetic record"""
        record = {}

        for column in self.schema.columns:
            value = self._generate_value(column)
            record[column.name] = value

            # Track generated PKs
            if column.is_primary_key:
                self._generated_pks.append(value)

        return record

    def _generate_value(self, column: ColumnSchema) -> Any:
        """Generate a value for a specific column"""

        # Handle nullable columns
        if column.nullable and random.random() < (column.null_percentage / 100):
            return None

        # Handle foreign keys
        if column.is_foreign_key and column.name in self._reference_values:
            refs = self._reference_values[column.name]
            if refs:
                return random.choice(refs)

        # Generate based on semantic type (highest priority)
        semantic_value = self._generate_semantic_value(column)
        if semantic_value is not None:
            return semantic_value

        # Generate based on learned patterns
        pattern = self.patterns.get(column.name)

        # Categorical columns
        if pattern and pattern.is_categorical and column.name in self._categorical_distributions:
            return self._sample_categorical(column.name)

        # Numeric columns
        if column.data_type in [DataType.INTEGER, DataType.FLOAT, DataType.DECIMAL]:
            return self._generate_numeric(column)

        # String columns
        if column.data_type in [DataType.STRING, DataType.TEXT]:
            return self._generate_string(column, pattern)

        # Date/time columns
        if column.data_type in [DataType.DATE, DataType.DATETIME, DataType.TIMESTAMP]:
            return self._generate_datetime(column, pattern)

        # Boolean
        if column.data_type == DataType.BOOLEAN:
            return random.choice([True, False])

        # UUID
        if column.data_type == DataType.UUID:
            return self.faker.uuid4()

        # Fallback
        return self._generate_fallback(column)

    def _generate_semantic_value(self, column: ColumnSchema) -> Optional[Any]:
        """Generate value based on semantic type"""

        # Check sensitivity and apply appropriate generation strategy
        if column.sensitivity in [SensitivityLevel.CONFIDENTIAL, SensitivityLevel.FINANCIAL]:
            return self._generate_protected_value(column)

        generators = {
            # Personal
            SemanticType.NAME: lambda: self.faker.name(),
            SemanticType.FIRST_NAME: lambda: self.faker.first_name(),
            SemanticType.LAST_NAME: lambda: self.faker.last_name(),
            SemanticType.EMAIL: lambda: self.faker.email(),
            SemanticType.PHONE: lambda: self.faker.phone_number(),

            # Address
            SemanticType.ADDRESS: lambda: self.faker.street_address(),
            SemanticType.CITY: lambda: self.faker.city(),
            SemanticType.STATE: lambda: self.faker.state_abbr(),
            SemanticType.COUNTRY: lambda: self.faker.country(),
            SemanticType.ZIP_CODE: lambda: self.faker.zipcode(),

            # IDs (generate but mark as synthetic)
            SemanticType.SSN: lambda: self.faker.ssn(),
            SemanticType.TAX_ID: lambda: f"XX-{random.randint(1000000, 9999999)}",

            # Employment
            SemanticType.DEPARTMENT: lambda: random.choice([
                "Engineering", "Sales", "Marketing", "HR", "Finance",
                "Operations", "Legal", "Product", "Design", "Support"
            ]),
            SemanticType.TITLE: lambda: self.faker.job(),
            SemanticType.ROLE: lambda: random.choice([
                "Individual Contributor", "Team Lead", "Manager",
                "Senior Manager", "Director", "VP", "C-Level"
            ]),

            # Technical
            SemanticType.IP_ADDRESS: lambda: self.faker.ipv4(),
            SemanticType.URL: lambda: self.faker.url(),
            SemanticType.USERNAME: lambda: self.faker.user_name(),

            # Generic
            SemanticType.GENERIC_ID: lambda: random.randint(1, 999999),
        }

        generator = generators.get(column.semantic_type)
        if generator:
            return generator()

        return None

    def _generate_protected_value(self, column: ColumnSchema) -> Any:
        """Generate value for sensitive columns based on view type"""

        # For dev/test view - use banded or noisy values
        if self.privacy.salary_view == "banded":
            if column.semantic_type in [SemanticType.SALARY, SemanticType.COMPENSATION]:
                bands = ["Band A", "Band B", "Band C", "Band D", "Band E"]
                return random.choice(bands)
            elif column.semantic_type == SemanticType.BILLING_RATE:
                # Random rate in a broad range
                return round(random.uniform(50, 250), 2)

        # For analytics view - use DP-protected values
        elif self.privacy.salary_view == "dp_protected":
            dist = self._numeric_distributions.get(column.name)
            if dist:
                # Add Laplace noise based on epsilon
                value = self._sample_from_distribution(dist)
                noise = self._laplace_noise(
                    dist["max"] - dist["min"],
                    self.privacy.epsilon
                )
                return max(0, value + noise)

        # Default numeric generation
        return self._generate_numeric(column)

    def _generate_numeric(self, column: ColumnSchema) -> Any:
        """Generate numeric value"""
        dist = self._numeric_distributions.get(column.name)

        if dist:
            value = self._sample_from_distribution(dist)
        else:
            # Fallback to reasonable defaults
            if column.min_value is not None and column.max_value is not None:
                value = random.uniform(column.min_value, column.max_value)
            else:
                value = random.uniform(0, 1000)

        if column.data_type == DataType.INTEGER:
            return int(round(value))
        return round(value, 2)

    def _sample_from_distribution(self, dist: Dict[str, float]) -> float:
        """Sample from learned distribution"""
        distribution_type = dist.get("distribution", "normal")

        if distribution_type == "normal":
            value = random.gauss(dist["mean"], dist["std"])
        elif distribution_type == "uniform":
            value = random.uniform(dist["min"], dist["max"])
        elif distribution_type == "exponential":
            # Exponential with mean adjustment
            rate = 1 / dist["mean"] if dist["mean"] > 0 else 1
            value = random.expovariate(rate)
        else:
            value = random.gauss(dist["mean"], dist["std"])

        # Clamp to valid range
        return max(dist["min"], min(dist["max"], value))

    def _sample_categorical(self, column_name: str) -> str:
        """Sample from categorical distribution"""
        dist = self._categorical_distributions[column_name]
        values = list(dist.keys())
        weights = list(dist.values())
        return random.choices(values, weights=weights, k=1)[0]

    def _generate_string(
        self,
        column: ColumnSchema,
        pattern: Optional[PatternProfile]
    ) -> str:
        """Generate string value"""
        if pattern:
            # Use learned patterns if available
            if pattern.regex_patterns:
                # Generate based on detected pattern
                if 'email' in pattern.regex_patterns:
                    return self.faker.email()
                elif 'uuid' in pattern.regex_patterns:
                    return self.faker.uuid4()
                elif 'code_pattern' in pattern.regex_patterns:
                    prefix = random.choice(pattern.common_prefixes) if pattern.common_prefixes else "CODE"
                    return f"{prefix}-{random.randint(1000, 99999)}"

            # Match approximate length
            if pattern.avg_length:
                target_length = int(pattern.avg_length)
                if target_length < 20:
                    return self.faker.pystr(min_chars=max(1, target_length - 5), max_chars=target_length + 5)

        # Fallback to random text
        return self.faker.text(max_nb_chars=50)

    def _generate_datetime(
        self,
        column: ColumnSchema,
        pattern: Optional[PatternProfile]
    ) -> datetime:
        """Generate datetime value"""
        if pattern and pattern.time_range_days:
            # Generate within learned time range
            days_back = pattern.time_range_days
        else:
            days_back = 365 * 2  # Default to 2 years

        start_date = datetime.now() - timedelta(days=days_back)
        end_date = datetime.now()

        time_between = end_date - start_date
        random_days = random.randint(0, time_between.days)
        random_seconds = random.randint(0, 86400)

        result = start_date + timedelta(days=random_days, seconds=random_seconds)

        if column.data_type == DataType.DATE:
            return result.date()

        return result

    def _generate_fallback(self, column: ColumnSchema) -> Any:
        """Fallback generation for unknown types"""
        if column.sample_values:
            # Use sample values as templates
            return random.choice(column.sample_values)
        return f"synthetic_{column.name}_{random.randint(1, 9999)}"

    def _laplace_noise(self, sensitivity: float, epsilon: float) -> float:
        """Generate Laplace noise for differential privacy"""
        scale = sensitivity / epsilon
        return random.uniform(-1, 1) * scale * math.log(random.random())

    def _calculate_std(self, values: List[float]) -> float:
        """Calculate standard deviation"""
        if len(values) < 2:
            return 0.0
        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        return math.sqrt(variance)

    def _is_numeric(self, value: Any) -> bool:
        """Check if value is numeric"""
        if isinstance(value, (int, float)):
            return True
        try:
            float(value)
            return True
        except (TypeError, ValueError):
            return False

    def get_generated_pks(self) -> List[Any]:
        """Get list of generated primary keys (for FK relationships)"""
        return self._generated_pks.copy()
