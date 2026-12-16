# HMS Enterprise Edition — Master Data Relationship Map
**Document Reference:** `docs/phase_03_master_data/HMS_MASTER_DATA_RELATIONSHIP_MAP.md`  
**Phase:** 03 of 60 — Master Data Management & Institutional Configuration Engine  
**Classification:** Enterprise Data Architecture & Entity Relationship Matrix  
**System Version:** HMS Enterprise Edition 2.4.0  

---

## 1. Executive Summary

The **HMS Enterprise Edition** integrates 15 distinct operational domains through an interconnected network of master entities. This document outlines the authoritative foreign key relationships, junction entities, and data boundaries linking master data tables with transactional operational tables.

---

## 2. Cross-Module Relationship Matrix

| Operational Domain | Primary Transaction Table | Referenced Master Tables | Relationship Key / Cardinality |
| :--- | :--- | :--- | :--- |
| **1. Room Allocation** | `allocations` | `students`, `rooms`, `beds`, `academic_years` | Many-to-One: `student_id -> students.id`, `room_id -> rooms.id`, `bed_id -> beds.id`, `academic_year_id -> academic_years.id` |
| **2. Admissions** | `student_admissions` | `students`, `departments`, `academic_programmes`, `academic_years` | Many-to-One: `student_id -> students.id`, `programme_id -> academic_programmes.id` |
| **3. Attendance** | `attendance_records` | `students`, `hostels`, `users` (marker) | Many-to-One: `student_id -> students.id`, `hostel_id -> hostels.id`, `marked_by -> users.id` |
| **4. Leaves & Outpasses** | `leave_applications` | `students`, `users` (approver) | Many-to-One: `student_id -> students.id`, `approved_by -> users.id` |
| **5. Grievances & Disciplinary** | `grievance_tickets`, `disciplinary_cases` | `students`, `users`, `departments`, `hostels` | Many-to-One: `complainant_user_id -> users.id`, `assigned_to -> users.id`, `hostel_id -> hostels.id` |
| **6. Maintenance Ops** | `maintenance_requests`, `work_orders` | `service_catalog`, `hostels`, `rooms`, `staff`, `designations` | Many-to-One: `service_id -> service_catalog.id`, `room_id -> rooms.id`, `assigned_staff_id -> staff.id` |
| **7. Fee Billing & Finance** | `invoices`, `payments` | `students`, `fee_types`, `academic_years` | Many-to-One: `student_id -> students.id`, `fee_type_id -> fee_types.id`, `academic_year_id -> academic_years.id` |
| **8. Mess & Dining** | `mess_menus`, `meal_logs` | `hostels`, `students`, `mess_meal_types` | Many-to-One: `hostel_id -> hostels.id`, `student_id -> students.id` |
| **9. Central Inventory** | `inventory_items`, `stock_transactions` | `inventory_categories`, `vendors`, `departments` | Many-to-One: `category_id -> inventory_categories.id`, `vendor_id -> vendors.id` |
| **10. Medical Infirmary** | `medical_visits`, `clinic_prescriptions` | `students`, `staff` (doctor), `medical_conditions` | Many-to-One: `student_id -> students.id`, `prescribed_by -> staff.id` |
| **11. Gate Security** | `gate_logs`, `visitor_passes` | `hostels`, `students`, `users` (guard) | Many-to-One: `hostel_id -> hostels.id`, `visiting_student_id -> students.id` |
| **12. Transport Fleet** | `transport_routes`, `shuttle_trips` | `campuses`, `staff` (driver) | Many-to-One: `origin_campus_id -> campuses.id`, `destination_campus_id -> campuses.id` |
| **13. Sports & Recreation** | `sports_facilities`, `equipment_loans` | `campuses`, `students`, `hostels` | Many-to-One: `campus_id -> campuses.id`, `student_id -> students.id` |
| **14. Clearances & No-Dues**| `clearance_requests`, `clearance_department_status` | `students`, `departments`, `academic_years` | Many-to-One: `student_id -> students.id`, `department_id -> departments.id` |
| **15. System RBAC & Auth** | `user_roles`, `role_permissions` | `users`, `roles`, `permissions`, `designations` | Many-to-Many via junctions: `user_roles` (`user_id`, `role_id`), `role_permissions` (`role_id`, `permission_id`) |

---

## 3. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    CAMPUSES ||--o{ HOSTELS : contains
    HOSTELS ||--o{ BUILDINGS : contains
    BUILDINGS ||--o{ FLOORS : contains
    FLOORS ||--o{ ROOMS : contains
    ROOMS ||--o{ BEDS : contains
    
    ACADEMIC_YEARS ||--o{ ACADEMIC_SEMESTERS : divides_into
    DEPARTMENTS ||--o{ ACADEMIC_PROGRAMMES : offers
    DEPARTMENTS ||--o{ STAFF : employs
    DESIGNATIONS ||--o{ STAFF : assigns_rank
    
    STUDENTS ||--o{ ALLOCATIONS : receives
    BEDS ||--o{ ALLOCATIONS : assigned_in
    ACADEMIC_YEARS ||--o{ ALLOCATIONS : governs
    
    STUDENTS ||--o{ INVOICES : billed_to
    ACADEMIC_YEARS ||--o{ INVOICES : period
    
    SERVICE_CATALOG ||--o{ MAINTENANCE_REQUESTS : classifies
    ROOMS ||--o{ MAINTENANCE_REQUESTS : location
    STAFF ||--o{ MAINTENANCE_REQUESTS : assigned_to
```

---

## 4. Referential Integrity Enforcement & Defensive Deletions

1. **Foreign Key Enactment:** All parent-child linkages in SQLite use explicit `FOREIGN KEY (column) REFERENCES parent(id)`.
2. **Deletion Restrictions:**
   - Deleting a `hostel`, `room`, or `bed` with existing records in `allocations` is blocked with `ON DELETE RESTRICT`.
   - Deleting an `academic_year` referenced in `invoices` or `allocations` is blocked.
   - Deleting a `service_catalog` entry referenced in `maintenance_requests` is blocked.
3. **Data Boundary Guarantees:** Operational logs (attendance, gate records, meal scans) store immutable foreign keys. Changes to master descriptive fields (e.g., room renumbering or staff title modification) do not mutate past transactional timestamps or financial figures.
