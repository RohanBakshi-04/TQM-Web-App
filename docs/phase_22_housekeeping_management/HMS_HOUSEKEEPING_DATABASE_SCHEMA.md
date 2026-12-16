# Housekeeping Database Schema (Module 4.7 - Phase 22)
## Enterprise Hostel Management System (HMS)

---

## 1. Schema Overview

Migration `052_m47_housekeeping_cleaning_hygiene` adds 17 normalized tables to the SQLite database (`hostel_web.db`), maintaining referential integrity and integer paise financial precision.

```mermaid
erDiagram
    institutions ||--o{ housekeeping_locations : contains
    hostels ||--o{ housekeeping_locations : contains
    rooms ||--o{ housekeeping_locations : references
    housekeeping_teams ||--o{ housekeeping_team_members : has
    housekeeping_teams ||--o{ housekeeping_locations : assigned_to
    cleaning_checklists ||--o{ cleaning_checklist_items : defines
    cleaning_schedules ||--o{ cleaning_tasks : generates
    housekeeping_locations ||--o{ cleaning_tasks : targets
    cleaning_tasks ||--o{ cleaning_task_checklist_items : tracks
    cleaning_tasks ||--o{ cleaning_task_materials : consumes
    cleaning_tasks ||--o{ cleaning_equipment_assignments : uses
    cleaning_tasks ||--o{ housekeeping_inspections : verified_by
    housekeeping_locations ||--o{ hygiene_complaints : reports
    housekeeping_locations ||--o{ pest_control_records : observes
    housekeeping_locations ||--o{ deep_cleaning_plans : schedules
```

---

## 2. Table Definitions

### 1. `housekeeping_locations`
- `id` (INTEGER PRIMARY KEY)
- `location_code` (TEXT NOT NULL UNIQUE)
- `location_name` (TEXT NOT NULL)
- `location_type` (TEXT CHECK IN `'Student_Accommodation', 'Washroom', 'Kitchen', 'Dining_Hall', 'Corridor', 'Staircase', 'Common_Room', 'Office', 'Outdoor_Area', 'Special_Facility'`)
- `cleaning_category` (TEXT CHECK IN `'Standard', 'Sanitary', 'Food_Contact', 'High_Traffic', 'Biohazard', 'Outdoor'`)
- `cleaning_frequency` (TEXT DEFAULT `'Daily'`)
- `institution_id`, `campus_id`, `hostel_id`, `building_id`, `floor_id`, `room_id`, `parent_location_id`
- `assigned_team_id` (INTEGER)
- `current_cleanliness_status` (TEXT DEFAULT `'Clean'`)
- `inspection_required` (INTEGER DEFAULT 1)
- `special_instructions` (TEXT)
- `is_active` (INTEGER DEFAULT 1)

### 2. `housekeeping_teams` & `housekeeping_team_members`
- `housekeeping_teams`: `id`, `team_code`, `team_name`, `hostel_id`, `supervisor_id`, `shift`, `status`.
- `housekeeping_team_members`: `id`, `team_id`, `user_id`, `role_in_team`, `is_primary`, `status`.

### 3. `cleaning_checklists` & `cleaning_checklist_items`
- `cleaning_checklists`: `id`, `checklist_code`, `title`, `location_type`, `cleaning_category`, `description`, `is_active`.
- `cleaning_checklist_items`: `id`, `checklist_id`, `item_order`, `checkpoint_name`, `checkpoint_description`, `item_type`, `expected_value`, `is_critical`.

### 4. `cleaning_schedules`
- `id`, `schedule_code`, `title`, `location_id`, `cleaning_category`, `task_type`, `frequency`, `shift`, `start_time`, `duration_minutes`, `required_staff_count`, `assigned_team_id`, `assigned_staff_id`, `checklist_id`, `priority`, `inspection_frequency`, `start_date`, `end_date`, `next_run_date`, `last_run_date`, `is_active`.

### 5. `cleaning_tasks` & `cleaning_task_checklist_items`
- `cleaning_tasks`: `id`, `task_code`, `title`, `description`, `location_id`, `cleaning_category`, `task_type`, `priority`, `schedule_id`, `complaint_id`, `scheduled_date`, `shift`, `scheduled_start_time`, `expected_duration_minutes`, `assigned_team_id`, `assigned_staff_id`, `checklist_id`, `status`, `actual_start_at`, `completed_at`, `verified_at`, `staff_remarks`, `supervisor_id`, `supervisor_remarks`, `evidence_url`, `sla_deadline`, `is_overdue`, `rework_count`.
- `cleaning_task_checklist_items`: `id`, `task_id`, `checklist_item_id`, `status` (`Pass`, `Fail`, `Not_Applicable`), `measured_value`, `remarks`, `evidence_url`, `checked_by_user_id`, `checked_at`.

### 6. `housekeeping_inspections`
- `id`, `inspection_code`, `task_id`, `location_id`, `inspector_id`, `inspection_date`, `inspection_type`, `cleanliness_score` (0.0 to 100.0), `result` (`Pass`, `Fail`, `Rework_Required`, `Conditional_Pass`), `defects_identified`, `corrective_instructions`, `rework_deadline`, `rework_task_id`, `is_verified`, `evidence_url`.

### 7. `deep_cleaning_plans`
- `id`, `plan_code`, `title`, `location_id`, `frequency`, `target_date`, `required_materials`, `required_equipment`, `assigned_team_id`, `supervisor_id`, `task_id`, `inspection_id`, `status`, `completion_evidence`.

### 8. `hygiene_complaints`
- `id`, `complaint_code`, `reporter_id`, `location_id`, `hostel_id`, `room_id`, `category`, `description`, `priority`, `evidence_url`, `assigned_supervisor_id`, `status`, `cleaning_task_id`, `resolution_notes`, `escalation_level`, `sla_deadline`, `reported_at`, `resolved_at`.

### 9. `cleaning_task_materials`
- `id`, `task_id`, `inventory_item_id`, `quantity_requested`, `quantity_issued`, `quantity_used`, `quantity_returned`, `unit_cost_paise`, `total_cost_paise`, `status`.

### 10. `cleaning_equipment_assignments`
- `id`, `assignment_code`, `asset_id`, `task_id`, `assigned_team_id`, `assigned_staff_id`, `checkout_time`, `checkin_time`, `condition_at_checkout`, `condition_at_checkin`, `status`, `maintenance_work_order_id`, `notes`.

### 11. `pest_control_records`
- `id`, `record_code`, `location_id`, `observation_date`, `pest_type`, `severity`, `description`, `evidence_url`, `priority`, `supervisor_id`, `vendor_id`, `purchase_order_id`, `treatment_date`, `treatment_details`, `follow_up_inspection_date`, `status`, `cost_paise`.

### 12. `housekeeping_sla_policies`, `housekeeping_escalation_history`, `housekeeping_audit_logs`
- Priority-based targets, escalation history, and immutable event audit trail.
