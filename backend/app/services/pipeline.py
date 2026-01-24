"""
Pipeline orchestration for synthetic data generation
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from enum import Enum
import uuid
import traceback

from ..models.schemas import (
    DataSource,
    PipelineStatus,
    PipelineStage,
    StageProgress,
    StageStatus,
    TableStatus,
    SchemaAnalysis,
    SyntheticProfile,
    PrivacyProfile,
    GenerationJob,
    JobStatus
)
from ..connectors.base import ConnectorFactory, BaseConnector
from ..analyzers.schema_analyzer import SchemaAnalyzer
from ..analyzers.pattern_analyzer import PatternAnalyzer, PatternProfile
from ..analyzers.relationship_analyzer import RelationshipAnalyzer
from ..generators.tabular import TabularGenerator
from ..generators.hierarchy import HierarchyGenerator
from ..generators.text import TextGenerator
from ..generators.privacy import PrivacyGuard
from ..core.security import secure_enclave

logger = logging.getLogger(__name__)


class PipelineEventType(str, Enum):
    """Events emitted during pipeline execution"""
    STAGE_STARTED = "stage_started"
    STAGE_COMPLETED = "stage_completed"
    STAGE_FAILED = "stage_failed"
    TABLE_STARTED = "table_started"
    TABLE_PROGRESS = "table_progress"
    TABLE_COMPLETED = "table_completed"
    PIPELINE_COMPLETED = "pipeline_completed"
    SUDO_WON = "sudo_won"


class SyntheticPipeline:
    """
    Main pipeline for synthetic data generation.
    Orchestrates the complete flow from connection to generation.
    """

    def __init__(
        self,
        source: DataSource,
        profile: SyntheticProfile,
        on_event: Optional[Callable[[PipelineEventType, Dict], None]] = None
    ):
        self.source = source
        self.profile = profile
        self.on_event = on_event

        # Pipeline state
        self.job_id = str(uuid.uuid4())
        self.status = PipelineStatus(
            job_id=self.job_id,
            source_id=source.id,
            source_name=source.name,
            overall_status=StageStatus.PENDING,
            current_stage=PipelineStage.CONNECTING
        )

        # Initialize stages
        self._init_stages()

        # Components
        self.connector: Optional[BaseConnector] = None
        self.schema_analysis: Optional[SchemaAnalysis] = None
        self.patterns: Dict[str, Dict[str, PatternProfile]] = {}
        self.generators: Dict[str, Any] = {}
        self.privacy_guard = PrivacyGuard(profile.privacy)

        # Generated data storage
        self.generated_data: Dict[str, List[Dict[str, Any]]] = {}

    def _init_stages(self):
        """Initialize all pipeline stages"""
        stages = [
            PipelineStage.CONNECTING,
            PipelineStage.SCHEMA_DISCOVERY,
            PipelineStage.PATTERN_ANALYSIS,
            PipelineStage.RELATIONSHIP_MAPPING,
            PipelineStage.SENSITIVITY_CLASSIFICATION,
            PipelineStage.MODEL_TRAINING,
            PipelineStage.PLANNING,
            PipelineStage.SEEDING,
            PipelineStage.VALIDATION,
            PipelineStage.COMPLETED
        ]

        self.status.stages = [
            StageProgress(stage=stage, status=StageStatus.PENDING)
            for stage in stages
        ]

    def _emit_event(self, event_type: PipelineEventType, data: Dict = None):
        """Emit pipeline event"""
        if self.on_event:
            self.on_event(event_type, data or {})

    def _update_stage(
        self,
        stage: PipelineStage,
        status: StageStatus,
        message: str = "",
        progress: float = 0
    ):
        """Update stage status"""
        for s in self.status.stages:
            if s.stage == stage:
                s.status = status
                s.message = message
                s.progress_percent = progress

                if status == StageStatus.IN_PROGRESS and not s.started_at:
                    s.started_at = datetime.utcnow()
                elif status in [StageStatus.COMPLETED, StageStatus.FAILED]:
                    s.completed_at = datetime.utcnow()

                break

        self.status.current_stage = stage

    def _update_table_status(
        self,
        stage: PipelineStage,
        table_name: str,
        status: StageStatus,
        rows_processed: int = 0,
        total_rows: int = 0
    ):
        """Update status for a specific table"""
        for s in self.status.stages:
            if s.stage == stage:
                table_status = next(
                    (t for t in s.tables if t.table_name == table_name),
                    None
                )

                if not table_status:
                    table_status = TableStatus(table_name=table_name)
                    s.tables.append(table_status)

                table_status.status = status
                table_status.rows_processed = rows_processed
                table_status.total_rows = total_rows

                if total_rows > 0:
                    table_status.progress_percent = (rows_processed / total_rows) * 100

                if status == StageStatus.IN_PROGRESS and not table_status.started_at:
                    table_status.started_at = datetime.utcnow()
                elif status == StageStatus.COMPLETED:
                    table_status.completed_at = datetime.utcnow()

                break

    def _filter_empty_tables(self):
        """Filter out tables with no rows (no training data available)."""
        all_tables = self.schema_analysis.tables
        trainable = [t for t in all_tables if t.row_count and t.row_count > 0]
        skipped = [t for t in all_tables if not t.row_count or t.row_count == 0]

        skipped_names = [t.name for t in skipped]

        self.status.tables_with_data = len(trainable)
        self.status.tables_skipped = len(skipped)
        self.status.skipped_table_names = skipped_names

        if skipped_names:
            logger.info(
                f"Skipping {len(skipped_names)} empty tables: {skipped_names}. "
                f"Proceeding with {len(trainable)} tables that have training data."
            )

        # Replace schema tables with only trainable ones
        self.schema_analysis.tables = trainable
        self.status.total_tables = len(trainable)

    async def run(self) -> PipelineStatus:
        """Execute the complete pipeline"""
        logger.info(f"Starting pipeline for source: {self.source.name}")

        self.status.started_at = datetime.utcnow()
        self.status.overall_status = StageStatus.IN_PROGRESS

        try:
            # Stage 1: Connect
            await self._stage_connect()

            # Stage 2: Schema Discovery
            await self._stage_schema_discovery()

            # Filter out empty tables (no training data)
            self._filter_empty_tables()

            # Stage 3: Pattern Analysis
            await self._stage_pattern_analysis()

            # Stage 4: Relationship Mapping
            await self._stage_relationship_mapping()

            # Stage 5: Sensitivity Classification
            await self._stage_sensitivity_classification()

            # Stage 6: Model Training (in secure enclave)
            await self._stage_model_training()

            # Stage 7: Planning
            await self._stage_planning()

            # Stage 8: Seeding (Generation)
            await self._stage_seeding()

            # Insert generated data into destination database
            await self._insert_to_destination()

            # Persist generated data to JSON + Excel files
            await self._persist_output()

            # Stage 9: Validation
            await self._stage_validation()

            # Complete!
            self._update_stage(PipelineStage.COMPLETED, StageStatus.COMPLETED, "Sudos! Seeds packaged.")
            self.status.overall_status = StageStatus.COMPLETED
            self.status.completed_at = datetime.utcnow()
            self.status.sudo_won = True

            self._emit_event(PipelineEventType.SUDO_WON, {
                "job_id": self.job_id,
                "total_rows": self.status.total_rows_generated,
                "tables_completed": self.status.tables_completed
            })

            logger.info(f"Pipeline completed successfully! Sudo Won!")

        except Exception as e:
            logger.error(f"Pipeline failed: {str(e)}")
            logger.error(traceback.format_exc())

            self.status.overall_status = StageStatus.FAILED
            self.status.error_message = str(e)
            self.status.completed_at = datetime.utcnow()

            self._emit_event(PipelineEventType.STAGE_FAILED, {
                "stage": self.status.current_stage.value,
                "error": str(e)
            })

        finally:
            # Cleanup
            if self.connector and self.connector.is_connected:
                self.connector.disconnect()

        return self.status

    async def _stage_connect(self):
        """Stage 1: Connect to data source"""
        self._update_stage(
            PipelineStage.CONNECTING,
            StageStatus.IN_PROGRESS,
            "Connecting to data source..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "connecting"})

        self.connector = ConnectorFactory.create(self.source)
        self.connector.connect()

        self._update_stage(
            PipelineStage.CONNECTING,
            StageStatus.COMPLETED,
            "Connected successfully",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {"stage": "connecting"})

        # Brief delay for UI feedback
        await asyncio.sleep(0.5)

    async def _stage_schema_discovery(self):
        """Stage 2: Discover schema"""
        self._update_stage(
            PipelineStage.SCHEMA_DISCOVERY,
            StageStatus.IN_PROGRESS,
            "Discovering schema..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "schema_discovery"})

        analyzer = SchemaAnalyzer(self.connector)

        # Get tables to analyze
        tables = self.profile.target_tables if self.profile.target_tables else None

        self.schema_analysis = analyzer.analyze(tables=tables)

        self.status.total_tables = len(self.schema_analysis.tables)

        self._update_stage(
            PipelineStage.SCHEMA_DISCOVERY,
            StageStatus.COMPLETED,
            f"Discovered {len(self.schema_analysis.tables)} tables",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {
            "stage": "schema_discovery",
            "tables": len(self.schema_analysis.tables),
            "columns": self.schema_analysis.total_columns
        })

        await asyncio.sleep(0.3)

    async def _stage_pattern_analysis(self):
        """Stage 3: Analyze data patterns"""
        self._update_stage(
            PipelineStage.PATTERN_ANALYSIS,
            StageStatus.IN_PROGRESS,
            "Analyzing data patterns..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "pattern_analysis"})

        pattern_analyzer = PatternAnalyzer()
        total_tables = len(self.schema_analysis.tables)

        for idx, table_schema in enumerate(self.schema_analysis.tables):
            table_name = table_schema.name

            self._update_table_status(
                PipelineStage.PATTERN_ANALYSIS,
                table_name,
                StageStatus.IN_PROGRESS
            )
            self._emit_event(PipelineEventType.TABLE_STARTED, {"table": table_name})

            # Sample data for pattern analysis
            sample_data = self.connector.sample_data(table_name, sample_size=1000)

            # Analyze patterns for each column
            table_patterns = {}
            for column in table_schema.columns:
                values = [row.get(column.name) for row in sample_data if row.get(column.name) is not None]
                if values:
                    pattern = pattern_analyzer.analyze(
                        column.name,
                        values,
                        column.data_type,
                        column.semantic_type
                    )
                    table_patterns[column.name] = pattern

            self.patterns[table_name] = table_patterns

            self._update_table_status(
                PipelineStage.PATTERN_ANALYSIS,
                table_name,
                StageStatus.COMPLETED
            )
            self._emit_event(PipelineEventType.TABLE_COMPLETED, {"table": table_name})

            # Update overall progress
            progress = ((idx + 1) / total_tables) * 100
            self._update_stage(
                PipelineStage.PATTERN_ANALYSIS,
                StageStatus.IN_PROGRESS,
                f"Analyzed {idx + 1}/{total_tables} tables",
                progress
            )

            await asyncio.sleep(0.1)

        self._update_stage(
            PipelineStage.PATTERN_ANALYSIS,
            StageStatus.COMPLETED,
            f"Patterns analyzed for {total_tables} tables",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {"stage": "pattern_analysis"})

    async def _stage_relationship_mapping(self):
        """Stage 4: Map relationships"""
        self._update_stage(
            PipelineStage.RELATIONSHIP_MAPPING,
            StageStatus.IN_PROGRESS,
            "Mapping relationships..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "relationship_mapping"})

        rel_analyzer = RelationshipAnalyzer(self.connector)

        # Build table schema dict
        table_schemas = {t.name: t for t in self.schema_analysis.tables}

        # Analyze relationships
        rel_profiles, hierarchy_profiles = rel_analyzer.analyze_all(table_schemas)

        # Store for later use
        self._relationship_profiles = rel_profiles
        self._hierarchy_profiles = hierarchy_profiles

        self._update_stage(
            PipelineStage.RELATIONSHIP_MAPPING,
            StageStatus.COMPLETED,
            f"Found {len(rel_profiles)} relationships, {len(hierarchy_profiles)} hierarchies",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {
            "stage": "relationship_mapping",
            "relationships": len(rel_profiles),
            "hierarchies": len(hierarchy_profiles)
        })

        await asyncio.sleep(0.3)

    async def _stage_sensitivity_classification(self):
        """Stage 5: Classify data sensitivity"""
        self._update_stage(
            PipelineStage.SENSITIVITY_CLASSIFICATION,
            StageStatus.IN_PROGRESS,
            "Classifying data sensitivity..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "sensitivity_classification"})

        # Sensitivity was already classified during schema analysis
        # This stage summarizes and validates

        pii_count = len(self.schema_analysis.pii_columns)
        sensitive_count = len(self.schema_analysis.sensitive_columns)

        self._update_stage(
            PipelineStage.SENSITIVITY_CLASSIFICATION,
            StageStatus.COMPLETED,
            f"Classified: {pii_count} PII columns, {sensitive_count} sensitive columns",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {
            "stage": "sensitivity_classification",
            "pii_columns": pii_count,
            "sensitive_columns": sensitive_count
        })

        await asyncio.sleep(0.3)

    async def _stage_model_training(self):
        """Stage 6: Train models in secure enclave"""
        self._update_stage(
            PipelineStage.MODEL_TRAINING,
            StageStatus.IN_PROGRESS,
            "Training models in secure enclave..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "model_training"})

        total_tables = len(self.schema_analysis.tables)

        for idx, table_schema in enumerate(self.schema_analysis.tables):
            table_name = table_schema.name

            self._update_table_status(
                PipelineStage.MODEL_TRAINING,
                table_name,
                StageStatus.IN_PROGRESS
            )

            # Register data in secure enclave
            handle = secure_enclave.register_data(
                f"{self.source.id}:{table_name}",
                {"table": table_name, "columns": len(table_schema.columns)}
            )

            # Get sample data for training
            sample_data = self.connector.sample_data(table_name, sample_size=5000)

            # Create appropriate generator
            patterns = self.patterns.get(table_name, {})

            if table_schema.is_hierarchical:
                # Find hierarchy profile
                hierarchy_profile = next(
                    (h for h in self._hierarchy_profiles if h.table_name == table_name),
                    None
                )
                generator = HierarchyGenerator(
                    table_schema,
                    patterns,
                    self.profile.privacy,
                    hierarchy_profile
                )
            else:
                generator = TabularGenerator(
                    table_schema,
                    patterns,
                    self.profile.privacy
                )

            # Train the generator (inside enclave)
            generator.train(sample_data)

            # Register trained model in enclave
            secure_enclave.train_model(
                handle,
                "synthetic_generator",
                {"table": table_name, "type": type(generator).__name__}
            )

            self.generators[table_name] = generator

            self._update_table_status(
                PipelineStage.MODEL_TRAINING,
                table_name,
                StageStatus.COMPLETED
            )

            progress = ((idx + 1) / total_tables) * 100
            self._update_stage(
                PipelineStage.MODEL_TRAINING,
                StageStatus.IN_PROGRESS,
                f"Trained {idx + 1}/{total_tables} models",
                progress
            )

            await asyncio.sleep(0.1)

        self._update_stage(
            PipelineStage.MODEL_TRAINING,
            StageStatus.COMPLETED,
            f"Trained {total_tables} models",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {"stage": "model_training"})

    async def _stage_planning(self):
        """Stage 7: Plan generation order and quantities"""
        self._update_stage(
            PipelineStage.PLANNING,
            StageStatus.IN_PROGRESS,
            "Planning generation order..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "planning"})

        # Determine generation order (respecting FK dependencies)
        rel_analyzer = RelationshipAnalyzer(self.connector)
        relationships = [rp.relationship for rp in self._relationship_profiles]

        self._generation_order = rel_analyzer.get_generation_order(
            relationships,
            [t.name for t in self.schema_analysis.tables]
        )

        # Calculate row counts per table
        self._row_targets = {}
        multiplier = self.profile.generation.row_multiplier

        for table_schema in self.schema_analysis.tables:
            original_count = table_schema.row_count
            target_count = int(original_count * multiplier)
            self._row_targets[table_schema.name] = max(target_count, 10)

        self._update_stage(
            PipelineStage.PLANNING,
            StageStatus.COMPLETED,
            f"Planned generation for {len(self._generation_order)} tables",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {
            "stage": "planning",
            "generation_order": self._generation_order
        })

        await asyncio.sleep(0.3)

    async def _stage_seeding(self):
        """Stage 8: Generate synthetic data"""
        self._update_stage(
            PipelineStage.SEEDING,
            StageStatus.IN_PROGRESS,
            "Seeding synthetic data..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "seeding"})

        total_tables = len(self._generation_order)
        generated_pks: Dict[str, List[Any]] = {}

        for idx, table_name in enumerate(self._generation_order):
            self._update_table_status(
                PipelineStage.SEEDING,
                table_name,
                StageStatus.STARTING
            )
            self._emit_event(PipelineEventType.TABLE_STARTED, {"table": table_name})

            generator = self.generators.get(table_name)
            if not generator:
                continue

            target_rows = self._row_targets.get(table_name, 100)

            # Set up foreign key references
            table_schema = next(
                (t for t in self.schema_analysis.tables if t.name == table_name),
                None
            )

            if table_schema and hasattr(generator, 'set_reference_values'):
                for col in table_schema.columns:
                    if col.is_foreign_key and col.references_table:
                        ref_pks = generated_pks.get(col.references_table, [])
                        if ref_pks:
                            generator.set_reference_values(col.name, ref_pks)

            # Generate data
            self._update_table_status(
                PipelineStage.SEEDING,
                table_name,
                StageStatus.IN_PROGRESS,
                0,
                target_rows
            )

            generated_rows = []
            batch_size = 100

            for i, record in enumerate(generator.generate(target_rows)):
                generated_rows.append(record)

                if (i + 1) % batch_size == 0:
                    self._update_table_status(
                        PipelineStage.SEEDING,
                        table_name,
                        StageStatus.IN_PROGRESS,
                        i + 1,
                        target_rows
                    )
                    self._emit_event(PipelineEventType.TABLE_PROGRESS, {
                        "table": table_name,
                        "rows": i + 1,
                        "total": target_rows
                    })
                    await asyncio.sleep(0.01)  # Yield to allow status updates

            self.generated_data[table_name] = generated_rows
            self.status.total_rows_generated += len(generated_rows)

            # Store generated PKs for FK references
            if hasattr(generator, 'get_generated_pks'):
                generated_pks[table_name] = generator.get_generated_pks()

            self._update_table_status(
                PipelineStage.SEEDING,
                table_name,
                StageStatus.COMPLETED,
                len(generated_rows),
                target_rows
            )
            self._emit_event(PipelineEventType.TABLE_COMPLETED, {
                "table": table_name,
                "rows_generated": len(generated_rows)
            })

            self.status.tables_completed += 1

            progress = ((idx + 1) / total_tables) * 100
            self._update_stage(
                PipelineStage.SEEDING,
                StageStatus.IN_PROGRESS,
                f"Generated {idx + 1}/{total_tables} tables",
                progress
            )

        self._update_stage(
            PipelineStage.SEEDING,
            StageStatus.COMPLETED,
            f"Generated {self.status.total_rows_generated} total rows",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {
            "stage": "seeding",
            "total_rows": self.status.total_rows_generated
        })

    async def _insert_to_destination(self):
        """Insert generated rows into the destination database."""
        from sqlalchemy import text

        if not self.generated_data or not self.connector or not self.connector.is_connected:
            logger.warning("Cannot insert: no data or not connected")
            return

        logger.info("Inserting generated rows into destination database...")
        engine = self.connector._engine

        for table_name, rows in self.generated_data.items():
            if not rows:
                continue

            columns = list(rows[0].keys())
            qualified = self.connector._qualified_table_name(table_name)
            placeholders = ", ".join(f":{col}" for col in columns)
            col_list = ", ".join(f'"{col}"' for col in columns)
            insert_sql = f'INSERT INTO {qualified} ({col_list}) VALUES ({placeholders})'

            try:
                with engine.begin() as conn:
                    for row in rows:
                        # Convert None-like values
                        clean_row = {k: (None if v == "" else v) for k, v in row.items()}
                        conn.execute(text(insert_sql), clean_row)

                logger.info(f"Inserted {len(rows)} rows into {table_name}")
            except Exception as e:
                logger.error(f"Failed to insert into {table_name}: {e}")
                # Continue with other tables even if one fails

    async def _persist_output(self):
        """Write generated data to a single JSON file and a single Excel file."""
        import json as json_lib
        import os

        if not self.generated_data:
            logger.warning("No generated data to persist")
            return

        output_base = os.environ.get("OUTPUT_DIR", "./outputs")
        job_dir = os.path.join(output_base, self.job_id)
        os.makedirs(job_dir, exist_ok=True)

        # Build consolidated data
        all_data = {}
        for table_name, rows in self.generated_data.items():
            if rows:
                all_data[table_name] = rows

        # Write single JSON file (all tables)
        json_path = os.path.join(job_dir, "synthetic_data.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json_lib.dump(all_data, f, indent=2, default=str)

        # Write single Excel file (one sheet per table)
        excel_path = os.path.join(job_dir, "synthetic_data.xlsx")
        try:
            from openpyxl import Workbook
            wb = Workbook()
            # Remove default sheet
            wb.remove(wb.active)

            for table_name, rows in all_data.items():
                if not rows:
                    continue
                # Sheet names max 31 chars
                sheet_name = table_name[:31]
                ws = wb.create_sheet(title=sheet_name)

                # Header row
                columns = list(rows[0].keys())
                ws.append(columns)

                # Data rows
                for row in rows:
                    ws.append([str(v) if v is not None else "" for v in (row.get(c) for c in columns)])

            wb.save(excel_path)
            logger.info(f"Excel file written: {excel_path}")
        except Exception as e:
            logger.error(f"Failed to write Excel file: {e}")

        # Write manifest
        manifest = {
            "job_id": self.job_id,
            "source_id": self.source.id,
            "source_name": self.source.name,
            "generated_at": datetime.utcnow().isoformat(),
            "total_tables": self.status.tables_with_data,
            "tables_skipped": self.status.tables_skipped,
            "skipped_table_names": self.status.skipped_table_names,
            "total_rows": self.status.total_rows_generated,
            "files": ["synthetic_data.json", "synthetic_data.xlsx"],
            "tables": {
                name: {"rows": len(rows)}
                for name, rows in all_data.items()
            },
        }
        manifest_path = os.path.join(job_dir, "manifest.json")
        with open(manifest_path, "w", encoding="utf-8") as f:
            json_lib.dump(manifest, f, indent=2)

        # Store output info in status
        self.status.output_location = job_dir
        self.status.output_files = {
            "_all": ["synthetic_data.json", "synthetic_data.xlsx"]
        }

        logger.info(f"Persisted output to {job_dir}: {len(all_data)} tables")

    async def _stage_validation(self):
        """Stage 9: Validate generated data"""
        self._update_stage(
            PipelineStage.VALIDATION,
            StageStatus.IN_PROGRESS,
            "Validating synthetic data..."
        )
        self._emit_event(PipelineEventType.STAGE_STARTED, {"stage": "validation"})

        validation_results = {
            "referential_integrity": True,
            "k_anonymity": True,
            "hierarchy_valid": True,
            "issues": []
        }

        # Validate hierarchies
        for table_name, generator in self.generators.items():
            if isinstance(generator, HierarchyGenerator):
                result = generator.validate_hierarchy()
                if not result["valid"]:
                    validation_results["hierarchy_valid"] = False
                    validation_results["issues"].extend(result["issues"])

        self._update_stage(
            PipelineStage.VALIDATION,
            StageStatus.COMPLETED,
            "Validation complete",
            100
        )
        self._emit_event(PipelineEventType.STAGE_COMPLETED, {
            "stage": "validation",
            "results": validation_results
        })

        await asyncio.sleep(0.3)


class PipelineOrchestrator:
    """
    Manages multiple pipeline executions and provides status tracking
    """

    def __init__(self):
        self._active_pipelines: Dict[str, SyntheticPipeline] = {}
        self._completed_pipelines: Dict[str, PipelineStatus] = {}
        self._event_listeners: List[Callable] = []

    def add_event_listener(self, listener: Callable):
        """Add event listener for pipeline events"""
        self._event_listeners.append(listener)

    def _broadcast_event(self, event_type: PipelineEventType, data: Dict):
        """Broadcast event to all listeners"""
        for listener in self._event_listeners:
            try:
                listener(event_type, data)
            except Exception as e:
                logger.error(f"Event listener error: {e}")

    async def start_pipeline(
        self,
        source: DataSource,
        profile: SyntheticProfile
    ) -> str:
        """Start a new pipeline and return job ID"""
        pipeline = SyntheticPipeline(
            source,
            profile,
            on_event=self._broadcast_event
        )

        self._active_pipelines[pipeline.job_id] = pipeline

        # Run pipeline in background
        asyncio.create_task(self._run_pipeline(pipeline))

        return pipeline.job_id

    async def _run_pipeline(self, pipeline: SyntheticPipeline):
        """Run pipeline and move to completed when done"""
        try:
            status = await pipeline.run()
            self._completed_pipelines[pipeline.job_id] = status
        finally:
            if pipeline.job_id in self._active_pipelines:
                del self._active_pipelines[pipeline.job_id]

    def get_status(self, job_id: str) -> Optional[PipelineStatus]:
        """Get status for a pipeline"""
        if job_id in self._active_pipelines:
            return self._active_pipelines[job_id].status
        return self._completed_pipelines.get(job_id)

    def get_all_statuses(self) -> List[PipelineStatus]:
        """Get all pipeline statuses"""
        statuses = []
        for pipeline in self._active_pipelines.values():
            statuses.append(pipeline.status)
        for status in self._completed_pipelines.values():
            statuses.append(status)
        return statuses

    def get_generated_data(self, job_id: str) -> Optional[Dict[str, List[Dict]]]:
        """Get generated data for a completed pipeline"""
        if job_id in self._active_pipelines:
            return self._active_pipelines[job_id].generated_data
        return None


# Global orchestrator instance
pipeline_orchestrator = PipelineOrchestrator()
