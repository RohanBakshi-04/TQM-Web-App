# HMS Enterprise Edition v2.4.0 — Human Resource & Employee Lifecycle Management

## Module 4.1 / Phase 16 Architectural Specification

---

### Executive Summary

The **Human Resource Management (HRM) and Employee Lifecycle Management Module** establishes a centralized, enterprise-grade workforce governance system for the Hostel Management System (HMS) Enterprise Edition v2.4.0. It bridges academic institutional administration with operational hostel execution, providing complete coverage across the entire employee lifecycle—from recruitment requisitioning and candidate evaluation through onboarding, contracts, internal transfers, merit promotions, statutory document compliance, professional development, 360-degree performance appraisal, confidential employee relations, and multi-department separation clearances.

---

### Core Architectural Principles

1. **Centralized Employee Master (`employee_profiles`)**:
   - Bridges the primary `users` authentication table and existing `staff_profiles` (78 seeded staff members).
   - Enforces strict segregation of duties between operational job designations (e.g. Senior Warden, Mess Supervisor, Chief Accountant) and system RBAC roles (`superadmin`, `admin`, `accountant`, `warden`, `manager`, etc.).
   - Tracks 8 employment categories (`Permanent`, `Contractual`, `Temporary`, `Part_Time`, `Full_Time`, `Visiting`, `Outsourced`, `Intern`), 7 employment statuses (`Active`, `On_Probation`, `Notice_Period`, `Suspended`, `On_Leave`, `Separated`, `Archived`), and 4 probation statuses (`Under_Probation`, `Confirmed`, `Extended`, `Waived`).

2. **Full-Spectrum Recruitment & Talent Acquisition**:
   - Structured job requisitions with unique numbering (`HMS-REQ-YYYYMM-XXXXXX`), multi-tier approval workflows (`Draft` $\rightarrow$ `Submitted` $\rightarrow$ `Approved` $\rightarrow$ `Published` $\rightarrow$ `Closed`).
   - Candidate application tracking (`HMS-APP-YYYYMM-XXXXXX`) across 10 defined pipeline stages with resume links, experience tracking, and offer generation with financial compensation in integer paise.
   - Multi-round interview coordination with structured rubrics, 1–5 scoring, and hiring recommendations (`Advance`, `Select`, `Reject`, `On_Hold`).

3. **Digital Onboarding & Institutional Joining**:
   - Pre-joining and day-one checklists (`HMS-ONB-YYYYMM-XXXXXX`) serialized in JSON schema with real-time verification status across identity, police verification, hostel quarter allotment, IT workstation allocation, and signed code of conduct.
   - Automatic conversion of accepted candidates into verified employee records without duplicating authentication identities.

4. **Contractual Governance & Merit Mobility**:
   - Legally structured employment contracts (`HMS-CNT-YYYYMM-XXXXXX`) with term tracking, base salary in integer paise, and proactive expiry alert monitoring (default 60-day horizon).
   - Internal mobility governance with internal transfers (`HMS-TRF-YYYYMM-XXXXXX`) across campus, hostel, department, and reporting hierarchy, and promotional tracks (`HMS-PRM-YYYYMM-XXXXXX`) with designation updates and salary revisions.

5. **Document Verification & Privacy Compliance**:
   - Secure encrypted document repository (`HMS-DOC-YYYYMM-XXXXXX`) covering 11 statutory categories with maker-checker verification workflows.

6. **Capacity Building & Performance Appraisals**:
   - Professional development tracking (`HMS-TRN-YYYY-XXXXXX`) with participant enrollment, attendance verification, and assessment scoring.
   - Comprehensive performance cycles (`HMS-PERF-YYYY-XXXXXX`) supporting self-appraisals, supervisory evaluations, recommendation flags, and HR finalization.

7. **Employee Relations, Grievances & Discipline**:
   - Confidential grievance submission (`HMS-GRV-YYYYMM-XXXXXX`) with independent investigator assignment and resolution tracking.
   - Disciplinary incident documentation (`HMS-DISC-YYYYMM-XXXXXX`) with formal hearing records and structured administrative actions.

8. **Multi-Department Separation Clearance**:
   - Multi-department clearance matrix (`HMS-EXIT-YYYYMM-XXXXXX`) mandating sign-offs across 7 institutional units (`HR`, `Finance`, `IT`, `Security`, `Hostel_Administration`, `Assets_Inventory`, `Department_Head`).
   - Hard validation preventing exit finalization while clearances remain pending, followed by account deactivation preserving historical service records.

---

### Database Schema Map

The module introduces 17 normalized SQLite tables integrated via foreign keys with zero database integrity violations:

```
[institutions] ----< [campuses] ----< [hostels]
                            |              |
                            v              v
[departments] --------< [employee_profiles] >-------- [designations]
                             |         ^
        +--------------------+         +--------------------+
        |                    |                              |
        v                    v                              v
[employment_contracts]  [employee_transfers]      [employee_promotions]
        |                    |                              |
        v                    v                              v
[employee_documents]    [training_participants]   [performance_reviews]
        |                    |                              |
        v                    v                              v
[employee_grievances]   [employee_disciplinary]   [employee_exits]
                                                            |
                                                            v
                                                  [employee_exit_clearances]
```
