"""
MFA, Session Management & Identity Security Data Transfer Objects (DTOs)
Phase 46: M4.31 Authentication, MFA, Session & Identity Security
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class MFAEnrollmentResponseDTO(BaseModel):
    secret: str = Field(..., description="Base32 TOTP Secret Key")
    qr_uri: str = Field(..., description="otpauth:// TOTP URI for QR scanner apps")
    method: str = "TOTP"
    issuer: str = "Hostel Management System"
    account_name: str


class MFAVerifyRequestDTO(BaseModel):
    code: str = Field(..., min_length=6, max_length=12, description="6-digit TOTP code or backup code")


class MFAVerifyResponseDTO(BaseModel):
    verified: bool
    mfa_enabled: bool
    recovery_codes: Optional[List[str]] = None
    message: str


class MFADisableRequestDTO(BaseModel):
    current_password: str = Field(..., description="Reauthentication password to confirm MFA disablement")
    code: Optional[str] = Field(None, description="Optional TOTP code confirmation")


class MFARecoveryCodeVerifyDTO(BaseModel):
    username_or_email: str
    recovery_code: str


class UserSessionResponseDTO(BaseModel):
    id: int
    session_id: str
    user_id: int
    device_info: Optional[str] = None
    browser: Optional[str] = None
    operating_system: Optional[str] = None
    ip_address: Optional[str] = None
    last_activity_at: str
    expires_at: str
    is_current: bool = False
    is_revoked: bool = False
    created_at: str


class RevokeSessionRequestDTO(BaseModel):
    session_id: Optional[str] = None
    reason: Optional[str] = "User requested termination"


class PasswordPolicyDTO(BaseModel):
    min_password_length: int = 8
    require_uppercase: bool = True
    require_lowercase: bool = True
    require_digits: bool = True
    require_special_chars: bool = True
    password_history_limit: int = 3
    max_failed_attempts: int = 5
    lockout_duration_minutes: int = 15
    session_idle_timeout_minutes: int = 30
    session_max_lifetime_hours: int = 24
    mfa_enforced_roles: List[str] = ["super_admin", "hostel_admin", "finance_officer", "warden"]


class IdentitySecurityDashboardDTO(BaseModel):
    total_accounts: int
    active_accounts: int
    suspended_accounts: int
    locked_accounts: int
    active_sessions: int
    mfa_enrolled_users: int
    mfa_adoption_percentage: float
    privileged_mfa_adoption_percentage: float
    failed_logins_last_24h: int
    password_resets_last_7d: int
    suspicious_anomalies_count: int
