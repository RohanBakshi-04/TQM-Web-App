# HMS Data Access Control & Tenant Isolation Policy

**Document ID:** HMS-SEC-DOC-04D  
**Version:** 2.4.0-ENT  
**Phase:** 04 of 60 — Identity & Access Management  
**Classification:** Enterprise Security Standard  
**Status:** Approved & Verified  

---

## 1. Objective & Scope
This policy mandates data isolation boundaries across all 32 stakeholder roles in the HMS Enterprise Edition. It prevents Insecure Direct Object References (IDOR), unauthorized cross-tenant data leakage, and horizontal/vertical privilege escalation.

---

## 2. Core Isolation Policies

### 2.1 Resident Student Data Isolation (ReBAC)
- A resident student is restricted to reading and mutating only records that contain `student_id == current_user.student_id`.
- Enforced at SQL layer via parameterized queries and service-layer ID assertions.
- Direct query attempts for other student allocations or fee transactions result in HTTP `403 Forbidden`.

### 2.2 Parent-to-Ward Mapping Isolation
- Parent accounts access student data exclusively via the cryptographic mapping table `parent_student_map`.
- Parents cannot query or view data of any student other than their registered wards.

### 2.3 Residential Leadership Scoping (Hostel Scoping)
- Chief Wardens and Assistant Wardens have operational jurisdiction restricted to the specific physical hostel facility they govern.
- Cross-hostel queries for resident rosters, attendance sheets, and room allocations are rejected unless the user possesses institutional-level authority (`super_admin`, `institutional_admin`, `hostel_admin`).

### 2.4 Poka-Yoke Trade-Based Access Isolation
To prevent operational mistakes and accidental data exposure, technical staff are physically and logically restricted to their exact maintenance specialty:

| Stakeholder Role | Permitted Inventory Categories | Prohibited Categories |
|---|---|---|
| **Plumber** | `plumbing`, `sanitary`, `pipes`, `drainage`, `taps`, `valves` | `groceries`, `dairy`, `electrical`, `wood`, `medical` |
| **Electrician** | `electrical`, `wiring`, `lighting`, `appliances`, `breakers` | `groceries`, `plumbing`, `sanitary`, `cleaning` |
| **Carpenter** | `carpentry`, `furniture`, `wood`, `locks`, `doors`, `windows` | `groceries`, `electrical`, `medical`, `chemicals` |
| **Head Chef / Mess Manager** | `groceries`, `dairy`, `food`, `vegetables`, `spices`, `rations` | `plumbing`, `electrical`, `carpentry`, `medical` |
| **Housekeeping** | `cleaning`, `detergent`, `disinfectant`, `sanitation`, `mops` | `groceries`, `electrical`, `carpentry`, `plumbing` |

Any attempt by a trade technician to query or requisition out-of-scope stock raises an explicit `403 Forbidden: Trade Isolation Enforced` error.

---

## 3. Sensitive Data Classification Controls

1. **Medical Records (`sensitive:medical_read`)**: Only authorized medical staff (`medical_officer`) and emergency break-glass sessions can view resident health records and clinical history.
2. **Grievance & Anti-Ragging Testimony (`sensitive:grievance_read`)**: Confidential witness depositions, audio transcripts, and inquiry notes are sealed against general staff access.
3. **Raw Financial Ledgers (`sensitive:finance_audit`)**: Detailed transaction adjustment histories and refund journals require explicit audit authorization.
