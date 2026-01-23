"""
Data Source Service - Manages data source connections and metadata.

Persists data sources to the metadata PostgreSQL database and provides
connection testing and schema discovery capabilities.
"""

import logging
from typing import Dict, List, Optional
from datetime import datetime
import uuid

from sqlalchemy.orm import Session

from ..models.schemas import (
    DataSource,
    DataSourceType,
    ConnectionConfig,
    DataSourceCreate,
)
from ..db.models import DataSourceModel
from ..core.database import get_db_session
from ..core.settings import get_settings

logger = logging.getLogger(__name__)


class DataSourceService:
    """
    Service for managing data sources.
    Handles CRUD operations, connection testing, and schema discovery.
    Persists to PostgreSQL.
    """

    def create(self, data: DataSourceCreate) -> dict:
        """Create a new data source and persist to database."""
        source_id = str(uuid.uuid4())

        with get_db_session() as db:
            model = DataSourceModel(
                id=source_id,
                name=data.name,
                type=data.type.value if hasattr(data.type, 'value') else str(data.type),
                host=data.connection.host if data.connection else None,
                port=data.connection.port if data.connection else None,
                database=data.connection.database if data.connection else None,
                username=data.connection.username if data.connection else None,
                password=data.connection.password if data.connection else None,
                connection_string=data.connection.connection_string if data.connection else None,
                ssl_enabled=data.connection.ssl_enabled if data.connection else False,
                file_type=data.file_type.value if data.file_type and hasattr(data.file_type, 'value') else None,
                file_path=data.file_path,
                tables_json=data.tables or [],
                status="disconnected",
            )
            db.add(model)
            db.flush()
            result = model.to_dict()

        logger.info(f"Created data source: {data.name} ({source_id})")
        return result

    def get(self, source_id: str) -> Optional[dict]:
        """Get a data source by ID."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                return None
            return model.to_dict()

    def get_connection_info(self, source_id: str) -> Optional[dict]:
        """Get full connection info including password (for internal pipeline use only)."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                return None
            result = model.to_dict()
            result["connection"]["password"] = model.password
            result["connection"]["connection_string"] = model.connection_string
            return result

    def get_all(self) -> List[dict]:
        """Get all data sources."""
        with get_db_session() as db:
            models = db.query(DataSourceModel).order_by(DataSourceModel.created_at.desc()).all()
            return [m.to_dict() for m in models]

    def delete(self, source_id: str) -> bool:
        """Delete a data source."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                return False
            db.delete(model)

        logger.info(f"Deleted data source: {source_id}")
        return True

    def test_connection(self, source_id: str) -> Dict:
        """Test connection to a data source and discover tables."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                return {"success": False, "error": "Data source not found"}

            try:
                connector = self._create_connector(model)
                connector.connect()
                tables = connector.get_tables()
                connector.disconnect()

                # Update the model with discovered tables and status
                model.tables_json = tables
                model.status = "connected"
                model.last_connected_at = datetime.utcnow()

                return {
                    "success": True,
                    "message": f"Connected successfully. Found {len(tables)} tables.",
                    "tables": tables,
                }

            except Exception as e:
                model.status = "error"
                logger.error(f"Connection test failed for {source_id}: {str(e)}")
                return {"success": False, "error": str(e)}

    def get_tables(self, source_id: str) -> List[str]:
        """Get list of tables for a data source."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                return []

            # Return cached tables if available
            if model.tables_json:
                return model.tables_json

            try:
                connector = self._create_connector(model)
                connector.connect()
                tables = connector.get_tables()
                connector.disconnect()

                model.tables_json = tables
                return tables
            except Exception as e:
                logger.error(f"Failed to get tables for {source_id}: {str(e)}")
                return []

    def preview_data(self, source_id: str, table_name: str, limit: int = 10) -> Dict:
        """Preview data from a table."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                return {"error": "Data source not found"}

            try:
                connector = self._create_connector(model)
                connector.connect()
                data = list(connector.read_data(table_name, limit=limit))
                schema = connector.get_table_schema(table_name)
                connector.disconnect()

                return {
                    "table": table_name,
                    "columns": [c.name for c in schema.columns],
                    "data": data,
                    "total_rows": schema.row_count,
                }
            except Exception as e:
                logger.error(f"Failed to preview data: {str(e)}")
                return {"error": str(e)}

    def _create_connector(self, model: DataSourceModel):
        """Create a connector instance from a DB model."""
        from ..connectors.database import PostgreSQLConnector, MySQLConnector, SQLiteConnector

        source = DataSource(
            id=model.id,
            name=model.name,
            type=DataSourceType(model.type),
            connection=ConnectionConfig(
                host=model.host,
                port=model.port,
                database=model.database,
                username=model.username,
                password=model.password,
                connection_string=model.connection_string,
                ssl_enabled=model.ssl_enabled or False,
            ),
        )

        connector_map = {
            "postgresql": PostgreSQLConnector,
            "mysql": MySQLConnector,
            "sqlite": SQLiteConnector,
        }

        connector_cls = connector_map.get(model.type)
        if not connector_cls:
            raise ValueError(f"Unsupported data source type: {model.type}")

        return connector_cls(source)

    def get_connector(self, source_id: str):
        """Create and return a connected connector for a source."""
        with get_db_session() as db:
            model = db.query(DataSourceModel).filter(DataSourceModel.id == source_id).first()
            if not model:
                raise ValueError(f"Data source not found: {source_id}")
            connector = self._create_connector(model)
            connector.connect()
            return connector

    def add_demo_sources(self):
        """Add demo data sources (no-op in live mode, sources come from UI)."""
        pass


# Global service instance
data_source_service = DataSourceService()
