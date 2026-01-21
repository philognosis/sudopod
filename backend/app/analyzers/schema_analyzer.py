"""
Schema Analyzer - Discovers and analyzes database/file schemas
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..connectors.base import BaseConnector
from ..models.schemas import (
    SchemaAnalysis,
    TableSchema,
    ColumnSchema,
    Relationship,
    DataType,
    SemanticType,
    SensitivityLevel
)
from .semantic_classifier import SemanticClassifier
from .pii_detector import PIIDetector

logger = logging.getLogger(__name__)


class SchemaAnalyzer:
    """
    Comprehensive schema analyzer that discovers table structures,
    relationships, and enriches with semantic/sensitivity classifications.
    """

    def __init__(self, connector: BaseConnector):
        self.connector = connector
        self.semantic_classifier = SemanticClassifier()
        self.pii_detector = PIIDetector()
        self._analysis_cache: Dict[str, TableSchema] = {}

    def analyze(
        self,
        tables: Optional[List[str]] = None,
        sample_size: int = 1000
    ) -> SchemaAnalysis:
        """
        Perform complete schema analysis.

        Args:
            tables: Specific tables to analyze (None = all)
            sample_size: Number of rows to sample for pattern analysis

        Returns:
            SchemaAnalysis with all discovered information
        """
        logger.info(f"Starting schema analysis for source: {self.connector.source.name}")

        # Get tables to analyze
        all_tables = self.connector.get_tables()
        target_tables = tables if tables else all_tables

        logger.info(f"Analyzing {len(target_tables)} tables")

        # Analyze each table
        analyzed_tables = []
        total_rows = 0
        total_columns = 0
        pii_columns = []
        sensitive_columns = []
        hierarchy_tables = []

        for table_name in target_tables:
            logger.info(f"Analyzing table: {table_name}")

            try:
                # Get base schema
                table_schema = self.connector.get_table_schema(table_name)

                # Sample data for pattern analysis
                sample_data = self.connector.sample_data(table_name, sample_size)

                # Enrich columns with semantic classification
                for column in table_schema.columns:
                    self._enrich_column(column, sample_data, table_name)

                    # Track PII and sensitive columns
                    if column.sensitivity == SensitivityLevel.PII:
                        pii_columns.append(f"{table_name}.{column.name}")
                    elif column.sensitivity in [
                        SensitivityLevel.CONFIDENTIAL,
                        SensitivityLevel.RESTRICTED,
                        SensitivityLevel.FINANCIAL,
                        SensitivityLevel.HEALTH
                    ]:
                        sensitive_columns.append(f"{table_name}.{column.name}")

                # Track hierarchical tables
                if table_schema.is_hierarchical:
                    hierarchy_tables.append(table_name)

                total_rows += table_schema.row_count
                total_columns += len(table_schema.columns)

                analyzed_tables.append(table_schema)
                self._analysis_cache[table_name] = table_schema

            except Exception as e:
                logger.error(f"Error analyzing table {table_name}: {str(e)}")
                continue

        # Discover relationships
        relationships = self.connector.get_relationships()

        # Generate quality score
        quality_score = self._calculate_quality_score(analyzed_tables)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            analyzed_tables, relationships, pii_columns, sensitive_columns
        )

        analysis = SchemaAnalysis(
            source_id=self.connector.source.id,
            source_name=self.connector.source.name,
            tables=analyzed_tables,
            relationships=relationships,
            total_rows=total_rows,
            total_columns=total_columns,
            pii_columns=pii_columns,
            sensitive_columns=sensitive_columns,
            hierarchy_tables=hierarchy_tables,
            analysis_timestamp=datetime.utcnow(),
            quality_score=quality_score,
            recommendations=recommendations
        )

        logger.info(f"Schema analysis complete: {len(analyzed_tables)} tables, "
                   f"{total_columns} columns, {len(pii_columns)} PII columns")

        return analysis

    def _enrich_column(
        self,
        column: ColumnSchema,
        sample_data: List[Dict[str, Any]],
        table_name: str
    ):
        """Enrich column with semantic type, sensitivity, and statistics"""

        # Extract column values from sample
        values = [
            row.get(column.name)
            for row in sample_data
            if row.get(column.name) is not None
        ]

        if not values:
            return

        # Classify semantic type
        semantic_result = self.semantic_classifier.classify(
            column_name=column.name,
            data_type=column.data_type,
            sample_values=values[:100],
            table_name=table_name
        )

        column.semantic_type = semantic_result.semantic_type
        column.sensitivity = semantic_result.sensitivity
        column.patterns = semantic_result.patterns

        # Detect PII
        pii_result = self.pii_detector.detect(
            column_name=column.name,
            values=values[:100]
        )

        if pii_result.is_pii:
            column.sensitivity = SensitivityLevel.PII
            if pii_result.pii_type:
                column.semantic_type = pii_result.pii_type

        # Calculate statistics
        column.unique_count = len(set(str(v) for v in values))
        column.null_percentage = (
            (len(sample_data) - len(values)) / len(sample_data) * 100
            if sample_data else 0
        )

        # Numeric statistics
        if column.data_type in [DataType.INTEGER, DataType.FLOAT, DataType.DECIMAL]:
            numeric_values = [v for v in values if isinstance(v, (int, float))]
            if numeric_values:
                column.min_value = min(numeric_values)
                column.max_value = max(numeric_values)
                column.avg_value = sum(numeric_values) / len(numeric_values)

        # Sample values (sanitized)
        column.sample_values = self._sanitize_samples(values[:5], column.sensitivity)

    def _sanitize_samples(
        self,
        values: List[Any],
        sensitivity: SensitivityLevel
    ) -> List[Any]:
        """Sanitize sample values based on sensitivity"""
        if sensitivity in [
            SensitivityLevel.PII,
            SensitivityLevel.CONFIDENTIAL,
            SensitivityLevel.RESTRICTED
        ]:
            # Don't expose sensitive samples
            return ["[REDACTED]"] * min(len(values), 3)

        return values

    def _calculate_quality_score(self, tables: List[TableSchema]) -> float:
        """Calculate overall data quality score (0-100)"""
        if not tables:
            return 0.0

        scores = []

        for table in tables:
            table_scores = []

            for column in table.columns:
                # Penalize high null percentage
                null_score = max(0, 100 - column.null_percentage)

                # Reward proper classification
                classification_score = 100 if column.semantic_type != SemanticType.UNKNOWN else 50

                # Reward unique constraints where appropriate
                uniqueness_score = 100 if column.is_primary_key or column.is_unique else 80

                table_scores.append(
                    (null_score + classification_score + uniqueness_score) / 3
                )

            if table_scores:
                scores.append(sum(table_scores) / len(table_scores))

        return round(sum(scores) / len(scores), 2) if scores else 0.0

    def _generate_recommendations(
        self,
        tables: List[TableSchema],
        relationships: List[Relationship],
        pii_columns: List[str],
        sensitive_columns: List[str]
    ) -> List[str]:
        """Generate recommendations for synthetic data generation"""
        recommendations = []

        # PII recommendations
        if pii_columns:
            recommendations.append(
                f"Found {len(pii_columns)} PII columns that will require locale-aware "
                "synthetic replacement (names, addresses, IDs)"
            )

        # Sensitive data recommendations
        if sensitive_columns:
            recommendations.append(
                f"Found {len(sensitive_columns)} sensitive columns. Consider using "
                "differential privacy (DP-GAN) for financial data and banding for dev views"
            )

        # Hierarchy recommendations
        hierarchy_tables = [t for t in tables if t.is_hierarchical]
        if hierarchy_tables:
            names = ", ".join(t.name for t in hierarchy_tables)
            recommendations.append(
                f"Detected hierarchical tables ({names}). Will use top-down generation "
                "to preserve organizational structure"
            )

        # Relationship recommendations
        if relationships:
            recommendations.append(
                f"Found {len(relationships)} foreign key relationships. "
                "Referential integrity will be preserved during generation"
            )

        # Missing relationships
        potential_fks = []
        for table in tables:
            for col in table.columns:
                if col.name.endswith('_id') and not col.is_foreign_key:
                    potential_fks.append(f"{table.name}.{col.name}")

        if potential_fks and len(potential_fks) <= 5:
            recommendations.append(
                f"Potential undeclared foreign keys detected: {', '.join(potential_fks)}. "
                "Consider adding explicit relationships"
            )

        return recommendations

    def get_table_analysis(self, table_name: str) -> Optional[TableSchema]:
        """Get cached analysis for a specific table"""
        return self._analysis_cache.get(table_name)

    def get_generation_order(self) -> List[str]:
        """
        Determine optimal table generation order based on relationships.
        Tables without dependencies come first.
        """
        relationships = self.connector.get_relationships()
        tables = self.connector.get_tables()

        # Build dependency graph
        dependencies: Dict[str, set] = {t: set() for t in tables}

        for rel in relationships:
            if rel.source_table != rel.target_table:  # Exclude self-referential
                dependencies[rel.source_table].add(rel.target_table)

        # Topological sort
        ordered = []
        visited = set()
        temp_visited = set()

        def visit(table: str):
            if table in temp_visited:
                # Circular dependency - just add it
                return
            if table in visited:
                return

            temp_visited.add(table)

            for dep in dependencies.get(table, []):
                if dep in tables:
                    visit(dep)

            temp_visited.remove(table)
            visited.add(table)
            ordered.append(table)

        for table in tables:
            if table not in visited:
                visit(table)

        return ordered
