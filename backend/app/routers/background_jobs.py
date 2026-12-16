"""
Module 4.37: Centralized Background Job, Scheduling, Queue Management & Reliable Processing Router

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & High Availability Asynchronous Execution
Phase 52 / Module 4.37: Background Jobs, Scheduling, Queues & Reliable Processing
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Request, status
from fastapi.responses import JSONResponse

from backend.app.models.background_jobs_dto import (
    JobSubmitRequest, JobResponse, ScheduleCreateRequest, ScheduleUpdateRequest,
    ScheduleResponse, QueueStatusDTO, QueueControlRequest, WorkerRegisterRequest,
    WorkerHeartbeatRequest, WorkerResponse, DeadLetterResponse, DeadLetterResolutionRequest,
    JobDashboardSummary
)
from backend.app.services.background_job_service import BackgroundJobService
from backend.app.routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/jobs", tags=["Background Jobs & Scheduling Engine"])


# -----------------------------------------------------------------------------
# 1. Job Management & Ingestion
# -----------------------------------------------------------------------------
@router.post("/submit", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def submit_job(
    request: JobSubmitRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Submit a background job to a priority queue with idempotency and retry policy."""
    try:
        user_id = current_user.get("id") or current_user.get("user_id")
        job = BackgroundJobService.submit_job(
            job_type=request.job_type,
            job_name=request.job_name,
            queue_name=request.queue_name,
            payload=request.payload,
            priority=request.priority,
            scheduled_at=request.scheduled_at,
            idempotency_key=request.idempotency_key,
            correlation_id=request.correlation_id,
            max_retries=request.max_retries,
            retry_delay_sec=request.retry_delay_sec,
            backoff_factor=request.backoff_factor,
            prerequisite_job_ids=request.prerequisite_job_ids,
            created_by_user_id=user_id
        )
        return {"success": True, "message": "Job submitted successfully", "data": job}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to submit job: {e}")


