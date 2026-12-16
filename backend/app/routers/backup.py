"""
Module 4.34: Automated Backup, Database Recovery & Disaster Recovery Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience
Phase: Phase 49 / 60 - Module 4.34
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Request, HTTPException, status
from pydantic import BaseModel

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.models.backup_dto import (
    BackupTriggerDTO,
    BackupRecordResponseDTO,
    BackupVerifyDTO,
    RestoreDrillDTO,
    BackupDestinationCreateDTO,
    BackupRetentionPolicyCreateDTO,
    BackupProtectionUpdateDTO,
    BackupAlertResolutionDTO
)
from backend.app.services.backup_service import BackupRecoveryService

router = APIRouter(prefix="/api/v1/backup", tags=["Automated Backup & Disaster Recovery"])


# =============================================================================
# 1. DISASTER RECOVERY DASHBOARD
# =============================================================================

@router.get("/dashboard", response_model=Dict[str, Any])
def get_backup_dashboard(
    target_rpo_minutes: int = Query(1440, ge=1, le=10080),
    target_rto_minutes: int = Query(30, ge=1, le=1440),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Returns executive disaster recovery & automated backup health dashboard:
    RPO compliance, RTO drill performance, storage utilization, and active alerts.
    """
    service = BackupRecoveryService()
    try:
        return service.get_dashboard(
            target_rpo_minutes=target_rpo_minutes,
            target_rto_minutes=target_rto_minutes
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 2. BACKUP OPERATIONS (Trigger, Verify, Prune)
# =============================================================================

@router.post("/trigger", status_code=status.HTTP_201_CREATED)
def trigger_backup(
    payload: BackupTriggerDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Triggers an on-demand, scheduled, or pre-migration backup using the SQLite Online Backup API.
    """
    service = BackupRecoveryService()
    try:
        result = service.trigger_backup(
            backup_type=payload.backup_type,
            trigger_type=payload.trigger_type,
            destination_id=payload.destination_id or 1,
            is_encrypted=payload.is_encrypted,
            encryption_password=payload.encryption_password,
            retention_days=payload.retention_days or 30,
            is_protected=payload.is_protected,
            protection_reason=payload.protection_reason,
            user_id=current_user.get("id", 1),
            backup_name=payload.backup_name
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/records", response_model=List[Dict[str, Any]])
def list_backups(
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Lists cataloged backup records with integrity and encryption status.
    """
    service = BackupRecoveryService()
    return service.list_backups(limit=limit)


@router.get("/records/{backup_id}", response_model=Dict[str, Any])
def get_backup_details(
    backup_id: int,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Retrieves detailed metadata for a specific backup record.
    """
    service = BackupRecoveryService()
    record = service.get_backup(backup_id)
    if not record:
        raise HTTPException(status_code=404, detail="Backup record not found.")
    return record


@router.post("/records/{backup_id}/verify", response_model=Dict[str, Any])
def verify_backup(
    backup_id: int,
    payload: Optional[BackupVerifyDTO] = None,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Executes automated checksum and SQLite PRAGMA integrity verification on a backup replica.
    """
    service = BackupRecoveryService()
    try:
        return service.verify_backup(backup_id, user_id=current_user.get("id", 1))
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/records/{backup_id}/protection", response_model=Dict[str, Any])
def update_backup_protection(
    backup_id: int,
    payload: BackupProtectionUpdateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Flags or unflags a backup as protected from automated pruning (e.g. for statutory audits / legal holds).
    """
    service = BackupRecoveryService()
    try:
        return service.update_protection(
            backup_id=backup_id,
            is_protected=payload.is_protected,
            reason=payload.protection_reason
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/prune", response_model=Dict[str, Any])
def prune_expired_backups(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Executes automated retention pruning while strictly preserving protected backups,
    respecting active legal holds, and guaranteeing immunity for the last verified recovery point.
    """
    service = BackupRecoveryService()
    try:
        return service.prune_expired_backups(user_id=current_user.get("id", 1))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 3. CONTROLLED RESTORE & DISASTER RECOVERY DRILLS
# =============================================================================

@router.post("/records/{backup_id}/restore", response_model=Dict[str, Any])
def execute_restore_or_drill(
    backup_id: int,
    payload: RestoreDrillDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Executes a controlled disaster recovery drill in an isolated sandbox, or executes
    authorized production recovery with an automated emergency pre-restore snapshot.
    """
    service = BackupRecoveryService()
    try:
        return service.execute_restore(
            backup_id=backup_id,
            restore_type=payload.restore_type,
            confirm_live_overwrite=payload.confirm_live_overwrite,
            target_sandbox_path=payload.target_sandbox_path,
            user_id=current_user.get("id", 1),
            authorized_by=payload.authorized_by
        )
    except PermissionError as pe:
        raise HTTPException(status_code=403, detail=str(pe))
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# 4. DESTINATIONS, POLICIES & ALERTS
# =============================================================================

@router.get("/destinations", response_model=List[Dict[str, Any]])
def list_backup_destinations(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Lists registered backup storage destinations (Local, External Mount, S3 Adapter).
    """
    service = BackupRecoveryService()
    return service.list_destinations()


@router.get("/retention-policies", response_model=List[Dict[str, Any]])
def list_retention_policies(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Lists configured backup retention schedules (Daily, Weekly, Monthly, Archival).
    """
    service = BackupRecoveryService()
    return service.list_retention_policies()


@router.get("/alerts", response_model=List[Dict[str, Any]])
def list_backup_alerts(
    unresolved_only: bool = Query(True),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 3, 12, 22, 44]))
):
    """
    Lists operational backup alerts (failures, verification mismatches, storage exhaustion).
    """
    service = BackupRecoveryService()
    return service.list_alerts(unresolved_only=unresolved_only)


@router.put("/alerts/{alert_id}/resolve", response_model=Dict[str, Any])
def resolve_backup_alert(
    alert_id: int,
    payload: BackupAlertResolutionDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """
    Marks a disaster recovery / backup alert as resolved with remediation notes.
    """
    service = BackupRecoveryService()
    return service.resolve_alert(
        alert_id=alert_id,
        notes=payload.resolution_notes,
        user_id=current_user.get("id", 1)
    )
