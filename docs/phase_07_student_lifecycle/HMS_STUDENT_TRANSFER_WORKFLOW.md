# Multi-Tier Student Transfer Management SOP

## 1. Transfer Classifications
The system manages 5 tiers of student transfers via `student_transfers`:
1. **Campus Transfer**: Relocation between physical campuses within the same university system.
2. **Hostel Transfer**: Relocation from one hostel facility to another within or across campuses.
3. **Department Transfer**: Lateral shift between academic departments.
4. **Programme Transfer**: Migration across academic degree programs.
5. **Institutional Transfer**: Inter-institutional student migration.

## 2. Lifecycle States of a Transfer Request
- `Pending`: Request registered by student, guardian, or academic advisor with supporting justification.
- `Under_Review`: Academic and hostel administrations verify eligibility and capacity footprints.
- `Approved`: Transfer approved; target campus/department mutated on student master record.
- `Rejected`: Transfer declined with mandatory documented reason.
- `Completed`: Handover and room reallocation successfully finalized.

## 3. Automatic Master Record Synchronization
Upon approval of a Campus Transfer:
- `students.campus_id` is updated to `to_campus_id`.
- If an active room allocation exists in the previous hostel, it is flagged for vacation/reallocation.
- Lifecycle event `Transfer_Approved` is recorded in `student_lifecycle_events`.
