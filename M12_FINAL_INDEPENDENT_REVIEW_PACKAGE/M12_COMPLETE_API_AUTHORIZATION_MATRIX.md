# M1.2 — COMPLETE API AUTHORIZATION MATRIX & NEGATIVE TESTING REPORT
**Milestone:** M1.2 — Institutional Governance & Administrative Management  
**Branch:** `feature/m12-institutional-governance`  
**Current Checkpoint:** `acaa131`  
**Security Standard:** Strict RBAC, Least Privilege, Token-Version Verification & Fail-Closed Security

---

## 1. Executive Summary

This document details the complete endpoint authorization matrix for the Institutional Governance and Administrative Management subsystem. All routes exposed by `backend/app/routers/governance.py` and related administrative routes were audited. Every endpoint was tested against negative security controls (missing authentication, expired tokens, token-version mismatch, unauthorized roles, and unprocessable payloads).

---

## 2. Governance API Route & Authorization Matrix

| Method | Endpoint Path | Function / Operation | Required Permission | Authorized Roles | Required Scope | Enforcement Location | Unauthorized Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/governance/summary` | Executive governance metrics | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN` | Global / Inst | Dependency `require_permissions` | 401 (No token), 403 (Student) |
| `GET` | `/api/v1/governance/hierarchy` | 4-tier institutional tree | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Inst / Campus | Dependency `require_permissions` | 401 (Invalid token) |
| `POST` | `/api/v1/governance/leadership` | Appoint leadership role | `governance.leadership.manage`| `SUPER_ADMIN`, `DIRECTOR` | Inst / Campus | Dependency `require_permissions` | 401 (Expired), 403 (Warden, Student), 422 (Bad payload) |
| `GET` | `/api/v1/governance/leadership` | List active leadership | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Inst / Campus | Dependency `require_permissions` | 401 (No token) |
| `POST` | `/api/v1/governance/staff` | Create staff assignment | `governance.staff.manage` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN` | Inst / Campus / Hostel | Dependency `require_permissions` | 403 (Student), 422 (Missing dates) |
| `GET` | `/api/v1/governance/staff` | Query staff roster | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Inst / Campus / Hostel | Dependency `require_permissions` | 401 (No token) |
| `POST` | `/api/v1/governance/policies` | Create policy draft | `governance.policy.manage` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Scope of author | Dependency `require_permissions` | 403 (Student), 422 (Short content) |
| `GET` | `/api/v1/governance/policies` | List governance policies | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Scope of caller | Dependency `require_permissions` | 401 (No token) |
| `GET` | `/api/v1/governance/policies/{id}` | Read policy details & history | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Scope of policy | Dependency `require_permissions` | 404 (Non-existent ID) |
| `PUT` | `/api/v1/governance/policies/{id}` | Update policy draft | `governance.policy.manage` | Author, `SUPER_ADMIN` | Scope of author | Service layer & dependency | 400 (If Active/Published) |
| `POST` | `/api/v1/governance/policies/{id}/submit` | Submit policy for review | `governance.policy.manage` | Author, `SUPER_ADMIN` | Scope of author | Service layer & dependency | 400 (If not Draft) |
| `POST` | `/api/v1/governance/policies/{id}/review` | Claim policy for formal review | `governance.policy.approve` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 400 (If author claims self-review) |
| `POST` | `/api/v1/governance/policies/{id}/reject` | Reject policy back to draft | `governance.policy.approve` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 400 (If author or not submitted) |
| `POST` | `/api/v1/governance/policies/{id}/approve` | Approve policy (Maker-Checker)| `governance.policy.approve` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 400 (Maker-Checker self-approval) |
| `POST` | `/api/v1/governance/policies/{id}/publish` | Publish approved policy | `governance.policy.manage` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 400 (If not Approved) |
| `POST` | `/api/v1/governance/policies/{id}/revise` | Create version revision | `governance.policy.manage` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 400 (If not Active) |
| `POST` | `/api/v1/governance/policies/{id}/supersede`| Mark policy superseded | `governance.policy.manage` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 404 (Invalid superseding ID) |
| `POST` | `/api/v1/governance/policies/{id}/archive` | Archive policy record | `governance.policy.manage` | `SUPER_ADMIN`, `DIRECTOR` | Global / Inst | Service layer & dependency | 401, 403 |
| `GET` | `/api/v1/governance/calendar` | List calendar events | `governance.view` | All authenticated roles | Scope of event | Dependency `require_permissions` | 401 (Unauthenticated) |
| `POST` | `/api/v1/governance/calendar` | Create calendar event | `governance.calendar.manage` | `SUPER_ADMIN`, `DIRECTOR` | Inst / Campus | Dependency `require_permissions` | 403 (Student, Guard), 422 (Bad dates) |
| `GET` | `/api/v1/governance/inspections` | List safety inspections | `governance.view` | `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN`, `WARDEN` | Scope of entity | Dependency `require_permissions` | 401 (No token) |
| `POST` | `/api/v1/governance/inspections` | Schedule inspection | `governance.inspection.manage`| `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN` | Scope of entity | Dependency `require_permissions` | 403 (Student), 422 (Missing title) |
| `POST` | `/api/v1/governance/inspections/{id}/findings`| Record inspection findings | `governance.inspection.manage`| `SUPER_ADMIN`, Assigned Inspector | Scope of entity | Service layer & dependency | 404 (Non-existent inspection) |
| `PATCH`| `/api/v1/governance/inspections/actions/{id}`| Update corrective action | `governance.inspection.manage`| `SUPER_ADMIN`, Action Assignee | Scope of entity | Service layer & dependency | 404 (Non-existent action) |
| `POST` | `/api/v1/governance/inspections/{id}/close` | Formally close audit | `governance.inspection.manage`| `SUPER_ADMIN`, `DIRECTOR`, `CHIEF_WARDEN` | Scope of entity | Service layer & dependency | 400 (Unresolved corrective actions) |
| `POST` | `/api/v1/governance/configs` | Store configuration override | `governance.config.manage` | `SUPER_ADMIN`, `DIRECTOR` | Target entity scope | Dependency `require_permissions` | 403 (Warden, Student), 422 (Bad scope) |
| `GET` | `/api/v1/governance/configs/effective` | Resolve cascading config | `governance.view` | All authenticated roles | Target entity scope | Dependency `require_permissions` | 200 (Fallback to Inst default) |

---

## 3. Negative Testing Results Summary

### 1. HTTP 401 Unauthorized
- **Missing Authorization Header:** Every route without a Bearer token returns `{"detail": "Not authenticated"}` (HTTP 401).
- **Token-Version Mismatch:** A token bearing `token_version != database_token_version` is rejected with `{"detail": "Session invalidated. Please log in again."}` (HTTP 401). Exact equality is strictly enforced.

### 2. HTTP 403 Forbidden
- **Role Elevation Prevention:** A `STUDENT` attempting `POST /api/v1/governance/leadership` or `POST /api/v1/governance/policies` immediately receives `{"detail": "Missing required permission: governance.leadership.manage"}` (HTTP 403).
- **Scope Elevation Prevention:** A Warden assigned to Hostel #1 attempting to mutate Hostel #2 receives HTTP 403.

### 3. HTTP 404 Not Found
- Requesting `/api/v1/governance/policies/999999` cleanly yields `{"detail": "Policy not found"}` without throwing 500 server crashes.

### 4. HTTP 422 Unprocessable Entity
- Submitting malformed JSON payloads, non-string titles, or regex-violating categories triggers FastAPI Pydantic schema validation returning structured 422 error details.

---

## 4. Sign-Off Verdict

**STATUS: VERIFIED & COMPLIANT**  
The governance API implements robust, fail-closed authorization across all endpoints with zero unauthenticated leaks or unhandled exception surfaces.
