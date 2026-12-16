# Student Movement Database Schema Reference
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Migration:** Migration 062 (`062_m417_student_movement_gate_pass_curfew_management`)  
**Tables Added:** 9 production tables (Database table count: 506)  

---

## 1. Table Definitions

### 1.1 `student_movement_categories`
Master table categorizing allowed movement types and administrative rules.
```sql
CREATE TABLE student_movement_categories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_code TEXT NOT NULL UNIQUE,
    category_name TEXT NOT NULL,
    description TEXT,
    max_duration_hours INTEGER NOT NULL DEFAULT 8,
    requires_guardian_approval INTEGER NOT NULL DEFAULT 0,
    requires_warden_approval INTEGER NOT NULL DEFAULT 1,
    requires_document INTEGER NOT NULL DEFAULT 0,
    is_overnight INTEGER NOT NULL DEFAULT 0,
    allowed_departure_time TEXT DEFAULT '06:00:00',
    curfew_return_time TEXT DEFAULT '21:30:00',
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.2 `curfew_policies`
Dynamic temporal curfew enforcement rules by hostel, category, and day.
```sql
CREATE TABLE curfew_policies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    policy_code TEXT NOT NULL UNIQUE,
    policy_name TEXT NOT NULL,
    hostel_id INTEGER REFERENCES hostels(id),
    campus_id INTEGER REFERENCES campuses(id),
    student_category TEXT DEFAULT 'General',
    applicable_days TEXT NOT NULL,
    curfew_time TEXT NOT NULL,
    grace_period_minutes INTEGER NOT NULL DEFAULT 15,
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_by_user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.3 `student_movements`
Central registry of student outpass, day-out, and leave requests.
```sql
CREATE TABLE student_movements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movement_reference TEXT NOT NULL UNIQUE,
    student_id INTEGER NOT NULL REFERENCES students(id),
    category_id INTEGER REFERENCES student_movement_categories(id),
    movement_category TEXT NOT NULL CHECK(movement_category IN (
        'Day_Out', 'Short_Outpass', 'Overnight_Leave', 'Home_Leave',
        'Weekend_Leave', 'Emergency_Leave', 'Medical_Leave',
        'Official_Duty', 'Academic_Visit', 'Sports_Event', 'Other'
    )),
    hostel_id INTEGER REFERENCES hostels(id),
    planned_departure_time TIMESTAMP NOT NULL,
    expected_return_time TIMESTAMP NOT NULL,
    actual_departure_time TIMESTAMP,
    actual_return_time TIMESTAMP,
    destination TEXT NOT NULL,
    purpose TEXT NOT NULL,
    emergency_contact TEXT,
    travel_details TEXT,
    guardian_consent_required INTEGER NOT NULL DEFAULT 0,
    guardian_consent_status TEXT NOT NULL DEFAULT 'Not_Required' CHECK(guardian_consent_status IN ('Not_Required', 'Pending', 'Approved', 'Rejected')),
    guardian_consent_by INTEGER REFERENCES users(id),
    guardian_consent_at TIMESTAMP,
    guardian_remarks TEXT,
    approval_status TEXT NOT NULL DEFAULT 'Submitted' CHECK(approval_status IN (
        'Draft', 'Submitted', 'Pending_Approval', 'Approved', 'Rejected', 'Cancelled', 'Expired'
    )),
    approved_by_user_id INTEGER REFERENCES users(id),
    approved_at TIMESTAMP,
    rejection_reason TEXT,
    movement_status TEXT NOT NULL DEFAULT 'Pending' CHECK(movement_status IN (
        'Pending', 'Approved', 'Checked_Out', 'Returned', 'Overdue', 'Cancelled'
    )),
    is_physically_outside INTEGER NOT NULL DEFAULT 0,
    supporting_document_url TEXT,
    created_by_user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.4 `student_gate_passes`
Security checkpoint tokens and single-entry departure guards.
```sql
CREATE TABLE student_gate_passes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pass_number TEXT NOT NULL UNIQUE,
    qr_token TEXT NOT NULL UNIQUE,
    movement_id INTEGER NOT NULL REFERENCES student_movements(id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES students(id),
    authorized_departure_from TIMESTAMP NOT NULL,
    authorized_return_until TIMESTAMP NOT NULL,
    status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Used_Exited', 'Used_Returned', 'Expired', 'Revoked')),
    is_single_entry INTEGER NOT NULL DEFAULT 1,
    has_exited INTEGER NOT NULL DEFAULT 0,
    exit_gate_id INTEGER REFERENCES campus_gates(id),
    exit_verified_by INTEGER REFERENCES users(id),
    exit_timestamp TIMESTAMP,
    exit_remarks TEXT,
    return_gate_id INTEGER REFERENCES campus_gates(id),
    return_verified_by INTEGER REFERENCES users(id),
    return_timestamp TIMESTAMP,
    return_remarks TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.5 `curfew_violations`
Adjudication registry for late returns and curfew breaches.
```sql
CREATE TABLE curfew_violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    violation_reference TEXT NOT NULL UNIQUE,
    movement_id INTEGER REFERENCES student_movements(id),
    student_id INTEGER NOT NULL REFERENCES students(id),
    violation_type TEXT NOT NULL CHECK(violation_type IN (
        'Late_Return', 'Unauthorized_Absence', 'Missed_Rollcall', 'Boundary_Breach', 'Unapproved_Movement'
    )),
    scheduled_return_time TIMESTAMP NOT NULL,
    actual_return_time TIMESTAMP,
    delay_minutes INTEGER NOT NULL DEFAULT 0,
    student_explanation TEXT,
    status TEXT NOT NULL DEFAULT 'Pending_Review' CHECK(status IN (
        'Pending_Review', 'Warning_Issued', 'Disciplinary_Escalated', 'Exonerated_Excused', 'Closed'
    )),
    reviewed_by_user_id INTEGER REFERENCES users(id),
    reviewed_at TIMESTAMP,
    resolution_remarks TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.6 `movement_extension_requests`
Extension workflow for students requesting later return dates while off-campus.
```sql
CREATE TABLE movement_extension_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    extension_reference TEXT NOT NULL UNIQUE,
    movement_id INTEGER NOT NULL REFERENCES student_movements(id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES students(id),
    original_return_time TIMESTAMP NOT NULL,
    requested_return_time TIMESTAMP NOT NULL,
    reason TEXT NOT NULL,
    supporting_document_url TEXT,
    approval_status TEXT NOT NULL DEFAULT 'Pending' CHECK(approval_status IN ('Pending', 'Approved', 'Rejected')),
    approved_by_user_id INTEGER REFERENCES users(id),
    approved_at TIMESTAMP,
    rejection_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.7 `student_movement_restrictions`
Disciplinary blacklists, exam curfews, or campus lockdowns.
```sql
CREATE TABLE student_movement_restrictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    restriction_reference TEXT NOT NULL UNIQUE,
    scope TEXT NOT NULL CHECK(scope IN ('Campus_Wide', 'Hostel_Specific', 'Individual_Student')),
    student_id INTEGER REFERENCES students(id),
    hostel_id INTEGER REFERENCES hostels(id),
    reason TEXT NOT NULL,
    restriction_type TEXT NOT NULL CHECK(restriction_type IN (
        'Exam_Curfew', 'Disciplinary_Suspension', 'Health_Quarantine', 'Special_Event_Lockdown'
    )),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    authorized_by_user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### 1.8 `student_presence_snapshots`
Immutable emergency roll-call snapshots.
```sql
CREATE TABLE student_presence_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot_reference TEXT NOT NULL UNIQUE,
    captured_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    triggered_by_user_id INTEGER REFERENCES users(id),
    total_active_residents INTEGER NOT NULL,
    total_verified_inside INTEGER NOT NULL,
    total_verified_outside INTEGER NOT NULL,
    total_on_approved_leave INTEGER NOT NULL,
    total_overdue INTEGER NOT NULL,
    total_unaccounted INTEGER NOT NULL DEFAULT 0,
    data_completeness_rating TEXT DEFAULT 'Complete_Verified',
    details_json TEXT
);
```

### 1.9 `student_movement_audit_logs`
Cryptographic tamper-evident operational log.
```sql
CREATE TABLE student_movement_audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    movement_id INTEGER REFERENCES student_movements(id),
    actor_user_id INTEGER REFERENCES users(id),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    description TEXT NOT NULL,
    old_state TEXT,
    new_state TEXT,
    ip_address TEXT
);
```
