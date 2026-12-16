# HMS Portal Database Schema Specification
**Module 4.11 / Phase 26 — Student & Parent/Guardian Self-Service Portals**
**Migration 056: `056_m411_student_parent_self_service_portals`**

---

## 1. Relational Entity Overview
Migration 056 introduces 11 tables providing normalized storage for UI preferences, student profile modification workflows, attendance disputes, service tickets, guardian verified accounts, relationship linkages, access consent scopes, guardian inquiries, notification preferences, and portal audit logs.

```
       ┌────────────────────────┐         ┌────────────────────────┐
       │        students        │         │         users          │
       └───────────┬────────────┘         └───────────┬────────────┘
                   │                                  │
    ┌──────────────┼──────────────┐        ┌──────────┴─────────────┐
    │              │              │        │                        │
    ▼              ▼              ▼        ▼                        ▼
┌────────┐   ┌───────────┐   ┌─────────────────────────────┐   ┌──────────────────┐
│ portal │   │  portal   │   │student_guardian_relationship│   │guardian_accounts │
│  pref  │   │  profile  │   └──────────────┬──────────────┘   └──────────────────┘
└────────┘   │  update   │                  │                           ▲
             └───────────┘                  ▼                           │
                               ┌─────────────────────────┐     ┌────────┴─────────┐
                               │ guardian_access_scopes  │     │guardian_verificat│
                               └─────────────────────────┘     └──────────────────┘
```

---

## 2. Table Schemas & Constraints

