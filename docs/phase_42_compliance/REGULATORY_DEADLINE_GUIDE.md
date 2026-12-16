# REGULATORY DEADLINES & RENEWALS GUIDE

**Module Code:** M4.27  
**Audience:** Compliance Managers, Administrative Officers, Facility Wardens  

---

## 1. PURPOSE & ARCHITECTURE

Statutory licenses, NOCs, environmental clearances, and safety certificates possess fixed expiration dates. Lapsing on statutory renewals exposes the institution to immediate legal penalties, closure orders, or loss of university accreditation.

The **Regulatory Deadlines Subsystem (`regulatory_deadlines`)** tracks time-sensitive obligations and interfaces directly with the **Phase 38 Task & SLA Engine** and **Phase 36 Notification Engine** to guarantee proactive renewal execution.

---

## 2. DEADLINE ITEM TYPES

- `Certificate_Expiry`: Expiration of municipal, state, or statutory certificates (e.g., Fire NOC).
- `License_Renewal`: Periodic commercial or operational licenses (e.g., FSSAI Mess License).
- `Safety_Inspection`: Mandatory periodic engineering inspection (e.g., elevator load testing, water potability tests).
- `Periodic_Audit`: Required statutory or internal compliance reviews.
- `Policy_Review`: Annual institutional policy recertification.
- `Contract_Renewal`: Statutory compliance terms for external service contractors (e.g., security agency labor law affidavits).
- `Training_Renewal`: Mandatory staff certifications (e.g., first aid training, fire warden drills).
- `Statutory_Submission`: Annual reports required by educational regulators (e.g., AISHE, UGC Anti-Ragging compliance returns).

---

## 3. PROMPT 38 TASK ENGINE INTEGRATION

When a deadline record is created with `create_task_record = True`:
1. The system automatically creates a dispatched task in `task_records`.
2. Sets `source_module = 'Compliance'`, `source_record_type = 'Regulatory_Deadline'`.
3. Sets `task_category_id = 11` (`Compliance`).
4. Assigns the responsible user and department.
5. Sets `priority = 'High'`, `status = 'Open'`, and links the due date.
6. Stores the generated `linked_task_id` in `regulatory_deadlines` for end-to-end audit tracing.

---

## 4. CONSOLIDATED COMPLIANCE CALENDAR

The system aggregates all time-sensitive events into a single queryable calendar interface:
```http
GET /api/v1/compliance/calendar?start_date=2026-11-01&end_date=2026-12-31
```
Combines:
1. Scheduled Compliance Audits (`compliance_audits`)
2. Regulatory Deadlines and Certificate Renewals (`regulatory_deadlines`)
3. Obligation Review Milestones (`compliance_requirements`)

---

## 5. API SPECIFICATIONS

- **List Deadlines:** `GET /api/v1/compliance/deadlines?status=Pending&upcoming_days=30`
- **Create Deadline:** `POST /api/v1/compliance/deadlines`
- **Update / Renew Deadline:** `PUT /api/v1/compliance/deadlines/{id}`
- **Retrieve Calendar:** `GET /api/v1/compliance/calendar`
