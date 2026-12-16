# HMS Enterprise Edition — Maintenance Management Database Schema (Phase 21)

## 1. Overview
Migration `051_m46_maintenance_preventive_corrective_emergency` provisions 13 normalized relational tables supporting Preventive, Corrective, and Emergency Maintenance operations.

---

## 2. Relational Schema Reference

### 2.1 `maintenance_categories`
Master classification of maintenance work types:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `code`: TEXT NOT NULL UNIQUE (e.g. `CAT-ELEC`, `CAT-PLUMB`)
- `name`: TEXT NOT NULL
- `description`: TEXT DEFAULT ''
- `default_priority`: TEXT CHECK(default_priority IN ('Low', 'Medium', 'High', 'Critical'))
- `sla_response_hours`: INTEGER DEFAULT 4
- `sla_resolution_hours`: INTEGER DEFAULT 24
- `is_active`: INTEGER DEFAULT 1
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.2 `maintenance_teams`
Institutional maintenance units and supervisory structure:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `team_code`: TEXT NOT NULL UNIQUE
- `team_name`: TEXT NOT NULL
- `specialization`: TEXT NOT NULL (Electrical, Plumbing, Carpentry, HVAC, Civil, General)
- `supervisor_user_id`: INTEGER NULL REFERENCES users(id)
- `campus_id`: INTEGER NULL REFERENCES campuses(id)
- `hostel_id`: INTEGER NULL REFERENCES hostels(id)
- `is_active`: INTEGER DEFAULT 1
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.3 `maintenance_team_members`
Staff/technician team rosters:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `team_id`: INTEGER REFERENCES maintenance_teams(id) ON DELETE CASCADE
- `user_id`: INTEGER REFERENCES users(id) ON DELETE CASCADE
- `role_in_team`: TEXT DEFAULT 'Technician' (Lead_Technician, Technician, Apprentice)
- `is_primary`: INTEGER DEFAULT 1
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- UNIQUE(team_id, user_id)

