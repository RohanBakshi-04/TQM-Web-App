# Student Lifecycle Database Schema Specification (Migration 037)

## 1. Overview
Migration `037_m22_student_lifecycle_progression_exit` expanded the HMS database from 165 to **173 tables**.

## 2. Tables & Schema Definitions

### 1. `student_status_history`
Tracks every status transition across the 15 supported lifecycle states.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `previous_status` TEXT NULL
- `new_status` TEXT NOT NULL
- `effective_date` TEXT NOT NULL
- `reason` TEXT NOT NULL
- `remarks` TEXT NULL
- `changed_by_user_id` INTEGER NULL REFERENCES users(id) ON DELETE SET NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2. `promotion_batches`
Tracks cohort-level bulk promotion runs.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `batch_code` TEXT UNIQUE NOT NULL
- `institution_id` INTEGER NOT NULL REFERENCES institutions(id)
- `campus_id` INTEGER NULL REFERENCES campuses(id)
- `from_academic_year` TEXT NOT NULL
- `to_academic_year` TEXT NOT NULL
- `from_semester` INTEGER NOT NULL
- `to_semester` INTEGER NOT NULL
- `total_candidates` INTEGER NOT NULL DEFAULT 0
- `promoted_count` INTEGER NOT NULL DEFAULT 0
- `held_count` INTEGER NOT NULL DEFAULT 0
- `promoted_by_user_id` INTEGER NULL REFERENCES users(id)
- `status` TEXT NOT NULL DEFAULT 'Executed'
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 3. `student_progression_history`
Records academic standing, credit, and GPA history per student semester.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `batch_id` INTEGER NULL REFERENCES promotion_batches(id) ON DELETE SET NULL
- `from_academic_year` TEXT NOT NULL
- `to_academic_year` TEXT NOT NULL
- `from_semester` INTEGER NOT NULL
- `to_semester` INTEGER NOT NULL
- `decision` TEXT NOT NULL CHECK(decision IN ('Promoted', 'Held', 'Conditional', 'Discontinued'))
- `effective_date` TEXT NOT NULL
- `decision_by_user_id` INTEGER NULL REFERENCES users(id)
- `credits_completed` REAL DEFAULT 0.0
- `gpa_score` REAL DEFAULT 0.0
- `remarks` TEXT NULL
- `hold_reason` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 4. `student_transfers`
Manages multi-tier student transfer requests and approvals.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `transfer_number` TEXT UNIQUE NOT NULL
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `transfer_type` TEXT NOT NULL CHECK(transfer_type IN ('Campus', 'Hostel', 'Department', 'Programme', 'Institution'))
- `from_institution_id` INTEGER NULL REFERENCES institutions(id)
- `to_institution_id` INTEGER NULL REFERENCES institutions(id)
- `from_campus_id` INTEGER NULL REFERENCES campuses(id)
- `to_campus_id` INTEGER NULL REFERENCES campuses(id)
- `from_hostel_id` INTEGER NULL REFERENCES hostels(id)
- `to_hostel_id` INTEGER NULL REFERENCES hostels(id)
- `from_bed_id` INTEGER NULL REFERENCES beds(id)
- `to_bed_id` INTEGER NULL REFERENCES beds(id)
- `reason` TEXT NOT NULL
- `requested_effective_date` TEXT NOT NULL
- `supporting_documents_json` TEXT DEFAULT '[]'
- `status` TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Under_Review', 'Approved', 'Rejected', 'Completed'))
- `requested_by_user_id` INTEGER NULL REFERENCES users(id)
- `reviewed_by_user_id` INTEGER NULL REFERENCES users(id)
- `reviewed_at` TIMESTAMP NULL
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 5. `student_programme_changes`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `from_programme_id` INTEGER NULL
- `to_programme_id` INTEGER NOT NULL
- `from_branch` TEXT NULL
- `to_branch` TEXT NOT NULL
- `reason` TEXT NOT NULL
- `merit_score` REAL NULL
- `status` TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Approved', 'Rejected'))
- `reviewed_by_user_id` INTEGER NULL REFERENCES users(id)
- `reviewed_at` TIMESTAMP NULL
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 6. `student_academic_interruptions`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `interruption_type` TEXT NOT NULL CHECK(interruption_type IN ('Medical', 'Personal', 'Administrative', 'Academic_Break'))
- `start_date` TEXT NOT NULL
- `expected_return_date` TEXT NOT NULL
- `actual_return_date` TEXT NULL
- `reason` TEXT NOT NULL
- `academic_impact_notes` TEXT NULL
- `status` TEXT NOT NULL DEFAULT 'Requested' CHECK(status IN ('Requested', 'Approved', 'Rejected', 'Active', 'Rejoining_Requested', 'Rejoined', 'Terminated'))
- `approved_by_user_id` INTEGER NULL REFERENCES users(id)
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 7. `student_exit_records`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `exit_type` TEXT NOT NULL CHECK(exit_type IN ('Graduation', 'Voluntary_Withdrawal', 'Expulsion', 'Deceased'))
- `effective_date` TEXT NOT NULL
- `reason` TEXT NOT NULL
- `hostel_clearance_status` TEXT NOT NULL DEFAULT 'Pending' CHECK(hostel_clearance_status IN ('Pending', 'Cleared', 'Waived', 'Dues_Pending'))
- `finance_clearance_status` TEXT NOT NULL DEFAULT 'Pending' CHECK(finance_clearance_status IN ('Pending', 'Cleared', 'Waived', 'Dues_Pending'))
- `inventory_clearance_status` TEXT NOT NULL DEFAULT 'Pending' CHECK(inventory_clearance_status IN ('Pending', 'Cleared', 'Waived', 'Dues_Pending'))
- `library_clearance_status` TEXT NOT NULL DEFAULT 'Pending' CHECK(library_clearance_status IN ('Pending', 'Cleared', 'Waived', 'Dues_Pending'))
- `security_clearance_status` TEXT NOT NULL DEFAULT 'Pending' CHECK(security_clearance_status IN ('Pending', 'Cleared', 'Waived', 'Dues_Pending'))
- `clearance_remarks_json` TEXT DEFAULT '{}'
- `status` TEXT NOT NULL DEFAULT 'Initiated' CHECK(status IN ('Initiated', 'Clearance_Pending', 'Clearance_Completed', 'Completed', 'Rejected'))
- `final_approved_by_user_id` INTEGER NULL REFERENCES users(id)
- `final_approved_at` TIMESTAMP NULL
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 8. `student_lifecycle_events`
Chronological, append-only immutable audit timeline stream.
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE
- `event_type` TEXT NOT NULL
- `event_date` TEXT NOT NULL
- `previous_value` TEXT NULL
- `new_value` TEXT NULL
- `actor_user_id` INTEGER NULL REFERENCES users(id)
- `actor_role` TEXT NULL
- `reference_table` TEXT NULL
- `reference_id` TEXT NULL
- `remarks` TEXT NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
