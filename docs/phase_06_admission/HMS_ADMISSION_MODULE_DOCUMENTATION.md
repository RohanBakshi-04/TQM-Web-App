# HMS Enterprise Edition 2.4.0 — Admission, Application & Enrollment Management Module Documentation
**Module Code**: M2.1 / Phase 06 of 60  
**Status**: Production-Ready / Fully Verified  
**Architecture**: Asynchronous FastAPI + SQLite WAL + Decoupled SPA  
**Target Stakeholders**: Applicants, Admission Officers, Hostel Clerks, Wardens, Super Administrators  

---

## 1. Executive Summary & Objective

The **Admission, Application & Enrollment Management Module (M2.1)** represents Phase 06 of the 60-phase enterprise transformation of the Hostel Management System (HMS). This module provides an end-to-end, auditable, and multi-tenant pipeline covering the entire applicant lifecycle:
1. **Institutional Admission Cycle Configuration**: Definition of intake windows, target seat quotas, application fees, eligibility criteria, and mandatory documentation policies.
2. **Online Applicant Scrutiny & Submission**: Public and authenticated multi-step application forms with draft autosaving, structured sequence tracking (`HMS-ADM-{YEAR}-{SEQ:06d}`), and voluntary withdrawal.
3. **Duplicate Detection Engine**: High-fidelity detection across applicant email, phone, Aadhaar/national ID, and existing enrolled student records with automated scoring and staff disposition tracking.
4. **Document Intake & Verification Lifecycle**: Cryptographic SHA-256 integrity verification, multi-document scrutiny, rejection reason categorization, and document-level audit history.
5. **Separation of Duties (SoD) & Maker-Checker Eligibility**: Autonomous pre-qualification evaluation, multi-reviewer scoring matrices, normalized ranking, and strict SoD enforcement between document screeners and approval authorities.
6. **Quota & Capacity Guards**: Real-time validation preventing over-admission across institutional campuses, hostels, and room tiers.
7. **Official Admission Offer Management**: Time-bounded digital offer issuance with cryptographically secure tokens, expiration management, applicant acceptance, and formal decline reasons.
8. **Atomic Student Enrollment Conversion**: Single-transaction conversion transforming an accepted applicant into an active enrolled student with automatic user credentials, student master record, guardian linkages, bed allocation readiness, and comprehensive audit telemetry.

---

## 2. Core Functional Components

```mermaid
flowchart TD
    A["Online Applicant"] -->|"Draft Autosave / Submit"| B["admission_applications"]
    B -->|"Deduplication Engine"| C{"Duplicate Check"}
    C -->|"Suspected Duplicate"| C1["Duplicate Flagged / Staff Review Queue"]
    C -->|"Unique"| D["Document Verification Stage"]
    D -->|"Clerk / Staff Review"| E["admission_documents"]
    E -->|"Passed"| F["Eligibility & Merit Review"]
    F -->|"Reviewer Scoring"| G["admission_merit_reviews"]
    G -->|"Selection Board (Maker-Checker)"| H{"Decision"}
    H -->|"Waitlist"| I["Waitlist Queue"]
    H -->|"Rejected"| J["Formal Rejection Notice"]
    H -->|"Approved"| K["Admission Offer Issuance"]
    K -->|"Time-Bound Token"| L{"Applicant Response"}
    L -->|"Declined / Expired"| M["Seat Released / Waitlist Promotion"]
    L -->|"Accepted"| N["Atomic Student Enrollment Transaction"]
    N -->|"Database Commit"| O["students / users / user_roles / audit_logs"]
```

### 2.1 Admission Cycle Governance
Admission cycles (`admission_cycles`) partition the application cohort into institutional intake windows. Each cycle enforces:
- `institution_id` & `campus_id` scoping.
- Start and end dates with `application_close_date` and `offer_expiry_days`.
- Maximum capacity quota (`max_capacity`) and allocated count tracking (`enrolled_count`).
- Status state machine: `Draft` -> `Open` -> `Closed` -> `Archived`.

### 2.2 Deduplication Engine
The deduplication engine executes a multi-attribute scan against both pending applications and existing active students:
- Exact email matching.
- Exact phone number matching.
- National ID / Registration number matching.
- Applicant name and date-of-birth fuzzy reconciliation.
- Flags records without disruptive hard-blocks, preserving staff discretion via `duplicate_review_notes`.

### 2.3 Maker-Checker Separation of Duties
To eliminate administrative bias and ensure regulatory compliance:
- **Maker**: Hostel Clerk or Document Verifier inspects physical/digital uploads, approves or rejects individual certificates, and assigns verified status.
- **Checker**: Chief Warden or Admission Officer reviews composite merit scores, assesses campus capacity, and executes final approval or waitlisting decisions.
- **Self-Approval Guard**: An admission officer cannot approve an application if they served as the sole document verifier or reviewer when SoD rules are active.

---

## 3. Database Architecture & Schema Integrity

The module operates within the 165-table enterprise SQLite WAL database schema. The table hierarchy preserves all 250 active baseline students and 250 occupied beds without modification:
- `admission_cycles`: Governs academic cycles, quotas, dates, and application fees.
- `admission_applications`: Tracks complete application metadata across 15 distinct lifecycle states.
- `admission_documents`: Stores uploaded credentials, SHA-256 hashes, verification flags, and rejection notes.
- `admission_merit_reviews`: Records multi-evaluator criteria scores, weightings, and timestamps.

Full schema details, table indexes, and foreign key relations are documented in [HMS_ADMISSION_DATABASE_SCHEMA.md](file:///docs/phase_06_admission/HMS_ADMISSION_DATABASE_SCHEMA.md).
