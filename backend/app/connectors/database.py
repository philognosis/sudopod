"""
Database connectors for SQL databases
"""

import logging
from typing import Dict, List, Any, Optional, Iterator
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


def _resolve_host(host: Optional[str]) -> Optional[str]:
    """Resolve localhost to host.docker.internal when running inside Docker."""
    if not host:
        return host
    if host in ("localhost", "127.0.0.1") and _is_docker():
        return "host.docker.internal"
    return host


def _is_docker() -> bool:
    """Check if running inside a Docker container."""
    import os
    return os.path.exists("/.dockerenv") or os.environ.get("SUDOPOD_DATABASE_URL", "").startswith("postgresql://")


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
            from sqlalchemy import create_engine, MetaData, text

            conn_string = self._get_connection_string()
            self._engine = create_engine(
                conn_string,
                pool_pre_ping=True,
                pool_recycle=3600
            )

            # Test connection
            with self._engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            # Reflect schema - only public schema for PostgreSQL
            self._metadata = MetaData(schema=self._get_schema())
            self._metadata.reflect(bind=self._engine, schema=self._get_schema())
            self._is_connected = True

            logger.info(f"Connected to {self.source.type.value}: {self.source.name}")
            return True

        except Exception as e:
            logger.error(f"Connection failed: {str(e)}")
            self._is_connected = False
            raise

    def _get_schema(self) -> Optional[str]:
        """Get schema to reflect. Override in subclasses."""
        return None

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
            from sqlalchemy import text
            if self._engine:
                with self._engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                return True
            return False
        except Exception:
            return False

    def get_tables(self) -> List[str]:
        """Get list of tables in the database"""
        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        schema = self._get_schema()
        tables = []
        for key in self._metadata.tables.keys():
            # Strip schema prefix if present (e.g., "public.employees" -> "employees")
            name = key.split(".")[-1] if "." in key else key
            tables.append(name)
        return tables

    def get_table_schema(self, table_name: str) -> TableSchema:
        """Get detailed schema for a table"""
        from sqlalchemy import inspect

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        inspector = inspect(self._engine)
        schema = self._get_schema()

        # Get columns
        columns = []
        for col in inspector.get_columns(table_name, schema=schema):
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
        pk_constraint = inspector.get_pk_constraint(table_name, schema=schema)
        primary_keys = pk_constraint.get('constrained_columns', []) if pk_constraint else []

        # Mark primary key columns
        for col in columns:
            if col.name in primary_keys:
                col.is_primary_key = True
                col.is_unique = True

        # Get foreign keys
        foreign_keys = []
        for fk in inspector.get_foreign_keys(table_name, schema=schema):
            foreign_keys.extend(fk.get('constrained_columns', []))
            # Mark FK columns
            for col in columns:
                if col.name in fk.get('constrained_columns', []):
                    col.is_foreign_key = True
                    col.references_table = fk.get('referred_table')
                    col.references_column = fk.get('referred_columns', [None])[0]

        # Get unique constraints
        unique_constraints = []
        for uc in inspector.get_unique_constraints(table_name, schema=schema):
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
        schema = self._get_schema()
        relationships = []

        for table_name in self.get_tables():
            for fk in inspector.get_foreign_keys(table_name, schema=schema):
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

    def _qualified_table_name(self, table_name: str) -> str:
        """Get schema-qualified table name for SQL queries."""
        schema = self._get_schema()
        if schema:
            return f'"{schema}"."{table_name}"'
        return f'"{table_name}"'

    def get_row_count(self, table_name: str) -> int:
        """Get row count for a table"""
        from sqlalchemy import text

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        qualified = self._qualified_table_name(table_name)
        with self._engine.connect() as conn:
            result = conn.execute(text(f"SELECT COUNT(*) FROM {qualified}"))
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

        qualified = self._qualified_table_name(table_name)
        col_str = ", ".join(f'"{c}"' for c in columns) if columns else "*"
        query = f"SELECT {col_str} FROM {qualified}"

        if limit:
            query += f" LIMIT {limit}"
        if offset:
            query += f" OFFSET {offset}"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            col_names = list(result.keys())
            for row in result:
                yield dict(zip(col_names, row))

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
        qualified = self._qualified_table_name(table_name)
        query = f"SELECT * FROM {qualified} ORDER BY RANDOM() LIMIT {sample_size}"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            col_names = list(result.keys())
            return [dict(zip(col_names, row)) for row in result]

    def get_statistics(self, table_name: str, column_name: str) -> Dict[str, Any]:
        """Get statistics for a column"""
        from sqlalchemy import text

        if not self._is_connected:
            raise RuntimeError("Not connected to database")

        stats = {}
        qualified = self._qualified_table_name(table_name)

        with self._engine.connect() as conn:
            # Count and null count
            result = conn.execute(text(f"""
                SELECT
                    COUNT(*) as total,
                    COUNT("{column_name}") as non_null,
                    COUNT(DISTINCT "{column_name}") as distinct_count
                FROM {qualified}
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

    def _get_schema(self) -> Optional[str]:
        """PostgreSQL uses 'public' schema by default."""
        return "public"

    def _get_connection_string(self) -> str:
        from urllib.parse import quote_plus
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        password = quote_plus(conn.password) if conn.password else ""
        username = quote_plus(conn.username) if conn.username else ""
        host = _resolve_host(conn.host)
        return (
            f"postgresql://{username}:{password}@"
            f"{host}:{conn.port or 5432}/{conn.database}"
        )

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """PostgreSQL-optimized random sampling using TABLESAMPLE"""
        from sqlalchemy import text

        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        # Use TABLESAMPLE for efficiency on large tables
        qualified = self._qualified_table_name(table_name)
        percentage = min(100, (sample_size / total) * 100 * 2)  # 2x for safety
        query = f"""
            SELECT * FROM {qualified}
            TABLESAMPLE BERNOULLI({percentage})
            LIMIT {sample_size}
        """

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            col_names = list(result.keys())
            return [dict(zip(col_names, row)) for row in result]


@register_connector(DataSourceType.MYSQL)
class MySQLConnector(BaseSQLConnector):
    """MySQL database connector"""

    def _get_connection_string(self) -> str:
        from urllib.parse import quote_plus
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        password = quote_plus(conn.password) if conn.password else ""
        username = quote_plus(conn.username) if conn.username else ""
        host = _resolve_host(conn.host)
        return (
            f"mysql+pymysql://{username}:{password}@"
            f"{host}:{conn.port or 3306}/{conn.database}"
        )

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """MySQL random sampling"""
        from sqlalchemy import text

        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        qualified = self._qualified_table_name(table_name)
        query = f"SELECT * FROM {qualified} ORDER BY RAND() LIMIT {sample_size}"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            col_names = list(result.keys())
            return [dict(zip(col_names, row)) for row in result]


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
        from urllib.parse import quote_plus
        conn = self.source.connection
        if conn.connection_string:
            return conn.connection_string

        password = quote_plus(conn.password) if conn.password else ""
        username = quote_plus(conn.username) if conn.username else ""
        host = _resolve_host(conn.host)
        return (
            f"mssql+pyodbc://{username}:{password}@"
            f"{host}:{conn.port or 1433}/{conn.database}"
            "?driver=ODBC+Driver+17+for+SQL+Server"
        )

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """SQL Server random sampling using TABLESAMPLE"""
        from sqlalchemy import text

        total = self.get_row_count(table_name)

        if total <= sample_size:
            return list(self.read_data(table_name, limit=total))

        qualified = self._qualified_table_name(table_name)
        query = f"SELECT TOP {sample_size} * FROM {qualified} ORDER BY NEWID()"

        with self._engine.connect() as conn:
            result = conn.execute(text(query))
            col_names = list(result.keys())
            return [dict(zip(col_names, row)) for row in result]
