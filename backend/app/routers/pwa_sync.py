"""
Module 4.38: PWA Offline Synchronization & Offline Operations Router

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & Seamless Offline Operational Continuity
Phase 53 / Module 4.38: PWA Enhancement, Offline Operations & Synchronization
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Request, status
from fastapi.responses import JSONResponse

from backend.app.models.pwa_sync_dto import (
    SyncBatchRequest, SyncBatchResponse, ConflictResolutionRequest,
    ClientRegisterRequest, PWAStatusResponse
)
from backend.app.services.pwa_sync_service import PWASyncService
from backend.app.routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/pwa", tags=["PWA & Offline Synchronization Engine"])


@router.post("/sync", response_model=Dict[str, Any], status_code=status.HTTP_200_OK)
def sync_offline_batch(
    request: SyncBatchRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Process an offline synchronization batch containing queued client operations.
    Validates idempotency, commits approved operations, and identifies data conflicts.
    """
    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        ops_data = [op.model_dump() for op in request.operations]
        client_ts_str = request.client_sync_started_at.strftime("%Y-%m-%d %H:%M:%S") if request.client_sync_started_at else None

        result = PWASyncService.process_sync_batch(
            user_id=user_id,
            batch_id=request.batch_id,
            operations=ops_data,
            device_fingerprint=request.device_fingerprint,
            client_sync_started_at=client_ts_str
        )
        return {"success": True, "message": "Batch processed", "data": result}
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to process sync batch: {e}")


@router.get("/conflicts", response_model=Dict[str, Any])
def list_conflicts(current_user: Dict[str, Any] = Depends(get_current_user)):
    """List pending offline synchronization conflicts requiring review."""
    user_id = current_user.get("id") or current_user.get("user_id") or 1
    # Check if admin or user
    role = current_user.get("role", "")
    filter_user_id = None if role in ("super_admin", "hostel_admin", "institutional_admin") else user_id

    conflicts = PWASyncService.get_conflicts(user_id=filter_user_id)
    return {"success": True, "count": len(conflicts), "data": conflicts}


@router.post("/conflicts/{conflict_id}/resolve", response_model=Dict[str, Any])
def resolve_conflict(
    conflict_id: str,
    request: ConflictResolutionRequest,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Resolve an offline synchronization conflict:
    - ACCEPT_SERVER: Discards client offline changes, keeping server state.
    - FORCE_CLIENT: Overwrites server state with client offline data.
    - MERGE: Applies a merged payload.
    - DISCARD: Rejects and cancels the conflicted operation.
    """
    if not request.confirmation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation is required to resolve synchronization conflicts."
        )

    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        res = PWASyncService.resolve_conflict(
            conflict_id=conflict_id,
            user_id=user_id,
            resolution_action=request.resolution_action,
            notes=request.resolution_notes,
            merged_payload=request.merged_payload
        )
        return {"success": True, "message": f"Conflict resolved as {request.resolution_action}", "data": res}
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to resolve conflict: {e}")


@router.get("/references", response_model=Dict[str, Any])
def get_offline_references(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Retrieve pre-packaged reference data bundle (rooms, emergency contacts, protocols) for IndexedDB caching."""
    user_id = current_user.get("id") or current_user.get("user_id") or 1
    bundle = PWASyncService.get_offline_references(user_id=user_id)
    return {"success": True, "data": bundle}


@router.get("/status", response_model=Dict[str, Any])
def get_pwa_status(current_user: Dict[str, Any] = Depends(get_current_user)):
    """Retrieve PWA configuration, capability flags, and synchronization health telemetry."""
    user_id = current_user.get("id") or current_user.get("user_id") or 1
    pwa_status = PWASyncService.get_pwa_status(user_id=user_id)
    return {"success": True, "data": pwa_status}
