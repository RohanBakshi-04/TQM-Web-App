# Tenant Data Isolation & Security Policy
## Hostel Management System (HMS) Enterprise Edition — Phase 05

---

### 1. Security Architecture & Threat Model
In a shared-database multi-tenant environment, the platform must guarantee that no tenant can inspect, tamper with, or inadvertently alter data belonging to another tenant. This document formalizes the tenant data isolation policy.

---

### 2. Five Pillars of Tenant Data Isolation

1. **Deterministic Tenant Resolution**:
   - Every authenticated request is tagged with a cryptographically verified `TenantContext`.
   - Tenant context cannot be spoofed via query parameters or unverified headers.
2. **Mandatory Query Scoping**:
   - All read operations across students, complaints, invoices, allocations, and attendance records enforce `WHERE institution_id = ?` or equivalent hierarchical joins.
   - Global queries are reserved strictly for authenticated `Super Admin` accounts.
3. **IDOR (Insecure Direct Object Reference) Protection**:
   - Attempting to access an entity (e.g., student record, room allocation, complaint) belonging to Institution B while authenticated under Institution A returns `404 Not Found` or `403 Forbidden`.
   - Entity ownership is verified prior to executing any mutation or data return.
4. **Separation of Institutional Financials**:
   - Fee structures, bank accounts, challans, payments, and refund ledgers are compartmentalized per institution.
   - Cross-institutional fee transactions are strictly prohibited.
5. **Audit Logging & Telemetry**:
   - Every cross-tenant attempt or authorization failure is recorded in `audit_logs` with the client's IP, user identity, requested resource, and timestamp.

---

### 3. Role-Based Scoping Matrix

| Role | Tenant Scope | Campus Scope | Hostel Scope | Cross-Tenant Read | Cross-Tenant Write |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Super Admin** | All Institutions | All Campuses | All Hostels | Allowed | Allowed |
| **Institutional Admin** | Own Institution | All Campuses | All Hostels | Blocked | Blocked |
| **Campus Director** | Own Institution | Assigned Campus | All Campus Hostels | Blocked | Blocked |
| **Chief Warden** | Own Institution | Assigned Campus | All Campus Hostels | Blocked | Blocked |
| **Hostel Warden** | Own Institution | Assigned Campus | Assigned Hostel | Blocked | Blocked |
| **Student / Parent** | Own Institution | Own Campus | Own Hostel / Bed | Blocked | Blocked |

---

### 4. Database Foreign Key Integrity
- Foreign key constraints with `ON DELETE RESTRICT` prevent orphaned records when parents are deleted.
- Cascade deletion is explicitly prohibited on core institutional entities to preserve audit integrity.
