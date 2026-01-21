"""
File-based data connectors (CSV, JSON, Parquet, Excel)
"""

import logging
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Iterator
import hashlib

from .base import BaseConnector, register_connector
from ..models.schemas import (
    DataSource,
    DataSourceType,
    TableSchema,
    ColumnSchema,
    Relationship,
    DataType,
    FileType
)

logger = logging.getLogger(__name__)

# Python type to DataType mapping
PYTHON_TYPE_MAP = {
    'int64': DataType.INTEGER,
    'int32': DataType.INTEGER,
    'int': DataType.INTEGER,
    'float64': DataType.FLOAT,
    'float32': DataType.FLOAT,
    'float': DataType.FLOAT,
    'bool': DataType.BOOLEAN,
    'object': DataType.STRING,
    'str': DataType.STRING,
    'datetime64': DataType.DATETIME,
    'datetime64[ns]': DataType.DATETIME,
    'date': DataType.DATE,
    'timedelta64': DataType.TIME,
}


class BaseFileConnector(BaseConnector):
    """Base class for file-based connectors"""

    def __init__(self, source: DataSource):
        super().__init__(source)
        self._dataframe = None
        self._file_path = source.file_path or ""

    def connect(self) -> bool:
        """Verify file exists and is accessible"""
        if not os.path.exists(self._file_path):
            raise FileNotFoundError(f"File not found: {self._file_path}")

        self._is_connected = True
        logger.info(f"Connected to file: {self._file_path}")
        return True

    def disconnect(self) -> bool:
        """Clear loaded data"""
        self._dataframe = None
        self._is_connected = False
        return True

    def test_connection(self) -> bool:
        """Test if file is accessible"""
        return os.path.exists(self._file_path)

    def get_tables(self) -> List[str]:
        """For files, 'table' is the file name"""
        return [Path(self._file_path).stem]

    def get_relationships(self) -> List[Relationship]:
        """Files don't have explicit relationships"""
        return []

    def _infer_column_schema(self, df, column_name: str) -> ColumnSchema:
        """Infer column schema from pandas DataFrame"""
        import pandas as pd
        import numpy as np

        dtype = str(df[column_name].dtype)
        data_type = PYTHON_TYPE_MAP.get(dtype, DataType.UNKNOWN)

        # Try to infer better type for object columns
        if data_type == DataType.STRING:
            sample = df[column_name].dropna().head(100)
            if len(sample) > 0:
                # Check if it's actually a date
                try:
                    pd.to_datetime(sample, errors='raise')
                    data_type = DataType.DATETIME
                except:
                    pass

        col = df[column_name]
        null_count = col.isna().sum()
        total_count = len(col)

        return ColumnSchema(
            name=column_name,
            data_type=data_type,
            nullable=null_count > 0,
            null_percentage=(null_count / total_count * 100) if total_count > 0 else 0,
            unique_count=col.nunique(),
            min_value=col.min() if data_type in [DataType.INTEGER, DataType.FLOAT, DataType.DECIMAL] else None,
            max_value=col.max() if data_type in [DataType.INTEGER, DataType.FLOAT, DataType.DECIMAL] else None,
            sample_values=col.dropna().head(5).tolist()
        )

    def _load_dataframe(self):
        """Load data into DataFrame - override in subclasses"""
        raise NotImplementedError


@register_connector(DataSourceType.LOCAL_FILE)
class CSVConnector(BaseFileConnector):
    """CSV file connector"""

    def _load_dataframe(self):
        import pandas as pd

        if self._dataframe is None:
            self._dataframe = pd.read_csv(self._file_path)
        return self._dataframe

    def get_table_schema(self, table_name: str) -> TableSchema:
        """Get schema from CSV file"""
        df = self._load_dataframe()

        columns = [
            self._infer_column_schema(df, col)
            for col in df.columns
        ]

        return TableSchema(
            name=table_name or Path(self._file_path).stem,
            columns=columns,
            row_count=len(df)
        )

    def get_row_count(self, table_name: str) -> int:
        """Get row count"""
        df = self._load_dataframe()
        return len(df)

    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        """Read data from CSV"""
        df = self._load_dataframe()

        if columns:
            df = df[columns]

        if offset:
            df = df.iloc[offset:]

        if limit:
            df = df.head(limit)

        for _, row in df.iterrows():
            yield row.to_dict()

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        """Get random sample from CSV"""
        df = self._load_dataframe()

        if len(df) <= sample_size:
            return df.to_dict('records')

        return df.sample(n=sample_size).to_dict('records')


