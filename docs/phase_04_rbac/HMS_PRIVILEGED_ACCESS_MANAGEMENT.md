# HMS Privileged Access Management (PAM) & Break-Glass Specification

**Document ID:** HMS-SEC-DOC-04E  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Enterprise Security Architecture  
**Status:** Approved & Verified  

---

## 1. Principles of Privileged Access
Privileged Access Management (PAM) safeguards administrative accounts against credential abuse, lateral movement, and unrecorded emergency operations.

Privileged roles in HMS:
- `super_admin`
- `institutional_admin`
- `it_admin`

---

## 2. Emergency "Break-Glass" Protocol

### 2.1 Workflow
```
[Emergency Occurs] (e.g. Critical DB Restore / Incident Response)
        |
        v
[Super Admin requests /api/v1/rbac/pam/break-glass]
        |
        v
[Input Mandatory Payload]:
 - Action identifier
 - Resource type & Target ID
 - Business Justification (>= 15 characters)
 - Step-Up Verification Secret
        |
        v
[PAM Engine Evaluates]:
 - Validates administrative privileges
 - Validates step-up authentication
 - Logs emergency session in `privileged_access_logs` (is_break_glass = 1)
 - Emits high-priority security audit event
        |
        v
[Emergency Access Granted] -> Ephemeral Session ID Issued (TTL: 1 Hour)
```

### 2.2 Immutable Logging Schema
Every break-glass invocation is recorded in `privileged_access_logs`:
- `id`: Auto-incrementing primary key.
- `user_id`: Identity of the administrator invoking break-glass.
- `action`: Specific emergency action taken (`BREAK_GLASS:<action>`).
- `resource_type` & `resource_id`: Target affected resources.
- `is_break_glass`: Flag set to `1`.
- `justification`: Documented justification.
- `step_up_verified`: Boolean indicator.
- `ip_address`: Source IPv4/IPv6 client address.
- `created_at`: High-precision UTC timestamp.

---

## 3. Temporary Access Grants
Administrators can grant time-bound, ephemeral permissions to users without permanently elevating their roles:
- Granted via `/api/v1/rbac/temporary-access`.
- Automatically expires when `end_time <= CURRENT_TIMESTAMP`.
- Can be manually revoked by administrators ahead of schedule.
