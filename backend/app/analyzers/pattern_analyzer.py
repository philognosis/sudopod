"""
Pattern Analyzer - Learns data patterns and distributions
"""

import logging
import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from collections import Counter
import re

from ..models.schemas import DataType, SemanticType

logger = logging.getLogger(__name__)


@dataclass
class PatternProfile:
    """Profile of patterns detected in a column"""
    column_name: str
    data_type: DataType
    semantic_type: SemanticType = SemanticType.UNKNOWN

    # Distribution characteristics
    distribution_type: str = "unknown"  # uniform, normal, exponential, categorical, etc.
    is_categorical: bool = False
    cardinality: int = 0  # Number of unique values
    cardinality_ratio: float = 0.0  # Unique/Total ratio

    # Numeric patterns
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    mean: Optional[float] = None
    median: Optional[float] = None
    std_dev: Optional[float] = None
    percentiles: Dict[int, float] = field(default_factory=dict)

    # String patterns
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    avg_length: Optional[float] = None
    regex_patterns: List[str] = field(default_factory=list)
    common_prefixes: List[str] = field(default_factory=list)
    common_suffixes: List[str] = field(default_factory=list)

    # Categorical patterns
    value_frequencies: Dict[str, float] = field(default_factory=dict)
    top_values: List[Tuple[Any, int]] = field(default_factory=list)

    # Temporal patterns
    time_range_days: Optional[int] = None
    has_weekday_pattern: bool = False
    has_seasonal_pattern: bool = False

    # Null patterns
    null_percentage: float = 0.0
    has_default_value: bool = False
    default_value: Optional[Any] = None


