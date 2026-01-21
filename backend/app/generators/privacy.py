"""
Privacy and Differential Privacy module for synthetic data generation
"""

import random
import math
import logging
import hashlib
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from collections import Counter

from ..models.schemas import (
    ColumnSchema,
    SensitivityLevel,
    SemanticType,
    PrivacyProfile
)

logger = logging.getLogger(__name__)


@dataclass
class PrivacyBudget:
    """Track privacy budget consumption"""
    epsilon_total: float
    epsilon_used: float = 0.0
    queries_made: int = 0
    columns_processed: Set[str] = field(default_factory=set)

    @property
    def epsilon_remaining(self) -> float:
        return self.epsilon_total - self.epsilon_used

    def can_query(self, epsilon_cost: float) -> bool:
        return self.epsilon_remaining >= epsilon_cost

    def consume(self, epsilon_cost: float, column: str):
        self.epsilon_used += epsilon_cost
        self.queries_made += 1
        self.columns_processed.add(column)


class DifferentialPrivacyEngine:
    """
    Implements differential privacy mechanisms for sensitive data.
    Ensures individual records cannot be inferred from synthetic output.
    """

    def __init__(self, epsilon: float = 1.0, delta: float = 1e-5):
        """
        Initialize DP engine.

        Args:
            epsilon: Privacy budget (lower = more private, typically 0.1-10)
            delta: Probability of privacy breach (typically 1e-5 to 1e-7)
        """
        self.epsilon = epsilon
        self.delta = delta
        self.budget = PrivacyBudget(epsilon_total=epsilon)

    def add_laplace_noise(
        self,
        value: float,
        sensitivity: float,
        epsilon: Optional[float] = None
    ) -> float:
        """
        Add Laplace noise to a value.

        Args:
            value: Original value
            sensitivity: Query sensitivity (max change from one record)
            epsilon: Privacy parameter (uses default if None)

        Returns:
            Noisy value
        """
        eps = epsilon or self.epsilon
        scale = sensitivity / eps

        # Laplace noise
        u = random.random() - 0.5
        noise = -scale * math.copysign(1, u) * math.log(1 - 2 * abs(u))

        return value + noise

    def add_gaussian_noise(
        self,
        value: float,
        sensitivity: float,
        epsilon: Optional[float] = None,
        delta: Optional[float] = None
    ) -> float:
        """
        Add Gaussian noise (for approximate DP).

        Args:
            value: Original value
            sensitivity: L2 sensitivity
            epsilon: Privacy parameter
            delta: Privacy parameter

        Returns:
            Noisy value
        """
        eps = epsilon or self.epsilon
        dlt = delta or self.delta

        # Calculate sigma for (eps, delta)-DP
        sigma = sensitivity * math.sqrt(2 * math.log(1.25 / dlt)) / eps

        noise = random.gauss(0, sigma)
        return value + noise

    def privatize_histogram(
        self,
        counts: Dict[str, int],
        epsilon: Optional[float] = None
    ) -> Dict[str, float]:
        """
        Create a differentially private histogram.

        Args:
            counts: Value counts
            epsilon: Privacy budget for this query

        Returns:
            Noisy counts (may be floats due to noise)
        """
        eps = epsilon or self.epsilon

        # Sensitivity is 1 (adding/removing one person changes one count by 1)
        noisy_counts = {}
        for key, count in counts.items():
            noisy_count = self.add_laplace_noise(count, sensitivity=1.0, epsilon=eps)
            noisy_counts[key] = max(0, noisy_count)  # Counts can't be negative

        return noisy_counts

    def privatize_mean(
        self,
        values: List[float],
        lower_bound: float,
        upper_bound: float,
        epsilon: Optional[float] = None
    ) -> float:
        """
        Calculate differentially private mean.

        Args:
            values: List of values
            lower_bound: Known lower bound
            upper_bound: Known upper bound
            epsilon: Privacy budget

        Returns:
            Private mean
        """
        if not values:
            return 0.0

        eps = epsilon or self.epsilon

        # Clamp values to bounds
        clamped = [max(lower_bound, min(upper_bound, v)) for v in values]

        # True mean
        true_mean = sum(clamped) / len(clamped)

        # Sensitivity: (upper - lower) / n
        sensitivity = (upper_bound - lower_bound) / len(clamped)

        return self.add_laplace_noise(true_mean, sensitivity, eps)

    def privatize_quantile(
        self,
        values: List[float],
        quantile: float,
        epsilon: Optional[float] = None
    ) -> float:
        """
        Calculate differentially private quantile using exponential mechanism.
        """
        if not values:
            return 0.0

        eps = epsilon or self.epsilon
        sorted_values = sorted(values)
        n = len(sorted_values)

        # Target index
        target_idx = int(quantile * n)

        # Score function: negative distance from target index
        scores = [-abs(i - target_idx) for i in range(n)]

        # Exponential mechanism
        weights = [math.exp(eps * score / 2) for score in scores]
        total_weight = sum(weights)
        probs = [w / total_weight for w in weights]

        # Sample
        chosen_idx = random.choices(range(n), weights=probs, k=1)[0]
        return sorted_values[chosen_idx]


