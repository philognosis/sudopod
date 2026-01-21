"""
Unit tests for the Tabular Data Generator.

Tests synthetic tabular data generation capabilities.
"""

import pytest
from datetime import datetime
from typing import Dict, List, Any

from app.generators.tabular import TabularGenerator
from app.analyzers.pattern_analyzer import PatternProfile
from app.models.schemas import (
    TableSchema,
    ColumnSchema,
    DataType,
    SemanticType,
    SensitivityLevel,
    PrivacyProfile,
)


class TestTabularGenerator:
    """Test suite for TabularGenerator."""

    @pytest.fixture
    def privacy_profile(self) -> PrivacyProfile:
        """Create privacy profile for testing."""
        return PrivacyProfile(
            epsilon=1.0,
            delta=1e-5,
            k_anonymity=5,
            l_diversity=3,
            salary_view="banded",
            feedback_personas=True,
        )

    @pytest.fixture
    def simple_schema(self) -> TableSchema:
        """Create simple schema for testing."""
        return TableSchema(
            name="users",
            columns=[
                ColumnSchema(
                    name="id",
                    data_type=DataType.INTEGER,
                    semantic_type=SemanticType.GENERIC_ID,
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
                    name="department",
                    data_type=DataType.STRING,
                    semantic_type=SemanticType.DEPARTMENT,
                    nullable=False,
                ),
            ],
            primary_keys=["id"],
            row_count=100,
        )

    @pytest.fixture
    def patterns(self) -> Dict[str, PatternProfile]:
        """Create pattern profiles for testing."""
        return {
            "id": PatternProfile(
                column_name="id",
                cardinality=100,
                cardinality_ratio=1.0,
                null_percentage=0.0,
            ),
            "first_name": PatternProfile(
                column_name="first_name",
                cardinality=50,
                min_length=2,
                max_length=15,
                avg_length=6,
            ),
            "last_name": PatternProfile(
                column_name="last_name",
                cardinality=60,
                min_length=2,
                max_length=20,
                avg_length=8,
            ),
            "email": PatternProfile(
                column_name="email",
                cardinality=100,
                regex_patterns={"email": r"[^@]+@[^@]+\.[^@]+"},
            ),
            "department": PatternProfile(
                column_name="department",
                cardinality=5,
                is_categorical=True,
                value_frequencies={"Engineering": 40, "Sales": 30, "HR": 15, "Finance": 10, "Legal": 5},
            ),
        }

    @pytest.fixture
    def generator(
        self,
        simple_schema: TableSchema,
        patterns: Dict[str, PatternProfile],
        privacy_profile: PrivacyProfile,
    ) -> TabularGenerator:
        """Create generator instance."""
        return TabularGenerator(
            schema=simple_schema,
            patterns=patterns,
            privacy=privacy_profile,
        )

    # =========================================================================
    # Basic Generation Tests
    # =========================================================================

    def test_generate_single_record(self, generator: TabularGenerator):
        """Test generating a single record."""
        records = generator.generate_batch(1)

        assert len(records) == 1
        record = records[0]
        assert "id" in record
        assert "first_name" in record
        assert "last_name" in record
        assert "email" in record
        assert "department" in record

    def test_generate_multiple_records(self, generator: TabularGenerator):
        """Test generating multiple records."""
        records = generator.generate_batch(10)

        assert len(records) == 10
        for record in records:
            assert all(key in record for key in ["id", "first_name", "last_name", "email", "department"])

    def test_generate_iterator(self, generator: TabularGenerator):
        """Test generator iterator."""
        count = 0
        for record in generator.generate(5):
            count += 1
            assert isinstance(record, dict)

        assert count == 5

    # =========================================================================
    # Semantic Type Generation Tests
    # =========================================================================

    def test_generate_email_format(self, generator: TabularGenerator):
        """Test that generated emails have valid format."""
        records = generator.generate_batch(10)

        for record in records:
            email = record["email"]
            assert "@" in email
            assert "." in email.split("@")[1]

    def test_generate_names(self, generator: TabularGenerator):
        """Test that names are generated properly."""
        records = generator.generate_batch(10)

        for record in records:
            assert record["first_name"]
            assert record["last_name"]
            assert isinstance(record["first_name"], str)
            assert isinstance(record["last_name"], str)

    def test_generate_department_from_distribution(self, generator: TabularGenerator):
        """Test department generation uses learned distribution."""
        # Train with data
        training_data = [
            {"department": "Engineering"} for _ in range(40)
        ] + [
            {"department": "Sales"} for _ in range(30)
        ] + [
            {"department": "HR"} for _ in range(15)
        ] + [
            {"department": "Finance"} for _ in range(10)
        ] + [
            {"department": "Legal"} for _ in range(5)
        ]
        generator.train(training_data)

        # Generate many records
        records = generator.generate_batch(100)
        departments = [r["department"] for r in records]

        # All should be valid departments
        valid_depts = {"Engineering", "Sales", "HR", "Finance", "Legal"}
        for dept in departments:
            assert dept in valid_depts

    # =========================================================================
    # Training Tests
    # =========================================================================

    def test_train_with_data(self, generator: TabularGenerator):
        """Test training with sample data."""
        training_data = [
            {"id": i, "first_name": f"Name{i}", "last_name": f"Last{i}", "email": f"user{i}@test.com", "department": "Engineering"}
            for i in range(100)
        ]

        result = generator.train(training_data)

        assert result is True
        assert generator._is_trained is True

    def test_train_empty_data(self, generator: TabularGenerator):
        """Test training with empty data."""
        result = generator.train([])

        assert result is False

    def test_train_learns_numeric_distribution(
        self,
        privacy_profile: PrivacyProfile,
    ):
        """Test that training learns numeric distributions."""
        schema = TableSchema(
            name="salaries",
            columns=[
                ColumnSchema(
                    name="salary",
                    data_type=DataType.DECIMAL,
                    semantic_type=SemanticType.SALARY,
                    sensitivity=SensitivityLevel.CONFIDENTIAL,
                ),
            ],
            row_count=100,
        )

        patterns = {
            "salary": PatternProfile(
                column_name="salary",
                min_value=50000,
                max_value=150000,
                mean=75000,
                std_dev=20000,
            )
        }

        generator = TabularGenerator(schema, patterns, privacy_profile)

        training_data = [{"salary": 50000 + i * 1000} for i in range(100)]
        generator.train(training_data)

        assert "salary" in generator._numeric_distributions
        assert generator._numeric_distributions["salary"]["min"] == 50000
        assert generator._numeric_distributions["salary"]["max"] == 149000

    # =========================================================================
    # Reference Values (FK) Tests
    # =========================================================================

    def test_set_reference_values(self, generator: TabularGenerator):
        """Test setting reference values for FK columns."""
        ref_values = [1, 2, 3, 4, 5]
        generator.set_reference_values("department_id", ref_values)

        assert "department_id" in generator._reference_values
        assert generator._reference_values["department_id"] == ref_values

    def test_generate_with_fk_reference(self, privacy_profile: PrivacyProfile):
        """Test generation uses FK reference values."""
        schema = TableSchema(
            name="employees",
            columns=[
                ColumnSchema(name="id", data_type=DataType.INTEGER, is_primary_key=True),
                ColumnSchema(
                    name="department_id",
                    data_type=DataType.INTEGER,
                    is_foreign_key=True,
                    references_table="departments",
                    references_column="id",
                ),
            ],
            row_count=10,
        )

        generator = TabularGenerator(schema, {}, privacy_profile)
        generator.set_reference_values("department_id", [1, 2, 3])

        records = generator.generate_batch(20)

        for record in records:
            assert record["department_id"] in [1, 2, 3]

    # =========================================================================
    # Primary Key Tests
    # =========================================================================

    def test_track_generated_pks(self, generator: TabularGenerator):
        """Test that generated PKs are tracked."""
        records = generator.generate_batch(10)

        pks = generator.get_generated_pks()
        assert len(pks) == 10

    # =========================================================================
    # Nullable Column Tests
    # =========================================================================

    def test_nullable_columns(self, privacy_profile: PrivacyProfile):
        """Test nullable column generation."""
        schema = TableSchema(
            name="data",
            columns=[
                ColumnSchema(name="id", data_type=DataType.INTEGER),
                ColumnSchema(
                    name="optional_field",
                    data_type=DataType.STRING,
                    nullable=True,
                    null_percentage=50,  # 50% nulls
                ),
            ],
            row_count=100,
        )

        generator = TabularGenerator(schema, {}, privacy_profile)
        records = generator.generate_batch(100)

        null_count = sum(1 for r in records if r["optional_field"] is None)

        # Should be roughly 50% null (allowing for randomness)
        assert 20 < null_count < 80

    # =========================================================================
    # Data Type Generation Tests
    # =========================================================================

    def test_generate_boolean(self, privacy_profile: PrivacyProfile):
        """Test boolean generation."""
        schema = TableSchema(
            name="flags",
            columns=[
                ColumnSchema(name="is_active", data_type=DataType.BOOLEAN),
            ],
            row_count=10,
        )

        generator = TabularGenerator(schema, {}, privacy_profile)
        records = generator.generate_batch(20)

        for record in records:
            assert isinstance(record["is_active"], bool)

    def test_generate_datetime(self, privacy_profile: PrivacyProfile):
        """Test datetime generation."""
        schema = TableSchema(
            name="events",
            columns=[
                ColumnSchema(
                    name="created_at",
                    data_type=DataType.DATETIME,
                ),
            ],
            row_count=10,
        )

        generator = TabularGenerator(schema, {}, privacy_profile)
        records = generator.generate_batch(10)

        for record in records:
            assert isinstance(record["created_at"], datetime)

    def test_generate_uuid(self, privacy_profile: PrivacyProfile):
        """Test UUID generation."""
        schema = TableSchema(
            name="items",
            columns=[
                ColumnSchema(name="uuid", data_type=DataType.UUID),
            ],
            row_count=10,
        )

        generator = TabularGenerator(schema, {}, privacy_profile)
        records = generator.generate_batch(10)

        for record in records:
            # UUID should be a string with hyphens
            uuid_str = str(record["uuid"])
            assert len(uuid_str) == 36
            assert uuid_str.count("-") == 4

    # =========================================================================
    # Protected Value Generation Tests
    # =========================================================================

    def test_salary_banding(self, privacy_profile: PrivacyProfile):
        """Test salary banding for dev/test view."""
        schema = TableSchema(
            name="employees",
            columns=[
                ColumnSchema(
                    name="salary",
                    data_type=DataType.DECIMAL,
                    semantic_type=SemanticType.SALARY,
                    sensitivity=SensitivityLevel.CONFIDENTIAL,
                ),
            ],
            row_count=10,
        )

        privacy = PrivacyProfile(
            epsilon=1.0,
            delta=1e-5,
            salary_view="banded",
        )

        generator = TabularGenerator(schema, {}, privacy)
        records = generator.generate_batch(10)

        for record in records:
            salary = record["salary"]
            # Should be a band label like "Band A", "Band B", etc.
            assert isinstance(salary, str)
            assert salary.startswith("Band ")

    # =========================================================================
    # Edge Cases
    # =========================================================================

    def test_empty_schema(self, privacy_profile: PrivacyProfile):
        """Test with schema that has no columns."""
        schema = TableSchema(name="empty", columns=[], row_count=0)

        generator = TabularGenerator(schema, {}, privacy_profile)
        records = generator.generate_batch(5)

        assert len(records) == 5
        for record in records:
            assert record == {}

    def test_generation_count_tracking(self, generator: TabularGenerator):
        """Test that generation count is tracked."""
        initial_count = generator._generation_count

        generator.generate_batch(10)

        assert generator._generation_count == initial_count + 10
