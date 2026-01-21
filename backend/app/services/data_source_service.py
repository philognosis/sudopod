"""
Data Source Service - Manages data source connections and metadata
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime
import uuid

from ..models.schemas import (
    DataSource,
    DataSourceType,
    ConnectionConfig,
    DataSourceCreate
)
from ..connectors.base import ConnectorFactory

logger = logging.getLogger(__name__)


class DataSourceService:
    """
    Service for managing data sources.
    Handles CRUD operations and connection testing.
    """

    def __init__(self):
        # In-memory storage (would be database in production)
        self._sources: Dict[str, DataSource] = {}

    def create(self, data: DataSourceCreate) -> DataSource:
        """Create a new data source"""
        source = DataSource(
            id=str(uuid.uuid4()),
            name=data.name,
            type=data.type,
            connection=data.connection,
            file_type=data.file_type,
            file_path=data.file_path,
            tables=data.tables,
            created_at=datetime.utcnow()
        )

        self._sources[source.id] = source
        logger.info(f"Created data source: {source.name} ({source.id})")

        return source

    def get(self, source_id: str) -> Optional[DataSource]:
        """Get a data source by ID"""
        return self._sources.get(source_id)

    def get_all(self) -> List[DataSource]:
        """Get all data sources"""
        return list(self._sources.values())

    def update(self, source_id: str, updates: Dict) -> Optional[DataSource]:
        """Update a data source"""
        source = self._sources.get(source_id)
        if not source:
            return None

        for key, value in updates.items():
            if hasattr(source, key):
                setattr(source, key, value)

        source.updated_at = datetime.utcnow()
        return source

    def delete(self, source_id: str) -> bool:
        """Delete a data source"""
        if source_id in self._sources:
            del self._sources[source_id]
            logger.info(f"Deleted data source: {source_id}")
            return True
        return False

    def test_connection(self, source_id: str) -> Dict:
        """Test connection to a data source"""
        source = self._sources.get(source_id)
        if not source:
            return {"success": False, "error": "Data source not found"}

        try:
            connector = ConnectorFactory.create(source)
            connector.connect()

            tables = connector.get_tables()
            connector.disconnect()

            return {
                "success": True,
                "message": f"Connected successfully. Found {len(tables)} tables.",
                "tables": tables
            }

        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_tables(self, source_id: str) -> List[str]:
        """Get list of tables for a data source"""
        source = self._sources.get(source_id)
        if not source:
            return []

        try:
            connector = ConnectorFactory.create(source)
            with connector.session():
                return connector.get_tables()
        except Exception as e:
            logger.error(f"Failed to get tables: {str(e)}")
            return []

    def preview_data(
        self,
        source_id: str,
        table_name: str,
        limit: int = 10
    ) -> Dict:
        """Preview data from a table"""
        source = self._sources.get(source_id)
        if not source:
            return {"error": "Data source not found"}

        try:
            connector = ConnectorFactory.create(source)
            with connector.session():
                data = list(connector.read_data(table_name, limit=limit))
                schema = connector.get_table_schema(table_name)

                return {
                    "table": table_name,
                    "columns": [c.name for c in schema.columns],
                    "data": data,
                    "total_rows": schema.row_count
                }

        except Exception as e:
            logger.error(f"Failed to preview data: {str(e)}")
            return {"error": str(e)}

    def add_demo_sources(self):
        """Add demo data sources for testing"""
        # SQLite demo
        sqlite_source = DataSource(
            id=str(uuid.uuid4()),
            name="Demo HR Database",
            type=DataSourceType.SQLITE,
            connection=ConnectionConfig(
                database="./demo_hr.db"
            ),
            created_at=datetime.utcnow(),
            metadata={"demo": True}
        )
        self._sources[sqlite_source.id] = sqlite_source

        # CSV demo
        csv_source = DataSource(
            id=str(uuid.uuid4()),
            name="Demo Employees CSV",
            type=DataSourceType.LOCAL_FILE,
            connection=ConnectionConfig(),
            file_path="./demo_employees.csv",
            created_at=datetime.utcnow(),
            metadata={"demo": True}
        )
        self._sources[csv_source.id] = csv_source

        logger.info("Added demo data sources")


# Global service instance
data_source_service = DataSourceService()
