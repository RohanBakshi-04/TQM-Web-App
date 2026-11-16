# HMS Enterprise Edition — Accommodation Database Schema Specification
**Module:** Phase 09 Accommodation Management  
**Version:** 2.4.0  
**Migration Number:** `039_m32_room_reservation_transfer_occupancy_management`  
**Total System Tables:** 183 Tables

---

## 1. Schema Overview
Migration 039 introduces 6 new production tables and enhances the core `room_transfers` table with comprehensive tracking attributes.

```mermaid
erDiagram
    room_reservations ||--o{ reservation_status_history : tracks
    room_reservations ||--o| room_allocations : converts_to
    room_transfers ||--o{ transfer_approval_history : logs
    room_allocations ||--o| checkin_confirmations : verifies
    accommodation_waitlist }o--|| hostels : queues_for
    occupancy_snapshots }o--|| hostels : snapshots
```

---

## 2. Table Specifications

### 2.1. `room_reservations`
Stores advance reservation records for rooms and beds.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `reservation_code` TEXT UNIQUE NOT NULL
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE RESTRICT
- `institution_id` INTEGER NULL REFERENCES `institutions(id)` ON DELETE SET NULL
- `campus_id` INTEGER NULL REFERENCES `campuses(id)` ON DELETE SET NULL
- `hostel_id` INTEGER NOT NULL REFERENCES `hostels(id)` ON DELETE RESTRICT
- `building_id` INTEGER NULL REFERENCES `buildings(id)` ON DELETE SET NULL
- `floor_id` INTEGER NULL REFERENCES `floors(id)` ON DELETE SET NULL
- `room_id` INTEGER NOT NULL REFERENCES `rooms(id)` ON DELETE RESTRICT
- `bed_id` INTEGER NOT NULL REFERENCES `beds(id)` ON DELETE RESTRICT
- `reservation_category` TEXT NOT NULL CHECK(`reservation_category` IN ('New Admission', 'Returning Student', 'Temporary', 'Priority', 'Special Accommodation', 'General'))
- `start_date` TEXT NOT NULL
- `end_date` TEXT NULL
- `expiration_date` TEXT NULL
- `status` TEXT NOT NULL DEFAULT 'Draft' CHECK(`status` IN ('Draft', 'Pending Approval', 'Approved', 'Confirmed', 'Waitlisted', 'Converted to Allocation', 'Rejected', 'Cancelled', 'Expired'))
- `priority` INTEGER NOT NULL DEFAULT 3
- `created_by_user_id` INTEGER NULL REFERENCES `users(id)` ON DELETE SET NULL
- `reviewed_by_user_id` INTEGER NULL REFERENCES `users(id)` ON DELETE SET NULL
- `reviewed_at` TIMESTAMP NULL
- `review_remarks` TEXT NULL
- `rejection_reason` TEXT NULL
- `cancellation_reason` TEXT NULL
- `allocation_id` INTEGER NULL REFERENCES `room_allocations(id)` ON DELETE SET NULL
- `notes` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.2. `reservation_status_history`
Full audit history of all reservation state transitions.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `reservation_id` INTEGER NOT NULL REFERENCES `room_reservations(id)` ON DELETE CASCADE
- `previous_status` TEXT NULL
- `new_status` TEXT NOT NULL
- `reason` TEXT NULL
- `changed_by_user_id` INTEGER NULL REFERENCES `users(id)` ON DELETE SET NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.3. `accommodation_waitlist`
Priority-ordered queue for oversubscribed hostels and room types.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `waitlist_code` TEXT UNIQUE NOT NULL
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE CASCADE
- `hostel_id` INTEGER NOT NULL REFERENCES `hostels(id)` ON DELETE CASCADE
- `preferred_room_type` TEXT NOT NULL
- `priority` INTEGER NOT NULL DEFAULT 3
- `status` TEXT NOT NULL DEFAULT 'Active' CHECK(`status` IN ('Active', 'Offered', 'Accepted', 'Declined', 'Cancelled', 'Expired'))
- `offered_bed_id` INTEGER NULL REFERENCES `beds(id)` ON DELETE SET NULL
- `offer_expires_at` TIMESTAMP NULL
- `decision_notes` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.4. `transfer_approval_history`
Audit log for multi-stage accommodation transfer reviews.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `transfer_id` INTEGER NOT NULL REFERENCES `room_transfers(id)` ON DELETE CASCADE
- `stage` TEXT NOT NULL
- `action` TEXT NOT NULL
- `reviewed_by_user_id` INTEGER NULL REFERENCES `users(id)` ON DELETE SET NULL
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.5. `occupancy_snapshots`
Periodic snapshots of bed and room occupancy for longitudinal reporting.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `snapshot_date` TEXT NOT NULL
- `institution_id` INTEGER NULL REFERENCES `institutions(id)` ON DELETE SET NULL
- `campus_id` INTEGER NULL REFERENCES `campuses(id)` ON DELETE SET NULL
- `hostel_id` INTEGER NOT NULL REFERENCES `hostels(id)` ON DELETE CASCADE
- `total_rooms` INTEGER NOT NULL
- `total_beds` INTEGER NOT NULL
- `occupied_beds` INTEGER NOT NULL
- `reserved_beds` INTEGER NOT NULL DEFAULT 0
- `available_beds` INTEGER NOT NULL
- `maintenance_beds` INTEGER NOT NULL DEFAULT 0
- `occupancy_rate_pct` REAL NOT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.6. `checkin_confirmations`
Physical check-in and room handover verification records.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `allocation_id` INTEGER NOT NULL REFERENCES `room_allocations(id)` ON DELETE CASCADE
- `actual_checkin_date` TEXT NOT NULL
- `verified_by_user_id` INTEGER NULL REFERENCES `users(id)` ON DELETE SET NULL
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

---

## 3. Performance & Index Optimization
Migration 039 provisions 10 performance indices:
- `idx_reservations_student` on `room_reservations(student_id)`
- `idx_reservations_bed` on `room_reservations(bed_id)`
- `idx_reservations_status` on `room_reservations(status)`
- `idx_reservations_dates` on `room_reservations(start_date, end_date)`
- `idx_reservations_expiry` on `room_reservations(status, expiration_date)`
- `idx_waitlist_hostel_status` on `accommodation_waitlist(hostel_id, status)`
- `idx_waitlist_student` on `accommodation_waitlist(student_id)`
- `idx_transfer_approval_transfer` on `transfer_approval_history(transfer_id)`
- `idx_occupancy_snapshot_date` on `occupancy_snapshots(snapshot_date, hostel_id)`
- `idx_checkin_allocation` on `checkin_confirmations(allocation_id)`
