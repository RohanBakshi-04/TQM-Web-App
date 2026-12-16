# Housekeeping Task Lifecycle & Operational Workflow (Module 4.7 - Phase 22)
## Enterprise Hostel Management System (HMS)

---

## 1. Task Lifecycle State Machine

The cleaning task lifecycle enforces strict operational gates, quality audits, and rework management:

```mermaid
stateDiagram-v2
    [*] --> Scheduled: Schedule Run / Manual Create
    Scheduled --> Assigned: Staff or Team Assigned
    Assigned --> Accepted: Cleaner Acknowledges
    Accepted --> In_Progress: Cleaner Starts Work
    Assigned --> In_Progress: Direct Start
    In_Progress --> Completed: Work Execution Finished
    Completed --> Awaiting_Inspection: Inspection Requested
    Completed --> Verified: Direct Verification (Supervisor)
    Awaiting_Inspection --> Verified: Inspection Passed (Score >= 70%)
    Awaiting_Inspection --> Rework_Required: Inspection Failed (Defects)
    Completed --> Rework_Required: Immediate Rejection
    Rework_Required --> In_Progress: Rework Commenced
    Scheduled --> Cancelled: Cancelled by Admin
    Assigned --> Cancelled: Cancelled by Admin
    Verified --> [*]
    Cancelled --> [*]
```

### State Transitions Table

| Current Status | Allowed Next Statuses | Action / Trigger |
| :--- | :--- | :--- |
| **Scheduled** | `Assigned`, `Cancelled` | Supervisor assigns team or cleaner |
| **Assigned** | `Accepted`, `In_Progress`, `Cancelled` | Cleaner accepts or starts work |
| **Accepted** | `In_Progress`, `Cancelled` | Cleaner commences work |
| **In_Progress** | `Completed`, `Awaiting_Inspection`, `Cancelled` | Cleaner finishes tasks and fills checklist |
| **Completed** | `Awaiting_Inspection`, `Verified`, `Rework_Required` | QA audit initiated |
| **Awaiting_Inspection**| `Verified`, `Rework_Required` | Inspection score recorded |
| **Rework_Required** | `In_Progress`, `Cancelled` | Cleaner resumes to rectify defects |
| **Verified** | *Terminal* | Certified clean; location marked `Inspected_Clean` |
| **Cancelled** | *Terminal* | Erroneous or superceded task |

---

## 2. Poka-Yoke Quality Gates & Inspection Scoring

1. **Cleanliness Scoring Scale**: 0.0 to 100.0
   - $\ge 85.0$: `Pass` (Excellent)
   - $70.0 - 84.9$: `Conditional_Pass` (Acceptable with minor comments)
   - $< 70.0$ or Critical Failure: `Rework_Required` / `Fail`
2. **Defect Tracking**:
   - Captures text/JSON of defects identified (e.g. dust, spillage, odor).
   - Specifies corrective instructions and rework deadline.
   - Automatically increments `cleaning_tasks.rework_count`.
3. **SoD Enforcement**:
   - `SOD_HOUSEKEEPING_SELF_INSPECTION` guarantees independent oversight.

---

## 3. Hygiene Complaint Resolution Flow

```mermaid
sequenceDiagram
    participant Student as Resident / Student
    participant System as HMS Housekeeping Engine
    participant Warden as Supervisor / Warden
    participant Cleaner as Housekeeping Staff

    Student->>System: Submit Hygiene Complaint (Dirty Washroom, Overflowing Bin)
    System->>System: Anti-duplicate Check (24h window)
    System->>System: Calculate SLA Deadline based on priority
    System->>Warden: Alert New Complaint & Triage
    Warden->>Cleaner: Dispatch Cleaning Task (Linked to Complaint)
    Cleaner->>System: Start Cleaning & Execute Checklist
    Cleaner->>System: Mark Completed
    Warden->>System: Inspect & Verify Area
    Warden->>System: Resolve Complaint (Resolution notes)
    System->>Student: Notification: Complaint Resolved & Inspected Clean
```
