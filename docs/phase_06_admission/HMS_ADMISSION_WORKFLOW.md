# HMS Enterprise Edition 2.4.0 — Admission & Enrollment Workflow Engine
**Module**: M2.1 Admission Lifecycle & Workflows  
**Document Ref**: HMS-DOC-ADM-002  

---

## 1. 15-Stage Application Lifecycle State Machine

The admission application lifecycle is modeled as a deterministic finite state machine with 15 verified states enforced by database `CHECK` constraints:

```mermaid
stateDiagram-v2
    [*] --> Draft: Save Incomplete Application
    Draft --> Draft: Edit Application Fields
    Draft --> Submitted: Formal Submission
    [*] --> Submitted: Direct Submission
    
    Submitted --> Initial_Screening: Intake Triage
    Initial_Screening --> Document_Verification: Scrutiny Desk
    Initial_Screening --> Rejected: Ineligible Criteria
    
    Document_Verification --> Eligibility_Review: All Documents Verified
    Document_Verification --> Rejected: Fraudulent / Missing Proofs
    
    Eligibility_Review --> Shortlisted: Cut-Off Satisfied
    Eligibility_Review --> Waitlisted: Quota Full / Borderline
    Eligibility_Review --> Rejected: Academic Cut-off Unmet
    
    Shortlisted --> Selected: Merit Board Finalization
    Selected --> Offer_Issued: Generation of Offer Letter
    Waitlisted --> Selected: Waitlist Clearance
    
    Offer_Issued --> Accepted: Candidate Acceptance
    Offer_Issued --> Declined: Candidate Decline
    Offer_Issued --> Waitlisted: Offer Expired (Seat Rolled Back)
    
    Accepted --> Approved: Administrative Sign-Off
    Approved --> Enrollment_Completed: Atomic Student Onboarding
    
    Draft --> Withdrawn: Voluntary Withdrawal
    Submitted --> Withdrawn: Voluntary Withdrawal
    Shortlisted --> Withdrawn: Voluntary Withdrawal
    Offer_Issued --> Withdrawn: Voluntary Withdrawal
    
    Enrollment_Completed --> [*]
    Rejected --> [*]
    Declined --> [*]
    Withdrawn --> [*]
```

---

## 2. Detailed Stage Specifications

| Stage | Allowed Transition Trigger | Required Roles | Enforced Pre-Conditions |
| :--- | :--- | :--- | :--- |
| **Draft** | `POST /api/v1/admissions` (`is_draft=true`) | Public / Candidate | Unique email/phone; minimum identity info saved. |
| **Submitted** | `POST /api/v1/admissions/{id}/submit` | Public / Candidate | Mandatory academic and guardian fields populated; terms accepted. |
| **Initial_Screening** | `POST /api/v1/admissions/{id}/decision` | Admission Officer, Clerk | Duplicate detection scan checked. |
| **Document_Verification** | `POST /api/v1/admissions/documents/{id}/verify`| Hostel Clerk, Admission Staff | ID proof, marksheets, medical certificate inspected. |
| **Eligibility_Review** | `POST /api/v1/admissions/{id}/evaluate-eligibility` | Automated / Reviewer | All required documents flagged as `Verified`. |
| **Shortlisted** | `POST /api/v1/admissions/merit-reviews` | Admission Committee | Merit reviews recorded; normalized score >= 50.0%. |
| **Selected** | `POST /api/v1/admissions/{id}/decision` | Chief Warden, Admission Officer | Campus/hostel capacity confirmed; SoD verified. |
| **Waitlisted** | `POST /api/v1/admissions/{id}/decision` | Admission Officer | Borderline merit score or target quota reached. |
| **Offer_Issued** | `POST /api/v1/admissions/{id}/offer` | Admission Officer, Super Admin | Application status is `Selected` or `Approved`. Time-bound validity (e.g., 14 days) set. |
| **Accepted** | `POST /api/v1/admissions/accept-offer` | Candidate | Valid offer token matching candidate email before expiry timestamp. |
| **Declined** | `POST /api/v1/admissions/decline-offer` | Candidate | Mandatory decline reason provided; releases reserved bed quota. |
| **Enrollment_Completed**| `POST /api/v1/admissions/{id}/enroll` | Admission Officer, Super Admin | Single ACID transaction creates `students`, `users`, `user_roles`, and audit records. |
| **Withdrawn** | `POST /api/v1/admissions/{id}/withdraw` | Candidate / Staff | Candidate explicitly requests cancellation; reason captured. |

---

## 3. Maker-Checker Separation of Duties (SoD) Protocol

To guarantee institutional integrity under TQM guidelines:
1. **Maker Phase**:
   - The document verifier (e.g., `hostel_clerk`) uploads document verification logs, notes physical discrepancies, and signs off on document authenticity.
   - The merit reviewer (e.g., `admission_assistant`) enters academic scores and interview ratings.
2. **Checker Phase**:
   - The decision maker (e.g., `admission_officer` or `chief_warden`) reviews the synthesized Dossier.
   - Self-approval restriction prevents any user from approving an application if they served as the sole reviewer.
3. **Audit Trail**:
   - Every status transition logs `user_id`, `username`, `action`, `entity_name`, and timestamp in `audit_logs`.
