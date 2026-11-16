# HMS Check-In, Check-Out, Clearance & No-Dues Database Schema

## 1. Migration Specification
- **Migration ID**: `040_m33_checkin_checkout_clearance_nodues_management`
- **Target Database**: `data/hostel_web.db`
- **Total Tables**: Exactly 190 tables (183 baseline + 7 Phase 10 tables).
- **Integrity**: `PRAGMA foreign_key_check` = 0 violations; `PRAGMA integrity_check` = `ok`.

## 2. Table Schemas & Relational Structure

### 1. `accommodation_checkins`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate record identifier |
| checkin_code | TEXT | NOT NULL UNIQUE | Reference code: HMS-CHK-YYYYMM-XXXXXX |
| student_id | INTEGER | NOT NULL REFERENCES students(id) | Resident student ID |
| allocation_id | INTEGER | NOT NULL REFERENCES room_allocations(id) | Active room allocation |
| hostel_id | INTEGER | NOT NULL REFERENCES hostels(id) | Hostel facility ID |
| room_id | INTEGER | NOT NULL REFERENCES rooms(id) | Room identifier |
| bed_id | INTEGER | NOT NULL REFERENCES beds(id) | Bed identifier |
| checkin_type | TEXT | NOT NULL DEFAULT 'Scheduled' | Scheduled, Walk-in, Early, Delayed |
| scheduled_date | TEXT | NOT NULL | Scheduled date (YYYY-MM-DD) |
| actual_checkin_time | TEXT | NULL | Actual arrival timestamp |
| verification_status | TEXT | NOT NULL DEFAULT 'Pending' | Pending, In_Progress, Verified, Rejected |
| checkin_status | TEXT | NOT NULL DEFAULT 'Scheduled' | Scheduled, Arrived, Verified, Completed, Cancelled |
| verified_by_user_id | INTEGER | REFERENCES users(id) | Verification officer user ID |
| remarks | TEXT | DEFAULT '' | Verification notes |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Record creation timestamp |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Record modification timestamp |

### 2. `checkin_verification_items`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate identifier |
| checkin_id | INTEGER | NOT NULL REFERENCES accommodation_checkins(id) | Checkin foreign key |
| item_key | TEXT | NOT NULL | Item key from 11-point checklist |
| title | TEXT | NOT NULL | Human-readable title |
| is_mandatory | INTEGER | NOT NULL DEFAULT 1 | 1 = Mandatory, 0 = Optional |
| status | TEXT | NOT NULL DEFAULT 'Pending' | Pending, Verified, Rejected, Not_Applicable |
| remarks | TEXT | NULL | Specific verification notes |
| verified_by_user_id | INTEGER | REFERENCES users(id) | Verification officer user ID |
| verified_at | DATETIME | NULL | Timestamp of verification |

### 3. `accommodation_checkouts`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate identifier |
| checkout_code | TEXT | NOT NULL UNIQUE | Reference code: HMS-OUT-YYYYMM-XXXXXX |
| student_id | INTEGER | NOT NULL REFERENCES students(id) | Student identifier |
| allocation_id | INTEGER | NOT NULL REFERENCES room_allocations(id) | Allocation identifier |
| hostel_id | INTEGER | NOT NULL REFERENCES hostels(id) | Hostel identifier |
| room_id | INTEGER | NOT NULL REFERENCES rooms(id) | Room identifier |
| bed_id | INTEGER | NOT NULL REFERENCES beds(id) | Bed identifier |
| checkout_category | TEXT | NOT NULL | Category of checkout |
| requested_departure_date | TEXT | NOT NULL | Departure request date |
| expected_departure_date | TEXT | NOT NULL | Expected departure date |
| actual_departure_time | TEXT | NULL | Actual departure timestamp |
| initiator_user_id | INTEGER | REFERENCES users(id) | Initiator user ID |
| reason | TEXT | NOT NULL | Rationale for departure |
| status | TEXT | NOT NULL DEFAULT 'Requested' | 10-state lifecycle status |
| rejection_reason | TEXT | NULL | Rejection rationale if rejected |
| cancellation_reason | TEXT | NULL | Cancellation rationale if cancelled |
| final_approved_by_user_id | INTEGER | REFERENCES users(id) | Approving authority user ID |
| final_approved_at | DATETIME | NULL | Timestamp of approval |
| certificate_id | INTEGER | REFERENCES no_dues_certificates(id) | Linked certificate ID |
| remarks | TEXT | DEFAULT '' | General notes |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Modification timestamp |

### 4. `checkout_departmental_clearances`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate identifier |
| checkout_id | INTEGER | NOT NULL REFERENCES accommodation_checkouts(id) | Checkout foreign key |
| department | TEXT | NOT NULL | One of 6 statutory departments |
| is_mandatory | INTEGER | NOT NULL DEFAULT 1 | 1 = Mandatory, 0 = Advisory |
| status | TEXT | NOT NULL DEFAULT 'Pending' | Pending, Under Review, Blocked, Cleared, Rejected, Waived |
| pending_obligations | TEXT | NULL | Unsettled obligations |
| outstanding_dues_paise | INTEGER | DEFAULT 0 | Dues in paise |
| remarks | TEXT | NULL | Officer remarks |
| evidence_ref | TEXT | NULL | Supporting document or URL |
| cleared_by_user_id | INTEGER | REFERENCES users(id) | Clearing officer user ID |
| cleared_at | DATETIME | NULL | Timestamp of clearance |
| waiver_justification | TEXT | NULL | Mandatory justification if Waived |
| waived_by_user_id | INTEGER | REFERENCES users(id) | Waiving executive user ID |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Modification timestamp |