### 2.1 `portal_student_preferences`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `student_id` INTEGER NOT NULL UNIQUE REFERENCES `students(id)` ON DELETE CASCADE
- `theme` TEXT NOT NULL DEFAULT 'system' CHECK (`theme` IN ('light', 'dark', 'system'))
- `dashboard_layout` TEXT DEFAULT 'standard'
- `preferred_language` TEXT DEFAULT 'en'
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.2 `portal_student_profile_update_requests`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `request_code` TEXT NOT NULL UNIQUE
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE CASCADE
- `field_name` TEXT NOT NULL CHECK (`field_name` IN ('phone', 'current_address', 'permanent_address', 'city', 'state', 'postal_code', 'blood_group', 'emergency_contact_name', 'emergency_contact_phone', 'guardian_phone', 'guardian_email'))
- `old_value` TEXT
- `new_value` TEXT NOT NULL
- `reason` TEXT NOT NULL
- `supporting_document_url` TEXT
- `status` TEXT NOT NULL DEFAULT 'Pending' CHECK (`status` IN ('Pending', 'Approved', 'Rejected', 'Cancelled'))
- `reviewed_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `reviewed_at` TIMESTAMP
- `review_notes` TEXT
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.3 `portal_student_attendance_disputes`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `dispute_code` TEXT NOT NULL UNIQUE
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE CASCADE
- `attendance_id` INTEGER REFERENCES `attendance(id)` ON DELETE SET NULL
- `attendance_date` DATE NOT NULL
- `recorded_status` TEXT NOT NULL
- `claimed_status` TEXT NOT NULL CHECK (`claimed_status` IN ('Present', 'On_Leave', 'Official_Duty', 'Medical_Leave'))
- `reason` TEXT NOT NULL
- `supporting_document_url` TEXT
- `status` TEXT NOT NULL DEFAULT 'Pending' CHECK (`status` IN ('Pending', 'Approved', 'Rejected', 'Under_Review'))
- `reviewed_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `reviewed_at` TIMESTAMP
- `resolution_remarks` TEXT
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.4 `portal_student_service_requests`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `request_code` TEXT NOT NULL UNIQUE
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE CASCADE
- `request_type` TEXT NOT NULL CHECK (`request_type` IN ('Room_Change', 'Mess_Feedback', 'Bonafide_Certificate', 'Fee_Receipt_Copy', 'Hostel_ID_Card', 'Medical_Appointment_Request', 'General_Support'))
- `category` TEXT NOT NULL DEFAULT 'General'
- `subject` TEXT NOT NULL
- `description` TEXT NOT NULL
- `priority` TEXT NOT NULL DEFAULT 'Normal' CHECK (`priority` IN ('Low', 'Normal', 'High', 'Urgent'))
- `status` TEXT NOT NULL DEFAULT 'Submitted' CHECK (`status` IN ('Submitted', 'In_Progress', 'Resolved', 'Rejected', 'Cancelled'))
- `assigned_department` TEXT DEFAULT 'Hostel_Administration'
- `assigned_to` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `resolution_notes` TEXT
- `resolved_at` TIMESTAMP
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.5 `guardian_accounts`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` INTEGER NOT NULL UNIQUE REFERENCES `users(id)` ON DELETE CASCADE
- `full_name` TEXT NOT NULL
- `relationship_to_ward` TEXT NOT NULL CHECK (`relationship_to_ward` IN ('Father', 'Mother', 'Guardian', 'Local_Guardian', 'Parent', 'Other'))
- `phone` TEXT NOT NULL
- `email` TEXT NOT NULL
- `occupation` TEXT
- `residential_address` TEXT
- `account_status` TEXT NOT NULL DEFAULT 'Active' CHECK (`account_status` IN ('Pending_Verification', 'Active', 'Suspended', 'Deactivated'))
- `verified_at` TIMESTAMP
- `verified_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.6 `guardian_verifications`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `verification_code` TEXT NOT NULL UNIQUE
- `guardian_user_id` INTEGER NOT NULL REFERENCES `users(id)` ON DELETE CASCADE
- `government_id_type` TEXT NOT NULL CHECK (`government_id_type` IN ('Aadhaar', 'Passport', 'Voter_ID', 'Driving_License', 'PAN', 'National_ID'))
- `id_document_masked` TEXT NOT NULL
- `document_proof_url` TEXT
- `verification_status` TEXT NOT NULL DEFAULT 'Pending' CHECK (`verification_status` IN ('Pending', 'Verified', 'Rejected', 'Expired'))
- `verified_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `verified_at` TIMESTAMP
- `rejection_reason` TEXT
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.7 `student_guardian_relationships`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `relationship_code` TEXT NOT NULL UNIQUE
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE CASCADE
- `guardian_user_id` INTEGER NOT NULL REFERENCES `users(id)` ON DELETE CASCADE
- `relationship_type` TEXT NOT NULL CHECK (`relationship_type` IN ('Father', 'Mother', 'Legal_Guardian', 'Local_Guardian', 'Parent', 'Other'))
- `is_primary` INTEGER NOT NULL DEFAULT 1 CHECK (`is_primary` IN (0, 1))
- `is_emergency_contact` INTEGER NOT NULL DEFAULT 1 CHECK (`is_emergency_contact` IN (0, 1))
- `status` TEXT NOT NULL DEFAULT 'Active' CHECK (`status` IN ('Pending_Consent', 'Pending_Verification', 'Active', 'Suspended', 'Revoked'))
- `student_consent_granted` INTEGER NOT NULL DEFAULT 1 CHECK (`student_consent_granted` IN (0, 1))
- `student_consent_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `approved_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `approved_at` TIMESTAMP
- `revoked_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `revocation_reason` TEXT
- `revoked_at` TIMESTAMP
- `valid_from` DATE NOT NULL DEFAULT (CURRENT_DATE)
- `valid_until` DATE
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `UNIQUE (student_id, guardian_user_id)`

