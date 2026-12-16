# Scholarship Eligibility Evaluation & Approval Workflow Guide

## 1. Eligibility Rule Evaluation Engine

The **Scholarship Eligibility Engine** performs programmatic checks against academic, financial, and attendance records before allowing a student application to advance to review.

### 1.1 Evaluated Criteria Matrix

| Criterion | Rule Field | Evaluation Mechanism | Failure Action |
| :--- | :--- | :--- | :--- |
| **Minimum CGPA** | `min_cgpa` | Compares student current CGPA against programme threshold (e.g., $\ge 8.5$). | Immediate Ineligibility Flag |
| **Attendance %** | `min_attendance` | Evaluates overall hostel/mess attendance percentage (e.g., $\ge 80.0\%$). | Immediate Ineligibility Flag |
| **Annual Family Income** | `max_family_income_paise` | Verifies submitted income against scheme upper ceiling (e.g., $\le ₹3,00,000$). | Ineligible for Need-Based |
| **Course Eligibility** | `eligible_courses` | Matches student enrolled programme (`B.Tech`, `M.Tech`, etc.) against allowed array. | Scheme Mismatch Flag |
| **Gender Restriction** | `gender` | Restricts specialized schemes (e.g., Women in STEM) to eligible applicants. | Ineligibility Flag |
| **Disciplinary Standing** | Active Violations | Checks `disciplinary_actions` for active suspensions or probation. | Automatic Disqualification |

---

## 2. Multi-Tier Application Lifecycle

```
[Draft / Form Submission]
          │
          ▼
     [Submitted] ───────────────► (Duplicate Check: Rejects if Active App Exists)
          │
          ▼
   [Under Review] ──────────────► (Document Verification: Verified / Resubmission / Rejected)
          │
          ├───► [Rejected] (with mandatory rejection_reason)
          │
          ▼
     [Approved] ────────────────► (Formal Award Generation: HMS-SCH-AWD-YYYYMM-XXXXXX)
          │
          ├────────────────────────┬────────────────────────┐
          ▼                        ▼                        ▼
[Disbursement Method A]   [Disbursement Method B]   [Academic Progression]
(Invoice Credit Offset)    (Bank Payout / UTR)       (Annual Renewal Check)
```

---

## 3. Maker-Checker Segregation & Approval Policy

To prevent fraud and maintain institutional compliance:
1. **No Self-Approval**: A system user linked to a student account cannot approve their own scholarship application (`student_user_id == approver_user_id` raises a 403 Forbidden).
2. **Reviewer Assignment**: Reviewers can be explicitly assigned via `/applications/{id}/assign-reviewer`.
3. **Mandatory Audit Records**: Every stage transition records `reviewed_by_user_id`, `reviewed_at`, `approved_by_user_id`, `approved_at`, and corresponding comments.

---

## 4. Academic Renewal & Progression Tracking

For multi-year scholarship schemes:
- **Progression Check**: The engine verifies that the student has progressed into the subsequent academic year and semester.
- **Maintenance Threshold**: Enforces maintenance CGPA (e.g., $\ge 8.0$) and attendance ($\ge 75\%$).
- **Traceable Award Creation**: Approval of a renewal request creates a distinct new `scholarship_awards` record referencing the `original_award_id` while preserving historical records.
