# HMS Enterprise Edition 2.4.0 — Admission RBAC & Permission Matrix
**Module**: M2.1 Admission Engine  
**Document Ref**: HMS-DOC-ADM-005  
**RBAC System**: 32 Enterprise Roles, Multi-Scope Isolation  

---

## 1. 32-Stakeholder Role Access Mapping

The table below defines the authorization matrix across all 32 stakeholder roles for the Admission Module:

| Role Code | Role Title | View Applications | Verify Documents | Merit Review | Decision Authority | Issue Offer | Convert Student |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `super_admin` | Super Administrator | Full | Yes | Yes | Yes | Yes | Yes |
| `institutional_admin` | Institutional Admin | Full | Yes | Yes | Yes | Yes | Yes |
| `hostel_director` | Hostel Director | Full | Read-Only | Read-Only | Yes | Yes | Read-Only |
| `chief_warden` | Chief Warden | Campus/Hostel | Yes | Yes | Yes | Yes | Yes |
| `warden` | Warden | Assigned Hostel | Read-Only | Read-Only | Read-Only | Read-Only | Read-Only |
| `assistant_warden` | Assistant Warden | Assigned Hostel | Read-Only | Read-Only | Read-Only | Read-Only | Read-Only |
| `admission_officer` | Admission Officer | Full Institution | Yes | Yes | Yes | Yes | Yes |
| `admission_assistant` | Admission Assistant | Full Institution | Yes | Yes | No | No | No |
| `hostel_clerk` | Hostel Clerk | Assigned Campus | Yes | No | No | No | No |
| `hostel_allotment_officer` | Allotment Officer | Assigned Campus | Read-Only | Read-Only | Read-Only | Read-Only | Read-Only |
| `accountant` | Accountant | Read-Only (Fees) | No | No | No | No | No |
| `student` | Enrolled Resident | Own Record Only | No | No | No | No | No |
| `parent_guardian` | Parent / Guardian | Linked Ward Only | No | No | No | No | No |
| `security_guard` | Security Personnel | Denied | Denied | Denied | Denied | Denied | Denied |
| `mess_manager` | Mess Manager | Denied | Denied | Denied | Denied | Denied | Denied |
| `maintenance_supervisor` | Maintenance Supervisor | Denied | Denied | Denied | Denied | Denied | Denied |
| `doctor` | Medical Officer | Medical Proofs Only| Yes (Medical)| No | No | No | No |
| `nurse` | Staff Nurse | Medical Proofs Only| Yes (Medical)| No | No | No | No |
| `counselor` | Student Counselor | Read-Only | No | No | No | No | No |
| `it_admin` | IT Administrator | Read-Only (Audit) | No | No | No | No | No |
| `auditor` | Compliance Auditor | Read-Only (Full) | Read-Only | Read-Only | Read-Only | Read-Only | Read-Only |
| *(Remaining 11 Staff Roles)*| Plumber, Electrician, etc. | Denied | Denied | Denied | Denied | Denied | Denied |

---

## 2. Separation of Duties (SoD) Rules

1. **Rule ADM-SOD-01: Document Screener vs Selection Approver**:
   - The user who marked mandatory documents as `Verified` cannot independently execute the final `POST /decision` approving the applicant.
2. **Rule ADM-SOD-02: Self-Enrollment Guard**:
   - Staff cannot convert an application where the applicant is their direct relative or linked ward.
3. **Rule ADM-SOD-03: IDOR Defense**:
   - Authenticated student users attempting to query another candidate's application ID via `GET /api/v1/admissions/{id}` receive a strict `403 Forbidden` response.