### 2.8 `guardian_access_scopes`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `relationship_id` INTEGER NOT NULL UNIQUE REFERENCES `student_guardian_relationships(id)` ON DELETE CASCADE
- `scope_basic_profile` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_basic_profile` IN (0, 1))
- `scope_hostel_room` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_hostel_room` IN (0, 1))
- `scope_attendance` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_attendance` IN (0, 1))
- `scope_fee_finances` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_fee_finances` IN (0, 1))
- `scope_leave_outpass` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_leave_outpass` IN (0, 1))
- `scope_transport` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_transport` IN (0, 1))
- `scope_announcements` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_announcements` IN (0, 1))
- `scope_documents` INTEGER NOT NULL DEFAULT 1 CHECK (`scope_documents` IN (0, 1))
- `scope_medical_summary` INTEGER NOT NULL DEFAULT 0 CHECK (`scope_medical_summary` IN (0, 1))
- `last_updated_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.9 `guardian_requests`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `request_code` TEXT NOT NULL UNIQUE
- `guardian_user_id` INTEGER NOT NULL REFERENCES `users(id)` ON DELETE CASCADE
- `student_id` INTEGER NOT NULL REFERENCES `students(id)` ON DELETE CASCADE
- `category` TEXT NOT NULL CHECK (`category` IN ('Contact_Update', 'Information_Clarification', 'Appointment_Request', 'Hostel_Inquiry', 'Fee_Inquiry', 'Leave_Communication', 'Transport_Inquiry', 'General_Query'))
- `department` TEXT NOT NULL CHECK (`department` IN ('Warden', 'Accounts', 'Administration', 'Transport', 'Chief_Warden'))
- `subject` TEXT NOT NULL
- `description` TEXT NOT NULL
- `priority` TEXT NOT NULL DEFAULT 'Normal' CHECK (`priority` IN ('Low', 'Normal', 'High', 'Urgent'))
- `status` TEXT NOT NULL DEFAULT 'Submitted' CHECK (`status` IN ('Submitted', 'Under_Review', 'Responded', 'Resolved', 'Closed'))
- `response_text` TEXT
- `responded_by` INTEGER REFERENCES `users(id)` ON DELETE SET NULL
- `responded_at` TIMESTAMP
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.10 `portal_notification_preferences`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `user_id` INTEGER NOT NULL UNIQUE REFERENCES `users(id)` ON DELETE CASCADE
- `user_type` TEXT NOT NULL CHECK (`user_type` IN ('Student', 'Guardian'))
- `email_enabled` INTEGER NOT NULL DEFAULT 1 CHECK (`email_enabled` IN (0, 1))
- `sms_enabled` INTEGER NOT NULL DEFAULT 1 CHECK (`sms_enabled` IN (0, 1))
- `in_app_enabled` INTEGER NOT NULL DEFAULT 1 CHECK (`in_app_enabled` IN (0, 1))
- `push_enabled` INTEGER NOT NULL DEFAULT 0 CHECK (`push_enabled` IN (0, 1))
- `leave_alerts` INTEGER NOT NULL DEFAULT 1 CHECK (`leave_alerts` IN (0, 1))
- `attendance_alerts` INTEGER NOT NULL DEFAULT 1 CHECK (`attendance_alerts` IN (0, 1))
- `fee_reminders` INTEGER NOT NULL DEFAULT 1 CHECK (`fee_reminders` IN (0, 1))
- `transport_updates` INTEGER NOT NULL DEFAULT 1 CHECK (`transport_updates` IN (0, 1))
- `announcements` INTEGER NOT NULL DEFAULT 1 CHECK (`announcements` IN (0, 1))
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.11 `portal_access_logs`
- `id` INTEGER PRIMARY KEY AUTOINCREMENT
- `log_code` TEXT NOT NULL UNIQUE
- `user_id` INTEGER NOT NULL REFERENCES `users(id)` ON DELETE CASCADE
- `role` TEXT NOT NULL
- `action` TEXT NOT NULL
- `resource_type` TEXT NOT NULL
- `resource_id` TEXT
- `student_id` INTEGER REFERENCES `students(id)` ON DELETE SET NULL
- `status` TEXT NOT NULL DEFAULT 'Success' CHECK (`status` IN ('Success', 'Denied', 'Error'))
- `ip_address` TEXT DEFAULT '127.0.0.1'
- `user_agent` TEXT
- `details` TEXT
- `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
