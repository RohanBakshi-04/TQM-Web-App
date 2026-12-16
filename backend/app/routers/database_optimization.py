"""
Module 4.35: Database Integrity, Concurrency & Performance Optimization Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Response Time Reduction (< 10ms SLA)
Phase 50 / Module 4.35: Database Integrity, Concurrency & Performance Optimization
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Request, HTTPException, status
from pydantic import BaseModel

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.models.database_optimization_dto import (
    IdempotencyCheckDTO,
    IdempotencyCompleteDTO,
    ConcurrencyLockAcquireDTO,
    ConcurrencyLockReleaseDTO,
    WALCheckpointDTO,
    ControlledVacuumDTO,
    IntegrityAuditRequestDTO,
    BenchmarkRequestDTO
)
from backend.app.services.database_optimization_service import DatabaseOptimizationService

router = APIRouter(prefix="/api/v1/database", tags=["Database Integrity, Concurrency & Optimization"])


# =============================================================================
# 1. DATABASE HEALTH & DIAGNOSTICS
# =============================================================================

@router.get("/health", response_model=Dict[str, Any])
def get_database_health(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Returns live SQLite PRAGMA configuration, file dimensions, page cache status,
    and relational quick-check health.
    """
    service = DatabaseOptimizationService()
    try:
        return service.get_database_health()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/diagnostics", response_model=Dict[str, Any])
def get_database_diagnostics(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Returns fragmentation ratio, freelist page analysis, top tables by row volume,
    and active concurrency lock inventory.
    """
    service = DatabaseOptimizationService()
    try:
        return service.get_database_diagnostics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 2. INTEGRITY AUDITING & ORPHAN DETECTION
# =============================================================================

@router.post("/integrity-audit", response_model=Dict[str, Any])
def run_integrity_audit(
    payload: Optional[IntegrityAuditRequestDTO] = None,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 12, 22, 44]))
):
    """
    Executes an in-depth relational integrity audit:
    SQLite PRAGMA integrity_check, foreign_key_check, and orphan record detection across core tables.
    """
    service = DatabaseOptimizationService()
    check_type = payload.check_type if payload else "FULL_INTEGRITY"
    try:
        return service.run_integrity_audit(
            check_type=check_type,
            user_id=current_user.get("id", 1)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 3. CONCURRENCY: ADVISORY LOCKS & IDEMPOTENCY
# =============================================================================

@router.post("/concurrency/lock", response_model=Dict[str, Any])
def acquire_concurrency_lock(
    payload: ConcurrencyLockAcquireDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Acquires an advisory resource lock to prevent conflicting concurrent operations
    (e.g., simultaneous room allocation or concurrent stock decrement).
    """
    service = DatabaseOptimizationService()
    res = service.acquire_concurrency_lock(
        lock_resource=payload.lock_resource,
        user_id=current_user.get("id", 1),
        expiry_seconds=payload.expiry_seconds
    )
    if not res["acquired"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=res["message"])
    return res


@router.post("/concurrency/unlock", response_model=Dict[str, Any])
def release_concurrency_lock(
    payload: ConcurrencyLockReleaseDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Releases an acquired advisory lock on a resource.
    """
    service = DatabaseOptimizationService()
    return service.release_concurrency_lock(lock_resource=payload.lock_resource)


@router.post("/idempotency/check", response_model=Dict[str, Any])
def check_or_set_idempotency(
    payload: IdempotencyCheckDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 5, 22, 44]))
):
    """
    Checks or registers an idempotency key to prevent duplicate request processing
    (e.g., preventing duplicate payment creation or double outpass submission).
    """
    service = DatabaseOptimizationService()
    return service.check_or_set_idempotency(
        idempotency_key=payload.idempotency_key,
        path=payload.request_path,
        method=payload.request_method,
        params_hash=payload.request_params_hash,
        user_id=current_user.get("id", 1),
        expiry_seconds=payload.expiry_seconds or 3600
    )


# =============================================================================
# 4. MAINTENANCE: CHECKPOINT & CONTROLLED VACUUM
# =============================================================================

@router.post("/checkpoint", response_model=Dict[str, Any])
def execute_wal_checkpoint(
    payload: Optional[WALCheckpointDTO] = None,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Executes a controlled SQLite WAL checkpoint (PASSIVE, RESTART, TRUNCATE).
    """
    service = DatabaseOptimizationService()
    mode = payload.mode if payload else "PASSIVE"
    try:
        return service.execute_wal_checkpoint(mode=mode, user_id=current_user.get("id", 1))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vacuum", response_model=Dict[str, Any])
def execute_controlled_vacuum(
    payload: ControlledVacuumDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Executes a controlled VACUUM to reclaim unallocated freelist space.
    Requires explicit confirmation flag.
    """
    if not payload.confirm:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Controlled VACUUM requires explicit confirm=True flag."
        )

    service = DatabaseOptimizationService()
    try:
        return service.execute_controlled_vacuum(user_id=current_user.get("id", 1))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 5. REPRODUCIBLE QUERY BENCHMARKING
# =============================================================================

@router.post("/benchmarks", response_model=Dict[str, Any])
def run_query_benchmarks(
    payload: Optional[BenchmarkRequestDTO] = None,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Executes standardized institutional query benchmarks across core operations,
    evaluating median and P95 latencies against the Q05 SLA (< 10ms).
    """
    service = DatabaseOptimizationService()
    iterations = payload.iterations if payload else 5
    try:
        return service.run_benchmarks(iterations=iterations)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
