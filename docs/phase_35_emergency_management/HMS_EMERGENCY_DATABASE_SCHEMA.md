# HMS Emergency Response & Disaster Recovery Database Schema

## 1. Schema Architecture Overview
Migration 065 (`065_m420_emergency_response_disaster_recovery_evacuation`) introduced 14 dedicated relational tables, expanding the HMS schema from 531 to 545 tables with 0 foreign key violations and pristine database integrity.

---

## 2. Table Specifications & Data Dictionaries

### 2.1 `emergency_incidents`
Primary crisis registry tracking active emergencies and their lifecycle.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `emergency_number`: TEXT UNIQUE NOT NULL (Format: `EMG-YYYYMM-XXXX`)
- `title`: TEXT NOT NULL
- `category`: TEXT NOT NULL CHECK (IN `'Fire_Safety'`, `'Medical'`, `'Natural_Disaster'`, `'Security'`, `'Infrastructure'`, `'Other'`)
- `sub_type`: TEXT NOT NULL
- `severity`: TEXT NOT NULL CHECK (IN `'Informational'`, `'Low'`, `'Moderate'`, `'High'`, `'Critical'`)
- `priority`: TEXT NOT NULL CHECK (IN `'Priority_1'`, `'Priority_2'`, `'Priority_3'`)
- `status`: TEXT NOT NULL CHECK (IN `'Reported'`, `'Under_Assessment'`, `'Activated'`, `'Response_in_Progress'`, `'Evacuation_in_Progress'`, `'Under_Control'`, `'Recovery_in_Progress'`, `'Resolved'`, `'Closed'`)
- `location_hostel_id`: INTEGER REFERENCES `hostels(id)`
- `building_name`: TEXT, `floor_number`: TEXT, `specific_location`: TEXT NOT NULL
- `incident_commander_id`: INTEGER REFERENCES `users(id)`
- `reported_by_user_id`: INTEGER NOT NULL REFERENCES `users(id)`
- `evacuation_required`: INTEGER DEFAULT 0

### 2.2 `emergency_response_teams`
Incident Command System roster tracking personnel assignments.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `emergency_id`: INTEGER NOT NULL REFERENCES `emergency_incidents(id)`
- `role_type`: TEXT NOT NULL CHECK (IN `'Incident_Commander'`, `'Emergency_Coordinator'`, `'Chief_Warden'`, `'Security_Lead'`, `'Medical_Lead'`, `'Fire_Safety_Lead'`, `'Evacuation_Marshal'`, `'Communications_Officer'`)
- `user_id`: INTEGER NOT NULL REFERENCES `users(id)`
- `contact_number`: TEXT, `assigned_at`: TIMESTAMP DEFAULT CURRENT_TIMESTAMP

### 2.3 `emergency_evacuation_plans`
Approved egress routes and building evacuation specifications.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `plan_code`: TEXT UNIQUE NOT NULL
- `title`: TEXT NOT NULL
- `location_hostel_id`: INTEGER REFERENCES `hostels(id)`
- `building_name`: TEXT, `floor_number`: TEXT
- `evacuation_procedure`: TEXT NOT NULL, `primary_route`: TEXT NOT NULL, `alternative_route`: TEXT NOT NULL
- `emergency_exits`: TEXT NOT NULL
- `assembly_point_id`: INTEGER REFERENCES `emergency_assembly_points(id)`
- `effective_date`: DATE NOT NULL

### 2.4 `emergency_assembly_points`
Physical designated safe outdoor congregation zones.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `point_code`: TEXT UNIQUE NOT NULL
- `name`: TEXT NOT NULL
- `location_hostel_id`: INTEGER REFERENCES `hostels(id)`
- `specific_location`: TEXT NOT NULL, `capacity`: INTEGER NOT NULL DEFAULT 200
- `is_accessible`: INTEGER DEFAULT 1, `current_headcount`: INTEGER DEFAULT 0, `is_safe`: INTEGER DEFAULT 1

