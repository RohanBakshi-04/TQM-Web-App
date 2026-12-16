# HMS Enterprise Edition 2.4.0 — Exhaustive Database Data Dictionary

**Phase:** Phase 02 / 60 — Database Schema Audit, Normalization & Migration Management  
**Date of Audit:** November 16, 2026  
**Auditor:** Principal Database Architect, Senior Backend Engineer & Database Reliability Engineer  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  
**Database File:** `data/hostel_web.db`  
**Total Tables Documented:** 150 Tables  

---

## 1. Executive Data Dictionary Overview

This dictionary provides an exhaustive column-level technical specification for all **150 database tables** in the HMS Enterprise Edition database. Each table entry defines column names, physical storage types, primary key status, nullability constraints, default expressions, and foreign key references.

---

## 2. Table Specifications Directory

### Table: `admission_applications` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `application_number` | `TEXT` |  | No | `NULL` | - |
| `applicant_name` | `TEXT` |  | No | `NULL` | - |
| `email` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | No | `NULL` | - |
| `gender` | `TEXT` |  | No | `NULL` | - |
| `branch` | `TEXT` |  | No | `NULL` | - |
| `academic_year` | `TEXT` |  | No | `NULL` | - |
| `preferred_room_type` | `TEXT` |  | No | `'Double'` | - |
| `application_status` | `TEXT` |  | No | `'Submitted'` | - |
| `applied_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `reviewed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reviewed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `guardian_name` | `TEXT` |  | Yes | `''` | - |
| `guardian_phone` | `TEXT` |  | Yes | `''` | - |
| `permanent_address` | `TEXT` |  | Yes | `''` | - |
| `merit_score` | `REAL` |  | Yes | `0.0` | - |
| `category` | `TEXT` |  | Yes | `'General'` | - |
| `preferred_hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `verification_status` | `TEXT` |  | Yes | `'Pending'` | - |
| `verification_notes` | `TEXT` |  | Yes | `''` | - |
| `verified_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `verified_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `decision_status` | `TEXT` |  | Yes | `'Pending'` | - |
| `decision_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `decision_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `offer_letter_code` | `TEXT` |  | Yes | `NULL` | - |
| `offer_generated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `offer_accepted_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `registered_student_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES students(id) |
| `registered_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `registered_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `announcement_views` (454 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `announcement_id` | `INTEGER` |  | No | `NULL` | REFERENCES announcements(id) |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `viewed_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `acknowledged_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `announcements` (334 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `content` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `'General Notice'` | - |
| `priority` | `TEXT` |  | No | `'Normal'` | - |
| `target_audience` | `TEXT` |  | No | `'All Users'` | - |
| `target_hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `target_roles` | `TEXT` |  | Yes | `''` | - |
| `status` | `TEXT` |  | No | `'Published'` | - |
| `publish_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `expires_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `attachment_url` | `TEXT` |  | Yes | `''` | - |
| `attachment_name` | `TEXT` |  | Yes | `''` | - |
| `created_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `published_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `published_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `archived_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `archived_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `anti_ragging_complaints` (17 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `case_number` | `TEXT` |  | No | `NULL` | - |
| `complainant_student_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES students(id) |
| `is_anonymous` | `INTEGER` |  | No | `0` | - |
| `anonymous_token` | `TEXT` |  | Yes | `NULL` | - |
| `accused_description` | `TEXT` |  | No | `NULL` | - |
| `incident_date` | `TEXT` |  | No | `NULL` | - |
| `incident_location` | `TEXT` |  | No | `NULL` | - |
| `details` | `TEXT` |  | No | `NULL` | - |
| `severity` | `TEXT` |  | No | `'High'` | - |
| `evidence_urls` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `assigned_committee_head_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `findings_report` | `TEXT` |  | Yes | `NULL` | - |
| `action_taken_summary` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `escalated_to_director` | `INTEGER` |  | Yes | `1` | - |
| `escalated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `closed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `attendance` (1,671 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `date` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Present'` | - |
| `marked_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `marked_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `session` | `TEXT` |  | Yes | `'Night Roll-Call'` | - |
| `verification_method` | `TEXT` |  | Yes | `'manual'` | - |
| `geo_lat` | `REAL` |  | Yes | `NULL` | - |
| `geo_lng` | `REAL` |  | Yes | `NULL` | - |
| `qr_token` | `TEXT` |  | Yes | `NULL` | - |
| `parent_alert_sent` | `INTEGER` |  | Yes | `0` | - |
| `parent_alert_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `attendance_corrections` (2 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `attendance_id` | `INTEGER` |  | No | `NULL` | REFERENCES attendance(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `previous_status` | `TEXT` |  | No | `NULL` | - |
| `new_status` | `TEXT` |  | No | `NULL` | - |
| `reason` | `TEXT` |  | No | `NULL` | - |
| `corrected_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `corrected_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `audit_logs` (9,958 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `username` | `TEXT` |  | No | `NULL` | - |
| `action` | `TEXT` |  | No | `NULL` | - |
| `entity_name` | `TEXT` |  | No | `NULL` | - |
| `entity_id` | `TEXT` |  | Yes | `''` | - |
| `details` | `TEXT` |  | Yes | `''` | - |
| `ip_address` | `TEXT` |  | Yes | `''` | - |
| `latency_ms` | `REAL` |  | No | `0.0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `background_job_leases` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `job_name` | `TEXT` | PK | Yes | `NULL` | - |
| `owner_id` | `TEXT` |  | No | `NULL` | - |
| `acquired_at` | `TEXT` |  | No | `NULL` | - |
| `expires_at` | `TEXT` |  | No | `NULL` | - |
| `heartbeat_at` | `TEXT` |  | No | `NULL` | - |
| `last_completed_at` | `TEXT` |  | Yes | `NULL` | - |


### Table: `bank_challans` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `challan_number` | `TEXT` |  | No | `NULL` | - |
| `invoice_id` | `INTEGER` |  | No | `NULL` | REFERENCES invoices(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `bank_name` | `TEXT` |  | No | `'State Bank of India'` | - |
| `account_number` | `TEXT` |  | No | `'38491029481'` | - |
| `ifsc_code` | `TEXT` |  | No | `'SBIN0001234'` | - |
| `branch_name` | `TEXT` |  | No | `'University Campus Branch'` | - |
| `amount_paise` | `INTEGER` |  | No | `NULL` | - |
| `generated_date` | `TEXT` |  | No | `NULL` | - |
| `expiry_date` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Generated'` | - |
| `bank_scroll_number` | `TEXT` |  | Yes | `NULL` | - |
| `paid_date` | `TEXT` |  | Yes | `NULL` | - |
| `verified_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `verified_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `beds` (321 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `room_id` | `INTEGER` |  | No | `NULL` | REFERENCES rooms(id) |
| `bed_number` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Available'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `maintenance_status` | `TEXT` |  | No | `'Operational'` | - |
| `monthly_rate` | `REAL` |  | Yes | `0.0` | - |


### Table: `blocks` (3 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `building_id` | `INTEGER` |  | No | `NULL` | REFERENCES buildings(id) |
| `hostel_id` | `INTEGER` |  | No | `NULL` | REFERENCES hostels(id) |
| `name` | `TEXT` |  | No | `NULL` | - |
| `code` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `buildings` (3 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `hostel_id` | `INTEGER` |  | No | `NULL` | REFERENCES hostels(id) |
| `name` | `TEXT` |  | No | `NULL` | - |
| `code` | `TEXT` |  | No | `NULL` | - |
| `total_floors` | `INTEGER` |  | No | `NULL` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `campus_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES campuses(id) |
| `construction_year` | `INTEGER` |  | Yes | `NULL` | - |
| `condition_rating` | `TEXT` |  | Yes | `'Good'` | - |
| `fire_safety_cert_date` | `TEXT` |  | Yes | `NULL` | - |
| `emergency_exits_count` | `INTEGER` |  | Yes | `2` | - |
| `elevators_count` | `INTEGER` |  | Yes | `0` | - |
| `latitude` | `REAL` |  | Yes | `NULL` | - |
| `longitude` | `REAL` |  | Yes | `NULL` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `campus_vehicles` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `vehicle_number` | `TEXT` |  | No | `NULL` | - |
| `vehicle_model` | `TEXT` |  | No | `NULL` | - |
| `vehicle_type` | `TEXT` |  | No | `NULL` | - |
| `seating_capacity` | `INTEGER` |  | No | `NULL` | - |
| `fuel_type` | `TEXT` |  | No | `'Electric'` | - |
| `assigned_driver_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Available'` | - |
| `odometer_reading_km` | `REAL` |  | No | `0.0` | - |
| `fitness_expiry_date` | `TEXT` |  | No | `NULL` | - |
| `insurance_expiry_date` | `TEXT` |  | No | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `campuses` (4 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `institution_id` | `INTEGER` |  | No | `NULL` | REFERENCES institutions(id) |
| `name` | `TEXT` |  | No | `NULL` | - |
| `code` | `TEXT` |  | No | `NULL` | - |
| `address` | `TEXT` |  | No | `NULL` | - |
| `city` | `TEXT` |  | Yes | `NULL` | - |
| `state` | `TEXT` |  | Yes | `NULL` | - |
| `country` | `TEXT` |  | Yes | `'India'` | - |
| `postal_code` | `TEXT` |  | Yes | `NULL` | - |
| `contact_person` | `TEXT` |  | Yes | `NULL` | - |
| `contact_email` | `TEXT` |  | Yes | `NULL` | - |
| `contact_phone` | `TEXT` |  | Yes | `NULL` | - |
| `admin_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `emergency_contact` | `TEXT` |  | Yes | `NULL` | - |
| `operating_status` | `TEXT` |  | Yes | `'Active'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `cashier_shifts` (18 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `shift_number` | `TEXT` |  | No | `NULL` | - |
| `cashier_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `shift_date` | `TEXT` |  | No | `NULL` | - |
| `opening_balance_paise` | `INTEGER` |  | No | `0` | - |
| `cash_collected_paise` | `INTEGER` |  | No | `0` | - |
| `cash_refunded_paise` | `INTEGER` |  | No | `0` | - |
| `closing_balance_paise` | `INTEGER` |  | No | `0` | - |
| `actual_cash_counted_paise` | `INTEGER` |  | No | `0` | - |
| `variance_paise` | `INTEGER` |  | No | `0` | - |
| `status` | `TEXT` |  | No | `'Open'` | - |
| `handover_to_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reconciled_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reconciled_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `clinic_dispensations` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `opd_visit_id` | `INTEGER` |  | No | `NULL` | REFERENCES clinic_opd_visits(id) |
| `medicine_name` | `TEXT` |  | No | `NULL` | - |
| `dosage` | `TEXT` |  | No | `NULL` | - |
| `quantity_dispensed` | `INTEGER` |  | No | `NULL` | - |
| `batch_number` | `TEXT` |  | Yes | `''` | - |
| `expiry_date` | `DATE` |  | Yes | `NULL` | - |
| `dispensed_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `clinic_opd_visits` (23 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `visit_number` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `visit_date` | `DATE` |  | No | `NULL` | - |
| `vitals_bp` | `TEXT` |  | Yes | `''` | - |
| `vitals_pulse` | `INTEGER` |  | Yes | `0` | - |
| `vitals_temp_f` | `REAL` |  | Yes | `98.6` | - |
| `vitals_spo2` | `INTEGER` |  | Yes | `99` | - |
| `symptoms` | `TEXT` |  | No | `NULL` | - |
| `diagnosis` | `TEXT` |  | No | `NULL` | - |
| `prescription` | `TEXT` |  | Yes | `''` | - |
| `doctor_notes` | `TEXT` |  | Yes | `''` | - |
| `requires_bed_rest` | `INTEGER` |  | No | `0` | - |
| `bed_rest_days` | `INTEGER` |  | No | `0` | - |
| `medical_officer_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `follow_up_date` | `DATE` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `complaint_updates` (1,766 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `complaint_id` | `INTEGER` |  | No | `NULL` | REFERENCES complaints(id) |
| `updated_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `previous_status` | `TEXT` |  | No | `NULL` | - |
| `new_status` | `TEXT` |  | No | `NULL` | - |
| `comment` | `TEXT` |  | No | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `complaints` (991 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `complaint_id` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `room_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES rooms(id) |
| `bed_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES beds(id) |
| `category` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `severity` | `TEXT` |  | No | `'Medium'` | - |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `assigned_to` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `attachment_url` | `TEXT` |  | Yes | `NULL` | - |
| `internal_remarks` | `TEXT` |  | Yes | `NULL` | - |
| `rejection_reason` | `TEXT` |  | Yes | `NULL` | - |
| `escalated` | `INTEGER` |  | No | `0` | - |
| `escalated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `escalation_reason` | `TEXT` |  | Yes | `NULL` | - |
| `feedback_rating` | `INTEGER` |  | Yes | `NULL` | - |
| `feedback_comment` | `TEXT` |  | Yes | `NULL` | - |
| `reopened_count` | `INTEGER` |  | No | `0` | - |
| `affects_occupancy` | `INTEGER` |  | No | `0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `resolved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `closed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `target_authority` | `TEXT` |  | Yes | `'Maintenance Desk'` | - |


### Table: `dashboard_roles` (32 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `dashboard_id` | `TEXT` |  | No | `NULL` | - |
| `role_id` | `INTEGER` |  | No | `NULL` | REFERENCES roles(id) |
| `is_default` | `INTEGER` |  | No | `0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `dashboards` (28 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `dashboard_id` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `route` | `TEXT` |  | No | `'dashboard'` | - |
| `icon` | `TEXT` |  | No | `'fa-chart-pie'` | - |
| `layout_type` | `TEXT` |  | No | `'standard'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_announcements` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `title` | `TEXT` |  | No | `NULL` | - |
| `content` | `TEXT` |  | No | `NULL` | - |
| `priority` | `TEXT` |  | No | `'Normal'` | - |
| `target_scope` | `TEXT` |  | No | `'Department'` | - |
| `expires_at` | `TEXT` |  | Yes | `NULL` | - |
| `created_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_approvals` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `approval_number` | `TEXT` |  | No | `NULL` | - |
| `workflow_type` | `TEXT` |  | No | `NULL` | - |
| `entity_type` | `TEXT` |  | No | `NULL` | - |
| `entity_id` | `TEXT` |  | No | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `step_number` | `INTEGER` |  | No | `1` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `requested_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `approver_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `comments` | `TEXT` |  | Yes | `NULL` | - |
| `decision_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `deadline` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_documents` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `title` | `TEXT` |  | No | `NULL` | - |
| `document_type` | `TEXT` |  | No | `'SOP'` | - |
| `file_path` | `TEXT` |  | No | `NULL` | - |
| `version` | `TEXT` |  | Yes | `'1.0'` | - |
| `uploaded_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `is_public_to_department` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_employee_assignments` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `designation` | `TEXT` |  | Yes | `'Staff'` | - |
| `assignment_type` | `TEXT` |  | No | `'Primary'` | - |
| `reporting_manager_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `joining_date` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `transfer_reason` | `TEXT` |  | Yes | `NULL` | - |
| `assigned_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_leadership_history` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `role_type` | `TEXT` |  | No | `NULL` | - |
| `appointment_status` | `TEXT` |  | No | `'Active'` | - |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | Yes | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |
| `appointed_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_meetings` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `title` | `TEXT` |  | No | `NULL` | - |
| `agenda` | `TEXT` |  | Yes | `NULL` | - |
| `scheduled_at` | `TIMESTAMP` |  | No | `NULL` | - |
| `duration_minutes` | `INTEGER` |  | Yes | `60` | - |
| `location` | `TEXT` |  | Yes | `'Conference Room'` | - |
| `meeting_link` | `TEXT` |  | Yes | `NULL` | - |
| `organizer_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `minutes_of_meeting` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Scheduled'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_requests` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `request_number` | `TEXT` |  | No | `NULL` | - |
| `requesting_department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `receiving_department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `category` | `TEXT` |  | No | `'General'` | - |
| `priority` | `TEXT` |  | No | `'Medium'` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `requested_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `assigned_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `due_date` | `TEXT` |  | Yes | `NULL` | - |
| `resolved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `resolution_notes` | `TEXT` |  | Yes | `NULL` | - |
| `sla_hours` | `INTEGER` |  | Yes | `48` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_resources` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `resource_name` | `TEXT` |  | No | `NULL` | - |
| `resource_type` | `TEXT` |  | No | `NULL` | - |
| `asset_tag` | `TEXT` |  | Yes | `NULL` | - |
| `serial_number` | `TEXT` |  | Yes | `NULL` | - |
| `assigned_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `condition_status` | `TEXT` |  | No | `'Good'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `allocated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_responsibilities` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `code` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `category` | `TEXT` |  | Yes | `'Operations'` | - |
| `primary_owner_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `secondary_owner_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approval_required` | `INTEGER` |  | No | `0` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `review_date` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_sla_policies` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `priority` | `TEXT` |  | No | `NULL` | - |
| `response_time_hours` | `INTEGER` |  | No | `4` | - |
| `resolution_time_hours` | `INTEGER` |  | No | `48` | - |
| `escalation_contact_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_task_comments` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `task_id` | `INTEGER` |  | No | `NULL` | REFERENCES department_tasks(id) |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `comment_text` | `TEXT` |  | No | `NULL` | - |
| `is_internal` | `INTEGER` |  | No | `0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `department_tasks` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `task_number` | `TEXT` |  | No | `NULL` | - |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `category` | `TEXT` |  | Yes | `'General'` | - |
| `priority` | `TEXT` |  | No | `'Medium'` | - |
| `status` | `TEXT` |  | No | `'Pending_Assignment'` | - |
| `assigned_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `assigned_team` | `TEXT` |  | Yes | `NULL` | - |
| `created_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `reviewer_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `start_date` | `TEXT` |  | Yes | `NULL` | - |
| `due_date` | `TEXT` |  | Yes | `NULL` | - |
| `completed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `estimated_hours` | `REAL` |  | Yes | `0.0` | - |
| `actual_hours` | `REAL` |  | Yes | `0.0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `departments` (17 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `code` | `TEXT` |  | No | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `head_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `category` | `TEXT` |  | Yes | `'Administration'` | - |
| `parent_department_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES departments(id) |
| `institution_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES institutions(id) |
| `campus_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES campuses(id) |
| `deputy_head_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `admin_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `contact_email` | `TEXT` |  | Yes | `''` | - |
| `contact_phone` | `TEXT` |  | Yes | `''` | - |
| `physical_location` | `TEXT` |  | Yes | `''` | - |
| `operating_hours` | `TEXT` |  | Yes | `'09:00 - 17:00'` | - |
| `budget_code` | `TEXT` |  | Yes | `''` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |


### Table: `disciplinary_actions` (15 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `action_number` | `TEXT` |  | No | `NULL` | - |
| `incident_id` | `INTEGER` |  | No | `NULL` | REFERENCES disciplinary_incidents(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `action_type` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `fine_amount_paise` | `INTEGER` |  | Yes | `0` | - |
| `suspension_start_date` | `TEXT` |  | Yes | `NULL` | - |
| `suspension_end_date` | `TEXT` |  | Yes | `NULL` | - |
| `issued_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `issued_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `hearing_date` | `TEXT` |  | Yes | `NULL` | - |
| `defense_statement` | `TEXT` |  | Yes | `NULL` | - |
| `appeal_status` | `TEXT` |  | Yes | `'None'` | - |
| `appeal_reason` | `TEXT` |  | Yes | `NULL` | - |
| `appeal_reviewed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `appeal_decision_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `appeal_remarks` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | Yes | `'Active'` | - |


### Table: `disciplinary_incidents` (24 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `incident_number` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `reported_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `category` | `TEXT` |  | No | `NULL` | - |
| `severity` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `incident_date` | `TEXT` |  | No | `NULL` | - |
| `incident_time` | `TEXT` |  | Yes | `NULL` | - |
| `location` | `TEXT` |  | Yes | `NULL` | - |
| `witness_statements` | `TEXT` |  | Yes | `NULL` | - |
| `evidence_urls` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Reported'` | - |
| `investigating_officer_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `findings` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `emergency_broadcasts` (3 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `broadcast_code` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `message` | `TEXT` |  | No | `NULL` | - |
| `severity` | `TEXT` |  | No | `'Urgent'` | - |
| `target_scope` | `TEXT` |  | No | `'Campus_Wide'` | - |
| `target_hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `broadcast_channels` | `TEXT` |  | No | `'In-App,Web-Push'` | - |
| `issued_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `issued_at` | `TIMESTAMP` |  | No | `CURRENT_TIMESTAMP` | - |
| `expires_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `emergency_sos_alarms` (17 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `alarm_code` | `TEXT` |  | No | `NULL` | - |
| `alarm_type` | `TEXT` |  | No | `NULL` | - |
| `location_hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `specific_location` | `TEXT` |  | No | `NULL` | - |
| `triggered_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `triggered_at` | `TIMESTAMP` |  | No | `CURRENT_TIMESTAMP` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `response_notes` | `TEXT` |  | Yes | `''` | - |
| `resolved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `resolved_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `fee_structures` (42 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `fee_category` | `TEXT` |  | No | `'Hostel Accommodation Fee'` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `room_type` | `TEXT` |  | No | `'All'` | - |
| `academic_year` | `TEXT` |  | No | `NULL` | - |
| `semester` | `TEXT` |  | No | `'All'` | - |
| `amount` | `REAL` |  | No | `NULL` | - |
| `payment_frequency` | `TEXT` |  | No | `'Semester'` | - |
| `is_mandatory` | `INTEGER` |  | No | `1` | - |
| `late_fine_amount` | `REAL` |  | No | `0.0` | - |
| `description` | `TEXT` |  | Yes | `''` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `amount_paise` | `INTEGER` |  | Yes | `0` | - |
| `late_fine_amount_paise` | `INTEGER` |  | Yes | `0` | - |


### Table: `fee_waiver_requests` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `waiver_code` | `TEXT` |  | No | `NULL` | - |
| `invoice_id` | `INTEGER` |  | No | `NULL` | REFERENCES invoices(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `requested_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `requested_amount_paise` | `INTEGER` |  | No | `NULL` | - |
| `waiver_category` | `TEXT` |  | No | `NULL` | - |
| `justification` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `decision_date` | `TEXT` |  | Yes | `NULL` | - |
| `decision_notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `floors` (4 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `building_id` | `INTEGER` |  | No | `NULL` | REFERENCES buildings(id) |
| `floor_number` | `INTEGER` |  | No | `NULL` | - |
| `floor_name` | `TEXT` |  | No | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `block_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES blocks(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `gate_entry_logs` (46 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `entry_number` | `TEXT` |  | No | `NULL` | - |
| `entry_type` | `TEXT` |  | No | `NULL` | - |
| `driver_or_person_name` | `TEXT` |  | No | `NULL` | - |
| `contact_phone` | `TEXT` |  | No | `NULL` | - |
| `vehicle_number` | `TEXT` |  | Yes | `NULL` | - |
| `company_or_agency` | `TEXT` |  | Yes | `NULL` | - |
| `purpose` | `TEXT` |  | No | `NULL` | - |
| `destination_hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `gate_number` | `TEXT` |  | No | `'Main Gate'` | - |
| `entry_time` | `TIMESTAMP` |  | No | `CURRENT_TIMESTAMP` | - |
| `exit_time` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Inside'` | - |
| `security_guard_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `governance_inspections` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `inspection_code` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `NULL` | - |
| `scope_type` | `TEXT` |  | No | `NULL` | - |
| `scope_id` | `TEXT` |  | No | `NULL` | - |
| `scheduled_date` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Scheduled'` | - |
| `lead_inspector_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `secondary_inspector_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `checklist_json` | `TEXT` |  | No | `'[]'` | - |
| `score_percent` | `REAL` |  | Yes | `NULL` | - |
| `overall_remarks` | `TEXT` |  | Yes | `NULL` | - |
| `completed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `closed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `closed_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `governance_policies` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `policy_code` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `content` | `TEXT` |  | No | `NULL` | - |
| `scope_type` | `TEXT` |  | No | `'institution'` | - |
| `scope_id` | `TEXT` |  | No | `'1'` | - |
| `version_number` | `INTEGER` |  | No | `1` | - |
| `status` | `TEXT` |  | No | `'Draft'` | - |
| `effective_date` | `TEXT` |  | Yes | `NULL` | - |
| `review_date` | `TEXT` |  | Yes | `NULL` | - |
| `author_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `reviewer_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approver_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `published_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `superseded_by_policy_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES governance_policies(id) |
| `change_summary` | `TEXT` |  | Yes | `NULL` | - |
| `attachment_url` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `governance_policy_versions` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `policy_id` | `INTEGER` |  | No | `NULL` | REFERENCES governance_policies(id) |
| `version_number` | `INTEGER` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `content` | `TEXT` |  | No | `NULL` | - |
| `change_summary` | `TEXT` |  | Yes | `NULL` | - |
| `effective_date` | `TEXT` |  | Yes | `NULL` | - |
| `approved_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `grievance_action_taken_reports` (15 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `report_code` | `TEXT` |  | No | `NULL` | - |
| `grievance_id` | `INTEGER` |  | No | `NULL` | REFERENCES grievance_cases(id) |
| `investigation_findings` | `TEXT` |  | No | `NULL` | - |
| `disciplinary_verdict` | `TEXT` |  | No | `NULL` | - |
| `fine_amount_paise` | `INTEGER` |  | No | `0` | - |
| `action_summary` | `TEXT` |  | No | `NULL` | - |
| `approved_by_authority` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `submitted_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `grievance_appeals` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `grievance_id` | `INTEGER` |  | No | `NULL` | REFERENCES grievance_cases(id) |
| `appellant_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `appeal_reason` | `TEXT` |  | No | `NULL` | - |
| `escalated_to_tier` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `review_verdict` | `TEXT` |  | Yes | `''` | - |
| `reviewed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `appealed_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `decided_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `grievance_cases` (33 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `grievance_code` | `TEXT` |  | No | `NULL` | - |
| `complainant_type` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES students(id) |
| `category` | `TEXT` |  | No | `NULL` | - |
| `subject` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `priority` | `TEXT` |  | No | `'Medium'` | - |
| `current_tier` | `TEXT` |  | No | `'Tier_1_Warden'` | - |
| `status` | `TEXT` |  | No | `'Open'` | - |
| `assigned_officer_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `sla_deadline` | `TEXT` |  | No | `NULL` | - |
| `is_anonymous` | `INTEGER` |  | No | `0` | - |
| `anonymous_token` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `resolved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `grievance_hearings` (15 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `grievance_id` | `INTEGER` |  | No | `NULL` | REFERENCES grievance_cases(id) |
| `hearing_date` | `TEXT` |  | No | `NULL` | - |
| `hearing_time` | `TEXT` |  | No | `NULL` | - |
| `venue_or_meeting_link` | `TEXT` |  | No | `NULL` | - |
| `committee_members_summary` | `TEXT` |  | No | `NULL` | - |
| `hearing_notes` | `TEXT` |  | Yes | `''` | - |
| `complainant_present` | `INTEGER` |  | No | `1` | - |
| `accused_present` | `INTEGER` |  | No | `1` | - |
| `conducted_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `grievance_witness_statements` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `grievance_id` | `INTEGER` |  | No | `NULL` | REFERENCES grievance_cases(id) |
| `witness_name` | `TEXT` |  | No | `NULL` | - |
| `witness_role` | `TEXT` |  | No | `NULL` | - |
| `statement_text` | `TEXT` |  | No | `NULL` | - |
| `recorded_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `recorded_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `guardians` (298 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `relationship` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | No | `NULL` | - |
| `email` | `TEXT` |  | Yes | `''` | - |
| `occupation` | `TEXT` |  | Yes | `''` | - |
| `address` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `historical_orphan_archives` (2 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `source_table` | `TEXT` |  | No | `NULL` | - |
| `source_record_id` | `INTEGER` |  | Yes | `NULL` | - |
| `broken_foreign_key_column` | `TEXT` |  | No | `NULL` | - |
| `original_referenced_id` | `INTEGER` |  | Yes | `NULL` | - |
| `record_payload_json` | `TEXT` |  | No | `NULL` | - |
| `archival_reason` | `TEXT` |  | No | `NULL` | - |
| `migration_version` | `TEXT` |  | No | `NULL` | - |
| `archived_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `hostels` (4 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `code` | `TEXT` |  | No | `NULL` | - |
| `hostel_type` | `TEXT` |  | No | `NULL` | - |
| `address` | `TEXT` |  | Yes | `''` | - |
| `warden_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `contact_phone` | `TEXT` |  | Yes | `''` | - |
| `contact_email` | `TEXT` |  | Yes | `''` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `institution_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES institutions(id) |
| `campus_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES campuses(id) |
| `category` | `TEXT` |  | Yes | `'General'` | - |
| `assistant_warden_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `supervisor_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `curfew_time` | `TEXT` |  | Yes | `'22:00'` | - |
| `visitor_hours` | `TEXT` |  | Yes | `'16:00 - 19:00'` | - |
| `mess_type` | `TEXT` |  | Yes | `'Veg and Non-Veg'` | - |
| `amenities` | `TEXT` |  | Yes | `'[]'` | - |
| `rules_policies` | `TEXT` |  | Yes | `''` | - |


### Table: `housekeeping_cleaning_logs` (40 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `log_code` | `TEXT` |  | No | `NULL` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `area_type` | `TEXT` |  | No | `NULL` | - |
| `room_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES rooms(id) |
| `area_name` | `TEXT` |  | No | `NULL` | - |
| `assigned_cleaner_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `cleaning_date` | `TEXT` |  | No | `NULL` | - |
| `cleaning_shift` | `TEXT` |  | No | `'Morning'` | - |
| `status` | `TEXT` |  | No | `'Scheduled'` | - |
| `cleanliness_rating` | `INTEGER` |  | Yes | `NULL` | - |
| `supervisor_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `inspection_notes` | `TEXT` |  | Yes | `''` | - |
| `completed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `inspection_corrective_actions` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `inspection_id` | `INTEGER` |  | No | `NULL` | REFERENCES governance_inspections(id) |
| `item_description` | `TEXT` |  | No | `NULL` | - |
| `severity` | `TEXT` |  | No | `'Medium'` | - |
| `corrective_action_required` | `TEXT` |  | No | `NULL` | - |
| `assigned_owner_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `due_date` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `remediation_notes` | `TEXT` |  | Yes | `NULL` | - |
| `remediated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `verified_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `verified_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `evidence_attachment_url` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `institutional_calendar_events` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `start_time` | `TIMESTAMP` |  | No | `NULL` | - |
| `end_time` | `TIMESTAMP` |  | No | `NULL` | - |
| `scope_type` | `TEXT` |  | No | `'institution'` | - |
| `scope_id` | `TEXT` |  | No | `'1'` | - |
| `responsible_department_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES departments(id) |
| `responsible_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Scheduled'` | - |
| `reminder_lead_hours` | `INTEGER` |  | Yes | `24` | - |
| `is_recurring` | `INTEGER` |  | Yes | `0` | - |
| `created_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `institutional_configs` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `scope_type` | `TEXT` |  | No | `NULL` | - |
| `scope_id` | `TEXT` |  | No | `NULL` | - |
| `config_key` | `TEXT` |  | No | `NULL` | - |
| `config_value` | `TEXT` |  | No | `NULL` | - |
| `is_secret` | `INTEGER` |  | No | `0` | - |
| `description` | `TEXT` |  | Yes | `NULL` | - |
| `updated_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `institutional_leadership_assignments` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `entity_type` | `TEXT` |  | No | `NULL` | - |
| `entity_id` | `INTEGER` |  | No | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `position_title` | `TEXT` |  | No | `NULL` | - |
| `role_code` | `TEXT` |  | No | `NULL` | - |
| `appointment_status` | `TEXT` |  | No | `'Active'` | - |
| `is_exclusive` | `INTEGER` |  | No | `1` | - |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | Yes | `NULL` | - |
| `appointed_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `termination_reason` | `TEXT` |  | Yes | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `institutional_staff_assignments` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `entity_type` | `TEXT` |  | No | `NULL` | - |
| `entity_id` | `INTEGER` |  | No | `NULL` | - |
| `designation` | `TEXT` |  | No | `'Administrative Staff'` | - |
| `assignment_type` | `TEXT` |  | No | `'Primary'` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | Yes | `NULL` | - |
| `assigned_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `transfer_reason` | `TEXT` |  | Yes | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `institutions` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `code` | `TEXT` |  | No | `NULL` | - |
| `legal_name` | `TEXT` |  | Yes | `NULL` | - |
| `established_year` | `INTEGER` |  | Yes | `NULL` | - |
| `affiliation` | `TEXT` |  | Yes | `NULL` | - |
| `website` | `TEXT` |  | Yes | `NULL` | - |
| `contact_email` | `TEXT` |  | Yes | `NULL` | - |
| `contact_phone` | `TEXT` |  | Yes | `NULL` | - |
| `address` | `TEXT` |  | Yes | `NULL` | - |
| `city` | `TEXT` |  | Yes | `NULL` | - |
| `state` | `TEXT` |  | Yes | `NULL` | - |
| `country` | `TEXT` |  | Yes | `'India'` | - |
| `postal_code` | `TEXT` |  | Yes | `NULL` | - |
| `logo_url` | `TEXT` |  | Yes | `NULL` | - |
| `timezone` | `TEXT` |  | Yes | `'Asia/Kolkata'` | - |
| `academic_year_start` | `TEXT` |  | Yes | `'07-01'` | - |
| `academic_year_end` | `TEXT` |  | Yes | `'06-30'` | - |
| `currency` | `TEXT` |  | Yes | `'INR'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `inventory_categories` (14 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `code` | `TEXT` |  | Yes | `NULL` | - |
| `is_active` | `INTEGER` |  | Yes | `1` | - |


### Table: `inventory_items` (41 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `item_code` | `TEXT` |  | No | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `category_id` | `INTEGER` |  | No | `NULL` | REFERENCES inventory_categories(id) |
| `supplier_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES suppliers(id) |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `description` | `TEXT` |  | Yes | `''` | - |
| `unit` | `TEXT` |  | No | `NULL` | - |
| `quantity_in_stock` | `REAL` |  | No | `0.0` | - |
| `min_reorder_level` | `REAL` |  | No | `0.0` | - |
| `max_stock_threshold` | `REAL` |  | Yes | `NULL` | - |
| `unit_price` | `REAL` |  | No | `0.0` | - |
| `storage_location` | `TEXT` |  | No | `'Main Store'` | - |
| `expiry_date` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `inventory_transactions` (12 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `transaction_reference` | `TEXT` |  | No | `NULL` | - |
| `item_id` | `INTEGER` |  | No | `NULL` | REFERENCES inventory_items(id) |
| `transaction_type` | `TEXT` |  | No | `NULL` | - |
| `quantity` | `REAL` |  | No | `NULL` | - |
| `unit_price` | `REAL` |  | No | `0.0` | - |
| `total_amount` | `REAL` |  | No | `0.0` | - |
| `supplier_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES suppliers(id) |
| `invoice_reference` | `TEXT` |  | Yes | `''` | - |
| `purchase_date` | `TEXT` |  | Yes | `NULL` | - |
| `department_destination` | `TEXT` |  | Yes | `''` | - |
| `purpose` | `TEXT` |  | Yes | `''` | - |
| `issued_to_user` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `source_location` | `TEXT` |  | Yes | `''` | - |
| `target_location` | `TEXT` |  | Yes | `''` | - |
| `adjustment_reason` | `TEXT` |  | Yes | `''` | - |
| `approval_status` | `TEXT` |  | No | `'Approved'` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `related_maintenance_task_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES maintenance_tasks(id) |
| `performed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `notes` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `invoice_items` (850 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `invoice_id` | `INTEGER` |  | No | `NULL` | REFERENCES invoices(id) |
| `title` | `TEXT` |  | No | `NULL` | - |
| `amount` | `REAL` |  | No | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `amount_paise` | `INTEGER` |  | Yes | `0` | - |


### Table: `invoices` (351 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `invoice_number` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `fee_structure_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES fee_structures(id) |
| `issue_date` | `TEXT` |  | No | `NULL` | - |
| `due_date` | `TEXT` |  | No | `NULL` | - |
| `total_amount` | `REAL` |  | No | `NULL` | - |
| `paid_amount` | `REAL` |  | No | `0.0` | - |
| `discount_amount` | `REAL` |  | No | `0.0` | - |
| `discount_reason` | `TEXT` |  | Yes | `''` | - |
| `fine_amount` | `REAL` |  | No | `0.0` | - |
| `status` | `TEXT` |  | No | `'Issued'` | - |
| `cancellation_reason` | `TEXT` |  | Yes | `''` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `total_amount_paise` | `INTEGER` |  | Yes | `0` | - |
| `paid_amount_paise` | `INTEGER` |  | Yes | `0` | - |
| `discount_amount_paise` | `INTEGER` |  | Yes | `0` | - |
| `fine_amount_paise` | `INTEGER` |  | Yes | `0` | - |


### Table: `kitchen_hygiene_audits` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `audit_reference` | `TEXT` |  | No | `NULL` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `audit_date` | `TEXT` |  | No | `NULL` | - |
| `refrigerator_temp_c` | `REAL` |  | Yes | `NULL` | - |
| `deep_freezer_temp_c` | `REAL` |  | Yes | `NULL` | - |
| `hot_holding_temp_c` | `REAL` |  | Yes | `NULL` | - |
| `food_sanitation_rating` | `INTEGER` |  | Yes | `NULL` | - |
| `personal_hygiene_rating` | `INTEGER` |  | Yes | `NULL` | - |
| `pest_control_status` | `TEXT` |  | No | `'Compliant'` | - |
| `water_testing_status` | `TEXT` |  | No | `'Potable'` | - |
| `compliance_score` | `REAL` |  | No | `NULL` | - |
| `corrective_actions` | `TEXT` |  | Yes | `NULL` | - |
| `audited_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `kitchen_production_logs` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `production_date` | `TEXT` |  | No | `NULL` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `meal_type` | `TEXT` |  | No | `NULL` | - |
| `expected_headcount` | `INTEGER` |  | No | `NULL` | - |
| `actual_portions_prepared` | `INTEGER` |  | No | `NULL` | - |
| `actual_portions_served` | `INTEGER` |  | No | `NULL` | - |
| `leftover_portions` | `INTEGER` |  | No | `0` | - |
| `food_waste_kg` | `REAL` |  | No | `0.0` | - |
| `cooking_start_time` | `TEXT` |  | Yes | `NULL` | - |
| `cooking_end_time` | `TEXT` |  | Yes | `NULL` | - |
| `head_chef_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `supervisor_notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `kitchen_ration_requisition_items` (15 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `requisition_id` | `INTEGER` |  | No | `NULL` | REFERENCES kitchen_ration_requisitions(id) |
| `item_id` | `INTEGER` |  | No | `NULL` | REFERENCES inventory_items(id) |
| `requested_quantity` | `REAL` |  | No | `NULL` | - |
| `issued_quantity` | `REAL` |  | No | `0.0` | - |
| `unit` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |


### Table: `kitchen_ration_requisitions` (15 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `requisition_number` | `TEXT` |  | No | `NULL` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `requisition_date` | `TEXT` |  | No | `NULL` | - |
| `meal_type` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `requested_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `issued_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `issued_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `remarks` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `kitchen_recipe_ingredients` (23 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `recipe_id` | `INTEGER` |  | No | `NULL` | REFERENCES kitchen_recipes(id) |
| `item_id` | `INTEGER` |  | No | `NULL` | REFERENCES inventory_items(id) |
| `quantity_per_yield` | `REAL` |  | No | `NULL` | - |
| `unit` | `TEXT` |  | No | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |


### Table: `kitchen_recipes` (23 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `recipe_name` | `TEXT` |  | No | `NULL` | - |
| `meal_type` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `'Main Course'` | - |
| `diet_type` | `TEXT` |  | No | `'Regular'` | - |
| `base_yield_servings` | `INTEGER` |  | No | `100` | - |
| `preparation_instructions` | `TEXT` |  | Yes | `NULL` | - |
| `allergens` | `TEXT` |  | Yes | `NULL` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `laundry_batches` (60 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `batch_number` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `hostel_id` | `INTEGER` |  | No | `NULL` | REFERENCES hostels(id) |
| `piece_count` | `INTEGER` |  | No | `NULL` | - |
| `weight_kg` | `REAL` |  | No | `0.0` | - |
| `special_care_items` | `TEXT` |  | Yes | `''` | - |
| `status` | `TEXT` |  | No | `'Received'` | - |
| `intake_staff_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `delivered_staff_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `received_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `delivered_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `leave_requests` (447 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `leave_type` | `TEXT` |  | No | `'Personal Leave'` | - |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | No | `NULL` | - |
| `departure_time` | `TEXT` |  | Yes | `NULL` | - |
| `expected_return_time` | `TEXT` |  | Yes | `NULL` | - |
| `reason` | `TEXT` |  | No | `NULL` | - |
| `destination` | `TEXT` |  | No | `NULL` | - |
| `emergency_contact` | `TEXT` |  | No | `NULL` | - |
| `guardian_contact` | `TEXT` |  | Yes | `NULL` | - |
| `document_url` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `rejection_reason` | `TEXT` |  | Yes | `NULL` | - |
| `reviewed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `parent_consent_status` | `TEXT` |  | Yes | `'Not_Required'` | - |
| `parent_consent_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `parent_consent_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `parent_remarks` | `TEXT` |  | Yes | `NULL` | - |
| `chief_warden_approval_required` | `INTEGER` |  | Yes | `0` | - |
| `chief_warden_approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `chief_warden_approved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `linen_inventory_logs` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `hostel_id` | `INTEGER` |  | No | `NULL` | REFERENCES hostels(id) |
| `linen_type` | `TEXT` |  | No | `NULL` | - |
| `total_stock` | `INTEGER` |  | No | `0` | - |
| `issued_to_students` | `INTEGER` |  | No | `0` | - |
| `in_laundry` | `INTEGER` |  | No | `0` | - |
| `condemned_damaged` | `INTEGER` |  | No | `0` | - |
| `last_audited_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `login_history` (7,618 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `username_or_email_attempted` | `TEXT` |  | No | `NULL` | - |
| `ip_address` | `TEXT` |  | Yes | `''` | - |
| `user_agent` | `TEXT` |  | Yes | `''` | - |
| `status` | `TEXT` |  | No | `NULL` | - |
| `failure_reason` | `TEXT` |  | Yes | `''` | - |
| `timestamp` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `maintenance_history` (1,821 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `task_id` | `INTEGER` |  | No | `NULL` | REFERENCES maintenance_tasks(id) |
| `updated_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `''` | - |
| `logged_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `maintenance_parts_consumed` (28 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `task_id` | `INTEGER` |  | No | `NULL` | REFERENCES maintenance_tasks(id) |
| `part_id` | `INTEGER` |  | No | `NULL` | REFERENCES spare_parts_inventory(id) |
| `quantity` | `INTEGER` |  | No | `1` | - |
| `unit_cost_paise` | `INTEGER` |  | No | `0` | - |
| `total_cost_paise` | `INTEGER` |  | No | `0` | - |
| `consumed_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `recorded_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |


### Table: `maintenance_tasks` (464 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `task_code` | `TEXT` |  | No | `NULL` | - |
| `complaint_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES complaints(id) |
| `room_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES rooms(id) |
| `building_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES buildings(id) |
| `bed_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES beds(id) |
| `category` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `priority` | `TEXT` |  | No | `'Medium'` | - |
| `status` | `TEXT` |  | No | `'Assigned'` | - |
| `assigned_worker` | `TEXT` |  | Yes | `''` | - |
| `assigned_to` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `resolution_notes` | `TEXT` |  | Yes | `''` | - |
| `completion_photo_url` | `TEXT` |  | Yes | `NULL` | - |
| `hold_reason` | `TEXT` |  | Yes | `NULL` | - |
| `deadline` | `TEXT` |  | Yes | `NULL` | - |
| `estimated_cost` | `REAL` |  | No | `0.0` | - |
| `actual_cost` | `REAL` |  | No | `0.0` | - |
| `scheduled_date` | `TEXT` |  | Yes | `''` | - |
| `verified_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `verified_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `completed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `meal_attendance` (2,256 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `subscription_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES mess_subscriptions(id) |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `date` | `TEXT` |  | No | `NULL` | - |
| `meal_type` | `TEXT` |  | No | `NULL` | - |
| `verification_method` | `TEXT` |  | No | `'Manual'` | - |
| `status` | `TEXT` |  | No | `'Present'` | - |
| `marked_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `correction_reason` | `TEXT` |  | Yes | `''` | - |
| `corrected_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `marked_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `mess_menus` (4 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `menu_date` | `TEXT` |  | Yes | `NULL` | - |
| `day_of_week` | `TEXT` |  | No | `NULL` | - |
| `meal_type` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | Yes | `''` | - |
| `items_description` | `TEXT` |  | No | `NULL` | - |
| `items` | `TEXT` |  | No | `'[]'` | - |
| `start_time` | `TEXT` |  | Yes | `''` | - |
| `end_time` | `TEXT` |  | Yes | `''` | - |
| `is_special` | `INTEGER` |  | No | `0` | - |
| `status` | `TEXT` |  | No | `'Published'` | - |
| `cancelled_reason` | `TEXT` |  | Yes | `''` | - |
| `created_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `mess_rebates` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `rebate_reference` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `subscription_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES mess_subscriptions(id) |
| `leave_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES leave_requests(id) |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | No | `NULL` | - |
| `total_days` | `INTEGER` |  | No | `NULL` | - |
| `daily_rebate_rate_paise` | `INTEGER` |  | No | `NULL` | - |
| `total_rebate_paise` | `INTEGER` |  | No | `NULL` | - |
| `reason` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Requested'` | - |
| `requested_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `decision_date` | `TEXT` |  | Yes | `NULL` | - |
| `decision_notes` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `mess_subscriptions` (250 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `subscription_reference` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `plan_type` | `TEXT` |  | No | `NULL` | - |
| `diet_type` | `TEXT` |  | No | `'Regular'` | - |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | No | `NULL` | - |
| `monthly_fee` | `REAL` |  | No | `NULL` | - |
| `total_fee` | `REAL` |  | No | `0.0` | - |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `invoice_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES invoices(id) |
| `is_exempted` | `INTEGER` |  | No | `0` | - |
| `exemption_reason` | `TEXT` |  | Yes | `''` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `night_patrol_logs` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `patrol_date` | `DATE` |  | No | `NULL` | - |
| `shift` | `TEXT` |  | No | `NULL` | - |
| `route_name` | `TEXT` |  | No | `NULL` | - |
| `checkpoint_name` | `TEXT` |  | No | `NULL` | - |
| `scanned_at` | `TIMESTAMP` |  | No | `CURRENT_TIMESTAMP` | - |
| `security_guard_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Normal'` | - |
| `observations` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `no_dues_clearances` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `request_id` | `INTEGER` |  | No | `NULL` | REFERENCES no_dues_requests(id) |
| `department_name` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `dues_amount_paise` | `INTEGER` |  | No | `0` | - |
| `clearance_remarks` | `TEXT` |  | Yes | `''` | - |
| `cleared_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `cleared_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `no_dues_requests` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `request_code` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `academic_year` | `TEXT` |  | No | `NULL` | - |
| `reason` | `TEXT` |  | No | `NULL` | - |
| `overall_status` | `TEXT` |  | No | `'Pending_Approvals'` | - |
| `requested_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `completed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `notification_deliveries` (35,910 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `notification_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES notifications(id) |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `channel` | `TEXT` |  | No | `NULL` | - |
| `provider` | `TEXT` |  | No | `NULL` | - |
| `delivery_status` | `TEXT` |  | No | `NULL` | - |
| `attempt_count` | `INTEGER` |  | Yes | `1` | - |
| `error_code` | `TEXT` |  | Yes | `''` | - |
| `safe_error_message` | `TEXT` |  | Yes | `''` | - |
| `provider_message_id` | `TEXT` |  | Yes | `''` | - |
| `attempted_at` | `TEXT` |  | No | `NULL` | - |
| `completed_at` | `TEXT` |  | Yes | `NULL` | - |


### Table: `notification_preferences` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `in_app_enabled` | `INTEGER` |  | Yes | `1` | - |
| `email_enabled` | `INTEGER` |  | Yes | `0` | - |
| `browser_enabled` | `INTEGER` |  | Yes | `0` | - |
| `disabled_categories` | `TEXT` |  | Yes | `'[]'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `notifications` (68,513 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `title` | `TEXT` |  | No | `NULL` | - |
| `message` | `TEXT` |  | No | `NULL` | - |
| `notification_type` | `TEXT` |  | No | `'info'` | - |
| `is_read` | `INTEGER` |  | No | `0` | - |
| `read_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `category` | `TEXT` |  | Yes | `'general'` | - |
| `priority` | `TEXT` |  | Yes | `'Normal'` | - |
| `related_entity_type` | `TEXT` |  | Yes | `''` | - |
| `related_entity_id` | `TEXT` |  | Yes | `''` | - |
| `event_key` | `TEXT` |  | Yes | `''` | - |
| `delivery_channel` | `TEXT` |  | Yes | `'in_app'` | - |


### Table: `outpasses` (236 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `outpass_number` | `TEXT` |  | No | `NULL` | - |
| `leave_request_id` | `INTEGER` |  | No | `NULL` | REFERENCES leave_requests(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `status` | `TEXT` |  | No | `'Issued'` | - |
| `expected_exit_time` | `TEXT` |  | No | `NULL` | - |
| `expected_return_time` | `TEXT` |  | No | `NULL` | - |
| `actual_exit_time` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `actual_return_time` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `exit_verified_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `return_verified_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `exit_remarks` | `TEXT` |  | Yes | `''` | - |
| `return_remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `curfew_time` | `TEXT` |  | Yes | `NULL` | - |
| `is_curfew_violation` | `INTEGER` |  | Yes | `0` | - |
| `infraction_id` | `INTEGER` |  | Yes | `NULL` | - |
| `qr_code` | `TEXT` |  | Yes | `NULL` | - |


### Table: `parent_student_links` (298 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `parent_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `guardian_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES guardians(id) |
| `relationship` | `TEXT` |  | No | `'Parent'` | - |
| `verified_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `password_resets` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `reset_token_hash` | `TEXT` |  | No | `NULL` | - |
| `expires_at` | `TIMESTAMP` |  | No | `NULL` | - |
| `is_used` | `INTEGER` |  | No | `0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `payment_gateway_orders` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `order_id` | `TEXT` |  | No | `NULL` | - |
| `invoice_id` | `INTEGER` |  | No | `NULL` | REFERENCES invoices(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `amount_paise` | `INTEGER` |  | No | `NULL` | - |
| `currency` | `TEXT` |  | No | `'INR'` | - |
| `gateway_provider` | `TEXT` |  | No | `'Razorpay'` | - |
| `gateway_order_id` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Created'` | - |
| `gateway_payment_id` | `TEXT` |  | Yes | `NULL` | - |
| `gateway_signature` | `TEXT` |  | Yes | `NULL` | - |
| `callback_payload` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `payments` (324 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `payment_reference` | `TEXT` |  | No | `NULL` | - |
| `invoice_id` | `INTEGER` |  | No | `NULL` | REFERENCES invoices(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `amount` | `REAL` |  | No | `NULL` | - |
| `payment_method` | `TEXT` |  | No | `NULL` | - |
| `payment_date` | `TEXT` |  | No | `NULL` | - |
| `transaction_id` | `TEXT` |  | Yes | `''` | - |
| `receipt_number` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Completed'` | - |
| `notes` | `TEXT` |  | Yes | `''` | - |
| `reversal_reason` | `TEXT` |  | Yes | `''` | - |
| `reversed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `recorded_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `amount_paise` | `INTEGER` |  | Yes | `0` | - |


### Table: `permission_change_history` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `role_id` | `INTEGER` |  | No | `NULL` | REFERENCES roles(id) |
| `permission_id` | `INTEGER` |  | No | `NULL` | REFERENCES permissions(id) |
| `action` | `TEXT` |  | No | `NULL` | - |
| `changed_by_user_id` | `INTEGER` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `permissions` (251 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `module` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `code` | `TEXT` |  | Yes | `NULL` | - |
| `display_name` | `TEXT` |  | Yes | `NULL` | - |
| `action` | `TEXT` |  | Yes | `'view'` | - |
| `sensitivity` | `TEXT` |  | Yes | `'Internal'` | - |
| `is_active` | `INTEGER` |  | Yes | `1` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `preventive_maintenance_schedules` (95 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `schedule_code` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `NULL` | - |
| `frequency` | `TEXT` |  | No | `NULL` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `last_run_date` | `TEXT` |  | Yes | `NULL` | - |
| `next_due_date` | `TEXT` |  | No | `NULL` | - |
| `assigned_specialist_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Active'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `purchase_order_items` (39 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `po_id` | `INTEGER` |  | No | `NULL` | REFERENCES purchase_orders(id) |
| `item_id` | `INTEGER` |  | No | `NULL` | REFERENCES inventory_items(id) |
| `ordered_quantity` | `REAL` |  | No | `NULL` | - |
| `unit_price_paise` | `INTEGER` |  | No | `NULL` | - |
| `total_paise` | `INTEGER` |  | No | `NULL` | - |
| `received_quantity` | `REAL` |  | No | `0.0` | - |
| `unit` | `TEXT` |  | No | `NULL` | - |


### Table: `purchase_orders` (39 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `po_number` | `TEXT` |  | No | `NULL` | - |
| `supplier_id` | `INTEGER` |  | No | `NULL` | REFERENCES suppliers(id) |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `order_date` | `TEXT` |  | No | `NULL` | - |
| `expected_delivery_date` | `TEXT` |  | Yes | `NULL` | - |
| `total_amount_paise` | `INTEGER` |  | No | `0` | - |
| `tax_amount_paise` | `INTEGER` |  | No | `0` | - |
| `status` | `TEXT` |  | No | `'Draft'` | - |
| `created_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `delivery_address` | `TEXT` |  | Yes | `NULL` | - |
| `terms_and_conditions` | `TEXT` |  | Yes | `NULL` | - |
| `cancellation_reason` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `refresh_tokens` (6,885 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `token_hash` | `TEXT` |  | No | `NULL` | - |
| `device_info` | `TEXT` |  | Yes | `''` | - |
| `ip_address` | `TEXT` |  | Yes | `''` | - |
| `is_revoked` | `INTEGER` |  | No | `0` | - |
| `expires_at` | `TIMESTAMP` |  | No | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `replaced_by_token_hash` | `TEXT` |  | Yes | `NULL` | - |


### Table: `refunds` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `refund_reference` | `TEXT` |  | No | `NULL` | - |
| `payment_id` | `INTEGER` |  | No | `NULL` | REFERENCES payments(id) |
| `invoice_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES invoices(id) |
| `student_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES students(id) |
| `amount` | `REAL` |  | No | `NULL` | - |
| `reason` | `TEXT` |  | No | `NULL` | - |
| `refund_method` | `TEXT` |  | No | `'Bank_Transfer'` | - |
| `rejection_reason` | `TEXT` |  | Yes | `''` | - |
| `status` | `TEXT` |  | No | `'Requested'` | - |
| `requested_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reviewed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `processed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `transaction_reference` | `TEXT` |  | Yes | `''` | - |
| `processed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `amount_paise` | `INTEGER` |  | Yes | `0` | - |


### Table: `registration_request_wards` (48 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `registration_request_id` | `INTEGER` |  | No | `NULL` | REFERENCES registration_requests(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `relationship` | `TEXT` |  | No | `'Parent'` | - |
| `student_approval_status` | `TEXT` |  | No | `'Pending'` | - |
| `student_approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `student_approved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `administrative_approval_status` | `TEXT` |  | No | `'Pending'` | - |
| `administrative_approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `administrative_approved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `rejection_reason` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `registration_requests` (1,098 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `username` | `TEXT` |  | No | `NULL` | - |
| `email` | `TEXT` |  | No | `NULL` | - |
| `first_name` | `TEXT` |  | No | `NULL` | - |
| `last_name` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | Yes | `NULL` | - |
| `requested_role` | `TEXT` |  | No | `NULL` | - |
| `specialization` | `TEXT` |  | Yes | `NULL` | - |
| `student_roll_no` | `TEXT` |  | Yes | `NULL` | - |
| `branch` | `TEXT` |  | Yes | `NULL` | - |
| `linked_student_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES students(id) |
| `relationship` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `admin_warden_approval_status` | `TEXT` |  | No | `'Pending'` | - |
| `admin_warden_approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `admin_warden_approved_at` | `TEXT` |  | Yes | `NULL` | - |
| `admin_warden_role` | `TEXT` |  | Yes | `NULL` | - |
| `student_approval_status` | `TEXT` |  | No | `'Pending'` | - |
| `student_approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `student_approved_at` | `TEXT` |  | Yes | `NULL` | - |
| `rejection_reason` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TEXT` |  | No | `datetime('now')` | - |
| `updated_at` | `TEXT` |  | No | `datetime('now')` | - |
| `staff_id` | `TEXT` |  | Yes | `NULL` | - |
| `gender` | `TEXT` |  | Yes | `'Male'` | - |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |


### Table: `role_change_history` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `changed_by_user_id` | `INTEGER` |  | Yes | `NULL` | - |
| `old_role` | `TEXT` |  | Yes | `NULL` | - |
| `new_role` | `TEXT` |  | Yes | `NULL` | - |
| `reason` | `TEXT` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `role_permissions` (816 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `role_id` | `INTEGER` |  | No | `NULL` | REFERENCES roles(id) |
| `permission_id` | `INTEGER` |  | No | `NULL` | REFERENCES permissions(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `roles` (32 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | Yes | `''` | - |
| `is_system` | `INTEGER` |  | No | `0` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `code` | `TEXT` |  | Yes | `NULL` | - |
| `stakeholder_category` | `TEXT` |  | Yes | `'Operational / Student Life'` | - |
| `is_system_role` | `INTEGER` |  | Yes | `1` | - |
| `department_code` | `TEXT` |  | Yes | `NULL` | - |


### Table: `room_allocations` (253 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `bed_id` | `INTEGER` |  | No | `NULL` | REFERENCES beds(id) |
| `room_id` | `INTEGER` |  | No | `NULL` | REFERENCES rooms(id) |
| `start_date` | `TEXT` |  | No | `NULL` | - |
| `end_date` | `TEXT` |  | Yes | `NULL` | - |
| `fee_status` | `TEXT` |  | No | `'Pending'` | - |
| `allocation_status` | `TEXT` |  | No | `'Active'` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `allocated_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `approval_status` | `TEXT` |  | No | `'Approved'` | - |
| `checkin_date` | `TEXT` |  | Yes | `NULL` | - |
| `checkout_date` | `TEXT` |  | Yes | `NULL` | - |
| `checkout_reason` | `TEXT` |  | Yes | `NULL` | - |


### Table: `room_asset_audits` (33 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `audit_code` | `TEXT` |  | No | `NULL` | - |
| `room_id` | `INTEGER` |  | No | `NULL` | REFERENCES rooms(id) |
| `audited_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `audit_date` | `TEXT` |  | No | `NULL` | - |
| `fan_condition` | `TEXT` |  | No | `'Good'` | - |
| `lights_condition` | `TEXT` |  | No | `'Good'` | - |
| `switches_condition` | `TEXT` |  | No | `'Good'` | - |
| `furniture_condition` | `TEXT` |  | No | `'Good'` | - |
| `plumbing_condition` | `TEXT` |  | No | `'Good'` | - |
| `overall_rating` | `TEXT` |  | No | `'Good'` | - |
| `repair_job_created` | `INTEGER` |  | No | `0` | - |
| `notes` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `room_handovers` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `allocation_id` | `INTEGER` |  | No | `NULL` | REFERENCES room_allocations(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `room_id` | `INTEGER` |  | No | `NULL` | REFERENCES rooms(id) |
| `bed_id` | `INTEGER` |  | No | `NULL` | REFERENCES beds(id) |
| `handover_type` | `TEXT` |  | No | `NULL` | - |
| `handover_date` | `TEXT` |  | No | `NULL` | - |
| `inspected_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `items_checklist_json` | `TEXT` |  | No | `'[]'` | - |
| `cleanliness_score` | `INTEGER` |  | Yes | `5` | - |
| `damages_notes` | `TEXT` |  | Yes | `''` | - |
| `damage_assessed_amount` | `REAL` |  | Yes | `0.0` | - |
| `acknowledged_by_student` | `INTEGER` |  | No | `1` | - |
| `student_remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `room_inspections` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `inspection_number` | `TEXT` |  | No | `NULL` | - |
| `room_id` | `INTEGER` |  | No | `NULL` | REFERENCES rooms(id) |
| `hostel_id` | `INTEGER` |  | No | `NULL` | REFERENCES hostels(id) |
| `inspected_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `inspection_date` | `TEXT` |  | No | `NULL` | - |
| `cleanliness_score` | `INTEGER` |  | Yes | `NULL` | - |
| `safety_compliance_score` | `INTEGER` |  | Yes | `NULL` | - |
| `unauthorized_items_found` | `TEXT` |  | Yes | `NULL` | - |
| `maintenance_issues_noted` | `TEXT` |  | Yes | `NULL` | - |
| `action_required` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Completed'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `room_transfers` (106 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `allocation_id` | `INTEGER` |  | No | `NULL` | REFERENCES room_allocations(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `from_bed_id` | `INTEGER` |  | No | `NULL` | REFERENCES beds(id) |
| `to_bed_id` | `INTEGER` |  | No | `NULL` | REFERENCES beds(id) |
| `reason` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `requested_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `reviewed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reviewed_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `room_turnaround_logs` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `room_id` | `INTEGER` |  | No | `NULL` | REFERENCES rooms(id) |
| `previous_allocation_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES room_allocations(id) |
| `turnaround_stage` | `TEXT` |  | No | `'Vacant'` | - |
| `is_sanitized` | `INTEGER` |  | No | `0` | - |
| `readiness_date` | `TEXT` |  | Yes | `NULL` | - |
| `certified_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `rooms` (166 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `floor_id` | `INTEGER` |  | No | `NULL` | REFERENCES floors(id) |
| `room_number` | `TEXT` |  | No | `NULL` | - |
| `room_type` | `TEXT` |  | No | `NULL` | - |
| `capacity` | `INTEGER` |  | No | `NULL` | - |
| `base_fee` | `REAL` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Available'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `maintenance_status` | `TEXT` |  | No | `'Operational'` | - |
| `condition_rating` | `TEXT` |  | Yes | `'Good'` | - |
| `amenities` | `TEXT` |  | Yes | `'[]'` | - |
| `is_ac` | `INTEGER` |  | No | `0` | - |
| `attached_washroom` | `INTEGER` |  | No | `0` | - |


### Table: `schema_migrations` (32 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `version` | `TEXT` |  | No | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `applied_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `search_index_fts` (2,811 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `entity_type` | `ANY` |  | Yes | `NULL` | - |
| `entity_id` | `ANY` |  | Yes | `NULL` | - |
| `title` | `ANY` |  | Yes | `NULL` | - |
| `subtitle` | `ANY` |  | Yes | `NULL` | - |
| `content` | `ANY` |  | Yes | `NULL` | - |
| `tags` | `ANY` |  | Yes | `NULL` | - |
| `hostel_id` | `ANY` |  | Yes | `NULL` | - |


### Table: `search_index_fts_config` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `k` | `ANY` | PK | No | `NULL` | - |
| `v` | `ANY` |  | Yes | `NULL` | - |


### Table: `search_index_fts_content` (2,811 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `c0` | `ANY` |  | Yes | `NULL` | - |
| `c1` | `ANY` |  | Yes | `NULL` | - |
| `c2` | `ANY` |  | Yes | `NULL` | - |
| `c3` | `ANY` |  | Yes | `NULL` | - |
| `c4` | `ANY` |  | Yes | `NULL` | - |
| `c5` | `ANY` |  | Yes | `NULL` | - |
| `c6` | `ANY` |  | Yes | `NULL` | - |


### Table: `search_index_fts_data` (99 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `block` | `BLOB` |  | Yes | `NULL` | - |


### Table: `search_index_fts_docsize` (2,811 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `sz` | `BLOB` |  | Yes | `NULL` | - |


### Table: `search_index_fts_idx` (85 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `segid` | `ANY` | PK | No | `NULL` | - |
| `term` | `ANY` | PK | No | `NULL` | - |
| `pgno` | `ANY` |  | Yes | `NULL` | - |


### Table: `security_incidents` (21 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `incident_number` | `TEXT` |  | No | `NULL` | - |
| `incident_category` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `location_hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `specific_location` | `TEXT` |  | No | `NULL` | - |
| `incident_time` | `TIMESTAMP` |  | No | `NULL` | - |
| `severity` | `TEXT` |  | No | `'Medium'` | - |
| `reported_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Reported'` | - |
| `investigating_officer_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `findings` | `TEXT` |  | Yes | `NULL` | - |
| `corrective_action` | `TEXT` |  | Yes | `NULL` | - |
| `resolved_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `separation_of_duties_rules` (19 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `rule_code` | `TEXT` |  | No | `NULL` | - |
| `rule_name` | `TEXT` |  | No | `NULL` | - |
| `description` | `TEXT` |  | No | `NULL` | - |
| `module` | `TEXT` |  | No | `NULL` | - |
| `conflicting_action_a` | `TEXT` |  | No | `NULL` | - |
| `conflicting_action_b` | `TEXT` |  | No | `NULL` | - |
| `enforcement_level` | `TEXT` |  | Yes | `'Strict'` | - |
| `is_active` | `INTEGER` |  | Yes | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `sick_leave_certificates` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `certificate_number` | `TEXT` |  | No | `NULL` | - |
| `opd_visit_id` | `INTEGER` |  | No | `NULL` | REFERENCES clinic_opd_visits(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `leave_request_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES leave_requests(id) |
| `recommended_start_date` | `DATE` |  | No | `NULL` | - |
| `recommended_end_date` | `DATE` |  | No | `NULL` | - |
| `diagnosis_summary` | `TEXT` |  | No | `NULL` | - |
| `hospital_admit` | `INTEGER` |  | No | `0` | - |
| `issued_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Issued'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `sla_escalation_logs` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `entity_type` | `TEXT` |  | No | `NULL` | - |
| `entity_id` | `INTEGER` |  | No | `NULL` | - |
| `previous_tier` | `TEXT` |  | No | `NULL` | - |
| `escalated_to_tier` | `TEXT` |  | No | `NULL` | - |
| `trigger_reason` | `TEXT` |  | No | `NULL` | - |
| `escalated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `acknowledged_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `acknowledged_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `spare_parts_inventory` (29 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `part_code` | `TEXT` |  | No | `NULL` | - |
| `part_name` | `TEXT` |  | No | `NULL` | - |
| `trade_category` | `TEXT` |  | No | `NULL` | - |
| `stock_quantity` | `INTEGER` |  | No | `0` | - |
| `unit_cost_paise` | `INTEGER` |  | No | `0` | - |
| `reorder_level` | `INTEGER` |  | No | `5` | - |
| `unit_of_measure` | `TEXT` |  | No | `'Units'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `sports_equipment` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `equipment_code` | `TEXT` |  | No | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `sport_category` | `TEXT` |  | No | `NULL` | - |
| `total_quantity` | `INTEGER` |  | No | `NULL` | - |
| `available_quantity` | `INTEGER` |  | No | `NULL` | - |
| `condition_status` | `TEXT` |  | No | `'Good'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `sports_equipment_issuances` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `issue_code` | `TEXT` |  | No | `NULL` | - |
| `equipment_id` | `INTEGER` |  | No | `NULL` | REFERENCES sports_equipment(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `quantity` | `INTEGER` |  | No | `1` | - |
| `issued_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `expected_return_at` | `ANY` |  | No | `NULL` | - |
| `returned_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `return_condition` | `TEXT` |  | Yes | `NULL` | - |
| `penalty_fine_paise` | `INTEGER` |  | No | `0` | - |
| `issued_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `status` | `TEXT` |  | No | `'Issued'` | - |


### Table: `sports_facility_bookings` (10 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `booking_code` | `TEXT` |  | No | `NULL` | - |
| `facility_name` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `booking_date` | `TEXT` |  | No | `NULL` | - |
| `start_slot` | `TEXT` |  | No | `NULL` | - |
| `end_slot` | `TEXT` |  | No | `NULL` | - |
| `player_count` | `INTEGER` |  | No | `1` | - |
| `status` | `TEXT` |  | No | `'Confirmed'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `sqlite_sequence` (98 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `name` | `ANY` |  | Yes | `NULL` | - |
| `seq` | `ANY` |  | Yes | `NULL` | - |


### Table: `staff_profiles` (78 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `employee_id` | `TEXT` |  | Yes | `NULL` | - |
| `category` | `TEXT` |  | No | `'staff'` | - |
| `designation` | `TEXT` |  | Yes | `''` | - |
| `department` | `TEXT` |  | Yes | `''` | - |
| `specialization` | `TEXT` |  | Yes | `''` | - |
| `employment_type` | `TEXT` |  | Yes | `'Full-Time'` | - |
| `date_of_joining` | `TEXT` |  | Yes | `NULL` | - |
| `assigned_location` | `TEXT` |  | Yes | `''` | - |
| `permanent_address` | `TEXT` |  | Yes | `''` | - |
| `current_address` | `TEXT` |  | Yes | `''` | - |
| `city` | `TEXT` |  | Yes | `''` | - |
| `state` | `TEXT` |  | Yes | `''` | - |
| `postal_code` | `TEXT` |  | Yes | `''` | - |
| `emergency_contact_name` | `TEXT` |  | Yes | `''` | - |
| `emergency_contact_phone` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `country` | `TEXT` |  | Yes | `'India'` | - |


### Table: `student_documents` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `document_type` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `file_path` | `TEXT` |  | No | `NULL` | - |
| `verification_status` | `TEXT` |  | No | `'Pending'` | - |
| `uploaded_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `student_guardians` (298 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `guardian_id` | `INTEGER` |  | No | `NULL` | REFERENCES guardians(id) |
| `is_primary` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `student_letters` (12 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `letter_type` | `TEXT` |  | No | `NULL` | - |
| `title` | `TEXT` |  | No | `NULL` | - |
| `reference_number` | `TEXT` |  | No | `NULL` | - |
| `content` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Issued'` | - |
| `issued_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `issued_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `valid_until` | `TEXT` |  | Yes | `NULL` | - |
| `metadata_json` | `TEXT` |  | Yes | `'{}'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `student_medical_profiles` (250 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `blood_group` | `TEXT` |  | No | `NULL` | - |
| `known_allergies` | `TEXT` |  | Yes | `''` | - |
| `chronic_conditions` | `TEXT` |  | Yes | `''` | - |
| `emergency_contact_name` | `TEXT` |  | No | `NULL` | - |
| `emergency_contact_phone` | `TEXT` |  | No | `NULL` | - |
| `current_medications` | `TEXT` |  | Yes | `''` | - |
| `dietary_restrictions` | `TEXT` |  | Yes | `''` | - |
| `insurance_policy_no` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `student_welfare_records` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `record_number` | `TEXT` |  | No | `NULL` | - |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `recorded_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `category` | `TEXT` |  | No | `NULL` | - |
| `summary` | `TEXT` |  | No | `NULL` | - |
| `detailed_notes` | `TEXT` |  | Yes | `NULL` | - |
| `follow_up_date` | `TEXT` |  | Yes | `NULL` | - |
| `referral_to` | `TEXT` |  | Yes | `NULL` | - |
| `confidentiality_level` | `TEXT` |  | No | `'Confidential'` | - |
| `status` | `TEXT` |  | No | `'Open'` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `students` (1,145 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `student_id` | `TEXT` |  | No | `NULL` | - |
| `user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `first_name` | `TEXT` |  | No | `NULL` | - |
| `last_name` | `TEXT` |  | No | `NULL` | - |
| `email` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | No | `NULL` | - |
| `gender` | `TEXT` |  | No | `NULL` | - |
| `date_of_birth` | `TEXT` |  | Yes | `NULL` | - |
| `blood_group` | `TEXT` |  | Yes | `NULL` | - |
| `branch` | `TEXT` |  | No | `NULL` | - |
| `academic_year` | `TEXT` |  | No | `NULL` | - |
| `semester` | `INTEGER` |  | Yes | `1` | - |
| `address` | `TEXT` |  | Yes | `NULL` | - |
| `admission_date` | `TEXT` |  | No | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending'` | - |
| `created_at` | `TEXT` |  | Yes | `datetime('now')` | - |
| `updated_at` | `TEXT` |  | Yes | `datetime('now')` | - |
| `course` | `TEXT` |  | Yes | `'B.Tech'` | - |
| `permanent_address` | `TEXT` |  | Yes | `''` | - |
| `current_address` | `TEXT` |  | Yes | `''` | - |
| `city` | `TEXT` |  | Yes | `''` | - |
| `state` | `TEXT` |  | Yes | `''` | - |
| `postal_code` | `TEXT` |  | Yes | `''` | - |
| `country` | `TEXT` |  | Yes | `'India'` | - |
| `guardian_name` | `TEXT` |  | Yes | `''` | - |
| `guardian_relation` | `TEXT` |  | Yes | `'Parent'` | - |
| `guardian_phone` | `TEXT` |  | Yes | `''` | - |
| `guardian_email` | `TEXT` |  | Yes | `''` | - |
| `emergency_contact_name` | `TEXT` |  | Yes | `''` | - |
| `emergency_contact_phone` | `TEXT` |  | Yes | `''` | - |


### Table: `suppliers` (5 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `contact_person` | `TEXT` |  | Yes | `''` | - |
| `phone` | `TEXT` |  | Yes | `''` | - |
| `email` | `TEXT` |  | Yes | `''` | - |
| `address` | `TEXT` |  | Yes | `''` | - |
| `category` | `TEXT` |  | Yes | `'General'` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `system_metadata` (1 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `key` | `TEXT` |  | Yes | `NULL` | - |
| `value` | `TEXT` |  | Yes | `NULL` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `system_setting_history` (115 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `setting_key` | `TEXT` |  | No | `NULL` | - |
| `old_value` | `TEXT` |  | Yes | `NULL` | - |
| `new_value` | `TEXT` |  | No | `NULL` | - |
| `changed_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reason` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `system_settings` (29 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `setting_key` | `TEXT` |  | No | `NULL` | - |
| `setting_value` | `TEXT` |  | No | `NULL` | - |
| `category` | `TEXT` |  | No | `'general'` | - |
| `description` | `TEXT` |  | Yes | `''` | - |
| `is_encrypted` | `INTEGER` |  | No | `0` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `transport_requisitions` (41 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `requisition_code` | `TEXT` |  | No | `NULL` | - |
| `requested_by` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `purpose_or_event` | `TEXT` |  | No | `NULL` | - |
| `destination` | `TEXT` |  | No | `NULL` | - |
| `travel_date` | `TEXT` |  | No | `NULL` | - |
| `departure_time` | `TEXT` |  | No | `NULL` | - |
| `estimated_return_time` | `TEXT` |  | No | `NULL` | - |
| `passenger_count` | `INTEGER` |  | No | `NULL` | - |
| `assigned_vehicle_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES campus_vehicles(id) |
| `status` | `TEXT` |  | No | `'Submitted'` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `approval_remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `transport_routes` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `route_code` | `TEXT` |  | No | `NULL` | - |
| `route_name` | `TEXT` |  | No | `NULL` | - |
| `origin` | `TEXT` |  | No | `NULL` | - |
| `destination` | `TEXT` |  | No | `NULL` | - |
| `scheduled_departure` | `TEXT` |  | No | `NULL` | - |
| `frequency` | `TEXT` |  | No | `'Daily'` | - |
| `assigned_vehicle_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES campus_vehicles(id) |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `user_departments` (578 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `department_id` | `INTEGER` |  | No | `NULL` | REFERENCES departments(id) |
| `role_in_department` | `TEXT` |  | Yes | `NULL` | - |
| `is_primary` | `INTEGER` |  | No | `1` | - |
| `assigned_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `user_roles` (1,646 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `role_id` | `INTEGER` |  | No | `NULL` | REFERENCES roles(id) |
| `assigned_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `status` | `TEXT` |  | Yes | `'Active'` | - |
| `valid_from` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `valid_until` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `assigned_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `reason` | `TEXT` |  | Yes | `NULL` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |


### Table: `user_scope_assignments` (2 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `scope_type` | `TEXT` |  | No | `NULL` | - |
| `scope_id` | `TEXT` |  | No | `NULL` | - |
| `assigned_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `status` | `TEXT` |  | Yes | `'Active'` | - |
| `assigned_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `valid_until` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `notes` | `TEXT` |  | Yes | `NULL` | - |


### Table: `users` (1,741 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `username` | `TEXT` |  | No | `NULL` | - |
| `email` | `TEXT` |  | No | `NULL` | - |
| `password_hash` | `TEXT` |  | No | `NULL` | - |
| `salt` | `TEXT` |  | No | `NULL` | - |
| `first_name` | `TEXT` |  | No | `NULL` | - |
| `last_name` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | Yes | `''` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `failed_login_attempts` | `INTEGER` |  | No | `0` | - |
| `locked_until` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `linked_student_id` | `INTEGER` |  | Yes | `NULL` | - |
| `linked_hostel_id` | `INTEGER` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `staff_id` | `TEXT` |  | Yes | `NULL` | - |
| `gender` | `TEXT` |  | Yes | `'Male'` | - |
| `account_status` | `TEXT` |  | Yes | `'Active'` | - |
| `token_version` | `INTEGER` |  | Yes | `1` | - |
| `status_reason` | `TEXT` |  | Yes | `NULL` | - |
| `status_updated_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `status_updated_by_user_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |


### Table: `visitor_blacklist` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `visitor_name` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | No | `NULL` | - |
| `id_proof_number` | `TEXT` |  | Yes | `NULL` | - |
| `reason_for_ban` | `TEXT` |  | No | `NULL` | - |
| `banned_by_user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `banned_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `is_active` | `INTEGER` |  | No | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `visitor_logs` (4 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `pass_number` | `TEXT` |  | No | `NULL` | - |
| `visitor_id` | `INTEGER` |  | No | `NULL` | REFERENCES visitors(id) |
| `student_id` | `INTEGER` |  | No | `NULL` | REFERENCES students(id) |
| `hostel_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES hostels(id) |
| `room_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES rooms(id) |
| `check_in_time` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `check_out_time` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `expected_exit_time` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `purpose` | `TEXT` |  | No | `NULL` | - |
| `approval_status` | `TEXT` |  | No | `'Approved'` | - |
| `status` | `TEXT` |  | No | `'Approved'` | - |
| `approved_by` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `rejection_reason` | `TEXT` |  | Yes | `NULL` | - |
| `remarks` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `visitors` (4 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `name` | `TEXT` |  | No | `NULL` | - |
| `phone` | `TEXT` |  | No | `NULL` | - |
| `id_proof_type` | `TEXT` |  | No | `NULL` | - |
| `id_proof_number` | `TEXT` |  | No | `NULL` | - |
| `address` | `TEXT` |  | Yes | `''` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `warden_shift_handovers` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `handover_number` | `TEXT` |  | No | `NULL` | - |
| `hostel_id` | `INTEGER` |  | No | `NULL` | REFERENCES hostels(id) |
| `outgoing_warden_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `incoming_warden_id` | `INTEGER` |  | Yes | `NULL` | REFERENCES users(id) |
| `shift_name` | `TEXT` |  | No | `NULL` | - |
| `shift_date` | `TEXT` |  | No | `NULL` | - |
| `present_students_count` | `INTEGER` |  | Yes | `0` | - |
| `absent_students_count` | `INTEGER` |  | Yes | `0` | - |
| `on_leave_students_count` | `INTEGER` |  | Yes | `0` | - |
| `active_outpasses_count` | `INTEGER` |  | Yes | `0` | - |
| `overdue_curfew_count` | `INTEGER` |  | Yes | `0` | - |
| `open_incidents_summary` | `TEXT` |  | Yes | `NULL` | - |
| `notes_and_instructions` | `TEXT` |  | Yes | `NULL` | - |
| `status` | `TEXT` |  | No | `'Pending_Ack'` | - |
| `acknowledged_at` | `TIMESTAMP` |  | Yes | `NULL` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |


### Table: `web_push_subscriptions` (0 records)

| Column Name | Data Type | PK | Nullable | Default | Foreign Key Reference |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `id` | `INTEGER` | PK | Yes | `NULL` | - |
| `user_id` | `INTEGER` |  | No | `NULL` | REFERENCES users(id) |
| `endpoint` | `TEXT` |  | No | `NULL` | - |
| `p256dh_key` | `TEXT` |  | No | `NULL` | - |
| `auth_key` | `TEXT` |  | No | `NULL` | - |
| `user_agent` | `TEXT` |  | Yes | `''` | - |
| `is_active` | `INTEGER` |  | Yes | `1` | - |
| `created_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |
| `updated_at` | `TIMESTAMP` |  | Yes | `CURRENT_TIMESTAMP` | - |