### 5. `checkout_exit_inspections`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate identifier |
| checkout_id | INTEGER | NOT NULL REFERENCES accommodation_checkouts(id) | Checkout foreign key |
| inspection_code | TEXT | NOT NULL UNIQUE | Reference code: HMS-EXI-YYYYMM-XXXXXX |
| room_id | INTEGER | NOT NULL REFERENCES rooms(id) | Room inspected |
| bed_id | INTEGER | NOT NULL REFERENCES beds(id) | Bed inspected |
| inspector_user_id | INTEGER | NOT NULL REFERENCES users(id) | Inspecting officer user ID |
| inspection_date | TEXT | NOT NULL | Date of inspection |
| condition_assessment | TEXT | NOT NULL DEFAULT 'No Damage' | Condition rating |
| furniture_condition | TEXT | NOT NULL DEFAULT 'Good' | Furniture condition |
| electrical_condition | TEXT | NOT NULL DEFAULT 'Good' | Electrical condition |
| civil_sanitary_condition | TEXT | NOT NULL DEFAULT 'Good' | Civil/sanitary condition |
| cleanliness_status | TEXT | NOT NULL DEFAULT 'Clean' | Cleanliness rating |
| keys_returned | INTEGER | NOT NULL DEFAULT 1 | 1 = Returned, 0 = Missing |
| damage_description | TEXT | NULL | Detailed damages if any |
| estimated_charge_paise | INTEGER | DEFAULT 0 | Estimated charge in paise |
| approved_charge_paise | INTEGER | DEFAULT 0 | Approved charge in paise |
| charge_status | TEXT | DEFAULT 'None' | None, Billed, Waived, Deducted_From_Deposit |
| remarks | TEXT | DEFAULT '' | Notes |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

### 6. `no_dues_certificates`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate identifier |
| certificate_number | TEXT | NOT NULL UNIQUE | Reference: HMS-NDC-YYYYMM-XXXXXX |
| student_id | INTEGER | NOT NULL REFERENCES students(id) | Student identifier |
| allocation_id | INTEGER | NOT NULL REFERENCES room_allocations(id) | Allocation identifier |
| checkout_id | INTEGER | NOT NULL REFERENCES accommodation_checkouts(id) | Checkout identifier |
| issue_date | TEXT | NOT NULL | Date of certificate issuance |
| verification_hash | TEXT | NOT NULL UNIQUE | 64-character SHA-256 digest |
| clearance_summary_json | TEXT | NOT NULL | JSON snapshot of departmental sign-offs |
| financial_clearance_confirmed | INTEGER | NOT NULL DEFAULT 1 | 1 = Financial liabilities cleared |
| exit_inspection_confirmed | INTEGER | NOT NULL DEFAULT 1 | 1 = Physical inspection complete |
| issued_by_user_id | INTEGER | NOT NULL REFERENCES users(id) | Issuing officer user ID |
| status | TEXT | NOT NULL DEFAULT 'Active' | Active, Revoked, Expired |
| qr_payload | TEXT | NULL | Quick verification QR payload |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

### 7. `temporary_departures`
| Column | Type | Constraints | Description |
|---|---|---|---|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | Surrogate identifier |
| departure_code | TEXT | NOT NULL UNIQUE | Reference code: HMS-TMP-YYYYMM-XXXXXX |
| student_id | INTEGER | NOT NULL REFERENCES students(id) | Student identifier |
| allocation_id | INTEGER | NOT NULL REFERENCES room_allocations(id) | Allocation identifier (retained) |
| departure_type | TEXT | NOT NULL DEFAULT 'Approved Leave' | Approved Leave, Outpass, etc. |
| departure_date | TEXT | NOT NULL | Date of departure |
| expected_return_date | TEXT | NOT NULL | Expected date of return |
| actual_return_date | TEXT | NULL | Actual return timestamp |
| status | TEXT | NOT NULL DEFAULT 'Departed' | Departed, Returned, Overdue, Cancelled |
| leave_request_id | INTEGER | NULL | Linked leave request |
| outpass_id | INTEGER | NULL | Linked outpass |
| verified_by_user_id | INTEGER | REFERENCES users(id) | Verifying officer user ID |
| remarks | TEXT | DEFAULT '' | Notes |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| updated_at | DATETIME | DEFAULT CURRENT_TIMESTAMP | Modification timestamp |

## 3. Performance Indexes
- `idx_checkins_student_alloc` ON `accommodation_checkins(student_id, allocation_id)`
- `idx_checkins_status_date` ON `accommodation_checkins(checkin_status, scheduled_date)`
- `idx_checkin_items_composite` ON `checkin_verification_items(checkin_id, item_key)`
- `idx_checkouts_student_alloc` ON `accommodation_checkouts(student_id, allocation_id)`
- `idx_checkouts_status` ON `accommodation_checkouts(status)`
- `idx_dept_clearances_checkout` ON `checkout_departmental_clearances(checkout_id, department)`
- `idx_exit_inspections_checkout` ON `checkout_exit_inspections(checkout_id)`
- `idx_nodues_cert_hash` ON `no_dues_certificates(verification_hash)`
- `idx_nodues_cert_number` ON `no_dues_certificates(certificate_number)`
- `idx_temp_departures_student` ON `temporary_departures(student_id, status)`
- `idx_temp_departures_dates` ON `temporary_departures(departure_date, expected_return_date)`
