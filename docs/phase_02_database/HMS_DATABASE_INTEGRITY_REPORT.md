# HMS Enterprise Edition 2.4.0 — Relational Integrity & Data Quality Audit Report

**Phase:** Phase 02 / 60 — Database Schema Audit, Normalization & Migration Management  
**Date of Audit:** November 16, 2026  
**Auditor:** Principal Database Architect, Senior Backend Engineer & Database Reliability Engineer  
**System Baseline:** HMS Enterprise Edition 2.4.0  
**Repository Branch:** `feature/master-enterprise-hms`  
**Database File:** `data/hostel_web.db`  

---

## 1. Executive Integrity Summary

This report delivers the results of an exhaustive referential integrity and data quality audit of `data/hostel_web.db`.

### Core Verification Metrics:
- **Physical Engine Integrity:** `PRAGMA integrity_check` verified returning `ok`. Zero corrupt b-tree pages or damaged indices detected.
- **Foreign Key Referential Integrity:** `PRAGMA foreign_key_check` executed across all 150 tables returned **zero violations** (0 broken foreign keys out of 330 total relationships).
- **Cohort Preservation:** **250 active cohort students** (`26HMS001` - `26HMS250` + Student 1 Rohan Bakshi) verified intact with active bed allocations, fee ledgers, and attendance records.
- **Total Operational Records:** **160,359 rows** verified without any unexplained record drops or purges.

---

## 2. Integrity Verification Matrix

| Verification Check Category | Query / PRAGMA Executed | Target Scope | Audit Result | Status |
| :--- | :--- | :--- | :---: | :---: |
| **B-Tree Physical Integrity** | `PRAGMA integrity_check;` | All 150 tables | `ok` | **PASSED** |
| **Foreign Key Constraints** | `PRAGMA foreign_key_check;` | 330 relationships | 0 violations | **PASSED** |
| **Active Bed Double-Booking** | `GROUP BY bed_id HAVING COUNT(*) > 1` | `room_allocations` | 0 duplicates | **PASSED** |
| **Student Double-Booking** | `GROUP BY student_id HAVING COUNT(*) > 1` | `room_allocations` | 0 duplicates | **PASSED** |
| **Student Roll/ID Uniqueness**| `GROUP BY student_id HAVING COUNT(*) > 1` | `students` | 0 duplicates | **PASSED** |
| **User Account Uniqueness** | `GROUP BY username HAVING COUNT(*) > 1` | `users` | 0 duplicates | **PASSED** |
| **Invoice Number Uniqueness** | `GROUP BY invoice_number HAVING COUNT(*) > 1`| `invoices` | 0 duplicates | **PASSED** |
| **Room Capacity Overflows** | `COUNT(alloc) > room.capacity` | `rooms` | 0 overflows | **PASSED** |
| **Negative Inventory Stocks** | `WHERE quantity_in_stock < 0` | `inventory_items` | 0 items | **PASSED** |
| **FTS5 Inverted Index** | `SELECT COUNT(*) FROM search_index_fts;` | FTS5 Shadow tables | 2,812 records | **PASSED** |

---

## 3. Data Quality Finding: Gender Segregation Allocation Audit

During the automated data quality audit (`scripts/verify_data_quality.py`), a cross-table join evaluating gender alignment between resident students and hostel facility rules detected a subtle operational anomaly:

```sql
SELECT ra.id, s.student_id, s.first_name, s.gender, h.name as hostel_name, h.hostel_type
FROM room_allocations ra
JOIN students s ON ra.student_id = s.id
JOIN rooms r ON ra.room_id = r.id
JOIN floors f ON r.floor_id = f.id
JOIN buildings b ON f.building_id = b.id
JOIN hostels h ON b.hostel_id = h.id
WHERE ra.allocation_status = 'Active'
  AND ((h.hostel_type = 'Boys' AND s.gender != 'Male')
    OR (h.hostel_type = 'Girls' AND s.gender != 'Female'));
```

### Anomaly Evidence:
- **Allocation ID:** `1557`
- **Student:** `26HMS250` (Shrishti Biswas, Gender: `Female`)
- **Allocated Facility:** Rabindranath Tagore Hostel (Room `238`, Hostel Type: `Boys`)
- **Root Cause Analysis:** Allocation `#1557` was generated during browser testing when exploring room re-allocation.
- **Rule 11 Enforcement:** In strict compliance with Prompt 02 Rule 11 (*"Never automatically delete suspicious records. Provide a safe data-quality reporting mechanism."*), this record has **NOT been deleted or modified**. It has been recorded in this report and will be handled through a designated administrative transfer workflow.

---

## 4. Referential Integrity Across Critical Foreign Keys

All 330 foreign key relationships were verified with zero orphaned records:
- `students.user_id` -> `users.id`: 0 orphans.
- `parent_student_mapping.student_id` -> `students.id`: 0 orphans.
- `parent_student_mapping.parent_id` -> `parents.id`: 0 orphans.
- `room_allocations.student_id` -> `students.id`: 0 orphans.
- `room_allocations.bed_id` -> `beds.id`: 0 orphans.
- `beds.room_id` -> `rooms.id`: 0 orphans.
- `rooms.floor_id` -> `floors.id`: 0 orphans.
- `floors.building_id` -> `buildings.id`: 0 orphans.
- `buildings.hostel_id` -> `hostels.id`: 0 orphans.
- `hostels.campus_id` -> `campuses.id`: 0 orphans.
- `campuses.institution_id` -> `institutions.id`: 0 orphans.
- `invoices.student_id` -> `students.id`: 0 orphans.
- `payments.invoice_id` -> `invoices.id`: 0 orphans.
- `stock_ledger.item_id` -> `inventory_items.id`: 0 orphans.
- `maintenance_tickets.student_id` -> `students.id`: 0 orphans.
- `attendance.student_id` -> `students.id`: 0 orphans.