@router.get("/list", response_model=Dict[str, Any])
def list_jobs(
    queue_name: Optional[str] = Query(None, description="Filter by queue name"),
    job_status: Optional[str] = Query(None, alias="status", description="Filter by status"),
    job_type: Optional[str] = Query(None, description="Filter by job type"),
    correlation_id: Optional[str] = Query(None, description="Filter by correlation ID"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List background jobs with filtering and pagination."""
    jobs = BackgroundJobService.list_jobs(
        queue_name=queue_name,
        status=job_status,
        job_type=job_type,
        correlation_id=correlation_id,
        limit=limit,
        offset=offset
    )
    return {"success": True, "count": len(jobs), "data": jobs}


@router.get("/types", response_model=Dict[str, Any])
def get_job_types(current_user: Dict[str, Any] = Depends(get_current_user)):
    """List all registered, executable background job handler types."""
    types = BackgroundJobService.get_registered_types()
    return {"success": True, "count": len(types), "data": types}


@router.get("/{job_id}", response_model=Dict[str, Any])
def get_job(job_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Retrieve detailed execution status and diagnostics for a specific job."""
    job = BackgroundJobService.get_job(job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job '{job_id}' not found")
    return {"success": True, "data": job}


@router.post("/{job_id}/execute", response_model=Dict[str, Any])
def execute_job(job_id: str, current_user: Dict[str, Any] = Depends(get_current_user)):
    """Trigger manual immediate execution of a job."""
    try:
        user_name = current_user.get("username", "admin_user")
        job = BackgroundJobService.execute_job(job_id, worker_id=f"manual_{user_name}")
        return {"success": True, "message": "Job executed successfully", "data": job}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Execution error: {e}")


@router.post("/{job_id}/cancel", response_model=Dict[str, Any])
def cancel_job(
    job_id: str,
    reason: str = Query("Cancelled by administrative request", description="Reason for cancellation"),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Cancel a pending, scheduled, or queued job."""
    try:
        job = BackgroundJobService.cancel_job(job_id, reason=reason)
        return {"success": True, "message": "Job cancelled successfully", "data": job}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to cancel job: {e}")


# -----------------------------------------------------------------------------
# 2. Worker Queue Management & Claiming
# -----------------------------------------------------------------------------
@router.post("/claim", response_model=Dict[str, Any])
def claim_job(
    worker_id: str = Query(..., description="Unique worker node identifier"),
    queue_name: Optional[str] = Query(None, description="Optional target queue name"),
    lease_duration_sec: int = Query(60, ge=10, le=600),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Atomically claims the highest priority ready job for a registered worker."""
    claimed = BackgroundJobService.claim_next_job(
        worker_id=worker_id,
        queue_name=queue_name,
        lease_duration_sec=lease_duration_sec
    )
    if not claimed:
        return {"success": True, "claimed": False, "message": "No jobs ready for claiming", "data": None}
    return {"success": True, "claimed": True, "data": claimed}


@router.get("/workers", response_model=Dict[str, Any])
def list_workers(current_user: Dict[str, Any] = Depends(get_current_user)):
    """List registered background worker nodes and their heartbeat states."""
    workers = BackgroundJobService.list_workers()
    return {"success": True, "count": len(workers), "data": workers}


@router.post("/workers/register", response_model=Dict[str, Any])
def register_worker(
    request: WorkerRegisterRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Register or refresh a worker node registration."""
    worker = BackgroundJobService.register_worker(
        worker_id=request.worker_id,
        hostname=request.hostname,
        process_pid=request.process_pid,
        concurrency_limit=request.concurrency_limit
    )
    return {"success": True, "message": "Worker registered successfully", "data": worker}


@router.post("/workers/heartbeat", response_model=Dict[str, Any])
def heartbeat_worker(
    request: WorkerHeartbeatRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update heartbeat timestamp and current task for a worker."""
    try:
        worker = BackgroundJobService.heartbeat_worker(
            worker_id=request.worker_id,
            status=request.status,
            current_job_id=request.current_job_id
        )
        return {"success": True, "data": worker}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


@router.post("/reclaim-stuck", response_model=Dict[str, Any])
def reclaim_stuck_jobs(
    lease_timeout_sec: int = Query(90, ge=30, le=3600),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Execute the stuck job sweeper to reclaim orphaned jobs from crashed workers."""
    reclaimed = BackgroundJobService.reclaim_stuck_jobs(lease_timeout_sec=lease_timeout_sec)
    return {"success": True, "reclaimed_count": len(reclaimed), "reclaimed_job_ids": reclaimed}


# -----------------------------------------------------------------------------
# 3. Schedule Management
# -----------------------------------------------------------------------------
@router.get("/schedules", response_model=Dict[str, Any])
def list_schedules(current_user: Dict[str, Any] = Depends(get_current_user)):
    """List recurring and one-time background job schedule configurations."""
    schedules = BackgroundJobService.list_schedules()
    return {"success": True, "count": len(schedules), "data": schedules}


@router.post("/schedules", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
def create_schedule(
    request: ScheduleCreateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Create a new recurring background job schedule."""
    try:
        user_id = current_user.get("id") or current_user.get("user_id")
        schedule = BackgroundJobService.create_schedule(
            schedule_code=request.schedule_code,
            schedule_name=request.schedule_name,
            job_type=request.job_type,
            queue_name=request.queue_name,
            frequency_type=request.frequency_type,
            cron_expression=request.cron_expression,
            interval_seconds=request.interval_seconds,
            execution_time=request.execution_time,
            timezone_str=request.timezone,
            payload_template=request.payload_template,
            is_active=request.is_active,
            created_by_user_id=user_id
        )
        return {"success": True, "message": "Schedule created successfully", "data": schedule}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to create schedule: {e}")


@router.put("/schedules/{schedule_code}", response_model=Dict[str, Any])
def update_schedule(
    schedule_code: str,
    request: ScheduleUpdateRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """Update an existing schedule configuration (toggle active, interval, etc.)."""
    try:
        updates = request.model_dump(exclude_unset=True)
        schedule = BackgroundJobService.update_schedule(schedule_code, updates)
        return {"success": True, "message": "Schedule updated successfully", "data": schedule}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to update schedule: {e}")


@router.post("/schedules/evaluate", response_model=Dict[str, Any])
def evaluate_schedules(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Evaluate due schedules and spawn background jobs."""
    jobs = BackgroundJobService.evaluate_schedules()
    return {"success": True, "spawned_count": len(jobs), "data": jobs}


# -----------------------------------------------------------------------------
# 4. Dead-Letter Queue (DLQ) Management
# -----------------------------------------------------------------------------
@router.get("/dead-letters", response_model=Dict[str, Any])
def list_dead_letters(
    resolution_status: Optional[str] = Query(None, description="Filter by resolution status"),
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """List dead-lettered jobs awaiting administrative review or resolution."""
    dlqs = BackgroundJobService.list_dead_letters(status=resolution_status, limit=limit)
    return {"success": True, "count": len(dlqs), "data": dlqs}


@router.post("/dead-letters/{dlq_id}/resolve", response_model=Dict[str, Any])
def resolve_dead_letter(
    dlq_id: int,
    request: DeadLetterResolutionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Safely reprocess or discard a dead-lettered job.
    Requires explicit confirmation flag.
    """
    if not request.confirmation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation required for dead-letter resolution action"
        )

    user_id = current_user.get("id") or current_user.get("user_id")

    try:
        if request.resolution_action == "REPROCESS":
            job = BackgroundJobService.reprocess_dead_letter(dlq_id, user_id=user_id, notes=request.notes)
            return {"success": True, "message": "Job reprocessed and queued", "data": job}
        elif request.resolution_action == "DISCARD":
            res = BackgroundJobService.discard_dead_letter(dlq_id, user_id=user_id, notes=request.notes)
            return {"success": True, "message": "Dead letter discarded", "data": res}
        else:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid resolution action")
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))


# -----------------------------------------------------------------------------
# 5. Monitoring Dashboard & Telemetry
# -----------------------------------------------------------------------------
@router.get("/dashboard", response_model=Dict[str, Any])
def get_dashboard(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Retrieve comprehensive background job telemetry and queue health metrics."""
    summary = BackgroundJobService.get_dashboard_summary()
    return {"success": True, "data": summary}
