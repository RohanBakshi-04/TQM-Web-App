"""
DTO Models for Module 4.40: CI/CD, Deployment, Release & Rollback Management.
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q02 - Zero Downtime & Reproducible Deployment Standards
Phase 55 / Module 4.40
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class ReleaseCreateDTO(BaseModel):
    version: str = Field(..., pattern=r"^v\d+\.\d+\.\d+", description="Semantic version string, e.g. v2.5.0")
    git_commit_hash: str = Field(..., min_length=7, max_length=40)
    git_branch: str = Field(default="main")
    release_title: str = Field(..., min_length=3, max_length=150)
    release_notes: Optional[str] = None
    schema_migration_version: Optional[str] = None
    build_artifact_hash: Optional[str] = None


class DeploymentTriggerDTO(BaseModel):
    release_id: str = Field(..., description="Target release identifier, e.g. rel_v2_5_0_observability")
    environment: str = Field(default="staging", description="development, testing, staging, production")
    trigger_type: str = Field(default="MANUAL", description="MANUAL, PIPELINE, ROLLBACK_TRIGGER")
    run_preflight: bool = Field(default=True, description="Execute pre-flight dependency & database checks")
    run_post_health: bool = Field(default=True, description="Execute post-deployment health verification")


class PreflightCheckDTO(BaseModel):
    environment: str = Field(default="staging")
    release_id: Optional[str] = None


class RollbackRequestDTO(BaseModel):
    deployment_id: str = Field(..., description="Deployment ID to rollback from")
    target_version: Optional[str] = Field(None, description="Optional target version to restore to")
    reason: str = Field(..., min_length=5, max_length=500, description="Audit justification for rollback")
    strategy: str = Field(default="EXPAND_CONTRACT", description="EXPAND_CONTRACT, APPLICATION_ONLY, FULL_RESTORE")
    confirmation: bool = Field(..., description="Confirmation flag strictly required to execute release rollback")


class ReleaseDashboardDTO(BaseModel):
    current_version: str
    current_environment: str
    last_deployment: Optional[Dict[str, Any]]
    total_releases: int
    active_deployments_count: int
    rollback_available: bool
    recent_deployments: List[Dict[str, Any]]
    system_health_status: str
