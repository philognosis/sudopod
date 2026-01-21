"""
Database connectors for SQL databases
"""

import logging
from typing import Dict, List, Any, Optional, Iterator
from contextlib import contextmanager
import re

from .base import BaseConnector, register_connector
from ..models.schemas import (
    DataSource,
    DataSourceType,
    TableSchema,
    ColumnSchema,
    Relationship,
    RelationshipType,
    DataType,
    SemanticType
)

logger = logging.getLogger(__name__)

# Data type mappings
SQL_TYPE_MAP = {
    # Integers
    'int': DataType.INTEGER,
    'integer': DataType.INTEGER,
    'smallint': DataType.INTEGER,
    'bigint': DataType.INTEGER,
    'tinyint': DataType.INTEGER,
    'serial': DataType.INTEGER,
    'bigserial': DataType.INTEGER,

    # Floats/Decimals
    'float': DataType.FLOAT,
    'real': DataType.FLOAT,
    'double': DataType.FLOAT,
    'double precision': DataType.FLOAT,
    'decimal': DataType.DECIMAL,
    'numeric': DataType.DECIMAL,
    'money': DataType.DECIMAL,

    # Strings
    'varchar': DataType.STRING,
    'char': DataType.STRING,
    'character varying': DataType.STRING,
    'character': DataType.STRING,
    'nvarchar': DataType.STRING,
    'nchar': DataType.STRING,
    'text': DataType.TEXT,
    'ntext': DataType.TEXT,

    # Boolean
    'boolean': DataType.BOOLEAN,
    'bool': DataType.BOOLEAN,
    'bit': DataType.BOOLEAN,

    # Date/Time
    'date': DataType.DATE,
    'time': DataType.TIME,
    'datetime': DataType.DATETIME,
    'datetime2': DataType.DATETIME,
    'timestamp': DataType.TIMESTAMP,
    'timestamp without time zone': DataType.TIMESTAMP,
    'timestamp with time zone': DataType.TIMESTAMP,
    'timestamptz': DataType.TIMESTAMP,

    # Binary
    'binary': DataType.BINARY,
    'varbinary': DataType.BINARY,
    'bytea': DataType.BINARY,
    'blob': DataType.BINARY,
    'image': DataType.BINARY,

    # JSON
    'json': DataType.JSON,
    'jsonb': DataType.JSON,

    # UUID
    'uuid': DataType.UUID,
    'uniqueidentifier': DataType.UUID,

    # Arrays
    'array': DataType.ARRAY,
}


