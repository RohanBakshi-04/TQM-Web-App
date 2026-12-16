# HMS Enterprise Edition v2.4.0 — Employee Lifecycle Workflow Guide

## Complete Employee Lifecycle Workflow Architecture

---

### 1. Lifecycle Overview

The HMS Employee Lifecycle spans eight interconnected operational stages, ensuring rigorous institutional governance, transparent career progression, and complete regulatory compliance:

```
+---------------------------------------------------------------------------------------------------+
|                                  EMPLOYEE LIFECYCLE PIPELINE                                      |
+---------------------------------------------------------------------------------------------------+
|  1. Requisition & Approval    -->   HMS-REQ-YYYYMM-XXXXXX (Dept Head -> Registrar -> Published)   |
|  2. Application & Evaluation  -->   HMS-APP-YYYYMM-XXXXXX (10 Pipeline Stages, Multi-Round Scoring)|
|  3. Formal Offer & Acceptance -->   Compensation in Paise, Target Joining Date                     |
|  4. Digital Onboarding        -->   HMS-ONB-YYYYMM-XXXXXX (JSON Checklist, Facility Allocation)    |
|  5. Active Employment Master  -->   EMP-YYYYMM-XXXXXX (Service Record, Contracts, Statutory Docs)  |
|  6. Mobility & Development    -->   Transfers (HMS-TRF-), Promotions (HMS-PRM-), Training (HMS-TRN-)|
|  7. Performance Appraisal     -->   HMS-PERF-YYYY-XXXXXX (Self -> Supervisory -> Final Grade)     |
|  8. Separation & Clearance    -->   HMS-EXIT-YYYYMM-XXXXXX (7 Functional Area Clearances, Relieved)|
+---------------------------------------------------------------------------------------------------+
```

---

### 2. Stage-by-Stage Operational Procedures

#### Stage 1: Requisition & Vacancy Declaration
- **Initiator**: Department Head / Chief Warden / Operations Manager.
- **Workflow**: Requisition draft submitted with minimum/maximum experience, educational criteria, budget band in paise, and target hire date.
- **Approval Gate**: Campus Director or Registrar verifies vacancy against institutional sanctioned strength. Status progresses: `Draft` $\rightarrow$ `Submitted` $\rightarrow$ `Approved` $\rightarrow$ `Published`.

#### Stage 2: Sourcing, Screening & Interviewing
- **Applicant Intake**: Resumes and profile data captured via direct application or portal referrals.
- **Screening & Interviews**: Candidates move through structured interview rounds (Screening, Technical, Behavioral, Management).
- **Evaluation Rubrics**: Interviewers record 1–5 ratings with hiring recommendations (`Advance`, `Select`, `Reject`, `On_Hold`).

#### Stage 3: Job Offer & Formal Acceptance
- **Offer Issuance**: Authorized HR manager issues formal offer letter specifying annual compensation in paise, probation duration, and reporting supervisor.
- **Stage Progression**: Status moves to `Offer_Issued` $\rightarrow$ `Accepted`.

#### Stage 4: Onboarding & Provisioning
- **Joining Formalities**: Onboarding record created (`HMS-ONB-`).
- **Checklist Verification**:
  1. Identity Verification (Aadhaar/Passport/Voter ID)
  2. Address Verification & Police Clearance
  3. Educational & Prior Experience Certificates
  4. Salary Bank Account Details & IFSC Verification
  5. ID Badge Issuance
  6. IT Access & Official Email Provisioning
  7. Hostel Quarters / Office Workstation Allocation
- **Completion**: Automatic employee master record creation upon checklist completion.

#### Stage 5: Employment Contracts & Renewals
- **Contract Governance**: Binding contracts (`HMS-CNT-`) with start/end dates, notice period days, and remuneration in integer paise.
- **Proactive Expiry Tracking**: Automated query filter flags contracts expiring within 60 days.
- **Renewal Flow**: Execution of salary revisions and period extensions.

#### Stage 6: Internal Mobility (Transfers & Promotions)
- **Transfers (`HMS-TRF-`)**: Movement across departments, campuses, hostels, or reporting hierarchy. Approval updates employee profile location and hierarchy.
- **Promotions (`HMS-PRM-`)**: Merit-based elevation with revised designation and compensation in paise.

#### Stage 7: Performance Evaluation & Continuous Development
- **Training Programmes (`HMS-TRN-`)**: Scheduling of compliance, safety, and operational workshops with attendance and completion scores.
- **Appraisal Cycles (`HMS-PERF-`)**: Structured self-evaluations, manager reviews, and committee finalization.

#### Stage 8: Employee Separation & Multi-Department Clearance
- **Exit Trigger**: Resignation, retirement, or contract completion logged (`HMS-EXIT-`).
- **Departmental Clearance Matrix**: Independent sign-offs across HR, Finance, IT, Security, Hostel Administration, Assets, and Department Head.
- **Final Settlement**: Verification of zero pending dues, issuance of relieving letter, and account deactivation without record loss.
