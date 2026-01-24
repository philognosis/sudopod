"""
API Routes for Synthetix Foundry
"""

import logging
import os
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from ..models.schemas import (
    DataSourceCreate,
    TrainAndSeedRequest,
    HealthResponse,
)
from ..core.config import settings
from ..services.data_source_service import data_source_service
from ..services.generation_service import generation_service
from ..services.pipeline import pipeline_orchestrator, PipelineEventType

logger = logging.getLogger(__name__)

router = APIRouter()


# ============== Health & Info ==============

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    result = {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "demo_mode": settings.demo_mode,
    }

    if not settings.demo_mode:
        try:
            from ..core.database import check_db_connection
            result["database"] = "connected" if check_db_connection() else "disconnected"
        except Exception:
            result["database"] = "error"

        try:
            from ..core.redis import check_redis_connection
            result["redis"] = "connected" if check_redis_connection() else "disconnected"
        except Exception:
            result["redis"] = "error"

    return result


@router.get("/info")
async def get_info():
    """Get system information"""
    return {
        "name": "Synthetix Foundry",
        "version": "1.0.0",
        "demo_mode": settings.demo_mode,
        "description": "Sovereign Data Engineering for Synthetic Data Generation",
        "features": [
            "Multi-source connectors (PostgreSQL, MySQL, SQLite, Files)",
            "Automatic schema discovery",
            "PII detection and protection",
            "Differential privacy",
            "Hierarchical data support",
            "Stylometric text protection",
            "Multi-view generation (Dev, Analytics)",
        ],
    }


# ============== Data Sources ==============

@router.post("/sources")
async def create_data_source(data: DataSourceCreate):
    """Create a new data source"""
    if settings.demo_mode:
        raise HTTPException(status_code=400, detail="Cannot create sources in demo mode")

    try:
        source = data_source_service.create(data)
        return source
    except Exception as e:
        logger.error(f"Failed to create data source: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/sources")
async def list_data_sources():
    """List all data sources"""
    if settings.demo_mode:
        return _get_demo_sources()

    try:
        return data_source_service.get_all()
    except Exception as e:
        logger.error(f"Failed to list sources: {e}")
        return []


