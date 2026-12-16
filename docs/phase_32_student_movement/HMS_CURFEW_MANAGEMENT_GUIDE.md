# Curfew Policy & Violation Management Guide
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Quality Goal:** Q05 — Configurable Curfew Enforcement & Multi-Stage Adjudication  

---

## 1. Configurable Curfew Policies

Curfew policies in `curfew_policies` provide granular temporal rules across weekdays, weekends, exams, and student risk profiles.

### Default Seeded Policies
1. **Standard Weekday Curfew (`STANDARD_WEEKDAY`)**:
   - Applicable Days: `Monday,Tuesday,Wednesday,Thursday,Friday`
   - Curfew Time: `21:30:00` (9:30 PM)
   - Grace Period: `15 minutes`
2. **Weekend Extended Curfew (`WEEKEND_CURFEW`)**:
   - Applicable Days: `Saturday,Sunday`
   - Curfew Time: `22:30:00` (10:30 PM)
   - Grace Period: `20 minutes`
3. **Examination Quiet Hours Curfew (`EXAM_PERIOD_CURFEW`)**:
   - Applicable Days: `Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday`
   - Curfew Time: `20:00:00` (8:00 PM)
   - Grace Period: `10 minutes`
4. **First-Year / High-Risk Student Curfew (`FRESHER_HIGH_RISK_CURFEW`)**:
   - Category: `First_Year`
   - Curfew Time: `20:30:00` (8:30 PM)
   - Grace Period: `10 minutes`

---

## 2. Violation Detection & Logging

When a student arrives at a campus gate past their authorized return window:
1. `delay_minutes` is calculated: `(return_time - authorized_return_until).total_minutes`.
2. If `delay_minutes > grace_period_minutes`:
   - Violation reference generated: `VIOL-CURFEW-YYYYMMDD-XXXX`
   - Row inserted into `curfew_violations` with:
     - `violation_type = 'Late_Return'`
     - `scheduled_return_time`, `actual_return_time`, and `delay_minutes`
     - `status = 'Pending_Review'`
   - Audit trail recorded.

---

## 3. Student Explanation & Warden Adjudication Workflow

```
[Violation Logged: Pending_Review]
             │
             ▼
[Student Submits Explanation]
(POST /api/v1/movement/violations/{id}/explain)
"Bus transit breakdown near highway flyover"
             │
             ▼
[Warden / Admin Adjudication]
(POST /api/v1/movement/violations/{id}/review)
             │
   ┌─────────┴───────────────────────┬─────────────────────────┐
   ▼                                 ▼                         ▼
[Exonerated_Excused]          [Warning_Issued]         [Disciplinary_Escalated]
(Genuine transit issue,       (First minor offense,     (Repeated late returns,
no disciplinary action)        advisory record saved)    disciplinary panel notified)
```

---

## 4. Background Overdue Sweep

The system provides automated detection for residents who departed campus but never returned before their return deadline:
- **API**: `POST /api/v1/movement/sweep-overdue`
- **Execution**: Scans all records with `movement_status = 'Checked_Out'` and `expected_return_time < current_timestamp`.
- **Action**: Transitions status to `Overdue`, increments accountability counters, and alerts security dispatch.
