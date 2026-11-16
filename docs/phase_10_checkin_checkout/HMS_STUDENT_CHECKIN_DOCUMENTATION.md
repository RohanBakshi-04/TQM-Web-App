# HMS Student Check-In & Physical Verification Documentation

## 1. Overview & Objective
The Student Check-In Management subsystem in Hostel Management System (HMS) Enterprise Edition v2.4.0 governs the formal reception, credential audit, physical verification, and room handover for admitted residents. It bridges the gap between administrative allocation and active physical occupancy, enforcing a strict 11-point Poka-Yoke verification checklist.

## 2. Check-In Lifecycle & Reference Numbers
Each check-in record is assigned an immutable, sequentially generated reference code following the enterprise format:
`HMS-CHK-YYYYMM-XXXXXX` (e.g., `HMS-CHK-202611-A1140B`).

### Check-In States
- `Scheduled`: Student has an upcoming check-in appointment with designated arrival window.
- `Arrived`: Student is physically present at the hostel reception desk.
- `Verified`: All mandatory verification checklist items have been validated by the intake officer.
- `Completed`: Handover confirmed, keys delivered, welcome pack issued, and room allocation synchronized.
- `Cancelled`: Appointment retracted or cancelled due to non-arrival or withdrawal.

## 3. The 11-Point Verification Checklist
To eliminate defects during student onboarding, HMS seeds 11 granular verification items for every check-in record:
1. `student_identity`: Identity & Biometric Verification (Mandatory).
2. `photograph`: Profile Photograph & Visual Verification (Mandatory).
3. `admission_confirmation`: Official University Admission Letter (Mandatory).
4. `student_id_card`: Institutional ID Card Issuance & Activation (Mandatory).
5. `guardian_info`: Parent/Guardian Contact & Emergency Proof (Mandatory).
6. `allocation_verification`: Formal Room & Bed Allotment Order (Mandatory).
7. `required_documents`: Anti-ragging affidavit, medical fitness certificate, code of conduct (Mandatory).
8. `fee_payment`: Hostel Accommodation Fee & Security Deposit Receipt (Mandatory).
9. `room_readiness`: Housekeeping, Cleanliness, & Operational Readiness (Mandatory).
10. `bed_readiness`: Bed Frame, Mattress, & Wardrobe Lock Operationality (Mandatory).
11. `inventory_handover`: Physical Room Key & Fixture Receipt (Mandatory).

## 4. Arrival Types Supported
- `Scheduled`: Pre-booked slot during designated semester intake waves.
- `Walk-in`: Unscheduled immediate intake during orientation week.
- `Early`: Early arrival authorized for sports, research, or international orientation.
- `Delayed`: Permitted late arrival with approved justification.

## 5. Allocation & Occupancy Synchronization
Upon final check-in confirmation (`POST /api/v1/clearance/checkins/{id}/confirm`):
1. `checkin_status` transitions to `Completed`.
2. `actual_checkin_time` is stamped with the authoritative UTC timestamp.
3. `room_allocations.checkin_date` is atomically synchronized.
4. An immutable audit record is committed to the central audit log.
