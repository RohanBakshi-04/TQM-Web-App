"""Module 4.32: Application Security & Vulnerability Protection Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q45 - Zero-Defect Application Security, Defensive Validation & OWASP Hardening
Phase: Phase 47 / 60 - Application Security & Vulnerability Protection
"""

import json
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, Query, Request, HTTPException, status
from pydantic import BaseModel, Field

from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.app_security_service import (
    AppSecurityService,
    FileSecurityService,
    InputSanitizerService
)
from backend.app.database.connection import get_db_connection

router = APIRouter(prefix="/api/v1/security", tags=["Application Security & Vulnerability Protection"])


# =============================================================================
# DTO SCHEMAS
# =============================================================================

class InputValidationRequestDTO(BaseModel):
    input_text: str = Field(..., max_length=5000, description="Text input to evaluate for injection or malicious patterns")
    field_name: Optional[str] = Field("generic_field", max_length=100)

class InputValidationResponseDTO(BaseModel):
    is_safe: bool
    sanitized_text: str
    sqli_detected: bool
    xss_detected: bool
    violations: List[str]

class FileSecurityScanRequestDTO(BaseModel):
    filename: str = Field(..., max_length=255)
    mime_type: Optional[str] = Field(None, max_length=100)
    file_size_bytes: Optional[int] = Field(None, ge=0)
    file_content_base64: Optional[str] = Field(None, description="Optional base64 encoded content buffer for signature analysis")

class FileSecurityScanResponseDTO(BaseModel):
    safe: bool
    filename: str
    reason: Optional[str] = None
    threat_name: Optional[str] = None
    sha256: Optional[str] = None
    scanner: str = "HMS-Antivirus-Engine (Integrated ClamAV Interface)"


# =============================================================================
# ENDPOINTS
# =============================================================================

@router.get("/posture", response_model=Dict[str, Any])
def get_security_posture(
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> Dict[str, Any]:
    """Retrieve comprehensive real-time institutional application security posture indicators."""
    return AppSecurityService.get_security_posture_summary()


@router.post("/validate-input", response_model=InputValidationResponseDTO)
def validate_and_sanitize_input(
    dto: InputValidationRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> InputValidationResponseDTO:
    """Analyze text for SQL injection tokens and cross-site scripting attack vectors."""
    sqli = InputSanitizerService.detect_sql_injection(dto.input_text)
    xss = InputSanitizerService.detect_xss(dto.input_text)
    sanitized = InputSanitizerService.sanitize_string(dto.input_text)

    violations = []
    if sqli:
        violations.append("SQL Injection signature detected.")
    if xss:
        violations.append("Cross-Site Scripting (XSS) attack vector detected.")

    if violations:
        AppSecurityService.log_security_event(
            event_type="INJECTION_ATTEMPT_DETECTED",
            severity="WARNING",
            user_id=current_user.get("id"),
            ip_address="127.0.0.1",
            details=f"Field '{dto.field_name}' triggered: {'; '.join(violations)}"
        )

    return InputValidationResponseDTO(
        is_safe=(len(violations) == 0),
        sanitized_text=sanitized,
        sqli_detected=sqli,
        xss_detected=xss,
        violations=violations
    )


@router.post("/scan-file", response_model=FileSecurityScanResponseDTO)
def scan_file_preflight(
    dto: FileSecurityScanRequestDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> FileSecurityScanResponseDTO:
    """Pre-flight security scan of file metadata and buffer for malware or prohibited extensions."""
    # 1. Metadata check
    is_valid, msg = FileSecurityService.validate_file_metadata(dto.filename, dto.mime_type, dto.file_size_bytes)
    clean_name = FileSecurityService.sanitize_filename(dto.filename)

    if not is_valid:
        # Record scan finding in DB
        with get_db_connection() as conn:
            conn.execute("""
                INSERT INTO app_security_scans (scan_type, target_entity, findings_count, scan_details, scanned_by_user_id)
                VALUES ('FILE_SCAN', ?, 1, ?, ?);
            """, (clean_name, msg, current_user.get("id")))
            conn.commit()

        return FileSecurityScanResponseDTO(
            safe=False,
            filename=clean_name,
            reason=msg,
            threat_name="ProhibitedFileType"
        )

    # 2. Buffer inspection if provided
    if dto.file_content_base64:
        import base64
        try:
            raw_bytes = base64.b64decode(dto.file_content_base64)
            scan_res = FileSecurityService.scan_file_buffer(raw_bytes, clean_name)
            if not scan_res.get("safe", True):
                with get_db_connection() as conn:
                    conn.execute("""
                        INSERT INTO app_security_scans (scan_type, target_entity, findings_count, scan_details, scanned_by_user_id)
                        VALUES ('FILE_SCAN', ?, 1, ?, ?);
                    """, (clean_name, scan_res.get("reason", "Malware detected"), current_user.get("id")))
                    conn.commit()

                return FileSecurityScanResponseDTO(
                    safe=False,
                    filename=clean_name,
                    reason=scan_res.get("reason"),
                    threat_name=scan_res.get("threat_name")
                )
            sha256 = scan_res.get("sha256")
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid base64 encoding in file buffer.")
    else:
        sha256 = None

    # Clean scan logged
    with get_db_connection() as conn:
        conn.execute("""
            INSERT INTO app_security_scans (scan_type, target_entity, findings_count, scan_details, scanned_by_user_id)
            VALUES ('FILE_SCAN', ?, 0, 'Clean file scan', ?);
        """, (clean_name, current_user.get("id")))
        conn.commit()

    return FileSecurityScanResponseDTO(
        safe=True,
        filename=clean_name,
        sha256=sha256
    )


@router.get("/scans", response_model=List[Dict[str, Any]])
def list_security_scans(
    limit: int = Query(50, ge=1, le=200),
    current_user: Dict[str, Any] = Depends(require_roles([1, 2, 44]))
) -> List[Dict[str, Any]]:
    """List recent security scan records."""
    with get_db_connection() as conn:
        rows = conn.execute("""
            SELECT id, scan_type, target_entity, findings_count, scan_details, scanned_by_user_id, created_at
            FROM app_security_scans
            ORDER BY id DESC
            LIMIT ?;
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]