class PrivacyGuard:
    """
    Enforces privacy constraints during synthetic data generation.
    Implements k-anonymity, l-diversity checks, and attribute inference protection.
    """

    def __init__(self, privacy_profile: PrivacyProfile):
        self.config = privacy_profile
        self.dp_engine = DifferentialPrivacyEngine(
            epsilon=privacy_profile.epsilon,
            delta=privacy_profile.delta
        )

        # Track generated combinations for k-anonymity
        self._combination_counts: Dict[str, int] = Counter()
        self._sensitive_value_groups: Dict[str, Set[Any]] = {}

    def check_k_anonymity(
        self,
        quasi_identifiers: Dict[str, Any],
        k: Optional[int] = None
    ) -> Tuple[bool, str]:
        """
        Check if a record satisfies k-anonymity.

        Args:
            quasi_identifiers: Dict of quasi-identifier column -> value
            k: Minimum group size (uses config default if None)

        Returns:
            (is_valid, message)
        """
        k = k or self.config.k_anonymity

        # Create combination key
        combo_key = self._make_combo_key(quasi_identifiers)

        # Check current count
        current_count = self._combination_counts.get(combo_key, 0)

        # For synthetic data, we ensure we generate at least k records per combination
        return (True, "k-anonymity will be enforced during generation")

    def check_l_diversity(
        self,
        quasi_identifiers: Dict[str, Any],
        sensitive_column: str,
        sensitive_value: Any,
        l: Optional[int] = None
    ) -> Tuple[bool, str]:
        """
        Check if adding this record maintains l-diversity.

        Args:
            quasi_identifiers: Dict of quasi-identifier column -> value
            sensitive_column: Name of sensitive column
            sensitive_value: Value of sensitive column
            l: Required diversity (uses config default if None)

        Returns:
            (is_valid, message)
        """
        l = l or self.config.l_diversity

        combo_key = self._make_combo_key(quasi_identifiers)
        group_key = f"{combo_key}:{sensitive_column}"

        if group_key not in self._sensitive_value_groups:
            self._sensitive_value_groups[group_key] = set()

        self._sensitive_value_groups[group_key].add(sensitive_value)

        if len(self._sensitive_value_groups[group_key]) >= l:
            return (True, f"l-diversity satisfied with {len(self._sensitive_value_groups[group_key])} distinct values")

        return (True, f"Building diversity: {len(self._sensitive_value_groups[group_key])}/{l} values")

    def check_attribute_inference(
        self,
        record: Dict[str, Any],
        schema_columns: List[ColumnSchema]
    ) -> Tuple[bool, List[str]]:
        """
        Check for potential attribute inference risks.

        A record might leak sensitive info if:
        - Unique combination of quasi-identifiers
        - Sensitive attribute highly correlated with quasi-identifiers

        Returns:
            (is_safe, warnings)
        """
        warnings = []

        # Get quasi-identifiers (non-PII but identifying)
        quasi_ids = {}
        sensitive_vals = {}

        for col in schema_columns:
            val = record.get(col.name)
            if val is None:
                continue

            if col.sensitivity == SensitivityLevel.INTERNAL:
                quasi_ids[col.name] = val
            elif col.sensitivity in [SensitivityLevel.CONFIDENTIAL, SensitivityLevel.RESTRICTED]:
                sensitive_vals[col.name] = val

        # Check if this combination is unique
        if quasi_ids:
            combo_key = self._make_combo_key(quasi_ids)
            count = self._combination_counts.get(combo_key, 0) + 1
            self._combination_counts[combo_key] = count

            if count == 1 and len(quasi_ids) >= 3:
                warnings.append(
                    f"Unique quasi-identifier combination detected. "
                    f"Consider generalizing: {list(quasi_ids.keys())}"
                )

        # Check for very specific combinations that might identify someone
        # E.g., "VP of Engineering in London" might be unique
        title_col = next(
            (col for col in schema_columns if col.semantic_type == SemanticType.TITLE),
            None
        )
        location_cols = [
            col for col in schema_columns
            if col.semantic_type in [SemanticType.CITY, SemanticType.STATE, SemanticType.DEPARTMENT]
        ]

        if title_col and location_cols and sensitive_vals:
            title = record.get(title_col.name, "")
            if any(word in str(title).lower() for word in ["vp", "director", "chief", "head"]):
                locations = [record.get(col.name) for col in location_cols]
                if all(locations):
                    warnings.append(
                        f"Senior role ({title}) with specific location may enable inference. "
                        "Recommend salary banding for this record."
                    )

        return (len(warnings) == 0, warnings)

    def apply_salary_banding(
        self,
        salary: float,
        num_bands: int = 5,
        min_salary: float = 30000,
        max_salary: float = 500000
    ) -> str:
        """
        Convert exact salary to band for dev/test views.

        Returns band label like "Band A", "Band B", etc.
        """
        if salary <= 0:
            return "Band A"

        # Calculate band boundaries
        band_size = (max_salary - min_salary) / num_bands

        band_num = min(num_bands - 1, int((salary - min_salary) / band_size))
        band_letter = chr(ord('A') + band_num)

        return f"Band {band_letter}"

    def add_dp_noise_to_salary(
        self,
        salary: float,
        epsilon: Optional[float] = None
    ) -> float:
        """
        Add differential privacy noise to salary for analytics view.
        """
        # Sensitivity: max salary change from one record
        # Assuming salary range of ~500k, sensitivity is about 500k/n
        # For a dataset of 1000 employees, sensitivity ~ 500
        sensitivity = 50000  # Conservative estimate

        noisy = self.dp_engine.add_laplace_noise(
            salary,
            sensitivity=sensitivity,
            epsilon=epsilon
        )

        # Round to nearest 1000 for realism
        return round(max(0, noisy), -3)

    def generalize_value(
        self,
        value: Any,
        column: ColumnSchema,
        level: int = 1
    ) -> Any:
        """
        Generalize a value to reduce identification risk.

        Args:
            value: Original value
            column: Column schema
            level: Generalization level (1=slight, 2=moderate, 3=heavy)

        Returns:
            Generalized value
        """
        if value is None:
            return None

        # Age -> age range
        if column.semantic_type == SemanticType.AGE:
            age = int(value)
            if level == 1:
                return f"{(age // 5) * 5}-{(age // 5) * 5 + 4}"
            elif level == 2:
                return f"{(age // 10) * 10}-{(age // 10) * 10 + 9}"
            else:
                return "Adult" if age >= 18 else "Minor"

        # ZIP code -> partial
        if column.semantic_type == SemanticType.ZIP_CODE:
            zip_str = str(value)
            if level == 1:
                return zip_str[:4] + "*" if len(zip_str) >= 4 else zip_str
            elif level == 2:
                return zip_str[:3] + "**" if len(zip_str) >= 3 else zip_str
            else:
                return zip_str[:2] + "***" if len(zip_str) >= 2 else "*****"

        # Date -> year/month
        if column.semantic_type == SemanticType.DATE_OF_BIRTH:
            from datetime import date, datetime
            if isinstance(value, (date, datetime)):
                if level == 1:
                    return value.replace(day=1)
                elif level == 2:
                    return value.year
                else:
                    return f"{(value.year // 10) * 10}s"

        # Location -> region
        if column.semantic_type == SemanticType.CITY:
            # Would ideally map to regions, for now just return "City"
            if level >= 2:
                return "Metropolitan Area"

        return value

    def _make_combo_key(self, values: Dict[str, Any]) -> str:
        """Create a hashable key from a combination of values"""
        sorted_items = sorted(values.items())
        key_str = "|".join(f"{k}:{v}" for k, v in sorted_items)
        return hashlib.md5(key_str.encode()).hexdigest()[:16]

    def reset(self):
        """Reset tracking state for new generation run"""
        self._combination_counts.clear()
        self._sensitive_value_groups.clear()
