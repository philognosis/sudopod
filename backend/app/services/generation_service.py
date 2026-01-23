"""
Generation Service - Manages synthetic data generation jobs
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid
import json
import os

from ..models.schemas import (
    DataSource,
    DataSourceType,
    ConnectionConfig,
    SyntheticProfile,
    PrivacyProfile,
    GenerationConfig,
    GenerationJob,
    JobStatus,
    PipelineStatus,
    TrainAndSeedRequest
)
from .pipeline import pipeline_orchestrator, PipelineEventType
from .data_source_service import data_source_service

logger = logging.getLogger(__name__)


class GenerationService:
    """
    Service for managing synthetic data generation.
    Provides high-level API for the UI.
    """

    def __init__(self):
        # Job tracking
        self._jobs: Dict[str, GenerationJob] = {}

        # Output storage path
        self._output_dir = os.environ.get("OUTPUT_DIR", "./outputs")
        os.makedirs(self._output_dir, exist_ok=True)

    async def train_and_seed(self, request: TrainAndSeedRequest) -> GenerationJob:
        """
        Main entry point for "Train and Seed" magic button.
        Orchestrates the complete synthetic data generation process.
        """
        logger.info(f"Starting Train and Seed for source: {request.source_id}")

        # Get data source with full connection info (includes password)
        source_dict = data_source_service.get_connection_info(request.source_id)
        if not source_dict:
            raise ValueError(f"Data source not found: {request.source_id}")

        source_name = source_dict.get("name", "Unknown")
        conn_info = source_dict.get("connection", {})

        # Build a DataSource pydantic model for the pipeline
        source = DataSource(
            id=source_dict["id"],
            name=source_name,
            type=DataSourceType(source_dict["type"]),
            connection=ConnectionConfig(
                host=conn_info.get("host"),
                port=conn_info.get("port"),
                database=conn_info.get("database"),
                username=conn_info.get("username"),
                password=conn_info.get("password"),
                connection_string=conn_info.get("connection_string"),
                ssl_enabled=conn_info.get("ssl_enabled", False),
            ),
            tables=source_dict.get("tables", []),
        )

        # Create or use provided profile
        if request.profile:
            profile = request.profile
        else:
            profile = SyntheticProfile(
                name=f"Generated Profile for {source_name}",
                description="Auto-generated profile",
                privacy=PrivacyProfile(
                    epsilon=1.0,
                    delta=1e-5,
                    k_anonymity=5,
                    l_diversity=3,
                    salary_view="banded" if request.view_type == "dev_test" else "dp_protected",
                    feedback_personas=True
                ),
                generation=GenerationConfig(
                    row_multiplier=request.row_multiplier,
                    preserve_relationships=True,
                    preserve_hierarchies=True,
                    generate_edge_cases=True
                ),
                target_tables=request.tables or source_dict.get("tables", []),
                view_type=request.view_type
            )

        # Create job record
        job = GenerationJob(
            id=str(uuid.uuid4()),
            source_id=source.id,
            profile_id=profile.id,
            status=JobStatus.QUEUED,
            created_at=datetime.utcnow(),
            created_by="user"
        )
        self._jobs[job.id] = job

        # Start pipeline
        try:
            pipeline_job_id = await pipeline_orchestrator.start_pipeline(source, profile)

            job.status = JobStatus.RUNNING
            job.started_at = datetime.utcnow()
            job.pipeline_status = pipeline_orchestrator.get_status(pipeline_job_id)

            logger.info(f"Pipeline started with job ID: {pipeline_job_id}")

        except Exception as e:
            job.status = JobStatus.FAILED
            job.error_message = str(e)
            logger.error(f"Failed to start pipeline: {str(e)}")

        return job

    def get_job(self, job_id: str) -> Optional[GenerationJob]:
        """Get job by ID"""
        job = self._jobs.get(job_id)
        if job and job.pipeline_status:
            # Update status from pipeline
            pipeline_status = pipeline_orchestrator.get_status(job.pipeline_status.job_id)
            if pipeline_status:
                job.pipeline_status = pipeline_status

                # Update job status based on pipeline
                if pipeline_status.sudo_won:
                    job.status = JobStatus.COMPLETED
                    job.completed_at = pipeline_status.completed_at
                elif pipeline_status.overall_status.value == "failed":
                    job.status = JobStatus.FAILED
                    job.error_message = pipeline_status.error_message

        return job

    def get_all_jobs(self) -> List[GenerationJob]:
        """Get all jobs"""
        return list(self._jobs.values())

    def get_job_status(self, job_id: str) -> Optional[PipelineStatus]:
        """Get detailed pipeline status for a job"""
        job = self._jobs.get(job_id)
        if job and job.pipeline_status:
            return pipeline_orchestrator.get_status(job.pipeline_status.job_id)
        return None

    def get_generated_data(
        self,
        job_id: str,
        table_name: Optional[str] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """Get generated synthetic data"""
        job = self._jobs.get(job_id)
        if not job or not job.pipeline_status:
            return {"error": "Job not found"}

        data = pipeline_orchestrator.get_generated_data(job.pipeline_status.job_id)
        if not data:
            return {"error": "No data available"}

        if table_name:
            table_data = data.get(table_name, [])
            return {
                "table": table_name,
                "data": table_data[:limit],
                "total_rows": len(table_data)
            }

        # Return summary for all tables
        summary = {}
        for name, rows in data.items():
            summary[name] = {
                "row_count": len(rows),
                "sample": rows[:5] if rows else []
            }

        return {"tables": summary}

    def export_data(
        self,
        job_id: str,
        format: str = "json",
        table_name: Optional[str] = None
    ) -> str:
        """Export generated data to file"""
        job = self._jobs.get(job_id)
        if not job or not job.pipeline_status:
            raise ValueError("Job not found")

        data = pipeline_orchestrator.get_generated_data(job.pipeline_status.job_id)
        if not data:
            raise ValueError("No data to export")

        # Create output directory for this job
        job_output_dir = os.path.join(self._output_dir, job_id)
        os.makedirs(job_output_dir, exist_ok=True)

        if table_name:
            data = {table_name: data.get(table_name, [])}

        if format == "json":
            output_path = os.path.join(job_output_dir, "synthetic_data.json")
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)

        elif format == "csv":
            import csv
            for name, rows in data.items():
                if not rows:
                    continue

                output_path = os.path.join(job_output_dir, f"{name}.csv")
                with open(output_path, 'w', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                    writer.writeheader()
                    writer.writerows(rows)

            output_path = job_output_dir

        job.output_location = output_path
        logger.info(f"Exported data to: {output_path}")

        return output_path

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job"""
        job = self._jobs.get(job_id)
        if not job:
            return False

        if job.status == JobStatus.RUNNING:
            # TODO: Implement pipeline cancellation
            job.status = JobStatus.CANCELLED
            return True

        return False

    def get_profiles(self) -> List[SyntheticProfile]:
        """Get available synthetic profiles"""
        # Return some default profiles
        return [
            SyntheticProfile(
                name="Development/Test",
                description="Safe for developers - PII replaced, salaries banded",
                privacy=PrivacyProfile(
                    salary_view="banded",
                    feedback_personas=True
                ),
                view_type="dev_test"
            ),
            SyntheticProfile(
                name="Analytics",
                description="For data analysis - DP-protected sensitive values",
                privacy=PrivacyProfile(
                    epsilon=1.0,
                    salary_view="dp_protected",
                    feedback_personas=True
                ),
                view_type="analytics"
            ),
            SyntheticProfile(
                name="ML Training",
                description="For ML model training - includes edge cases",
                privacy=PrivacyProfile(
                    salary_view="dp_protected",
                    feedback_personas=True
                ),
                generation=GenerationConfig(
                    row_multiplier=2.0,
                    generate_edge_cases=True,
                    edge_case_percentage=10.0
                ),
                view_type="analytics"
            )
        ]


# Global service instance
generation_service = GenerationService()