### 2.5 `emergency_evacuation_progress`
Real-time floor clearance tracking.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `emergency_id`: INTEGER NOT NULL REFERENCES `emergency_incidents(id)`
- `building_name`: TEXT NOT NULL, `floor_number`: TEXT NOT NULL
- `marshal_user_id`: INTEGER REFERENCES `users(id)`
- `status`: TEXT NOT NULL CHECK (IN `'Not_Started'`, `'Initiated'`, `'In_Progress'`, `'Partially_Completed'`, `'Awaiting_Verification'`, `'Completed'`, `'Blocked'`, `'Suspended'`)
- `blocked_route_notes`: TEXT

### 2.6 `emergency_accountability_records`
Roll-call accountability register linking expected occupants to safe headcounts.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `emergency_id`: INTEGER NOT NULL REFERENCES `emergency_incidents(id)`
- `person_type`: TEXT NOT NULL CHECK (IN `'Student'`, `'Employee'`, `'Visitor'`, `'Contractor'`, `'Delivery'`)
- `person_id`: INTEGER, `person_name`: TEXT NOT NULL, `contact_number`: TEXT
- `location_hostel_id`: INTEGER REFERENCES `hostels(id)`
- `accountability_status`: TEXT NOT NULL CHECK (IN `'Expected'`, `'Present_Verified'`, `'Absent_Confirmed_Safe'`, `'Missing_Unaccounted'`, `'Requires_Assistance'`)
- `assembly_point_id`: INTEGER REFERENCES `emergency_assembly_points(id)`

### 2.7 `emergency_assistance_registry`
Persons requiring assistance during evacuations.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `person_type`: TEXT NOT NULL, `person_id`: INTEGER, `person_name`: TEXT NOT NULL
- `hostel_id`: INTEGER REFERENCES `hostels(id)`, `room_number`: TEXT
- `assistance_category`: TEXT NOT NULL CHECK (IN `'Mobility_Limitation'`, `'Visual_Auditory'`, `'Temporary_Injury'`, `'Medical_LifeSupport'`, `'Other'`)
- `designated_assistance_officer_id`: INTEGER REFERENCES `users(id)`
- `evacuation_plan_notes`: TEXT

### 2.8 `emergency_equipment_register`
Inventory of physical fire protection and life safety devices.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `equipment_code`: TEXT UNIQUE NOT NULL
- `equipment_category`: TEXT NOT NULL CHECK (IN `'Fire_Extinguisher'`, `'Fire_Alarm_Panel'`, `'Smoke_Detector'`, `'Emergency_Lighting'`, `'Fire_Hose_Reel'`, `'First_Aid_Kit'`, `'Evacuation_Chair'`, `'Signage'`, `'Rescue_Tool'`)
- `location_hostel_id`: INTEGER REFERENCES `hostels(id)`, `specific_location`: TEXT NOT NULL
- `condition`: TEXT NOT NULL CHECK (IN `'Operational'`, `'Degraded'`, `'Defective'`, `'Expired'`, `'Missing'`)
- `next_inspection_due_date`: DATE NOT NULL

### 2.9 `emergency_drills_and_inspections`
Simulation drills and clearance speed measurements.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `drill_code`: TEXT UNIQUE NOT NULL
- `drill_type`: TEXT NOT NULL CHECK (IN `'Fire_Evacuation'`, `'Earthquake_Duck_Cover'`, `'Medical_Mass_Casualty'`, `'Night_Curfew_Evacuation'`, `'Chemical_Spill'`, `'Equipment_Inspection'`)
- `title`: TEXT NOT NULL, `location_hostel_id`: INTEGER REFERENCES `hostels(id)`
- `scheduled_date`: DATE NOT NULL, `evacuation_time_seconds`: INTEGER, `total_participants`: INTEGER
- `target_evacuation_time_seconds`: INTEGER DEFAULT 180, `drill_status`: TEXT DEFAULT 'Scheduled'

### 2.10 `disaster_recovery_plans` & `disaster_recovery_tests`
Mission-critical service continuity runbooks and audit logs.
- `disaster_recovery_plans`: `id`, `service_name`, `criticality_tier`, `rto_minutes`, `rpo_minutes`, `primary_system`, `failover_procedure`, `alternative_manual_procedure`, `responsible_team`
- `disaster_recovery_tests`: `id`, `test_code`, `plan_id`, `test_type`, `executed_by_user_id`, `test_environment`, `rto_achieved_minutes`, `rpo_achieved_minutes`, `data_integrity_verified`, `test_status`
