# Graduation, Voluntary Withdrawal & Exit Management SOP

## 1. Exit Categories
Student institutional departures are categorized into 4 distinct types:
1. **Graduation**: Successful completion of academic degree requirements.
2. **Voluntary Withdrawal**: Student-initiated withdrawal (medical, personal, relocation).
3. **Expulsion**: Institutional disciplinary expulsion.
4. **Deceased**: Formal termination of enrollment due to demise.

## 2. Multi-Department Clearance Architecture
No student exit can be finalized until all 5 institutional departments submit formal clearance:
1. **Hostel Clearance**: Room inventory handover, key return, damage assessment settled.
2. **Finance Clearance**: All invoices, tuition fees, and mess dues paid in full (balance = 0).
3. **Inventory Clearance**: Lab equipment, sports gear, and institutional assets returned.
4. **Library Clearance**: Books, journals, and digital assets returned with zero overdue fines.
5. **Security Clearance**: Campus biometric pass, smart card, and parking tags surrendered.

## 3. Bed Inventory Release & Record Preservation
Upon exit approval (`POST /api/v1/students/exits/{exit_id}/finalize`):
1. **Automatic Bed De-allocation**:
   - Active row in `room_allocations` is set to `allocation_status = 'Vacated'` and `end_date = CURRENT_DATE`.
   - The associated bed in `beds` table is automatically set to `status = 'Available'`.
2. **Absolute Record Preservation**:
   - The student record in `students` is updated to `Graduated`, `Withdrawn`, or `Expelled`.
   - **Student rows are NEVER deleted**, preserving historical cohort analytics, audit logs, and academic transcripts permanently.
