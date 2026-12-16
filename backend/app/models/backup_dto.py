"""
Pydantic DTOs for Module 4.34: Automated Backup, Database Recovery & Disaster Recovery
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class BackupTriggerDTO(BaseModel):
    backup_name: Optional[str] = Field(None, description="Human readable backup label")
    backup_type: str = Field("DATABASE_ONLY", description="DATABASE_ONLY, FULL_ARCHIVE, DOCUMENTS_ONLY, CONFIG_METADATA, SNAPSHOT")
    trigger_type: str = Field("MANUAL", description="MANUAL, SCHEDULED, PRE_MIGRATION, PRE_UPGRADE, EMERGENCY")
    destination_id: Optional[int] = Field(1, description="Target destination ID")
    is_encrypted: bool = Field(False, description="Enable AES-256 encryption")
    encryption_password: Optional[str] = Field(None, description="Optional custom encryption passphrase")
    retention_days: Optional[int] = Field(30, description="Retention window in days")
    is_protected: bool = Field(False, description="Protect from automated pruning")
    protection_reason: Optional[str] = Field(None, description="Reason for backup protection / legal hold")


class BackupRecordResponseDTO(BaseModel):
    id: int
    backup_code: str
    backup_name: str
    backup_type: str
    trigger_type: str
    status: str
    file_path: str
    file_size_bytes: int
    sha256_checksum: Optional[str] = None
    database_table_count: int = 0
    database_row_count: int = 0
    is_wal_clean: int = 1
    is_encrypted: int = 0
    verification_status: str = "UNVERIFIED"
    last_verified_at: Optional[str] = None
    is_protected: int = 0
    protection_reason: Optional[str] = None
    retention_expires_at: Optional[str] = None
    duration_seconds: float = 0.0
    created_at: str


class BackupVerifyDTO(BaseModel):
    check_type: str = Field("FULL_INTEGRITY", description="FULL_INTEGRITY, CHECKSUM_ONLY, SCHEMA_CHECK")


class RestoreDrillDTO(BaseModel):
    restore_type: str = Field("DRILL_SANDBOX", description="DRILL_SANDBOX, TEST_ENVIRONMENT, LIVE_PRODUCTION")
    confirm_live_overwrite: bool = Field(False, description="Explicit confirmation for production database restore")
    target_sandbox_path: Optional[str] = Field(None, description="Custom isolated directory for sandbox restore")
    authorized_by: Optional[str] = Field(None, description="Authorization note or reference")


class BackupDestinationCreateDTO(BaseModel):
    destination_code: str
    name: str
    destination_type: str = Field(..., description="LOCAL_PROTECTED, EXTERNAL_MOUNT, S3_COMPATIBLE")
    target_path: str
    s3_endpoint_url: Optional[str] = None
    s3_bucket_name: Optional[str] = None
    s3_region: Optional[str] = None
    storage_capacity_bytes: int = Field(107374182400, description="Total storage limit in bytes")


class BackupRetentionPolicyCreateDTO(BaseModel):
    policy_code: str
    policy_name: str
    scope_type: str = Field(..., description="DAILY, WEEKLY, MONTHLY, SPECIAL")
    retention_days: int = Field(..., description="Retention period in days")
    min_retained_backups: int = Field(1, description="Minimum backups to retain at all times")
    enforce_legal_hold: bool = Field(True, description="Halt pruning if active legal hold is present")


class BackupProtectionUpdateDTO(BaseModel):
    is_protected: bool
    protection_reason: Optional[str] = None


class BackupAlertResolutionDTO(BaseModel):
    resolution_notes: str
