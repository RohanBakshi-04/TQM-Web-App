"""
Pydantic DTOs for Module 4.35: Database Integrity, Concurrency & Performance Optimization
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class IdempotencyCheckDTO(BaseModel):
    idempotency_key: str = Field(..., description="Unique client or transaction idempotency token")
    request_path: str = Field(..., description="Target API route path")
    request_method: str = Field("POST", description="HTTP method")
    request_params_hash: Optional[str] = Field(None, description="SHA-256 hash of request payload")
    expiry_seconds: Optional[int] = Field(3600, description="Idempotency TTL in seconds")


class IdempotencyCompleteDTO(BaseModel):
    response_status_code: int = Field(200, description="HTTP response status code")
    response_body: str = Field(..., description="Serialized JSON response body")
    response_headers_json: Optional[str] = Field(None, description="Optional response headers")


class ConcurrencyLockAcquireDTO(BaseModel):
    lock_resource: str = Field(..., description="Target lock resource, e.g., 'ALLOCATION:BED:142'")
    lock_type: str = Field("EXCLUSIVE", description="EXCLUSIVE or SHARED")
    expiry_seconds: int = Field(30, ge=1, le=600, description="Lock expiration timeout in seconds")


class ConcurrencyLockReleaseDTO(BaseModel):
    lock_resource: str = Field(..., description="Target lock resource to release")


class WALCheckpointDTO(BaseModel):
    mode: str = Field("PASSIVE", description="PASSIVE, RESTART, TRUNCATE")


class ControlledVacuumDTO(BaseModel):
    confirm: bool = Field(False, description="Explicit confirmation to execute VACUUM")


class IntegrityAuditRequestDTO(BaseModel):
    check_type: str = Field("FULL_INTEGRITY", description="FULL_INTEGRITY, FOREIGN_KEY_CHECK, ORPHAN_CHECK")


class BenchmarkRequestDTO(BaseModel):
    iterations: int = Field(5, ge=1, le=50, description="Iterations per benchmark query")
