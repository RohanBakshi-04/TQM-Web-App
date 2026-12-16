# HMS Enterprise Edition v2.4.0 — Performance Appraisal & Training Management Guide

## 360-Degree Appraisals, Evaluation Cycles, Capacity Building & Training Governance

---

### 1. Training & Professional Development Management

The HMS training system (`training_programmes` and `training_participants`) provides systematic workforce upskilling and mandatory compliance certification.

#### Categories of Training:
- `Safety`: Fire evacuation, hazardous material handling, disaster drills, CPR & first aid.
- `Compliance`: Prevention of Sexual Harassment (POSH), student anti-ragging protocols, data privacy.
- `Technical`: ERP maintenance ticketing, smart lock operations, electrical safety, plumbing diagnostics.
- `Soft_Skills`: Conflict de-escalation, student counseling, empathetic communication.
- `Internal` & `External`: Institutional orientation or specialized vendor certifications.

#### Training Programme Lifecycle:
1. **Creation**: Program defined with dates, maximum capacity, venue, and trainer details. Status starts as `Scheduled`.
2. **Participant Enrollment**: Employees enrolled individually or by department cohort. Initial status: `Enrolled`.
3. **Execution & Evaluation**: Following training delivery, participant attendance is logged (`Attended`, `Completed`, `Absent`, `Failed`) along with numerical `assessment_score` (0–100%). Scores $\ge 60\%$ are flagged as passed.

---

### 2. Performance Management Framework

Performance management operates through structured appraisal cycles (`performance_cycles`) with multi-stage review evaluations (`performance_reviews`).

#### Appraisal Cycle Architecture:
- `cycle_code`: Format `HMS-PERF-YYYY-XXXXXX` (e.g., `HMS-PERF-2026-A`).
- `cycle_name`: Descriptive title (e.g., *Annual Staff Performance Appraisal 2026-2027*).
- `start_date` & `end_date`: Calendar bounds.
- `status`: `Draft`, `Active`, `Evaluation_Open`, `Review_Period`, `Closed`.

#### 3-Stage Appraisal Review Workflow:
```
+-------------+      Self-Review      +-------------------+      Manager Review      +--------------------+      HR Review      +--------------+
|    Draft    |  -------------------> |   Self_Submitted  |  ----------------------> |  Manager_Reviewed  |  -----------------> |   Finalized  |
+-------------+                       +-------------------+                          +--------------------+                     +--------------+
```

1. **Stage 1 — Self-Assessment**:
   - Employee records accomplishments, self-rating (1.0 to 5.0), and operational challenges.
   - Status updates to `Self_Submitted`.
2. **Stage 2 — Supervisory / Manager Review**:
   - Direct reporting manager reviews self-submission, assigns supervisory rating (1.0 to 5.0), documents key strengths, identifies areas for improvement, and provides recommendations (`promotion_recommendation = Yes/No`).
   - Status updates to `Manager_Reviewed`.
3. **Stage 3 — Institutional Committee Finalization**:
   - HR / Registrar Committee reviews normalized scores across departments, confirms final weighted grade (A+, A, B+, B, C, D), and authorizes merit increments.
   - Status updates to `Finalized`.
