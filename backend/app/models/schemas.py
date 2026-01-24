"""
Pydantic schemas for the Synthetix Foundry
"""

from datetime import datetime
from typing import Optional, List, Dict, Any, Union
from enum import Enum
from pydantic import BaseModel, Field
import uuid


# ============== Data Source Models ==============

class DataSourceType(str, Enum):
    POSTGRESQL = "postgresql"
    MYSQL = "mysql"
    SQLITE = "sqlite"
    MSSQL = "mssql"
    ORACLE = "oracle"
    MONGODB = "mongodb"
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"
    REDSHIFT = "redshift"
    S3 = "s3"
    AZURE_BLOB = "azure_blob"
    GCS = "gcs"
    LOCAL_FILE = "local_file"
    API = "api"


class FileType(str, Enum):
    CSV = "csv"
    JSON = "json"
    PARQUET = "parquet"
    EXCEL = "excel"
    PDF = "pdf"
    DOCX = "docx"
    DOC = "doc"
    PPTX = "pptx"
    PPT = "ppt"
    AUDIO = "audio"
    VIDEO = "video"
    IMAGE = "image"


class ConnectionConfig(BaseModel):
    """Database/storage connection configuration"""
    host: Optional[str] = None
    port: Optional[int] = None
    database: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = Field(None, exclude=True)  # Never serialize password
    ssl_enabled: bool = False
    ssl_cert_path: Optional[str] = None
    connection_string: Optional[str] = Field(None, exclude=True)
    extra_params: Dict[str, Any] = Field(default_factory=dict)


class DataSource(BaseModel):
    """Data source configuration"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    type: DataSourceType
    connection: ConnectionConfig
    file_type: Optional[FileType] = None
    file_path: Optional[str] = None
    tables: List[str] = Field(default_factory=list)  # Empty = all tables
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    is_active: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ============== Schema Models ==============

class DataType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    TIME = "time"
    TIMESTAMP = "timestamp"
    BINARY = "binary"
    JSON = "json"
    ARRAY = "array"
    UUID = "uuid"
    TEXT = "text"
    UNKNOWN = "unknown"


class SensitivityLevel(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    PII = "pii"
    FINANCIAL = "financial"
    HEALTH = "health"


class SemanticType(str, Enum):
    """Semantic classification of data"""
    NAME = "name"
    FIRST_NAME = "first_name"
    LAST_NAME = "last_name"
    EMAIL = "email"
    PHONE = "phone"
    ADDRESS = "address"
    CITY = "city"
    STATE = "state"
    COUNTRY = "country"
    ZIP_CODE = "zip_code"
    SSN = "ssn"
    TAX_ID = "tax_id"
    CREDIT_CARD = "credit_card"
    BANK_ACCOUNT = "bank_account"
    SALARY = "salary"
    COMPENSATION = "compensation"
    BILLING_RATE = "billing_rate"
    DATE_OF_BIRTH = "date_of_birth"
    AGE = "age"
    GENDER = "gender"
    ETHNICITY = "ethnicity"
    EMPLOYEE_ID = "employee_id"
    MANAGER_ID = "manager_id"
    DEPARTMENT = "department"
    TITLE = "title"
    ROLE = "role"
    EVALUATION = "evaluation"
    FEEDBACK = "feedback"
    RATING = "rating"
    PERFORMANCE_SCORE = "performance_score"
    PROJECT_ID = "project_id"
    SKILL = "skill"
    IP_ADDRESS = "ip_address"
    URL = "url"
    USERNAME = "username"
    PASSWORD = "password"
    API_KEY = "api_key"
    GENERIC_ID = "generic_id"
    GENERIC_TEXT = "generic_text"
    GENERIC_NUMBER = "generic_number"
    GENERIC_DATE = "generic_date"
    UNKNOWN = "unknown"


class ColumnSchema(BaseModel):
    """Schema for a single column"""
    name: str
    data_type: DataType
    semantic_type: SemanticType = SemanticType.UNKNOWN
    sensitivity: SensitivityLevel = SensitivityLevel.INTERNAL
    nullable: bool = True
    is_primary_key: bool = False
    is_foreign_key: bool = False
    is_unique: bool = False
    references_table: Optional[str] = None
    references_column: Optional[str] = None
    default_value: Optional[Any] = None
    min_value: Optional[Any] = None
    max_value: Optional[Any] = None
    avg_value: Optional[float] = None
    null_percentage: float = 0.0
    unique_count: int = 0
    sample_values: List[Any] = Field(default_factory=list)
    patterns: List[str] = Field(default_factory=list)  # Regex patterns detected
    statistics: Dict[str, Any] = Field(default_factory=dict)


class RelationshipType(str, Enum):
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    MANY_TO_MANY = "many_to_many"
    SELF_REFERENTIAL = "self_referential"  # For org hierarchies
    RECURSIVE = "recursive"


class Relationship(BaseModel):
    """Relationship between tables"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    type: RelationshipType
    source_table: str
    source_column: str
    target_table: str
    target_column: str
    is_nullable: bool = True
    cascade_delete: bool = False
    is_hierarchical: bool = False  # For org charts
    hierarchy_depth: Optional[int] = None


