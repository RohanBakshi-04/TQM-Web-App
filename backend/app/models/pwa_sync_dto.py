"""
Data Transfer Objects for Module 4.38: PWA Enhancement, Offline Operations & Synchronization
Pydantic v2 compliant.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class SyncOperationItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    operation_id: str = Field(..., pattern=r"^op_[a-zA-Z0-9_\-]+$", description="Client-generated unique operation UUID")
    operation_type: str = Field(..., pattern=r"^(ATTENDANCE_RECORD|MAINTENANCE_WORK_NOTE|MAINTENANCE_INSPECTION_CHECKLIST|STUDENT_OUTPASS_DRAFT|COMPLAINT_DRAFT|SECURITY_INCIDENT_DRAFT)$")
    entity_type: Optional[str] = Field(default=None, max_length=64)
    entity_id: Optional[str] = Field(default=None, max_length=64)
    payload: Dict[str, Any] = Field(default_factory=dict)
    idempotency_key: Optional[str] = Field(default=None, max_length=128)
    client_timestamp: datetime = Field(..., description="Local timestamp when action was recorded offline")


class SyncBatchRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    batch_id: str = Field(..., pattern=r"^batch_[a-zA-Z0-9_\-]+$")
    device_fingerprint: Optional[str] = Field(default=None, max_length=128)
    client_sync_started_at: Optional[datetime] = None
    operations: List[SyncOperationItem] = Field(default_factory=list, min_length=1, max_length=100)


class SyncOperationResult(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    operation_id: str
    status: str = Field(..., pattern=r"^(APPLIED|CONFLICT|REJECTED|IGNORED)$")
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    server_state: Optional[Dict[str, Any]] = None
    conflict_reason: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class SyncBatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    batch_id: str
    total_operations: int
    applied_count: int
    conflict_count: int
    rejected_count: int
    results: List[SyncOperationResult]


class ConflictResolutionRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    resolution_action: str = Field(..., pattern=r"^(ACCEPT_SERVER|FORCE_CLIENT|MERGE|DISCARD)$")
    merged_payload: Optional[Dict[str, Any]] = None
    resolution_notes: Optional[str] = Field(default=None, max_length=500)
    confirmation: bool = Field(..., description="Explicit confirmation required to resolve offline conflicts")


class ClientRegisterRequest(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    client_id: str = Field(..., min_length=4, max_length=128)
    device_fingerprint: str = Field(..., min_length=4, max_length=128)
    user_agent: Optional[str] = Field(default=None, max_length=256)
    app_version: str = Field(default="2.4.0", max_length=32)


class PWAStatusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pwa_enabled: bool = True
    app_version: str
    service_worker_scope: str = "/"
    offline_capabilities: List[str]
    unresolved_conflicts: int
    last_sync_timestamp: Optional[str] = None
