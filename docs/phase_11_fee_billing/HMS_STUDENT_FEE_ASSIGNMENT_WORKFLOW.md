# HMS Enterprise Edition — Student Fee Assignment Workflow

## 1. Purpose & Responsibilities
The Student Fee Assignment Engine links enrolled students with their applicable fee structures based on academic programme, semester, hostel, and room type.

## 2. Assignment Modes
1. **Individual Assignment**: Manual assignment for special cases or mid-semester admissions via `POST /api/v1/billing/assignments`.
2. **Bulk Assignment**: Batch assignment across an entire student cohort via `POST /api/v1/billing/assignments/bulk` with filters for campus, programme, academic year, and student IDs.

## 3. Poka-Yoke Duplicate Prevention
Before creating an assignment:
- The system verifies the student is in an `Active` or `On Leave` state.
- The system verifies the fee structure is active.
- The system checks `student_fee_assignments` for an existing active record matching `(student_id, fee_structure_id, academic_year)`.
- If a match is found, creation is rejected with `409 Conflict`.

## 4. Assignment Identifier Specification
All assignments receive a deterministic, human-readable reference:
`HMS-SFA-YYYYMM-XXXXXX`