class TableSchema(BaseModel):
    """Schema for a table"""
    name: str
    columns: List[ColumnSchema]
    primary_keys: List[str] = Field(default_factory=list)
    foreign_keys: List[str] = Field(default_factory=list)
    unique_constraints: List[List[str]] = Field(default_factory=list)
    row_count: int = 0
    estimated_size_mb: float = 0.0
    is_hierarchical: bool = False
    hierarchy_column: Optional[str] = None  # e.g., "manager_id"
    relationships: List[Relationship] = Field(default_factory=list)


class SchemaAnalysis(BaseModel):
    """Complete schema analysis result"""
    source_id: str
    source_name: str
    tables: List[TableSchema]
    relationships: List[Relationship]
    total_rows: int = 0
    total_columns: int = 0
    pii_columns: List[str] = Field(default_factory=list)
    sensitive_columns: List[str] = Field(default_factory=list)
    hierarchy_tables: List[str] = Field(default_factory=list)
    analysis_timestamp: datetime = Field(default_factory=datetime.utcnow)
    quality_score: float = 0.0
    recommendations: List[str] = Field(default_factory=list)


# ============== Pipeline Models ==============

class StageStatus(str, Enum):
    PENDING = "pending"
    STARTING = "starting"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PipelineStage(str, Enum):
    CONNECTING = "connecting"
    SCHEMA_DISCOVERY = "schema_discovery"
    PATTERN_ANALYSIS = "pattern_analysis"
    RELATIONSHIP_MAPPING = "relationship_mapping"
    SENSITIVITY_CLASSIFICATION = "sensitivity_classification"
    MODEL_TRAINING = "model_training"
    PLANNING = "planning"
    SEEDING = "seeding"
    VALIDATION = "validation"
    COMPLETED = "completed"


class TableStatus(BaseModel):
    """Status for individual table processing"""
    table_name: str
    status: StageStatus = StageStatus.PENDING
    rows_processed: int = 0
    total_rows: int = 0
    progress_percent: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None


class StageProgress(BaseModel):
    """Progress for a pipeline stage"""
    stage: PipelineStage
    status: StageStatus = StageStatus.PENDING
    progress_percent: float = 0.0
    message: str = ""
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    tables: List[TableStatus] = Field(default_factory=list)
    details: Dict[str, Any] = Field(default_factory=dict)


