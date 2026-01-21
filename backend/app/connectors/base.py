"""
Base connector interface and factory
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Iterator, Type
import logging
from contextlib import contextmanager

from ..models.schemas import (
    DataSource,
    DataSourceType,
    TableSchema,
    ColumnSchema,
    Relationship
)

logger = logging.getLogger(__name__)


class BaseConnector(ABC):
    """Abstract base class for all data source connectors"""

    def __init__(self, source: DataSource):
        self.source = source
        self._connection = None
        self._is_connected = False

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection to the data source"""
        pass

    @abstractmethod
    def disconnect(self) -> bool:
        """Close connection to the data source"""
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """Test if connection is valid"""
        pass

    @abstractmethod
    def get_tables(self) -> List[str]:
        """Get list of available tables/collections"""
        pass

    @abstractmethod
    def get_table_schema(self, table_name: str) -> TableSchema:
        """Get schema for a specific table"""
        pass

    @abstractmethod
    def get_relationships(self) -> List[Relationship]:
        """Discover relationships between tables"""
        pass

    @abstractmethod
    def get_row_count(self, table_name: str) -> int:
        """Get row count for a table"""
        pass

    @abstractmethod
    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        """Read data from a table as an iterator of rows"""
        pass

    @abstractmethod
    def sample_data(
        self,
        table_name: str,
        sample_size: int = 1000
    ) -> List[Dict[str, Any]]:
        """Get a random sample of data from a table"""
        pass

    @contextmanager
    def session(self):
        """Context manager for connection lifecycle"""
        try:
            self.connect()
            yield self
        finally:
            self.disconnect()

    @property
    def is_connected(self) -> bool:
        return self._is_connected

    def get_statistics(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get basic statistics for a column"""
        # Default implementation - can be overridden
        return {}


class ConnectorFactory:
    """Factory for creating appropriate connectors"""

    _connectors: Dict[DataSourceType, Type[BaseConnector]] = {}

    @classmethod
    def register(cls, source_type: DataSourceType, connector_class: Type[BaseConnector]):
        """Register a connector for a data source type"""
        cls._connectors[source_type] = connector_class
        logger.info(f"Registered connector: {source_type.value} -> {connector_class.__name__}")

    @classmethod
    def create(cls, source: DataSource) -> BaseConnector:
        """Create a connector for the given data source"""
        connector_class = cls._connectors.get(source.type)
        if connector_class is None:
            raise ValueError(f"No connector registered for source type: {source.type}")

        return connector_class(source)

    @classmethod
    def get_supported_types(cls) -> List[DataSourceType]:
        """Get list of supported data source types"""
        return list(cls._connectors.keys())


# Decorator for easy registration
def register_connector(source_type: DataSourceType):
    """Decorator to register a connector class"""
    def decorator(cls: Type[BaseConnector]):
        ConnectorFactory.register(source_type, cls)
        return cls
    return decorator