class BaseSQLConnector(BaseConnector):
    """Base class for SQL database connectors"""

    def __init__(self, source: DataSource):
        super().__init__(source)
        self._engine = None
        self._metadata = None

    def _get_connection_string(self) -> str:
        """Build connection string - override in subclasses"""
        raise NotImplementedError

    def connect(self) -> bool:
        """Connect to the database using SQLAlchemy"""
        try:
            from sqlalchemy import create_engine, MetaData

            conn_string = self._get_connection_string()
            self._engine = create_engine(
                conn_string,
                pool_pre_ping=True,
                pool_recycle=3600
            )

            # Test connection
            with self._engine.connect() as conn:
                conn.execute("SELECT 1")

            self._metadata = MetaData()
            self._metadata.reflect(bind=self._engine)
            self._is_connected = True

            logger.info(f"Connected to {self.source.type.value}: {self.source.name}")
            return True

        except Exception as e:
            logger.error(f"Connection failed: {str(e)}")
            self._is_connected = False
            raise

    def disconnect(self) -> bool:
        """Disconnect from the database"""
        try:
            if self._engine:
                self._engine.dispose()
            self._is_connected = False
            logger.info(f"Disconnected from {self.source.name}")
            return True
        except Exception as e:
            logger.error(f"Disconnect error: {str(e)}")
            return False

    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            if self._engine:
                with self._engine.connect() as conn:
                    conn.execute("SELECT 1")
                return True
            return False
        except:
            return False

    def get_tables(self) -> List[str]:
        """Get list of tables in the database"""
        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        return list(self._metadata.tables.keys())

    def get_table_schema(self, table_name: str) -> TableSchema:
        """Get detailed schema for a table"""
        from sqlalchemy import inspect

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        inspector = inspect(self._engine)

        # Get columns
        columns = []
        for col in inspector.get_columns(table_name):
            col_type = str(col['type']).lower()
            # Extract base type (e.g., "varchar(255)" -> "varchar")
            base_type = re.split(r'[\(\[]', col_type)[0].strip()

            data_type = SQL_TYPE_MAP.get(base_type, DataType.UNKNOWN)

            column = ColumnSchema(
                name=col['name'],
                data_type=data_type,
                nullable=col.get('nullable', True),
                default_value=str(col.get('default')) if col.get('default') else None
            )
            columns.append(column)

        # Get primary keys
        pk_constraint = inspector.get_pk_constraint(table_name)
        primary_keys = pk_constraint.get('constrained_columns', []) if pk_constraint else []

        # Mark primary key columns
        for col in columns:
            if col.name in primary_keys:
                col.is_primary_key = True
                col.is_unique = True

        # Get foreign keys
        foreign_keys = []
        for fk in inspector.get_foreign_keys(table_name):
            foreign_keys.extend(fk.get('constrained_columns', []))
            # Mark FK columns
            for col in columns:
                if col.name in fk.get('constrained_columns', []):
                    col.is_foreign_key = True
                    col.references_table = fk.get('referred_table')
                    col.references_column = fk.get('referred_columns', [None])[0]

        # Get unique constraints
        unique_constraints = []
        for uc in inspector.get_unique_constraints(table_name):
            unique_cols = uc.get('column_names', [])
            unique_constraints.append(unique_cols)
            if len(unique_cols) == 1:
                for col in columns:
                    if col.name == unique_cols[0]:
                        col.is_unique = True

        # Get row count
        row_count = self.get_row_count(table_name)

        # Detect hierarchy (self-referential)
        is_hierarchical = False
        hierarchy_column = None
        for col in columns:
            if col.is_foreign_key and col.references_table == table_name:
                is_hierarchical = True
                hierarchy_column = col.name
                break

        return TableSchema(
            name=table_name,
            columns=columns,
            primary_keys=primary_keys,
            foreign_keys=foreign_keys,
            unique_constraints=unique_constraints,
            row_count=row_count,
            is_hierarchical=is_hierarchical,
            hierarchy_column=hierarchy_column
        )

    def get_relationships(self) -> List[Relationship]:
        """Discover all relationships in the database"""
        from sqlalchemy import inspect

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        inspector = inspect(self._engine)
        relationships = []

        for table_name in self.get_tables():
            for fk in inspector.get_foreign_keys(table_name):
                rel_type = RelationshipType.MANY_TO_ONE

                # Check for self-referential (hierarchy)
                if fk.get('referred_table') == table_name:
                    rel_type = RelationshipType.SELF_REFERENTIAL

                for i, col in enumerate(fk.get('constrained_columns', [])):
                    ref_cols = fk.get('referred_columns', [])
                    ref_col = ref_cols[i] if i < len(ref_cols) else None

                    relationship = Relationship(
                        name=fk.get('name', f"{table_name}_{col}_fk"),
                        type=rel_type,
                        source_table=table_name,
                        source_column=col,
                        target_table=fk.get('referred_table'),
                        target_column=ref_col,
                        is_hierarchical=(rel_type == RelationshipType.SELF_REFERENTIAL)
                    )
                    relationships.append(relationship)

        return relationships

    def get_row_count(self, table_name: str) -> int:
        """Get row count for a table"""
        from sqlalchemy import text

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        with self._engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            return result.scalar()

    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        """Read data from a table"""
        from sqlalchemy import text

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        col_str = ", ".join(columns) if columns else "*"
        query = f"SELECT {col_str} FROM {table_name}"

        if limit:
            query += f" LIMIT {limit}"
        if offset:
            query += f" OFFSET {offset}"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            columns = result.keys()
            for row in result:
                yield dict(zip(columns, row))

    def sample_data(
        self,
        table_name: str,
        sample_size: int = 1000
    ) -> List[Dict[str, Any]]:
        """Get a random sample of data"""
        from sqlalchemy import text

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        # Get total count
        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        # Random sample (database-specific implementations should override)
        query = f"SELECT * FROM {table_name} ORDER BY RANDOM() LIMIT {sample_size}"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            columns = result.keys()
            return [dict(zip(columns, row)) for row in result]

    def get_statistics(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get statistics for a column"""
        from sqlalchemy import text

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        stats = {}

        with self._engine.connect() as conn:
            # Count and null count
            result = conn.execute(text(f"""
                SELECT
                    COUNT(*) as total,
                    COUNT({column_name}) as non_null,
                    COUNT(DISTINCT {column_name}) as distinct_count
                FROM {table_name}
            """))
            row = result.fetchone()
            stats['total'] = row[0]
            stats['non_null'] = row[1]
            stats['distinct_count'] = row[2]
            stats['null_count'] = row[0] - row[1]
            stats['null_percentage'] = (stats['null_count'] / stats['total'] * 100) if stats['total'] > 0 else 0

        return stats


@register_connector(DataSourceType.POSTGRESQL)
class PostgreSQLConnector(BaseSQLConnector):
    """PostgreSQL database connector"""

    def _get_connection_string(self) -> str:
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        return (
            f"postgresql://{conn.username}:{conn.password}@"
            f"{conn.host}:{conn.port or 5432}/{conn.database}"
        )

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """PostgreSQL-optimized random sampling using TABLESAMPLE"""
        from sqlalchemy import text

        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        # Use TABLESAMPLE for efficiency on large tables
        percentage = min(100, (sample_size / total) * 100 * 2)  # 2x for safety
        query = f"""
            SELECT * FROM {table_name}
            TABLESAMPLE BERNOULLI({percentage})
            LIMIT {sample_size}
        """

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            columns = result.keys()
            return [dict(zip(columns, row)) for row in result]


@register_connector(DataSourceType.MYSQL)
class MySQLConnector(BaseSQLConnector):
    """MySQL database connector"""

    def _get_connection_string(self) -> str:
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        return (
            f"mysql+pymysql://{conn.username}:{conn.password}@"
            f"{conn.host}:{conn.port or 3306}/{conn.database}"
        )

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """MySQL random sampling"""
        from sqlalchemy import text

        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        query = f"SELECT * FROM {table_name} ORDER BY RAND() LIMIT {sample_size}"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            columns = result.keys()
            return [dict(zip(columns, row)) for row in result]


@register_connector(DataSourceType.SQLITE)
class SQLiteConnector(BaseSQLConnector):
    """SQLite database connector"""

    def _get_connection_string(self) -> str:
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        # For SQLite, database is the file path
        return f"sqlite:///{conn.database}"


@register_connector(DataSourceType.MSSQL)
class MSSQLConnector(BaseSQLConnector):
    """Microsoft SQL Server connector"""

    def _get_connection_string(self) -> str:
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        return (
            f"mssql+pyodbc://{conn.username}:{conn.password}@"
            f"{conn.host}:{conn.port or 1433}/{conn.database}"
            "?driver=ODBC+Driver+17+for+SQL+Server"
        )

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """SQL Server random sampling using TABLESAMPLE"""
        from sqlalchemy import text

        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        query = f"SELECT TOP {sample_size} * FROM {table_name} ORDER BY NEWID()"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            columns = result.keys()
            return [dict(zip(columns, row)) for row in result]
