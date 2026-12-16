# Module 4.31: Authentication, MFA & Session API and Database Documentation

### 1. Database Schema Specification

Module 4.31 establishes 5 fully normalized, foreign-key validated tables:

#### 1.1 `user_mfa_settings`
Tracks TOTP enrollment status and secrets.
```sql
CREATE TABLE IF NOT EXISTS user_mfa_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    totp_secret TEXT NOT NULL,
    mfa_enabled INTEGER NOT NULL DEFAULT 0,
    mfa_method TEXT NOT NULL DEFAULT 'TOTP',
    enrolled_at TEXT,
    last_verified_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
```

#### 1.2 `user_mfa_recovery_codes`
Stores SHA-256 hashed single-use recovery codes.
```sql
CREATE TABLE IF NOT EXISTS user_mfa_recovery_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    code_hash TEXT NOT NULL,
    is_used INTEGER NOT NULL DEFAULT 0,
    used_at TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_mfa_rec_user_used ON user_mfa_recovery_codes(user_id, is_used);
```

#### 1.3 `active_user_sessions`
Maintains live device and connection tracking.
```sql
CREATE TABLE IF NOT EXISTS active_user_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL,
    ip_address TEXT,
    user_agent TEXT,
    device_info TEXT,
    device_type TEXT DEFAULT 'desktop',
    browser TEXT,
    operating_system TEXT,
    is_revoked INTEGER NOT NULL DEFAULT 0,
    revoked_at TEXT,
    revocation_reason TEXT,
    last_activity_at TEXT NOT NULL DEFAULT (datetime('now')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_active ON active_user_sessions(user_id, is_revoked);
```

#### 1.4 `user_password_history`
Enforces historical password reuse limits.
```sql
CREATE TABLE IF NOT EXISTS user_password_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_pwd_hist_user ON user_password_history(user_id, created_at);
```

#### 1.5 `auth_security_policies`
Houses institutional authentication and session governance policies.
```sql
CREATE TABLE IF NOT EXISTS auth_security_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_name TEXT NOT NULL UNIQUE,
    min_password_length INTEGER NOT NULL DEFAULT 10,
    require_uppercase INTEGER NOT NULL DEFAULT 1,
    require_lowercase INTEGER NOT NULL DEFAULT 1,
    require_digits INTEGER NOT NULL DEFAULT 1,
    require_special_chars INTEGER NOT NULL DEFAULT 1,
    password_history_limit INTEGER NOT NULL DEFAULT 5,
    max_failed_attempts INTEGER NOT NULL DEFAULT 5,
    lockout_duration_minutes INTEGER NOT NULL DEFAULT 15,
    idle_session_timeout_minutes INTEGER NOT NULL DEFAULT 15,
    absolute_session_lifetime_hours INTEGER NOT NULL DEFAULT 12,
    mfa_enforced_roles TEXT NOT NULL DEFAULT '["super_admin","hostel_admin","finance_officer","warden","compliance_officer"]',
    allow_remember_device INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

### 2. REST API Endpoint Reference

All endpoints are registered under `/api/v1/auth`.

| HTTP Method | Endpoint Path | Description | Access Control / Permissions |
| :--- | :--- | :--- | :--- |
| `POST` | `/mfa/enroll/initiate` | Initiates TOTP enrollment, returning Base32 secret & URI. | Authenticated User |
| `POST` | `/mfa/enroll/confirm` | Confirms enrollment with 6-digit TOTP; yields 8 recovery codes. | Authenticated User |
| `GET` | `/mfa/status` | Returns MFA status, method, and remaining recovery codes. | Authenticated User |
| `POST` | `/mfa/verify` | Verifies login challenge using 6-digit TOTP or backup code. | Public / Auth Challenge |
| `POST` | `/mfa/recovery-codes/regenerate` | Invalidates current recovery codes and generates 8 new codes. | Authenticated User |
| `POST` | `/mfa/disable` | Disables MFA; requires current account password verification. | Authenticated User |
| `GET` | `/sessions/active` | Lists all active device sessions for authenticated user. | `auth.sessions.view` |
| `POST` | `/sessions/revoke` | Revokes a designated active session. | `auth.sessions.revoke` |
| `POST` | `/sessions/revoke-all-others` | Terminates all other sessions and increments `token_version`. | `auth.sessions.revoke` |
| `GET` | `/security/policy` | Fetches active institutional security and session policy. | `auth.policy.manage` |
| `PUT` | `/security/policy` | Updates institutional security and session policy. | `auth.policy.manage` |
| `GET` | `/security/dashboard` | Compiles live Identity Security posture and compliance KPIs. | `auth.security.dashboard` |

---

### 3. Granular RBAC Permissions

Seeded into `permissions` and bound to administrative roles:
- `auth.sessions.view`: View active multi-device sessions and connection details.
- `auth.sessions.revoke`: Terminate user sessions and trigger remote device logouts.
- `auth.mfa.manage`: Configure and enforce multi-factor authentication mandates.
- `auth.security.dashboard`: Access enterprise identity posture metrics and security alerts.
- `auth.policy.manage`: Update institutional password complexity and session timeouts.