@router.get("/sources/{source_id}")
async def get_data_source(source_id: str):
    """Get a specific data source"""
    if settings.demo_mode:
        sources = _get_demo_sources()
        source = next((s for s in sources if s["id"] == source_id), None)
        if not source:
            raise HTTPException(status_code=404, detail="Data source not found")
        return source

    source = data_source_service.get(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    return source


@router.delete("/sources/{source_id}")
async def delete_data_source(source_id: str):
    """Delete a data source"""
    if settings.demo_mode:
        raise HTTPException(status_code=400, detail="Cannot delete in demo mode")

    if data_source_service.delete(source_id):
        return {"message": "Data source deleted"}
    raise HTTPException(status_code=404, detail="Data source not found")


@router.post("/sources/{source_id}/test")
async def test_connection(source_id: str):
    """Test connection to a data source"""
    if settings.demo_mode:
        return {"success": True, "message": "Demo mode - connection simulated", "tables": ["employees", "departments"]}

    result = data_source_service.test_connection(source_id)
    return result


@router.get("/sources/{source_id}/tables")
async def get_tables(source_id: str):
    """Get tables for a data source"""
    if settings.demo_mode:
        return {"tables": ["employees", "departments", "salaries", "performance_reviews"]}

    tables = data_source_service.get_tables(source_id)
    return {"tables": tables}


@router.get("/sources/{source_id}/preview/{table_name}")
async def preview_table(source_id: str, table_name: str, limit: int = 10):
    """Preview data from a table"""
    if settings.demo_mode:
        return {"table": table_name, "columns": ["id", "name"], "data": [], "total_rows": 0}

    result = data_source_service.preview_data(source_id, table_name, limit)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ============== Generation ==============

@router.post("/generate/train-and-seed")
async def train_and_seed(request: TrainAndSeedRequest, background_tasks: BackgroundTasks):
    """
    Main entry point: Train on data source and generate synthetic data.
    This is the "magic button" that does everything!
    """
    if settings.demo_mode:
        return {
            "job_id": "demo-job-1",
            "status": "running",
            "message": "Demo mode - pipeline simulated",
        }

    try:
        job = await generation_service.train_and_seed(request)
        return {
            "job_id": job.id,
            "status": job.status.value if hasattr(job.status, 'value') else str(job.status),
            "message": "Pipeline started. Use /jobs/{job_id}/status for updates.",
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Train and seed failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== Jobs ==============

@router.get("/jobs")
async def list_jobs():
    """List all generation jobs"""
    if settings.demo_mode:
        return []

    return generation_service.get_all_jobs()


@router.get("/jobs/{job_id}")
async def get_job(job_id: str):
    """Get a specific job"""
    if settings.demo_mode:
        raise HTTPException(status_code=404, detail="No jobs in demo mode")

    job = generation_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/jobs/{job_id}/status")
async def get_job_status(job_id: str):
    """Get detailed pipeline status for a job"""
    if settings.demo_mode:
        raise HTTPException(status_code=404, detail="No jobs in demo mode")

    status = generation_service.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    return status


@router.get("/jobs/{job_id}/data")
async def get_generated_data(
    job_id: str,
    table: Optional[str] = None,
    limit: int = 100,
):
    """Get generated synthetic data"""
    result = generation_service.get_generated_data(job_id, table, limit)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    """Cancel a running job"""
    if generation_service.cancel_job(job_id):
        return {"message": "Job cancelled"}
    raise HTTPException(status_code=400, detail="Cannot cancel job")


@router.get("/jobs/{job_id}/download/{filename}")
async def download_file(job_id: str, filename: str):
    """Download a generated file (CSV or JSON)"""
    output_dir = os.environ.get("OUTPUT_DIR", "./outputs")
    file_path = os.path.join(output_dir, job_id, filename)

    # Security: prevent directory traversal
    real_path = os.path.realpath(file_path)
    real_output = os.path.realpath(output_dir)
    if not real_path.startswith(real_output):
        raise HTTPException(status_code=403, detail="Access denied")

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")

    if filename.endswith(".csv"):
        media_type = "text/csv"
    elif filename.endswith(".xlsx"):
        media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    else:
        media_type = "application/json"
    return FileResponse(
        file_path,
        media_type=media_type,
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@router.get("/sources/{source_id}/jobs")
async def get_source_jobs(source_id: str):
    """Get all generation jobs for a data source"""
    if settings.demo_mode:
        return []

    return generation_service.get_jobs_for_source(source_id)


# ============== WebSocket for Real-time Updates ==============

class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass


manager = ConnectionManager()


# Register event listener for pipeline events
def on_pipeline_event(event_type: PipelineEventType, data: dict):
    """Handle pipeline events and broadcast to WebSocket clients"""
    import asyncio

    message = {
        "event": event_type.value,
        "data": data,
        "timestamp": datetime.utcnow().isoformat(),
    }

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(manager.broadcast(message))
    except Exception:
        pass


pipeline_orchestrator.add_event_listener(on_pipeline_event)


@router.websocket("/ws/status")
async def websocket_status(websocket: WebSocket):
    """WebSocket endpoint for real-time pipeline status updates"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()

            if data == "ping":
                await websocket.send_json({"type": "pong"})
            elif data.startswith("subscribe:"):
                job_id = data.split(":")[1]
                status = generation_service.get_job_status(job_id)
                if status:
                    await websocket.send_json({
                        "event": "status_update",
                        "data": status.model_dump() if hasattr(status, "model_dump") else status,
                    })

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============== Demo Data ==============

def _get_demo_sources() -> List[dict]:
    """Return demo data sources for demo mode."""
    return [
        {
            "id": "demo-1",
            "name": "HR Database",
            "type": "postgresql",
            "status": "connected",
            "connection": {"host": "demo-host", "port": 5432, "database": "hr_db"},
            "tables": ["employees", "departments", "salaries"],
            "created_at": "2024-01-15T00:00:00",
        },
        {
            "id": "demo-2",
            "name": "Analytics DB",
            "type": "mysql",
            "status": "connected",
            "connection": {"host": "demo-host", "port": 3306, "database": "analytics"},
            "tables": ["events", "users"],
            "created_at": "2024-01-10T00:00:00",
        },
    ]
