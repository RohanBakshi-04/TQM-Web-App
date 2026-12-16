# HMS User Access Administration & Identity Governance Guide

**Document ID:** HMS-SEC-DOC-04F  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Operational Standard Operating Procedure (SOP)  
**Status:** Approved & Verified  

---

## 1. User Lifecycle Management

### 1.1 Provisioning
1. User identity created via `/api/v1/admin/users`.
2. Initial role assignment mapped via `user_roles`.
3. Password hashed using PBKDF2 with SHA-256 and unique cryptographic salt.
4. Default state: `is_active = 1`.

### 1.2 Deprovisioning & Suspension
- Account suspension (`is_active = 0`) immediately invalidates JWT sessions upon token refresh and purges the user cache.
- Hard deletions of accounts are strictly prohibited to maintain referential integrity with financial, medical, and attendance ledgers.

---

## 2. Authority Delegation Lifecycle
When an institutional officer goes on scheduled leave or field duty, their operational authority can be delegated to a qualified peer:

1. **Delegation Creation (`/api/v1/rbac/delegations`)**:
   - Delegator specifies delegatee, role to delegate, scope, start timestamp, end timestamp, and official reason.
   - **Anti-Escalation Check**: A user CANNOT delegate a role or permission they do not personally possess.
2. **Active Status**:
   - The delegatee inherits the permissions of the delegated role within the active time window.
3. **Revocation**:
   - The delegator or Super Admin can revoke the delegation at any point, instantly restoring original permissions.