### 2.4 `maintenance_requests`
Centralized fault and maintenance tickets:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `request_number`: TEXT NOT NULL UNIQUE (`HMS-MR-YYYYMM-XXXX`)
- `title`: TEXT NOT NULL
- `description`: TEXT NOT NULL
- `category_id`: INTEGER NULL REFERENCES maintenance_categories(id)
- `category_name`: TEXT DEFAULT 'General'
- `subcategory`: TEXT DEFAULT ''
- `request_type`: TEXT CHECK(request_type IN ('Corrective', 'Preventive', 'Emergency', 'Routine', 'Inspection'))
- `priority`: TEXT CHECK(priority IN ('Low', 'Medium', 'High', 'Critical'))
- `severity`: TEXT CHECK(severity IN ('Life_Safety_Risk', 'Major_Infrastructure_Failure', 'Hostel_Service_Disruption', 'Equipment_Breakdown', 'Minor_Repair', 'Routine_Maintenance'))
- `campus_id`: INTEGER NULL REFERENCES campuses(id)
- `hostel_id`: INTEGER NULL REFERENCES hostels(id)
- `building_id`: INTEGER NULL REFERENCES buildings(id)
- `floor_id`: INTEGER NULL REFERENCES floors(id)
- `room_id`: INTEGER NULL REFERENCES rooms(id)
- `bed_id`: INTEGER NULL REFERENCES beds(id)
- `asset_id`: INTEGER NULL REFERENCES fixed_assets(id)
- `requested_by_user_id`: INTEGER NOT NULL REFERENCES users(id)
- `submission_date`: TEXT NOT NULL
- `preferred_inspection_time`: TEXT DEFAULT ''
- `safety_operational_impact`: TEXT DEFAULT ''
- `attachment_url`: TEXT DEFAULT ''
- `status`: TEXT CHECK(status IN ('Submitted', 'Under_Review', 'Approved', 'Rejected', 'Converted_to_Work_Order', 'In_Progress', 'On_Hold', 'Resolved', 'Closed'))
- `assigned_team_id`: INTEGER NULL REFERENCES maintenance_teams(id)
- `assigned_technician_id`: INTEGER NULL REFERENCES users(id)
- `rejection_reason`: TEXT DEFAULT ''
- `internal_remarks`: TEXT DEFAULT ''
- `is_emergency`: INTEGER DEFAULT 0
- `converted_work_order_id`: INTEGER NULL
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.5 `preventive_maintenance_plans`
Recurring asset/infrastructure maintenance schedules:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `plan_code`: TEXT NOT NULL UNIQUE (`HMS-PMP-YYYYMM-XXXX`)
- `title`: TEXT NOT NULL
- `description`: TEXT NOT NULL
- `category_id`: INTEGER NULL REFERENCES maintenance_categories(id)
- `asset_id`: INTEGER NULL REFERENCES fixed_assets(id)
- `hostel_id`: INTEGER NULL REFERENCES hostels(id)
- `building_id`: INTEGER NULL REFERENCES buildings(id)
- `room_id`: INTEGER NULL REFERENCES rooms(id)
- `frequency`: TEXT CHECK(frequency IN ('Daily', 'Weekly', 'Monthly', 'Quarterly', 'Half_Yearly', 'Annually', 'Custom'))
- `custom_interval_days`: INTEGER DEFAULT 30
- `start_date`: TEXT NOT NULL
- `last_generated_date`: TEXT NULL
- `next_due_date`: TEXT NOT NULL
- `assigned_team_id`: INTEGER NULL REFERENCES maintenance_teams(id)
- `assigned_user_id`: INTEGER NULL REFERENCES users(id)
- `vendor_id`: INTEGER NULL REFERENCES suppliers(id)
- `estimated_duration_hours`: REAL DEFAULT 2.0
- `estimated_cost_paise`: INTEGER DEFAULT 0
- `required_tools_notes`: TEXT DEFAULT ''
- `instructions`: TEXT DEFAULT ''
- `checklist_id`: INTEGER NULL
- `status`: TEXT DEFAULT 'Active' CHECK(status IN ('Active', 'Paused', 'Retired'))
- `postponed_reason`: TEXT DEFAULT ''
- `created_by_user_id`: INTEGER NOT NULL REFERENCES users(id)
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.6 `work_orders`
Central work order execution engine:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `work_order_number`: TEXT NOT NULL UNIQUE (`HMS-WO-YYYYMM-XXXX`)
- `maintenance_request_id`: INTEGER NULL REFERENCES maintenance_requests(id)
- `preventive_plan_id`: INTEGER NULL REFERENCES preventive_maintenance_plans(id)
- `asset_id`: INTEGER NULL REFERENCES fixed_assets(id)
- `campus_id`: INTEGER NULL REFERENCES campuses(id)
- `hostel_id`: INTEGER NULL REFERENCES hostels(id)
- `building_id`: INTEGER NULL REFERENCES buildings(id)
- `floor_id`: INTEGER NULL REFERENCES floors(id)
- `room_id`: INTEGER NULL REFERENCES rooms(id)
- `bed_id`: INTEGER NULL REFERENCES beds(id)
- `work_type`: TEXT CHECK(work_type IN ('Corrective', 'Preventive', 'Emergency', 'Routine', 'Inspection'))
- `category`: TEXT DEFAULT 'General'
- `priority`: TEXT CHECK(priority IN ('Low', 'Medium', 'High', 'Critical'))
- `severity`: TEXT CHECK(severity IN ('Life_Safety_Risk', 'Major_Infrastructure_Failure', 'Hostel_Service_Disruption', 'Equipment_Breakdown', 'Minor_Repair', 'Routine_Maintenance'))
- `title`: TEXT NOT NULL
- `description`: TEXT NOT NULL
- `assigned_team_id`: INTEGER NULL REFERENCES maintenance_teams(id)
- `assigned_technician_id`: INTEGER NULL REFERENCES users(id)
- `vendor_id`: INTEGER NULL REFERENCES suppliers(id)
- `vendor_po_id`: INTEGER NULL REFERENCES purchase_orders(id)
- `vendor_quotation_ref`: TEXT DEFAULT ''
- `vendor_service_report`: TEXT DEFAULT ''
- `status`: TEXT CHECK(status IN ('Draft', 'Approved', 'Assigned', 'Accepted', 'In_Progress', 'On_Hold', 'Awaiting_Parts', 'Awaiting_Vendor', 'Awaiting_Inspection', 'Completed', 'Closed', 'Cancelled'))
- `hold_reason`: TEXT DEFAULT ''
- `cancellation_reason`: TEXT DEFAULT ''
- `planned_start_date`: TEXT NULL
- `planned_completion_date`: TEXT NULL
- `actual_start_date`: TEXT NULL
- `actual_completion_date`: TEXT NULL
- `estimated_labor_cost_paise`: INTEGER DEFAULT 0
- `estimated_parts_cost_paise`: INTEGER DEFAULT 0
- `estimated_vendor_cost_paise`: INTEGER DEFAULT 0
- `estimated_total_cost_paise`: INTEGER DEFAULT 0
- `actual_labor_cost_paise`: INTEGER DEFAULT 0
- `actual_parts_cost_paise`: INTEGER DEFAULT 0
- `actual_vendor_cost_paise`: INTEGER DEFAULT 0
- `actual_total_cost_paise`: INTEGER DEFAULT 0
- `labor_hours`: REAL DEFAULT 0.0
- `downtime_hours`: REAL DEFAULT 0.0
- `safety_precautions`: TEXT DEFAULT ''
- `root_cause_analysis`: TEXT DEFAULT ''
- `technician_notes`: TEXT DEFAULT ''
- `completion_notes`: TEXT DEFAULT ''
- `completion_photo_url`: TEXT DEFAULT ''
- `inspection_status`: TEXT DEFAULT 'Pending' CHECK(inspection_status IN ('Pending', 'Passed', 'Failed', 'Waived'))
- `inspection_notes`: TEXT DEFAULT ''
- `verified_by_user_id`: INTEGER NULL REFERENCES users(id)
- `verified_at`: TIMESTAMP NULL
- `closed_by_user_id`: INTEGER NULL REFERENCES users(id)
- `closed_at`: TIMESTAMP NULL
- `is_emergency`: INTEGER DEFAULT 0
- `sla_target_response_date`: TEXT NULL
- `sla_target_resolution_date`: TEXT NULL
- `is_sla_breached`: INTEGER DEFAULT 0
- `created_by_user_id`: INTEGER NOT NULL REFERENCES users(id)
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
- `updated_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.7 `work_order_parts`
Spare parts tracking against inventory:
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `work_order_id`: INTEGER REFERENCES work_orders(id) ON DELETE CASCADE
- `inventory_item_id`: INTEGER REFERENCES inventory_items(id)
- `quantity_planned`: REAL DEFAULT 1.0
- `quantity_issued`: REAL DEFAULT 0.0
- `quantity_consumed`: REAL DEFAULT 0.0
- `quantity_returned`: REAL DEFAULT 0.0
- `unit_cost_paise`: INTEGER DEFAULT 0
- `total_cost_paise`: INTEGER DEFAULT 0
- `status`: TEXT CHECK(status IN ('Reserved', 'Issued', 'Consumed', 'Returned'))
- `issued_by_user_id`: INTEGER NULL REFERENCES users(id)
- `issued_at`: TIMESTAMP NULL
- `consumed_at`: TIMESTAMP NULL
- `created_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP
