# Laundry Management & QR Tracking Database Schema (Module 4.8 - Phase 23)
## Enterprise Hostel Management System (HMS)

---

## 1. Schema Overview

Module 4.8 introduces 16 normalized relational tables, adding comprehensive garment tracking, cryptographic QR scanning, batching, quality assurance, delivery receipts, equipment assignment, and material consumption to the existing database schema.

```mermaid
erDiagram
    students ||--o{ laundry_orders : places
    laundry_orders ||--|{ laundry_order_items : contains
    laundry_services ||--o{ laundry_order_items : prices
    laundry_orders ||--o{ laundry_qr_identifiers : identified_by
    laundry_order_items ||--o{ laundry_qr_identifiers : identified_by
    laundry_qr_identifiers ||--o{ laundry_scan_events : logs
    laundry_orders ||--o{ laundry_quality_inspections : inspected_by
    laundry_orders ||--o{ laundry_deliveries : fulfilled_by
    laundry_deliveries ||--|{ laundry_delivery_items : details
    laundry_orders ||--o{ laundry_exception_cases : reports
    laundry_orders ||--o{ laundry_invoices : bills
    laundry_processing_batches ||--|{ laundry_batch_items : aggregates
    laundry_order_items ||--o{ laundry_batch_items : included_in
    fixed_assets ||--o{ laundry_equipment_assignments : checked_out
    inventory_items ||--o{ laundry_task_materials : consumes
```

---

## 2. Table Specifications

### 2.1 `laundry_services`
Stores the master catalog of laundry service offerings and unit costs in integer paise.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique service ID |
| `service_code` | TEXT | NOT NULL UNIQUE | E.g. `SRV-WASH-REG` |
| `service_name` | TEXT | NOT NULL | Human-readable title |
| `service_category` | TEXT | NOT NULL CHECK IN (...) | `Regular_Wash`, `Wash_And_Iron`, `Iron_Only`, `Dry_Clean`, `Delicate`, `Heavy_Linen`, `Special_Treatment` |
| `pricing_method` | TEXT | NOT NULL CHECK IN (...) | `Per_Item`, `Per_Kg`, `Per_Order`, `Fixed_Charge`, `Complimentary` |
| `unit_price_paise`| INTEGER | NOT NULL DEFAULT 0 | Price in integer paise ($1\text{ INR} = 100\text{ paise}$) |
| `estimated_hours` | REAL | NOT NULL DEFAULT 24.0 | Standard processing duration |
| `description` | TEXT | NULL | Service description |
| `applicable_item_types`| TEXT | NULL | JSON array or comma-separated list |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 | 1 = Active, 0 = Inactive |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| `updated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Update timestamp |

---

### 2.2 `laundry_orders`
Tracks laundry orders submitted by or on behalf of students.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique order ID |
| `order_number` | TEXT | NOT NULL UNIQUE | E.g. `LND-YYYYMMDD-XXXX` |
| `student_id` | INTEGER | NOT NULL REFERENCES students(id) | Associated student |
| `hostel_id` | INTEGER | REFERENCES hostels(id) | Origin hostel |
| `room_id` | INTEGER | REFERENCES rooms(id) | Resident room |
| `status` | TEXT | NOT NULL CHECK IN (...) | `Created`, `Received`, `Verified`, `Sorting`, `Washing`, `Drying`, `Ironing`, `Folding`, `Quality_Check`, `Ready_For_Delivery`, `Delivered`, `Partial_Delivered`, `Cancelled` |
| `priority` | TEXT | NOT NULL CHECK IN (...) | `Express`, `Standard`, `Economy` |
| `total_items_count`| INTEGER | NOT NULL DEFAULT 0 | Count of individual garments |
| `total_weight_kg` | REAL | NOT NULL DEFAULT 0.0 | Recorded weight during intake |
| `estimated_cost_paise`| INTEGER | NOT NULL DEFAULT 0 | Preliminary price in paise |
| `final_cost_paise` | INTEGER | NOT NULL DEFAULT 0 | Final settled cost in paise |
| `payment_status` | TEXT | NOT NULL CHECK IN (...) | `Pending`, `Paid`, `Included_In_Fee`, `Waived` |
| `submitted_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Submission timestamp |
| `received_at` | TEXT | NULL | Intake timestamp |
| `expected_completion_date`| TEXT | NULL | SLA target deadline |
| `completed_at` | TEXT | NULL | Quality clearance timestamp |
| `delivered_at` | TEXT | NULL | Delivery handover timestamp |
| `special_instructions`| TEXT | NULL | Student handling preferences |
| `intake_notes` | TEXT | NULL | Staff intake observations |
| `received_by_staff_id`| INTEGER | REFERENCES users(id) | Staff who received intake |
| `delivered_by_staff_id`| INTEGER | REFERENCES users(id) | Staff who performed delivery |
| `qr_identifier` | TEXT | NULL | Master order QR token |
| `created_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Audit creation |
| `updated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Audit update |

---

### 2.3 `laundry_order_items`
Tracks individual garment pieces within an order.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique item ID |
| `item_code` | TEXT | NOT NULL UNIQUE | E.g. `ITM-YYYYMMDD-XXXX-XX` |
| `order_id` | INTEGER | NOT NULL REFERENCES laundry_orders(id) | Parent order |
| `item_category` | TEXT | NOT NULL CHECK IN (...) | `Shirt`, `T_Shirt`, `Trousers`, `Jeans`, `Jacket`, `Uniform`, `Bedsheet`, `Blanket`, `Towel`, `Undergarment`, `Ethnic_Wear`, `Other` |
| `description` | TEXT | NOT NULL | Item description |
| `quantity` | INTEGER | NOT NULL DEFAULT 1 | Item quantity |
| `color` | TEXT | NULL | Garment color |
| `brand` | TEXT | NULL | Garment brand |
| `condition_at_intake`| TEXT | NOT NULL CHECK IN (...) | `Good`, `Worn`, `Torn`, `Stained`, `Missing_Button`, `Faded`, `Damaged` |
| `damage_notes` | TEXT | NULL | Pre-existing damage notes |
| `service_id` | INTEGER | NOT NULL REFERENCES laundry_services(id) | Applied service |
| `unit_price_paise`| INTEGER | NOT NULL DEFAULT 0 | Price per item in paise |
| `total_price_paise`| INTEGER | NOT NULL DEFAULT 0 | Total price in paise |
| `status` | TEXT | NOT NULL CHECK IN (...) | `Received`, `Sorting`, `Washing`, `Drying`, `Ironing`, `Folding`, `Quality_Check`, `Ready_For_Delivery`, `Delivered`, `Rework_Required`, `Damaged`, `Lost` |
| `qr_identifier` | TEXT | NULL | Individual garment QR token |
| `evidence_photo_url`| TEXT | NULL | Intake photo evidence |

---

### 2.4 `laundry_qr_identifiers`
Stores high-entropy cryptographic QR tokens for orders, items, and batches.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique token record ID |
| `qr_token` | TEXT | NOT NULL UNIQUE | E.g. `QR-ORD-A7C8E9B2F104` |
| `entity_type` | TEXT | NOT NULL CHECK IN (...) | `Order`, `Item`, `Batch` |
| `entity_id` | INTEGER | NOT NULL | Referenced entity primary key |
| `label_text` | TEXT | NOT NULL | Printable label caption |
| `print_url` | TEXT | NULL | Direct print template link |
| `is_active` | INTEGER | NOT NULL DEFAULT 1 | Token validity status |
| `generated_by_user_id`| INTEGER | REFERENCES users(id) | User who created token |
| `generated_at` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Generation timestamp |

---

### 2.5 `laundry_scan_events`
Audit trail of physical scan events across workstations.

| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Unique scan event ID |
| `qr_token` | TEXT | NOT NULL REFERENCES laundry_qr_identifiers(qr_token)| Scanned token |
| `entity_type` | TEXT | NOT NULL | `Order`, `Item`, `Batch` |
| `entity_id` | INTEGER | NOT NULL | ID of entity |
| `scanned_by_user_id`| INTEGER | NOT NULL REFERENCES users(id) | Operator staff user |
| `station` | TEXT | NOT NULL CHECK IN (...) | `Intake`, `Sorting`, `Washing`, `Drying`, `Ironing`, `Folding`, `Quality_Check`, `Dispatch`, `Delivery` |
| `action_taken` | TEXT | NOT NULL | Description of action |
| `previous_status` | TEXT | NULL | Entity prior status |
| `new_status` | TEXT | NULL | Entity resulting status |
| `device_info` | TEXT | NULL | Scanner device / terminal details |
| `scan_timestamp` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP | Scan timestamp |

---

### 2.6 `laundry_processing_batches` & `laundry_batch_items`
Supports grouping multiple garments into washing and drying machine loads while maintaining garment-level traceability.

---

### 2.7 `laundry_quality_inspections`
5-checkpoint inspection gateway implementing poka-yoke rework rerouting.

---

### 2.8 `laundry_deliveries` & `laundry_delivery_items`
Tracks delivery receipts, student acknowledgement signatures, and PIN verification.

---

### 2.9 `laundry_exception_cases`
Manages claims for lost, torn, or damaged garments, including investigation notes and financial compensation credits in integer paise.

---

### 2.10 `laundry_invoices`
Settles laundry fees, calculates discounts, taxes, and totals in integer paise, and integrates with Prompt 11 billing.

---

### 2.11 `laundry_equipment_assignments`
Tracks machinery checkouts (Prompt 20 fixed assets) and auto-generates Prompt 21 corrective work orders upon breakdown.

---

### 2.12 `laundry_task_materials`
Tracks consumable detergents, issuing stock (`Stock_Out`) and returning unused stock (`Stock_In`) with inventory.

---

### 2.13 `laundry_sla_policies` & `laundry_audit_logs`
Manages turnaround commitments and maintains immutable audit logs for all laundry operations.
