"""
MFA, Session Management & Identity Security API Router
Phase 46: M4.31 Authentication, MFA, Session & Identity Security
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status

from backend.app.models.mfa_session_dto import (
    MFAEnrollmentResponseDTO, MFAVerifyRequestDTO, MFAVerifyResponseDTO,
    MFADisableRequestDTO, UserSessionResponseDTO, RevokeSessionRequestDTO,
    PasswordPolicyDTO, IdentitySecurityDashboardDTO
)
from backend.app.services.mfa_session_service import (
    MFAService, SessionManagementService, IdentitySecurityService
)
from backend.app.routers.auth import get_current_user

router = APIRouter(prefix="/api/v1/auth", tags=["MFA, Sessions & Identity Security"])


# =============================================================================
# 1. MULTI-FACTOR AUTHENTICATION (MFA)
# =============================================================================

@router.post("/mfa/enroll", response_model=MFAEnrollmentResponseDTO)
def enroll_mfa(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Initiate RFC 6238 TOTP MFA enrollment: generate secret key and otpauth:// URI.
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    return MFAService.initiate_mfa_enrollment(user_id)


@router.post("/mfa/confirm", response_model=MFAVerifyResponseDTO)
def confirm_mfa(
    req: MFAVerifyRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Confirm and activate TOTP MFA by verifying initial 6-digit authenticator code.
    Returns 8 single-use backup recovery codes.
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    return MFAService.confirm_mfa_enrollment(user_id, req.code)


@router.post("/mfa/verify")
def verify_mfa_challenge(
    req: MFAVerifyRequestDTO,
    user_id: Optional[int] = Query(None),
    current_user: Optional[Dict[str, Any]] = Depends(get_current_user)
):
    """
    Verify TOTP or backup recovery code for two-step login or step-up authentication.
    """
    target_uid = user_id or (current_user.get("id") if current_user else None)
    if not target_uid:
        raise HTTPException(status_code=400, detail="User ID required for MFA verification.")

    valid = MFAService.verify_login_mfa(target_uid, req.code)
    if not valid:
        raise HTTPException(status_code=401, detail="Invalid TOTP code or recovery code.")

    return {"verified": True, "message": "Multi-factor authentication verified successfully."}


@router.post("/mfa/disable")
def disable_mfa(
    req: MFADisableRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Disable MFA after reauthenticating with current account password.
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    return MFAService.disable_mfa(user_id, req.current_password)


@router.get("/mfa/status")
def get_mfa_status(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Inspect user MFA enrollment status and remaining recovery codes.
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    return MFAService.get_mfa_status(user_id)


@router.post("/mfa/recovery-codes/regenerate")
def regenerate_recovery_codes(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Invalidate previous recovery codes and generate 8 new single-use backup codes.
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    status_info = MFAService.get_mfa_status(user_id)
    if not status_info["mfa_enabled"]:
        raise HTTPException(status_code=400, detail="MFA is not enabled on this account.")

    new_codes = MFAService.generate_recovery_codes(8)
    # Store hashed in DB
    from backend.app.database.connection import get_db_connection
    import hashlib
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM user_mfa_recovery_codes WHERE user_id = ?;", (user_id,))
    for c in new_codes:
        cur.execute("INSERT INTO user_mfa_recovery_codes (user_id, code_hash, is_used) VALUES (?, ?, 0);",
                    (user_id, hashlib.sha256(c.encode("utf-8")).hexdigest()))
    conn.commit()
    conn.close()

    return {
        "recovery_codes": new_codes,
        "message": "New recovery codes generated. Previous codes are now invalid."
    }


# =============================================================================
# 2. SESSION MANAGEMENT
# =============================================================================

@router.get("/sessions", response_model=List[UserSessionResponseDTO])
def list_sessions(
    request: Request,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    List active user sessions, device details, and current session indicator.
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    # Identify session from header if present
    sess_id = request.headers.get("X-Session-ID")
    return SessionManagementService.list_user_sessions(user_id, current_session_id=sess_id)


@router.delete("/sessions/{session_id}")
def revoke_single_session(
    session_id: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Terminate a specific user session.
    """
    success = SessionManagementService.revoke_session(session_id, reason="Terminated via user session console")
    if not success:
        raise HTTPException(status_code=404, detail="Session not found or already terminated.")
    return {"success": True, "message": f"Session {session_id} successfully revoked."}


@router.post("/sessions/revoke-all")
def revoke_all_other_sessions(
    request: Request,
    req: Optional[RevokeSessionRequestDTO] = None,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Terminate all active sessions across all devices (optionally preserving current).
    """
    user_id = current_user.get("id") or current_user.get("user_id")
    sess_id = request.headers.get("X-Session-ID")
    reason = req.reason if req and req.reason else "Terminated all other device sessions"

    revoked_count = SessionManagementService.revoke_all_user_sessions(
        user_id=user_id,
        except_session_id=sess_id,
        reason=reason
    )
    return {
        "success": True,
        "revoked_count": revoked_count,
        "message": f"Successfully revoked {revoked_count} active sessions."
    }


# =============================================================================
# 3. IDENTITY SECURITY POLICIES & DASHBOARD
# =============================================================================

@router.get("/security/policy")
def get_security_policy(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Retrieve active institutional password and authentication security policy.
    """
    return IdentitySecurityService.get_security_policy()


@router.put("/security/policy")
def update_security_policy(
    dto: PasswordPolicyDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Update institutional password complexity and lockout thresholds (Super Admin only).
    """
    role = current_user.get("role") or current_user.get("active_role")
    if role not in ("super_admin", "Super Admin", "director"):
        raise HTTPException(status_code=403, detail="Only Super Administrators can update security policies.")

    import json
    from backend.app.database.connection import get_db_connection
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        UPDATE auth_security_policies
        SET min_password_length = ?, require_uppercase = ?, require_lowercase = ?,
            require_digits = ?, require_special_chars = ?, password_history_limit = ?,
            max_failed_attempts = ?, lockout_duration_minutes = ?,
            session_idle_timeout_minutes = ?, session_max_lifetime_hours = ?,
            mfa_enforced_roles_json = ?, updated_at = CURRENT_TIMESTAMP
        WHERE is_active = 1;
    """, (
        dto.min_password_length, 1 if dto.require_uppercase else 0,
        1 if dto.require_lowercase else 0, 1 if dto.require_digits else 0,
        1 if dto.require_special_chars else 0, dto.password_history_limit,
        dto.max_failed_attempts, dto.lockout_duration_minutes,
        dto.session_idle_timeout_minutes, dto.session_max_lifetime_hours,
        json.dumps(dto.mfa_enforced_roles)
    ))
    conn.commit()
    conn.close()
    return {"status": "SUCCESS", "message": "Security policy updated successfully."}


@router.get("/security/dashboard", response_model=IdentitySecurityDashboardDTO)
def get_security_dashboard(
    current_user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Compile comprehensive identity, MFA, session, and authentication metrics.
    """
    return IdentitySecurityService.get_identity_security_dashboard()
