"""
Base generator interface and registry
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Iterator, Type
import logging
from datetime import datetime

from ..models.schemas import (
    TableSchema,
    ColumnSchema,
    SyntheticProfile,
    PrivacyProfile
)
from ..analyzers.pattern_analyzer import PatternProfile

logger = logging.getLogger(__name__)


class BaseGenerator(ABC):
    """Abstract base class for synthetic data generators"""

    def __init__(
        self,
        schema: TableSchema,
        patterns: Dict[str, PatternProfile],
        privacy: PrivacyProfile
    ):
        self.schema = schema
        self.patterns = patterns
        self.privacy = privacy
        self._is_trained = False
        self._generation_count = 0

    @abstractmethod
    def train(self, data: List[Dict[str, Any]]) -> bool:
        """
        Train the generator on real data.
        This happens inside the secure enclave.
        """
        pass

    @abstractmethod
    def generate(self, count: int) -> Iterator[Dict[str, Any]]:
        """
        Generate synthetic records.
        Yields records one at a time for memory efficiency.
        """
        pass

    @abstractmethod
    def generate_batch(self, count: int) -> List[Dict[str, Any]]:
        """Generate a batch of synthetic records"""
        pass

    def get_model_weights(self) -> Dict[str, Any]:
        """
        Export model weights (patterns learned).
        This is what leaves the secure enclave.
        """
        return {
            "schema": self.schema.name,
            "trained_at": datetime.utcnow().isoformat(),
            "patterns": {
                name: {
                    "distribution": p.distribution_type,
                    "cardinality": p.cardinality,
                    "is_categorical": p.is_categorical
                }
                for name, p in self.patterns.items()
            }
        }

    @property
    def is_trained(self) -> bool:
        return self._is_trained

    @property
    def generation_count(self) -> int:
        return self._generation_count


class GeneratorRegistry:
    """Registry for generator types"""

    _generators: Dict[str, Type[BaseGenerator]] = {}

    @classmethod
    def register(cls, name: str, generator_class: Type[BaseGenerator]):
        """Register a generator type"""
        cls._generators[name] = generator_class
        logger.info(f"Registered generator: {name}")

    @classmethod
    def get(cls, name: str) -> Optional[Type[BaseGenerator]]:
        """Get a generator class by name"""
        return cls._generators.get(name)

    @classmethod
    def create(
        cls,
        name: str,
        schema: TableSchema,
        patterns: Dict[str, PatternProfile],
        privacy: PrivacyProfile
    ) -> BaseGenerator:
        """Create a generator instance"""
        generator_class = cls._generators.get(name)
        if not generator_class:
            raise ValueError(f"Unknown generator: {name}")
        return generator_class(schema, patterns, privacy)


def register_generator(name: str):
    """Decorator to register a generator class"""
    def decorator(cls: Type[BaseGenerator]):
        GeneratorRegistry.register(name, cls)
        return cls
    return decorator
