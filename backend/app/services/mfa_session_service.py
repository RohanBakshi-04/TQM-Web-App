"""
Enterprise Multi-Factor Authentication (MFA), Session Management & Identity Security Service
Phase 46: M4.31 Authentication, MFA, Session & Identity Security
"""

import os
import time
import base64
import struct
import hmac
import hashlib
import json
import uuid
import datetime
from typing import Optional, List, Dict, Any, Tuple
from urllib.parse import quote

from fastapi import HTTPException, status
from backend.app.database.connection import get_db_connection
from backend.app.services.security import verify_password
from backend.app.services.audit_governance_service import EnterpriseAuditService
from backend.app.models.audit_governance_dto import AuditEventCreateDTO
from backend.app.models.mfa_session_dto import PasswordPolicyDTO


class MFAService:
    """
    RFC 6238-compliant Time-based One-Time Password (TOTP) and Recovery Code Engine.
    """

    @staticmethod
    def generate_totp_secret() -> str:
        """Generate high-entropy 20-byte random Base32 string."""
        raw = os.urandom(20)
        return base64.b32encode(raw).decode("utf-8").replace("=", "")

    @staticmethod
    def generate_totp_uri(secret: str, account_name: str, issuer: str = "Hostel Management System") -> str:
        """Generate standardized otpauth:// URI compatible with Google/Microsoft Authenticator."""
        enc_issuer = quote(issuer)
        enc_account = quote(account_name)
        return f"otpauth://totp/{enc_issuer}:{enc_account}?secret={secret}&issuer={enc_issuer}&algorithm=SHA1&digits=6&period=30"

    @classmethod
    def compute_totp(cls, secret: str, for_time: Optional[int] = None, interval: int = 30) -> str:
        """Compute standard 6-digit TOTP code for a given timestamp."""
        if for_time is None:
            for_time = int(time.time())
        counter = for_time // interval

        # Normalize Base32 padding
        padded_secret = secret + "=" * ((8 - len(secret) % 8) % 8)
        key = base64.b32decode(padded_secret.upper())
        counter_bytes = struct.pack(">Q", counter)

        hmac_hash = hmac.new(key, counter_bytes, hashlib.sha1).digest()
        offset = hmac_hash[-1] & 0x0F
        code = (
            (hmac_hash[offset] & 0x7F) << 24
            | (hmac_hash[offset + 1] & 0xFF) << 16
            | (hmac_hash[offset + 2] & 0xFF) << 8
            | (hmac_hash[offset + 3] & 0xFF)
        )
        return str(code % 1000000).zfill(6)

    @classmethod
    def verify_totp(cls, secret: str, code: str, interval: int = 30, window: int = 1) -> bool:
        """Verify TOTP code within a configurable time window (+/- 30s)."""
        now = int(time.time())
        clean_code = str(code).strip().replace(" ", "")
        for w in range(-window, window + 1):
            expected = cls.compute_totp(secret, for_time=now + (w * interval), interval=interval)
            if hmac.compare_digest(expected, clean_code):
                return True
        return False

    @staticmethod
    def generate_recovery_codes(count: int = 8) -> List[str]:
        """Generate random alphanumeric backup recovery codes (e.g. 'ABCD-1234')."""
        codes = []
        for _ in range(count):
            part1 = uuid.uuid4().hex[:4].upper()
            part2 = uuid.uuid4().hex[:4].upper()
            codes.append(f"{part1}-{part2}")
        return codes

    @classmethod
    def initiate_mfa_enrollment(cls, user_id: int) -> Dict[str, Any]:
        """Start MFA enrollment: generate secret and store pending setup in user_mfa_settings."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT username, email FROM users WHERE id = ?;", (user_id,))
        user = cur.fetchone()
        if not user:
            conn.close()
            raise HTTPException(status_code=404, detail="User not found")

        secret = cls.generate_totp_secret()
        account_name = user["email"] or user["username"]
        qr_uri = cls.generate_totp_uri(secret, account_name)

        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            INSERT INTO user_mfa_settings (user_id, mfa_enabled, mfa_method, totp_secret, enrolled_at, updated_at)
            VALUES (?, 0, 'TOTP', ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                mfa_enabled = 0,
                mfa_method = 'TOTP',
                totp_secret = excluded.totp_secret,
                updated_at = excluded.updated_at;
        """, (user_id, secret, now, now))
        conn.commit()
        conn.close()

        return {
            "secret": secret,
            "qr_uri": qr_uri,
            "method": "TOTP",
            "issuer": "Hostel Management System",
            "account_name": account_name
        }

    @classmethod
    def confirm_mfa_enrollment(cls, user_id: int, code: str) -> Dict[str, Any]:
        """Verify initial TOTP code to activate MFA and generate 8 recovery backup codes."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT totp_secret, mfa_enabled FROM user_mfa_settings WHERE user_id = ?;", (user_id,))
        row = cur.fetchone()
        if not row or not row["totp_secret"]:
            conn.close()
            raise HTTPException(status_code=400, detail="MFA enrollment not initiated. Request new secret.")

        secret = row["totp_secret"]
        if not cls.verify_totp(secret, code):
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid verification code. Please check your authenticator clock.")

        # Activate MFA
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE user_mfa_settings
            SET mfa_enabled = 1, enrolled_at = ?, last_verified_at = ?, updated_at = ?
            WHERE user_id = ?;
        """, (now, now, now, user_id))

        # Generate and hash recovery codes
        raw_recovery_codes = cls.generate_recovery_codes(8)
        cur.execute("DELETE FROM user_mfa_recovery_codes WHERE user_id = ?;", (user_id,))
        for r_code in raw_recovery_codes:
            c_hash = hashlib.sha256(r_code.encode("utf-8")).hexdigest()
            cur.execute("""
                INSERT INTO user_mfa_recovery_codes (user_id, code_hash, is_used)
                VALUES (?, ?, 0);
            """, (user_id, c_hash))

        conn.commit()
        conn.close()

        # Audit log
        EnterpriseAuditService.log_event(AuditEventCreateDTO(
            event_category="AUTHENTICATION",
            event_type="MFA_ENROLLED",
            actor_user_id=user_id,
            module="auth",
            action="UPDATE",
            affected_entity_type="users",
            affected_entity_id=str(user_id),
            outcome="SUCCESS",
            reason="User completed TOTP MFA setup and generated recovery codes"
        ))

        return {
            "verified": True,
            "mfa_enabled": True,
            "recovery_codes": raw_recovery_codes,
            "message": "Multi-factor authentication successfully enabled. Store these recovery codes in a secure location."
        }

    @classmethod
    def verify_login_mfa(cls, user_id: int, code: str) -> bool:
        """Verify TOTP code or valid single-use recovery code for authentication challenge."""
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT totp_secret, mfa_enabled FROM user_mfa_settings WHERE user_id = ?;", (user_id,))
        settings_row = cur.fetchone()
        if not settings_row or not settings_row["mfa_enabled"]:
            conn.close()
            return True  # MFA not enabled, pass

        secret = settings_row["totp_secret"]

        # 1. Try TOTP code first
        if secret and cls.verify_totp(secret, code):
            now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("UPDATE user_mfa_settings SET last_verified_at = ? WHERE user_id = ?;", (now, user_id))
            conn.commit()
            conn.close()
            return True

        # 2. Check if it's an unused recovery code
        code_hash = hashlib.sha256(code.strip().encode("utf-8")).hexdigest()
        cur.execute("""
            SELECT id FROM user_mfa_recovery_codes
            WHERE user_id = ? AND code_hash = ? AND is_used = 0;
        """, (user_id, code_hash))
        rec_row = cur.fetchone()

        if rec_row:
            now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("UPDATE user_mfa_recovery_codes SET is_used = 1, used_at = ? WHERE id = ?;", (now, rec_row["id"]))
            cur.execute("UPDATE user_mfa_settings SET last_verified_at = ? WHERE user_id = ?;", (now, user_id))
            conn.commit()
            conn.close()

            EnterpriseAuditService.log_event(AuditEventCreateDTO(
                event_category="AUTHENTICATION",
                event_type="MFA_RECOVERY_CODE_USED",
                actor_user_id=user_id,
                module="auth",
                action="LOGIN",
                affected_entity_type="users",
                affected_entity_id=str(user_id),
                outcome="SUCCESS",
                reason="Authentication completed using single-use backup recovery code"
            ))
            return True

        conn.close()
        return False

    @classmethod
    def disable_mfa(cls, user_id: int, password: str) -> Dict[str, Any]:
        """Disable MFA after verifying current user password."""
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT password_hash FROM users WHERE id = ?;", (user_id,))
        user = cur.fetchone()
        if not user or not verify_password(password, user["password_hash"]):
            conn.close()
            raise HTTPException(status_code=400, detail="Invalid password verification. Cannot disable MFA.")

        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        cur.execute("""
            UPDATE user_mfa_settings
            SET mfa_enabled = 0, totp_secret = NULL, updated_at = ?
            WHERE user_id = ?;
        """, (now, user_id))
        cur.execute("DELETE FROM user_mfa_recovery_codes WHERE user_id = ?;", (user_id,))

        conn.commit()
        conn.close()

        EnterpriseAuditService.log_event(AuditEventCreateDTO(
            event_category="AUTHENTICATION",
            event_type="MFA_DISABLED",
            actor_user_id=user_id,
            module="auth",
            action="UPDATE",
            affected_entity_type="users",
            affected_entity_id=str(user_id),
            outcome="SUCCESS",
            reason="MFA disabled by user after reauthentication"
        ))

        return {"verified": True, "mfa_enabled": False, "message": "Multi-factor authentication disabled."}

    @classmethod
    def get_mfa_status(cls, user_id: int) -> Dict[str, Any]:
        """Retrieve current MFA status and remaining recovery codes count."""
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT mfa_enabled, mfa_method, enrolled_at, last_verified_at FROM user_mfa_settings WHERE user_id = ?;", (user_id,))
        row = cur.fetchone()

        cur.execute("SELECT COUNT(*) FROM user_mfa_recovery_codes WHERE user_id = ? AND is_used = 0;", (user_id,))
        rem_codes = cur.fetchone()[0]
        conn.close()

        if not row:
            return {
                "mfa_enabled": False,
                "method": "NONE",
                "enrolled_at": None,
                "last_verified_at": None,
                "remaining_recovery_codes": 0
            }

        return {
            "mfa_enabled": bool(row["mfa_enabled"]),
            "method": row["mfa_method"] or "TOTP",
            "enrolled_at": row["enrolled_at"],
            "last_verified_at": row["last_verified_at"],
            "remaining_recovery_codes": rem_codes
        }