class JSONConnector(BaseFileConnector):
    """JSON file connector"""

    def _load_dataframe(self):
        import pandas as pd

        if self._dataframe is None:
            self._dataframe = pd.read_json(self._file_path)
        return self._dataframe

    def get_table_schema(self, table_name: str) -> TableSchema:
        """Get schema from JSON file"""
        df = self._load_dataframe()

        columns = [
            self._infer_column_schema(df, col)
            for col in df.columns
        ]

        return TableSchema(
            name=table_name or Path(self._file_path).stem,
            columns=columns,
            row_count=len(df)
        )

    def get_row_count(self, table_name: str) -> int:
        df = self._load_dataframe()
        return len(df)

    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        """Read data from JSON"""
        df = self._load_dataframe()

        if columns:
            df = df[columns]

        if offset:
            df = df.iloc[offset:]

        if limit:
            df = df.head(limit)

        for _, row in df.iterrows():
            yield row.to_dict()

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        df = self._load_dataframe()

        if len(df) <= sample_size:
            return df.to_dict('records')

        return df.sample(n=sample_size).to_dict('records')


class ParquetConnector(BaseFileConnector):
    """Parquet file connector"""

    def _load_dataframe(self):
        import pandas as pd

        if self._dataframe is None:
            self._dataframe = pd.read_parquet(self._file_path)
        return self._dataframe

    def get_table_schema(self, table_name: str) -> TableSchema:
        df = self._load_dataframe()

        columns = [
            self._infer_column_schema(df, col)
            for col in df.columns
        ]

        return TableSchema(
            name=table_name or Path(self._file_path).stem,
            columns=columns,
            row_count=len(df)
        )

    def get_row_count(self, table_name: str) -> int:
        df = self._load_dataframe()
        return len(df)

    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        df = self._load_dataframe()

        if columns:
            df = df[columns]

        if offset:
            df = df.iloc[offset:]

        if limit:
            df = df.head(limit)

        for _, row in df.iterrows():
            yield row.to_dict()

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        df = self._load_dataframe()

        if len(df) <= sample_size:
            return df.to_dict('records')

        return df.sample(n=sample_size).to_dict('records')


class ExcelConnector(BaseFileConnector):
    """Excel file connector - supports multiple sheets as tables"""

    def __init__(self, source: DataSource):
        super().__init__(source)
        self._sheets: Dict[str, Any] = {}

    def _load_dataframe(self, sheet_name: str = None):
        import pandas as pd

        if not self._sheets:
            xlsx = pd.ExcelFile(self._file_path)
            for sheet in xlsx.sheet_names:
                self._sheets[sheet] = pd.read_excel(xlsx, sheet_name=sheet)

        if sheet_name:
            return self._sheets.get(sheet_name)

        # Return first sheet by default
        return list(self._sheets.values())[0] if self._sheets else None

    def get_tables(self) -> List[str]:
        """Return sheet names as tables"""
        import pandas as pd

        xlsx = pd.ExcelFile(self._file_path)
        return xlsx.sheet_names

    def get_table_schema(self, table_name: str) -> TableSchema:
        df = self._load_dataframe(table_name)

        if df is None:
            raise ValueError(f"Sheet not found: {table_name}")

        columns = [
            self._infer_column_schema(df, col)
            for col in df.columns
        ]

        return TableSchema(
            name=table_name,
            columns=columns,
            row_count=len(df)
        )

    def get_row_count(self, table_name: str) -> int:
        df = self._load_dataframe(table_name)
        return len(df) if df is not None else 0

    def read_data(
        self,
        table_name: str,
        columns: Optional[List[str]] = None,
        limit: Optional[int] = None,
        offset: int = 0
    ) -> Iterator[Dict[str, Any]]:
        df = self._load_dataframe(table_name)

        if df is None:
            return

        if columns:
            df = df[columns]

        if offset:
            df = df.iloc[offset:]

        if limit:
            df = df.head(limit)

        for _, row in df.iterrows():
            yield row.to_dict()

    def sample_data(self, table_name: str, sample_size: int = 1000) -> List[Dict[str, Any]]:
        df = self._load_dataframe(table_name)

        if df is None:
            return []

        if len(df) <= sample_size:
            return df.to_dict('records')

        return df.sample(n=sample_size).to_dict('records')