class PatternAnalyzer:
    """
    Analyzes data to learn patterns and distributions.
    These patterns are used to generate realistic synthetic data.
    """

    # Common regex patterns to test
    COMMON_PATTERNS = {
        'uuid': r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
        'alpha': r'^[A-Za-z]+$',
        'alphanumeric': r'^[A-Za-z0-9]+$',
        'numeric_string': r'^\d+$',
        'code_pattern': r'^[A-Z]{2,4}-\d{3,6}$',  # e.g., EMP-12345
        'date_iso': r'^\d{4}-\d{2}-\d{2}$',
        'datetime_iso': r'^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}',
        'email_domain': r'@[\w\.-]+\.\w{2,}$',
    }

    def __init__(self):
        self._compiled_patterns = {
            name: re.compile(pattern, re.IGNORECASE)
            for name, pattern in self.COMMON_PATTERNS.items()
        }

    def analyze(
        self,
        column_name: str,
        values: List[Any],
        data_type: DataType,
        semantic_type: SemanticType = SemanticType.UNKNOWN
    ) -> PatternProfile:
        """
        Analyze a column to learn its patterns.

        Args:
            column_name: Name of the column
            values: Sample values from the column
            data_type: Data type of the column
            semantic_type: Semantic type if known

        Returns:
            PatternProfile with learned patterns
        """
        profile = PatternProfile(
            column_name=column_name,
            data_type=data_type,
            semantic_type=semantic_type
        )

        if not values:
            return profile

        # Filter out None values for analysis
        non_null_values = [v for v in values if v is not None]
        total_count = len(values)

        # Calculate null percentage
        profile.null_percentage = (
            (total_count - len(non_null_values)) / total_count * 100
            if total_count > 0 else 0
        )

        if not non_null_values:
            return profile

        # Cardinality analysis
        unique_values = set(str(v) for v in non_null_values)
        profile.cardinality = len(unique_values)
        profile.cardinality_ratio = profile.cardinality / len(non_null_values)

        # Determine if categorical
        profile.is_categorical = (
            profile.cardinality <= 100 and
            profile.cardinality_ratio < 0.5 and
            data_type in [DataType.STRING, DataType.TEXT, DataType.INTEGER]
        )

        # Type-specific analysis
        if data_type in [DataType.INTEGER, DataType.FLOAT, DataType.DECIMAL]:
            self._analyze_numeric(profile, non_null_values)
        elif data_type in [DataType.STRING, DataType.TEXT]:
            self._analyze_string(profile, non_null_values)
        elif data_type in [DataType.DATE, DataType.DATETIME, DataType.TIMESTAMP]:
            self._analyze_temporal(profile, non_null_values)

        # Value frequency analysis for categorical
        if profile.is_categorical:
            self._analyze_categorical(profile, non_null_values)

        # Detect default value
        self._detect_default_value(profile, values)

        return profile

    def _analyze_numeric(self, profile: PatternProfile, values: List[Any]):
        """Analyze numeric column patterns"""
        try:
            numeric_values = [float(v) for v in values if self._is_numeric(v)]

            if not numeric_values:
                return

            profile.min_value = min(numeric_values)
            profile.max_value = max(numeric_values)
            profile.mean = sum(numeric_values) / len(numeric_values)

            # Median
            sorted_values = sorted(numeric_values)
            n = len(sorted_values)
            if n % 2 == 0:
                profile.median = (sorted_values[n//2 - 1] + sorted_values[n//2]) / 2
            else:
                profile.median = sorted_values[n//2]

            # Standard deviation
            variance = sum((x - profile.mean) ** 2 for x in numeric_values) / len(numeric_values)
            profile.std_dev = math.sqrt(variance)

            # Percentiles
            for p in [10, 25, 50, 75, 90, 95, 99]:
                idx = int(len(sorted_values) * p / 100)
                profile.percentiles[p] = sorted_values[min(idx, len(sorted_values) - 1)]

            # Determine distribution type
            profile.distribution_type = self._detect_distribution(numeric_values)

        except Exception as e:
            logger.warning(f"Error in numeric analysis: {str(e)}")

    def _analyze_string(self, profile: PatternProfile, values: List[Any]):
        """Analyze string column patterns"""
        try:
            string_values = [str(v) for v in values]

            lengths = [len(s) for s in string_values]
            profile.min_length = min(lengths)
            profile.max_length = max(lengths)
            profile.avg_length = sum(lengths) / len(lengths)

            # Detect regex patterns
            sample = string_values[:100]
            detected_patterns = []

            for pattern_name, pattern in self._compiled_patterns.items():
                match_count = sum(1 for v in sample if pattern.match(str(v)))
                if match_count / len(sample) > 0.8:
                    detected_patterns.append(pattern_name)

            profile.regex_patterns = detected_patterns

            # Find common prefixes/suffixes
            if len(sample) >= 10:
                profile.common_prefixes = self._find_common_affixes(sample, prefix=True)
                profile.common_suffixes = self._find_common_affixes(sample, prefix=False)

        except Exception as e:
            logger.warning(f"Error in string analysis: {str(e)}")

    def _analyze_temporal(self, profile: PatternProfile, values: List[Any]):
        """Analyze temporal column patterns"""
        try:
            from datetime import datetime, date

            dates = []
            for v in values:
                if isinstance(v, (datetime, date)):
                    dates.append(v if isinstance(v, datetime) else datetime.combine(v, datetime.min.time()))
                elif isinstance(v, str):
                    try:
                        # Try ISO format
                        dates.append(datetime.fromisoformat(v.replace('Z', '+00:00')))
                    except:
                        pass

            if not dates:
                return

            # Time range
            min_date = min(dates)
            max_date = max(dates)
            profile.time_range_days = (max_date - min_date).days

            # Check for weekday patterns
            weekdays = [d.weekday() for d in dates]
            weekday_counts = Counter(weekdays)
            if weekday_counts:
                min_count = min(weekday_counts.values())
                max_count = max(weekday_counts.values())
                profile.has_weekday_pattern = (max_count > min_count * 2)

            # Check for monthly patterns (basic)
            months = [d.month for d in dates]
            month_counts = Counter(months)
            if len(month_counts) >= 6:
                month_values = list(month_counts.values())
                month_std = math.sqrt(sum((x - sum(month_values)/len(month_values))**2 for x in month_values) / len(month_values))
                profile.has_seasonal_pattern = (month_std > sum(month_values)/len(month_values) * 0.5)

        except Exception as e:
            logger.warning(f"Error in temporal analysis: {str(e)}")

    def _analyze_categorical(self, profile: PatternProfile, values: List[Any]):
        """Analyze categorical distribution"""
        value_counts = Counter(str(v) for v in values)
        total = sum(value_counts.values())

        # Value frequencies (as percentages)
        profile.value_frequencies = {
            k: (v / total * 100)
            for k, v in value_counts.items()
        }

        # Top values
        profile.top_values = value_counts.most_common(20)

    def _detect_distribution(self, values: List[float]) -> str:
        """Detect the type of distribution"""
        if len(values) < 30:
            return "insufficient_data"

        mean = sum(values) / len(values)
        variance = sum((x - mean) ** 2 for x in values) / len(values)
        std = math.sqrt(variance)

        if std == 0:
            return "constant"

        # Check for uniform distribution
        min_val, max_val = min(values), max(values)
        if max_val > min_val:
            range_val = max_val - min_val
            expected_std = range_val / math.sqrt(12)
            if abs(std - expected_std) / expected_std < 0.2:
                return "uniform"

        # Check for normal distribution (rough heuristic)
        # In normal distribution, ~68% within 1 std, ~95% within 2 std
        within_1_std = sum(1 for v in values if abs(v - mean) <= std) / len(values)
        within_2_std = sum(1 for v in values if abs(v - mean) <= 2 * std) / len(values)

        if 0.60 < within_1_std < 0.76 and within_2_std > 0.90:
            return "normal"

        # Check for exponential (skewed right)
        skewness = sum((x - mean) ** 3 for x in values) / (len(values) * std ** 3)
        if skewness > 1.5:
            return "exponential"
        elif skewness < -1.5:
            return "left_skewed"

        return "unknown"

    def _find_common_affixes(
        self,
        values: List[str],
        prefix: bool = True,
        min_length: int = 2,
        min_frequency: float = 0.1
    ) -> List[str]:
        """Find common prefixes or suffixes"""
        affix_counts: Dict[str, int] = Counter()

        for value in values:
            if len(value) < min_length:
                continue

            # Check different lengths
            for length in range(min_length, min(8, len(value))):
                if prefix:
                    affix = value[:length]
                else:
                    affix = value[-length:]

                affix_counts[affix] += 1

        # Filter by frequency
        threshold = len(values) * min_frequency
        common = [
            affix for affix, count in affix_counts.items()
            if count >= threshold
        ]

        # Sort by length descending, take top 5
        common.sort(key=len, reverse=True)
        return common[:5]

    def _detect_default_value(self, profile: PatternProfile, values: List[Any]):
        """Detect if there's a common default value"""
        if not values:
            return

        value_counts = Counter(str(v) if v is not None else 'NULL' for v in values)
        most_common, count = value_counts.most_common(1)[0]

        # If one value appears in >50% of rows and is simple
        if count / len(values) > 0.5:
            if most_common in ['NULL', '', '0', 'None', 'N/A', 'Unknown', 'false', 'true']:
                profile.has_default_value = True
                profile.default_value = most_common if most_common != 'NULL' else None

    def _is_numeric(self, value: Any) -> bool:
        """Check if value is numeric"""
        if isinstance(value, (int, float)):
            return True
        try:
            float(value)
            return True
        except (TypeError, ValueError):
            return False

    def learn_correlations(
        self,
        data: List[Dict[str, Any]],
        columns: List[str]
    ) -> Dict[Tuple[str, str], float]:
        """
        Learn correlations between numeric columns.
        Returns dict of (col1, col2) -> correlation coefficient.
        """
        if len(data) < 10 or len(columns) < 2:
            return {}

        correlations = {}

        # Extract numeric columns
        numeric_data: Dict[str, List[float]] = {}
        for col in columns:
            values = []
            for row in data:
                val = row.get(col)
                if self._is_numeric(val):
                    values.append(float(val))
            if len(values) >= 10:
                numeric_data[col] = values

        # Calculate correlations
        cols = list(numeric_data.keys())
        for i, col1 in enumerate(cols):
            for col2 in cols[i+1:]:
                vals1 = numeric_data[col1]
                vals2 = numeric_data[col2]

                # Ensure same length
                min_len = min(len(vals1), len(vals2))
                vals1 = vals1[:min_len]
                vals2 = vals2[:min_len]

                corr = self._pearson_correlation(vals1, vals2)
                if corr is not None:
                    correlations[(col1, col2)] = corr

        return correlations

    def _pearson_correlation(
        self,
        x: List[float],
        y: List[float]
    ) -> Optional[float]:
        """Calculate Pearson correlation coefficient"""
        if len(x) != len(y) or len(x) < 3:
            return None

        n = len(x)
        mean_x = sum(x) / n
        mean_y = sum(y) / n

        numerator = sum((x[i] - mean_x) * (y[i] - mean_y) for i in range(n))
        denom_x = math.sqrt(sum((xi - mean_x) ** 2 for xi in x))
        denom_y = math.sqrt(sum((yi - mean_y) ** 2 for yi in y))

        if denom_x == 0 or denom_y == 0:
            return None

        return numerator / (denom_x * denom_y)