class PipelineStatus(BaseModel):
    """Overall pipeline status"""
    job_id: str
    source_id: str
    source_name: str
    overall_status: StageStatus = StageStatus.PENDING
    current_stage: PipelineStage = PipelineStage.CONNECTING
    stages: List[StageProgress] = Field(default_factory=list)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    total_tables: int = 0
    tables_with_data: int = 0
    tables_skipped: int = 0
    skipped_table_names: List[str] = Field(default_factory=list)
    tables_completed: int = 0
    total_rows_generated: int = 0
    output_location: Optional[str] = None
    output_files: Dict[str, List[str]] = Field(default_factory=dict)  # table -> [csv_path, json_path]
    error_message: Optional[str] = None
    sudo_won: bool = False  # Victory flag!


# ============== Generation Models ==============

class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class PrivacyProfile(BaseModel):
    """Privacy settings for generation"""
    epsilon: float = 1.0
    delta: float = 1e-5
    k_anonymity: int = 5
    l_diversity: int = 3
    suppress_outliers: bool = True
    apply_stylometry_protection: bool = True
    salary_view: str = "banded"  # "banded", "dp_protected", "full"
    feedback_personas: bool = True
    max_attribute_combinations: int = 100


class GenerationConfig(BaseModel):
    """Configuration for synthetic data generation"""
    row_multiplier: float = 1.0  # Generate N times the original rows
    preserve_relationships: bool = True
    preserve_hierarchies: bool = True
    preserve_temporal_consistency: bool = True
    generate_edge_cases: bool = True
    edge_case_percentage: float = 5.0
    anomaly_types: List[str] = Field(default_factory=lambda: [
        "outliers", "rare_combinations", "edge_values", "toxic_positivity", "burnout_signals"
    ])
    locale: str = "en_US"
    locales: List[str] = Field(default_factory=lambda: ["en_US"])
    seed: Optional[int] = None
    output_format: str = "database"  # "database", "csv", "parquet", "json"


class SyntheticProfile(BaseModel):
    """Profile for synthetic data generation"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str = ""
    privacy: PrivacyProfile = Field(default_factory=PrivacyProfile)
    generation: GenerationConfig = Field(default_factory=GenerationConfig)
    target_tables: List[str] = Field(default_factory=list)  # Empty = all
    view_type: str = "dev_test"  # "dev_test", "analytics", "full"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None


class GenerationJob(BaseModel):
    """A synthetic data generation job"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_id: str
    profile_id: str
    status: JobStatus = JobStatus.QUEUED
    pipeline_status: Optional[PipelineStatus] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_by: str = "system"
    output_location: Optional[str] = None
    error_message: Optional[str] = None
    metrics: Dict[str, Any] = Field(default_factory=dict)


# ============== Unstructured Data Models ==============

class DocumentAnalysis(BaseModel):
    """Analysis of unstructured document"""
    file_path: str
    file_type: FileType
    content_hash: str
    text_extracted: bool = False
    text_length: int = 0
    language: str = "en"
    entities_detected: Dict[str, List[str]] = Field(default_factory=dict)
    pii_detected: List[str] = Field(default_factory=list)
    sentiment_score: Optional[float] = None
    topics: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SyntheticDocument(BaseModel):
    """Generated synthetic document"""
    original_hash: str
    synthetic_path: str
    file_type: FileType
    transformations_applied: List[str] = Field(default_factory=list)
    pii_replaced: int = 0
    style_transformed: bool = False
    generation_timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============== API Request/Response Models ==============

class DataSourceCreate(BaseModel):
    """Request to create a data source"""
    name: str
    type: DataSourceType
    connection: ConnectionConfig
    file_type: Optional[FileType] = None
    file_path: Optional[str] = None
    tables: List[str] = Field(default_factory=list)


class TrainAndSeedRequest(BaseModel):
    """Request to train and seed synthetic data"""
    source_id: str
    profile: Optional[SyntheticProfile] = None
    tables: List[str] = Field(default_factory=list)  # Empty = all
    row_multiplier: float = 1.0
    view_type: str = "dev_test"


class JobResponse(BaseModel):
    """Response with job information"""
    job_id: str
    status: JobStatus
    message: str
    pipeline_status: Optional[PipelineStatus] = None


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