class SessionManagementService:
    """
    Session tracking, idle timeout enforcement, and multi-device revocation.
    """

    @classmethod
    def create_session(
        cls,
        user_id: int,
        ip_address: str,
        user_agent: str,
        device_info: Optional[str] = None
    ) -> str:
        """Create a registered user session with idle and absolute expiration."""
        conn = get_db_connection()
        cur = conn.cursor()

        # Parse basic browser/OS info
        browser = "Unknown Browser"
        os_info = "Unknown OS"
        ua = user_agent.lower()
        if "chrome" in ua: browser = "Chrome"
        elif "firefox" in ua: browser = "Firefox"
        elif "safari" in ua: browser = "Safari"
        elif "edge" in ua: browser = "Edge"

        if "windows" in ua: os_info = "Windows"
        elif "mac" in ua: os_info = "macOS"
        elif "linux" in ua: os_info = "Linux"
        elif "android" in ua: os_info = "Android"
        elif "iphone" in ua or "ipad" in ua: os_info = "iOS"

        session_id = f"SESS-{uuid.uuid4().hex}"
        now = datetime.datetime.utcnow()
        # Default 24 hours absolute session expiry
        expires_at = now + datetime.timedelta(hours=24)

        cur.execute("""
            INSERT INTO active_user_sessions (
                session_id, user_id, device_info, browser, operating_system,
                ip_address, last_activity_at, expires_at, is_revoked
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0);
        """, (
            session_id, user_id, device_info or user_agent[:100], browser, os_info,
            ip_address, now.strftime("%Y-%m-%d %H:%M:%S"),
            expires_at.strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()
        conn.close()
        return session_id

    @classmethod
    def list_user_sessions(cls, user_id: int, current_session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List active sessions for a user, indicating current session."""
        conn = get_db_connection()
        cur = conn.cursor()
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        cur.execute("""
            SELECT * FROM active_user_sessions
            WHERE user_id = ? AND is_revoked = 0 AND expires_at > ?
            ORDER BY last_activity_at DESC;
        """, (user_id, now))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        for r in rows:
            r["is_current"] = (current_session_id is not None and r["session_id"] == current_session_id)
        return rows

    @classmethod
    def revoke_session(cls, session_id: str, reason: str = "User requested termination") -> bool:
        """Revoke a specific active session."""
        conn = get_db_connection()
        cur = conn.cursor()
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        cur.execute("SELECT user_id FROM active_user_sessions WHERE session_id = ?;", (session_id,))
        row = cur.fetchone()
        if not row:
            conn.close()
            return False

        user_id = row["user_id"]
        cur.execute("""
            UPDATE active_user_sessions
            SET is_revoked = 1, revoked_at = ?, revocation_reason = ?
            WHERE session_id = ?;
        """, (now, reason, session_id))
        conn.commit()
        conn.close()

        EnterpriseAuditService.log_event(AuditEventCreateDTO(
            event_category="AUTHENTICATION",
            event_type="SESSION_REVOKED",
            actor_user_id=user_id,
            module="auth",
            action="DELETE",
            affected_entity_type="active_user_sessions",
            affected_entity_id=session_id,
            outcome="SUCCESS",
            reason=reason
        ))
        return True

    @classmethod
    def revoke_all_user_sessions(
        cls,
        user_id: int,
        except_session_id: Optional[str] = None,
        reason: str = "Logged out from all devices"
    ) -> int:
        """Revoke all sessions for a user, optionally preserving current session."""
        conn = get_db_connection()
        cur = conn.cursor()
        now = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        query = "UPDATE active_user_sessions SET is_revoked = 1, revoked_at = ?, revocation_reason = ? WHERE user_id = ? AND is_revoked = 0"
        params = [now, reason, user_id]
        if except_session_id:
            query += " AND session_id != ?"
            params.append(except_session_id)

        cur.execute(query, params)
        revoked_count = cur.rowcount

        # Increment token_version in users table to instantly invalidate access tokens
        cur.execute("UPDATE users SET token_version = token_version + 1 WHERE id = ?;", (user_id,))
        conn.commit()
        conn.close()

        EnterpriseAuditService.log_event(AuditEventCreateDTO(
            event_category="AUTHENTICATION",
            event_type="ALL_SESSIONS_REVOKED",
            actor_user_id=user_id,
            module="auth",
            action="DELETE",
            affected_entity_type="users",
            affected_entity_id=str(user_id),
            outcome="SUCCESS",
            reason=f"{reason} (revoked {revoked_count} sessions)"
        ))
        return revoked_count


class IdentitySecurityService:
    """
    Password policy enforcement, history checks, and security dashboard.
    """

    @classmethod
    def get_security_policy(cls) -> Dict[str, Any]:
        """Fetch active institutional security policy."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM auth_security_policies WHERE is_active = 1 LIMIT 1;")
        row = cur.fetchone()
        conn.close()
        if row:
            p = dict(row)
            if p.get("mfa_enforced_roles_json"):
                p["mfa_enforced_roles"] = json.loads(p["mfa_enforced_roles_json"])
            return p
        return {
            "min_password_length": 8,
            "require_uppercase": 1,
            "require_lowercase": 1,
            "require_digits": 1,
            "require_special_chars": 1,
            "password_history_limit": 3,
            "max_failed_attempts": 5,
            "lockout_duration_minutes": 15,
            "session_idle_timeout_minutes": 30,
            "session_max_lifetime_hours": 24,
            "mfa_enforced_roles": ["super_admin", "hostel_admin", "finance_officer", "warden"]
        }

    @classmethod
    def validate_password_strength(cls, password: str) -> None:
        """Validate password against active institutional security policy."""
        policy = cls.get_security_policy()
        min_len = policy.get("min_password_length", 8)

        if len(password) < min_len:
            raise HTTPException(
                status_code=400,
                detail=f"Password must be at least {min_len} characters in length."
            )
        if policy.get("require_uppercase") and not any(c.isupper() for c in password):
            raise HTTPException(status_code=400, detail="Password must contain at least one uppercase letter.")
        if policy.get("require_lowercase") and not any(c.islower() for c in password):
            raise HTTPException(status_code=400, detail="Password must contain at least one lowercase letter.")
        if policy.get("require_digits") and not any(c.isdigit() for c in password):
            raise HTTPException(status_code=400, detail="Password must contain at least one numerical digit.")
        if policy.get("require_special_chars") and not any(not c.isalnum() for c in password):
            raise HTTPException(status_code=400, detail="Password must contain at least one special character.")

    @classmethod
    def check_and_record_password_history(cls, user_id: int, new_password: str, new_password_hash: str) -> None:
        """Ensure new password does not match recent password history, then record it."""
        conn = get_db_connection()
        cur = conn.cursor()
        policy = cls.get_security_policy()
        limit = policy.get("password_history_limit", 3)

        cur.execute("""
            SELECT password_hash FROM user_password_history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?;
        """, (user_id, limit))
        history_hashes = [r[0] for r in cur.fetchall()]

        for h in history_hashes:
            if verify_password(new_password, h):
                conn.close()
                raise HTTPException(
                    status_code=400,
                    detail=f"New password cannot be one of your last {limit} previous passwords."
                )

        # Record new password in history
        cur.execute("""
            INSERT INTO user_password_history (user_id, password_hash)
            VALUES (?, ?);
        """, (user_id, new_password_hash))
        conn.commit()
        conn.close()

    @classmethod
    def get_identity_security_dashboard(cls) -> Dict[str, Any]:
        """Compile comprehensive identity and authentication security metrics."""
        conn = get_db_connection()
        cur = conn.cursor()

        # 1. Total & status counts
        cur.execute("SELECT COUNT(*) FROM users;")
        total_accs = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM users WHERE is_active = 1;")
        active_accs = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM users WHERE account_status = 'Suspended';")
        suspended_accs = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM users WHERE locked_until IS NOT NULL AND locked_until > datetime('now');")
        locked_accs = cur.fetchone()[0]

        # 2. Active sessions
        cur.execute("SELECT COUNT(*) FROM active_user_sessions WHERE is_revoked = 0 AND expires_at > datetime('now');")
        active_sess = cur.fetchone()[0]

        # 3. MFA enrollment
        cur.execute("SELECT COUNT(*) FROM user_mfa_settings WHERE mfa_enabled = 1;")
        mfa_users = cur.fetchone()[0]
        mfa_pct = round((mfa_users / total_accs) * 100.0, 1) if total_accs > 0 else 0.0

        # Privileged MFA adoption
        cur.execute("""
            SELECT COUNT(DISTINCT u.id)
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            JOIN user_mfa_settings m ON u.id = m.user_id
            WHERE r.name IN ('super_admin', 'hostel_admin', 'finance_officer', 'warden')
              AND m.mfa_enabled = 1;
        """)
        priv_mfa_count = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(DISTINCT u.id)
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            WHERE r.name IN ('super_admin', 'hostel_admin', 'finance_officer', 'warden');
        """)
        total_priv_users = cur.fetchone()[0]
        priv_mfa_pct = round((priv_mfa_count / total_priv_users) * 100.0, 1) if total_priv_users > 0 else 100.0

        # 4. Failed logins last 24h
        cur.execute("""
            SELECT COUNT(*) FROM login_history
            WHERE status IN ('FAILED', 'BLOCKED') AND timestamp >= datetime('now', '-1 day');
        """)
        failed_24h = cur.fetchone()[0]

        # 5. Password resets last 7d
        cur.execute("""
            SELECT COUNT(*) FROM password_resets
            WHERE created_at >= datetime('now', '-7 day');
        """)
        resets_7d = cur.fetchone()[0]

        # 6. Suspicious anomalies (users with >3 failed attempts or locked)
        cur.execute("SELECT COUNT(*) FROM users WHERE failed_login_attempts >= 3;")
        anomalies = cur.fetchone()[0]

        conn.close()

        return {
            "total_accounts": total_accs,
            "active_accounts": active_accs,
            "suspended_accounts": suspended_accs,
            "locked_accounts": locked_accs,
            "active_sessions": active_sess,
            "mfa_enrolled_users": mfa_users,
            "mfa_adoption_percentage": mfa_pct,
            "privileged_mfa_adoption_percentage": priv_mfa_pct,
            "failed_logins_last_24h": failed_24h,
            "password_resets_last_7d": resets_7d,
            "suspicious_anomalies_count": anomalies
        }
