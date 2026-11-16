# Academic Progression & Bulk Promotion Workflow SOP

## 1. Individual Student Progression
Administrators can promote or hold an individual student via `POST /api/v1/students/{student_id}/progression`.

### Progression Decisions:
- `Promoted`: Student advances to next semester/academic year.
- `Held`: Student repeats semester due to academic deficiency or attendance shortage.
- `Conditional`: Provisional progression pending supplementary examinations.
- `Discontinued`: Student ceases academic advancement.

## 2. Bulk Academic Promotion Workflow
The bulk promotion engine automates cohort-wide progression while ensuring zero integrity violations.

### Two-Phase Execution:
1. **Phase 1: Preview & Eligibility Diagnostics (`POST /api/v1/students/progression/bulk-preview`)**:
   - Queries all active students in the specified institutional scope (`institution_id`, `campus_id`, `from_academic_year`, `from_semester`).
   - Identifies eligible students and flags held students (e.g., unpaid fee blocks, disciplinary holds, attendance shortage).
   - Generates summary diagnostics without modifying database state.
2. **Phase 2: Atomic Execution (`POST /api/v1/students/progression/bulk-execute`)**:
   - Creates a unique batch record in `promotion_batches` (`PROMO-YYYYMM-XXXXXX`).
   - Atomically updates `students.academic_year` and `students.semester`.
   - Inserts progression logs into `student_progression_history` for each student.
   - Records corresponding immutable events in `student_lifecycle_events`.
   - Rolls back transaction atomically if any error occurs.
