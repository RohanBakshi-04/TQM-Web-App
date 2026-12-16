# Module 4.31: Identity Administration & Security Governance Guide

### 1. Identity Administration Console

The Identity Administration console equips Super Administrators and Security Officers with complete oversight and administrative control over user accounts, security policies, and session states.

```mermaid
graph TD
    Dashboard[Identity Security Dashboard] --> KPI1[Total & Active Users]
    Dashboard --> KPI2[MFA Adoption & Privileged Compliance %]
    Dashboard --> KPI3[Concurrent Active Sessions]
    Dashboard --> KPI4[Locked Accounts & 24h Failed Logins]

    Dashboard --> Actions{Admin Controls}
    Actions --> Act1[Update Security Policy]
    Actions --> Act2[Unlock User Account]
    Actions --> Act3[Revoke Suspicious Session]
    Actions --> Act4[Enforce MFA on High-Privilege Roles]
```

---

### 2. Live Dashboard KPI Metrics

Administrators query `GET /api/v1/auth/security/dashboard` (requiring `auth.security.dashboard` permission) to retrieve real-time posture indicators:

| KPI Metric | Data Source & Calculation | Institutional Purpose |
| :--- | :--- | :--- |
| **Total Users** | `COUNT(*) FROM users` | Total registered stakeholder population. |
| **Active Users** | `COUNT(*) FROM users WHERE is_active = 1` | Verified active accounts. |
| **Locked Accounts** | `COUNT(*) FROM users WHERE locked_until > NOW()` | Accounts undergoing active brute-force or lockout. |
| **MFA Adoption Rate** | $\frac{\text{Users with MFA}}{\text{Total Users}} \times 100\%$ | Institutional two-factor security adoption percentage. |
| **Privileged MFA Compliance** | $\frac{\text{Privileged Users with MFA}}{\text{Total Privileged Users}} \times 100\%$ | Mandatory compliance across Super Admin, Hostel Admin, Finance, Warden, Compliance. |
| **Active Sessions** | `COUNT(*) FROM active_user_sessions WHERE is_revoked = 0` | Total unexpired, valid authenticated sessions. |
| **Failed Logins (24h)** | Audit events of type `LOGIN_FAILED` in last 24h | Real-time credential stuffing and brute-force detection. |
| **Suspicious Anomalies** | Logins from unfamiliar subnets / foreign countries | Threat triage and proactive incident response. |

---

### 3. Institutional Policy Governance

Administrators manage institutional security rules via `GET` and `PUT` on `/api/v1/auth/security/policy` (requiring `auth.policy.manage` permission):

```json
{
  "policy_name": "DEFAULT_INSTITUTIONAL_POLICY",
  "min_password_length": 10,
  "require_uppercase": true,
  "require_lowercase": true,
  "require_digits": true,
  "require_special_chars": true,
  "password_history_limit": 5,
  "max_failed_attempts": 5,
  "lockout_duration_minutes": 15,
  "idle_session_timeout_minutes": 15,
  "absolute_session_lifetime_hours": 12,
  "mfa_enforced_roles": [
    "super_admin",
    "hostel_admin",
    "finance_officer",
    "warden",
    "compliance_officer"
  ],
  "allow_remember_device": false
}
```

Updating these parameters takes immediate effect without requiring system reboot or process restarts.
