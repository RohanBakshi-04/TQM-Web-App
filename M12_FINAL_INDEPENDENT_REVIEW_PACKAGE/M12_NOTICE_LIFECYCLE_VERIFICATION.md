# M1.2 — INSTITUTIONAL NOTICES & ANNOUNCEMENT LIFECYCLE VERIFICATION
**Milestone:** M1.2 — Institutional Governance & Administrative Management  
**Branch:** `feature/m12-institutional-governance`  
**Current Checkpoint:** `acaa131`  
**Quality Standard:** Total Quality Management (TQM) — Defect Prevention & Formal Traceability

---

## 1. Executive Summary

An audit of the institutional notice and announcement subsystem was performed to determine whether institutional notices represent a complete, end-to-end operational module or merely superficial notification dispatching.

The audit verified that notices operate through a comprehensive entity model backed by database tables `announcements`, `announcement_views`, and `announcement_roles`. The system supports a full administrative lifecycle including drafting, scheduling, audience filtering, emergency priorities, mandatory resident acknowledgements, view tracking, and archival.

---

## 2. Institutional Notice Lifecycle Architecture

```mermaid
flowchart LR
    A["Draft (Authoring)"] --> B["Scheduled (Time-locked)"]
    A --> C["Published (Active broadcast)"]
    B --> C
    C --> D["Acknowledged (Resident Sign-off)"]
    C --> E["Archived (Historical log)"]
```

### Operational Capabilities:
1. **Audience Targeting Engine:**
   - Targets across scopes: `All Users`, `All Students`, `Hostel Residents`, `Guardians`, `Roles`, and `Selected Users`.
   - Structural boundary filtering: Filters announcements by `target_hostel_id` and specific campus scopes, preventing information cross-contamination between unrelated hostels.
2. **Priority and Category Classification:**
   - Priority levels: `Low`, `Normal`, `High`, `Critical`, `Emergency`. Critical and emergency notices bypass client rate limits and pin to resident dashboards.
   - Categorization: `General Notice`, `Hostel Notice`, `Academic Notice`, `Fee Notice`, `Mess Notice`, `Maintenance Notice`, `Emergency Notice`, `Event Notice`.
3. **Mandatory Formal Acknowledgement:**
   - For high-stakes notices (e.g. fire drills, curfew changes, emergency maintenance), the system records student acknowledgements in `announcement_views` with `acknowledged_at` timestamps.
   - Prevents residents from claiming lack of notice for disciplinary or safety directives.
4. **Administrative Audit & View Metrics:**
   - Administrators can query `GET /api/v1/announcements/{id}/views` to view an itemized roster of students who viewed and formally acknowledged the directive.

---

## 3. Empirical Test Verification

The complete lifecycle was tested end-to-end via automated regression tests in [test_m12_governance_service_and_api.py](file:///c:/Users/nrgam/OneDrive/Documents/Desktop/Hostel%20Managment%20System%20TQM/Hostel%20Management%20System%20Web%20App/backend/tests/test_m12_governance_service_and_api.py#L608-L652):

| Stage | Action / Endpoint | Caller Role | HTTP Status | Response Verification |
| :--- | :--- | :--- | :--- | :--- |
| **1. Create** | `POST /api/v1/announcements` | `SUPER_ADMIN` | `201 Created` | Notice created with status `Draft`, assigned unique ID. |
| **2. Update** | `PUT /api/v1/announcements/{id}` | `SUPER_ADMIN` | `200 OK` | Title and content modified successfully. |
| **3. Publish** | `POST /api/v1/announcements/{id}/publish` | `SUPER_ADMIN` | `200 OK` | State transitions to `Published`; timestamp stamped. |
| **4. Acknowledge** | `POST /api/v1/announcements/{id}/acknowledge` | `STUDENT` | `200 OK` | Record created in `announcement_views` with timestamp. |
| **5. Audit Views** | `GET /api/v1/announcements/{id}/views` | `SUPER_ADMIN` | `200 OK` | Student's ID, username, and acknowledgement logged. |
| **6. Archive** | `POST /api/v1/announcements/{id}/archive` | `SUPER_ADMIN` | `200 OK` | Notice transitioned to `Archived`; hidden from active feed. |

---

## 4. Scope Isolation & Security Controls

1. **Unauthorized Mutations Blocked:**
   - Non-administrative roles (e.g. `STUDENT`, `PARENT`, `GUEST`) attempting `POST`, `PUT`, `publish`, or `archive` are rejected with `403 Forbidden` (`announcements.create`, `announcements.manage` required).
2. **Hostel Resident Filtering:**
   - When `target_audience == 'Hostel Residents'` and `target_hostel_id == 1`, residents belonging to Hostel #2 cannot fetch or acknowledge the announcement.
3. **Data Integrity:**
   - Cascading foreign keys ensure that when an announcement is decommissioned, orphaned records in `announcement_roles` and `announcement_views` are cleaned cleanly.

---

## 5. Sign-Off Verdict

**STATUS: VERIFIED & COMPLIANT**  
Institutional Notices are a fully integrated, enterprise-grade governance communications subsystem with verified multi-tier audience targeting, formal acknowledgement tracking, and database-backed scope isolation.
