"""
API Routes for Synthetix Foundry
"""

import logging
from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ..models.schemas import (
    DataSource,
    DataSourceCreate,
    TrainAndSeedRequest,
    JobResponse,
    HealthResponse,
    SyntheticProfile,
    PipelineStatus,
    GenerationJob
)
from ..services.data_source_service import data_source_service
from ..services.generation_service import generation_service
from ..services.pipeline import pipeline_orchestrator, PipelineEventType

logger = logging.getLogger(__name__)

router = APIRouter()


# ============== Health & Info ==============

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow()
    )


@router.get("/info")
async def get_info():
    """Get system information"""
    return {
        "name": "Synthetix Foundry",
        "version": "1.0.0",
        "description": "Sovereign Data Engineering for Synthetic Data Generation",
        "features": [
            "Multi-source connectors (PostgreSQL, MySQL, SQLite, Files)",
            "Automatic schema discovery",
            "PII detection and protection",
            "Differential privacy",
            "Hierarchical data support",
            "Stylometric text protection",
            "Multi-view generation (Dev, Analytics)"
        ]
    }


# ============== Data Sources ==============

@router.post("/sources", response_model=DataSource)
async def create_data_source(data: DataSourceCreate):
    """Create a new data source"""
    try:
        source = data_source_service.create(data)
        return source
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/sources", response_model=List[DataSource])
async def list_data_sources():
    """List all data sources"""
    return data_source_service.get_all()


@router.get("/sources/{source_id}", response_model=DataSource)
async def get_data_source(source_id: str):
    """Get a specific data source"""
    source = data_source_service.get(source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Data source not found")
    return source


@router.delete("/sources/{source_id}")
async def delete_data_source(source_id: str):
    """Delete a data source"""
    if data_source_service.delete(source_id):
        return {"message": "Data source deleted"}
    raise HTTPException(status_code=404, detail="Data source not found")


@router.post("/sources/{source_id}/test")
async def test_connection(source_id: str):
    """Test connection to a data source"""
    result = data_source_service.test_connection(source_id)
    return result


@router.get("/sources/{source_id}/tables")
async def get_tables(source_id: str):
    """Get tables for a data source"""
    tables = data_source_service.get_tables(source_id)
    return {"tables": tables}


@router.get("/sources/{source_id}/preview/{table_name}")
async def preview_table(source_id: str, table_name: str, limit: int = 10):
    """Preview data from a table"""
    result = data_source_service.preview_data(source_id, table_name, limit)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ============== Generation ==============

@router.post("/generate/train-and-seed", response_model=JobResponse)
async def train_and_seed(request: TrainAndSeedRequest, background_tasks: BackgroundTasks):
    """
    Main entry point: Train on data source and generate synthetic data.
    This is the "magic button" that does everything!
    """
    try:
        job = await generation_service.train_and_seed(request)

        return JobResponse(
            job_id=job.id,
            status=job.status,
            message="Pipeline started. Use /jobs/{job_id}/status for updates.",
            pipeline_status=job.pipeline_status
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Train and seed failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/profiles", response_model=List[SyntheticProfile])
async def get_profiles():
    """Get available synthetic data profiles"""
    return generation_service.get_profiles()


# ============== Jobs ==============

@router.get("/jobs", response_model=List[GenerationJob])
async def list_jobs():
    """List all generation jobs"""
    return generation_service.get_all_jobs()


@router.get("/jobs/{job_id}", response_model=GenerationJob)
async def get_job(job_id: str):
    """Get a specific job"""
    job = generation_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.get("/jobs/{job_id}/status", response_model=PipelineStatus)
async def get_job_status(job_id: str):
    """Get detailed pipeline status for a job"""
    status = generation_service.get_job_status(job_id)
    if not status:
        raise HTTPException(status_code=404, detail="Job not found")
    return status


@router.get("/jobs/{job_id}/data")
async def get_generated_data(
    job_id: str,
    table: Optional[str] = None,
    limit: int = 100
):
    """Get generated synthetic data"""
    result = generation_service.get_generated_data(job_id, table, limit)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/jobs/{job_id}/export")
async def export_data(
    job_id: str,
    format: str = "json",
    table: Optional[str] = None
):
    """Export generated data to file"""
    try:
        output_path = generation_service.export_data(job_id, format, table)
        return {"message": "Data exported", "path": output_path}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str):
    """Cancel a running job"""
    if generation_service.cancel_job(job_id):
        return {"message": "Job cancelled"}
    raise HTTPException(status_code=400, detail="Cannot cancel job")


# ============== WebSocket for Real-time Updates ==============

class ConnectionManager:
    """Manages WebSocket connections"""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass


manager = ConnectionManager()


# Register event listener for pipeline events
def on_pipeline_event(event_type: PipelineEventType, data: dict):
    """Handle pipeline events and broadcast to WebSocket clients"""
    import asyncio

    message = {
        "event": event_type.value,
        "data": data,
        "timestamp": datetime.utcnow().isoformat()
    }

    # Schedule broadcast (async)
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(manager.broadcast(message))
    except:
        pass


pipeline_orchestrator.add_event_listener(on_pipeline_event)


@router.websocket("/ws/status")
async def websocket_status(websocket: WebSocket):
    """WebSocket endpoint for real-time pipeline status updates"""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive
            data = await websocket.receive_text()

            # Handle ping/pong or status requests
            if data == "ping":
                await websocket.send_json({"type": "pong"})
            elif data.startswith("subscribe:"):
                job_id = data.split(":")[1]
                status = generation_service.get_job_status(job_id)
                if status:
                    await websocket.send_json({
                        "event": "status_update",
                        "data": status.model_dump() if hasattr(status, 'model_dump') else status.dict()
                    })

    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============== Demo Endpoints ==============

@router.post("/demo/setup")
async def setup_demo():
    """Set up demo data sources for testing"""
    data_source_service.add_demo_sources()
    return {"message": "Demo sources created", "sources": data_source_service.get_all()}
