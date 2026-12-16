"""
CI/CD, Deployment, Release & Rollback Router.
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & Reproducible Deployment Standards
Phase 55 / Module 4.40: CI/CD, Deployment, Release & Rollback
"""

from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Header, Request, status

from backend.app.models.deployment_dto import (
    ReleaseCreateDTO,
    DeploymentTriggerDTO,
    PreflightCheckDTO,
    RollbackRequestDTO,
    ReleaseDashboardDTO
)
from backend.app.services.deployment_service import DeploymentService
from backend.app.services.auth_dependencies import get_current_user, require_roles

router = APIRouter(prefix="/api/v1/deployments", tags=["CI/CD, Deployment & Release Management"])


# =============================================================================
# 1. RELEASE REGISTRY
# =============================================================================

@router.get("/releases", summary="List Software Releases")
def list_releases(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Retrieves all registered software versions and release digests."""
    return DeploymentService.list_releases()


@router.post("/releases", summary="Register New Software Release")
def create_release(
    payload: ReleaseCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 22]))
):
    """Registers a new release version tagged with git commit hash."""
    user_id = current_user.get("id") or 1
    return DeploymentService.create_release(payload.model_dump(), user_id=user_id)


# =============================================================================
# 2. DEPLOYMENT EXECUTION & PRE-FLIGHT
# =============================================================================

@router.get("/history", summary="List Deployment History")
def list_deployment_history(
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Retrieves deployment executions across development, staging, and production."""
    return DeploymentService.list_history(limit=limit)


@router.post("/preflight", summary="Run Pre-Flight Deployment Safety Gates")
def run_preflight_checks(
    payload: PreflightCheckDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Validates configuration, database integrity, schema migrations, and storage before deploying."""
    return DeploymentService.run_preflight_checks(
        environment=payload.environment,
        release_id=payload.release_id
    )


@router.post("/deploy", summary="Execute Controlled Deployment")
def trigger_deployment(
    payload: DeploymentTriggerDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 22]))
):
    """Executes a controlled deployment to target environment with safety checks."""
    user_id = current_user.get("id") or 1
    try:
        return DeploymentService.execute_deployment(
            release_id=payload.release_id,
            environment=payload.environment,
            user_id=user_id,
            trigger_type=payload.trigger_type,
            run_preflight=payload.run_preflight,
            run_post_health=payload.run_post_health
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# =============================================================================
# 3. CONTROLLED RELEASE ROLLBACK
# =============================================================================

@router.post("/rollback", summary="Execute Controlled Release Rollback")
def trigger_rollback(
    payload: RollbackRequestDTO,
    current_user: Dict[str, Any] = Depends(require_roles([1, 22]))
):
    """Executes emergency rollback to previous known-good release using expand-and-contract."""
    if not payload.confirmation:
        raise HTTPException(status_code=400, detail="Confirmation required to authorize release rollback.")

    user_id = current_user.get("id") or 1
    try:
        return DeploymentService.execute_rollback(
            deployment_id=payload.deployment_id,
            user_id=user_id,
            reason=payload.reason,
            strategy=payload.strategy,
            target_version=payload.target_version
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# 4. DASHBOARD & ENVIRONMENTS
# =============================================================================

@router.get("/dashboard", summary="Release Management Dashboard Telemetry")
def get_deployment_dashboard(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Returns aggregated telemetry for the release management dashboard."""
    return DeploymentService.get_dashboard_data()


@router.get("/environments", summary="List Environment Configuration States")
def get_environments(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 22, 44]))
):
    """Returns profiles and readiness for development, testing, staging, and production."""
    return DeploymentService.get_environments()
