"""
Data Transfer Objects for Module 4.37: Background Jobs, Scheduling, Queues & Reliable Processing
Pydantic v2 compliant.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class JobSubmitRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_type: str = Field(..., description="Registered job handler type", pattern=r"^[a-zA-Z0-9_\-\.]{3,64}$")
    job_name: str = Field(..., min_length=3, max_length=128, description="Human readable job title")
    queue_name: str = Field(default="default", pattern=r"^[a-zA-Z0-9_\-]{2,32}$")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Job parameters (sensitive secrets must be redacted)")
    priority: int = Field(default=5, ge=1, le=10, description="1=Lowest, 5=Normal, 10=Critical/Emergency")
    scheduled_at: Optional[datetime] = Field(default=None, description="Future scheduled start time in UTC or local with offset")
    idempotency_key: Optional[str] = Field(default=None, max_length=128, description="Unique key to prevent duplicate job creation")
    correlation_id: Optional[str] = Field(default=None, max_length=128, description="Distributed tracing / telemetry correlation ID")
    max_retries: int = Field(default=3, ge=0, le=10, description="Max retry attempts upon recoverable failure")
    retry_delay_sec: int = Field(default=30, ge=1, le=3600, description="Base retry delay in seconds")
    backoff_factor: float = Field(default=2.0, ge=1.0, le=10.0, description="Exponential backoff factor")
    prerequisite_job_ids: List[str] = Field(default_factory=list, description="List of job_ids that must complete successfully first")


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: str
    queue_name: str
    job_type: str
    job_name: str
    payload: Dict[str, Any]
    priority: int
    status: str
    attempt_count: int
    max_retries: int
    worker_id: Optional[str] = None
    lease_expires_at: Optional[str] = None
    idempotency_key: Optional[str] = None
    correlation_id: Optional[str] = None
    created_by_user_id: Optional[int] = None
    scheduled_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    duration_ms: Optional[float] = None
    result: Optional[Dict[str, Any]] = None
    error_details: Optional[Dict[str, Any]] = None
    created_at: str
    updated_at: str


class ScheduleCreateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    schedule_code: str = Field(..., pattern=r"^[A-Z0-9_\-]{4,64}$", description="Unique schedule identifier code")
    schedule_name: str = Field(..., min_length=3, max_length=128)
    job_type: str = Field(..., pattern=r"^[a-zA-Z0-9_\-\.]{3,64}$")
    queue_name: str = Field(default="default", pattern=r"^[a-zA-Z0-9_\-]{2,32}$")
    frequency_type: str = Field(
        default="INTERVAL",
        pattern=r"^(ONE_TIME|INTERVAL|DAILY|WEEKLY|MONTHLY|QUARTERLY|ANNUAL|CRON)$"
    )
    cron_expression: Optional[str] = Field(default=None, max_length=64)
    interval_seconds: Optional[int] = Field(default=None, ge=10, le=31536000)
    execution_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):([0-5]\d)$", description="HH:MM in local timezone")
    timezone: str = Field(default="Asia/Kolkata", min_length=2, max_length=64)
    payload_template: Dict[str, Any] = Field(default_factory=dict)
    is_active: bool = Field(default=True)


class ScheduleUpdateRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    schedule_name: Optional[str] = Field(default=None, min_length=3, max_length=128)
    queue_name: Optional[str] = Field(default=None, pattern=r"^[a-zA-Z0-9_\-]{2,32}$")
    frequency_type: Optional[str] = Field(default=None, pattern=r"^(ONE_TIME|INTERVAL|DAILY|WEEKLY|MONTHLY|QUARTERLY|ANNUAL|CRON)$")
    cron_expression: Optional[str] = None
    interval_seconds: Optional[int] = Field(default=None, ge=10, le=31536000)
    execution_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):([0-5]\d)$")
    timezone: Optional[str] = Field(default=None, min_length=2, max_length=64)
    payload_template: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class ScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    schedule_code: str
    schedule_name: str
    job_type: str
    queue_name: str
    frequency_type: str
    cron_expression: Optional[str] = None
    interval_seconds: Optional[int] = None
    execution_time: Optional[str] = None
    timezone: str
    payload_template: Dict[str, Any]
    is_active: bool
    last_run_at: Optional[str] = None
    next_run_at: Optional[str] = None
    last_run_job_id: Optional[str] = None
    last_run_status: Optional[str] = None
    total_runs: int
    created_at: str
    updated_at: str


class QueueStatusDTO(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    queue_name: str
    display_name: str
    description: Optional[str] = None
    priority_weight: int
    max_concurrency: int
    is_paused: bool
    rate_limit_per_minute: int
    pending_count: int = 0
    running_count: int = 0
    completed_count: int = 0
    failed_count: int = 0
    dead_letter_count: int = 0


class QueueControlRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    is_paused: Optional[bool] = None
    max_concurrency: Optional[int] = Field(default=None, ge=1, le=10)
    rate_limit_per_minute: Optional[int] = Field(default=None, ge=1, le=1000)


class WorkerRegisterRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: str = Field(..., pattern=r"^[a-zA-Z0-9_\-\.]{3,64}$")
    hostname: str = Field(..., min_length=1, max_length=128)
    process_pid: int = Field(..., ge=1)
    concurrency_limit: int = Field(default=2, ge=1, le=10)


class WorkerHeartbeatRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: str
    status: str = Field(default="ACTIVE", pattern=r"^(ACTIVE|IDLE|DRAINING|STOPPED)$")
    current_job_id: Optional[str] = None


class WorkerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: str
    hostname: str
    process_pid: int
    status: str
    current_job_id: Optional[str] = None
    concurrency_limit: int
    jobs_completed: int
    jobs_failed: int
    started_at: str
    last_heartbeat_at: str


class DeadLetterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: str
    queue_name: str
    job_type: str
    failure_reason: str
    stack_trace: Optional[str] = None
    resolution_status: str
    resolution_notes: Optional[str] = None
    resolved_by_user_id: Optional[int] = None
    resolved_at: Optional[str] = None
    created_at: str


class DeadLetterResolutionRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resolution_action: str = Field(..., pattern=r"^(REPROCESS|DISCARD)$")
    notes: Optional[str] = Field(default=None, max_length=500)
    confirmation: bool = Field(..., description="Confirmation flag required for reprocessing or discarding dead-letter records")


class JobDashboardSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_jobs: int
    pending_jobs: int
    scheduled_jobs: int
    queued_jobs: int
    running_jobs: int
    completed_jobs: int
    failed_jobs: int
    retry_pending_jobs: int
    cancelled_jobs: int
    dead_letter_jobs: int
    active_workers: int
    average_duration_ms: float
    queues: List[QueueStatusDTO]
    recent_failures: List[Dict[str, Any]]
