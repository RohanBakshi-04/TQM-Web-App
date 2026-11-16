# HMS Infrastructure & Facility Management Database Schema
**Document ID:** HMS-PHASE08-DOC-06  
**Module:** Infrastructure & Facility Management  
**Release:** v2.4.0 (Enterprise Edition)  
**Status:** Implemented & Verified  

---

## 1. Schema Enhancements & New Tables

Migration `038_m31_advanced_infrastructure_facility_management` introduced 5 new enterprise tables and safely extended `rooms` and `beds` while maintaining 0 foreign key violations.

### 1.1 Extended `rooms` Table
- Added `code` TEXT (Unique room code)
- Added `accessibility_type` TEXT DEFAULT 'Standard'
- Added `occupancy_type` TEXT DEFAULT 'General'
- Added `special_purpose` TEXT DEFAULT 'None'
- Status CHECK constraint expanded to 8 states: `('Available', 'Occupied', 'Maintenance', 'Reserved', 'Blocked', 'Out of Service', 'Decommissioned', 'Pending_Inspection')`

### 1.2 Extended `beds` Table
- Added `bed_code` TEXT (Unique bed code)
- Added `bed_category` TEXT DEFAULT 'Standard'
- Added `bed_condition` TEXT DEFAULT 'Good'
- Status CHECK constraint expanded to 8 states: `('Available', 'Occupied', 'Reserved', 'Under Maintenance', 'Blocked', 'Out of Service', 'Temporarily Unavailable', 'Decommissioned')`

---

## 2. New Relational Tables

### 2.1 `infrastructure_categories`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Category identifier |
| `code` | TEXT | UNIQUE NOT NULL | Category code (e.g., HVAC, PLUMB, ELEC) |
| `name` | TEXT | NOT NULL | Category display name |
| `description` | TEXT | | Category description |
| `is_active` | INTEGER | DEFAULT 1 | Active status flag |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

### 2.2 `facility_blocks`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Block record identifier |
| `entity_type` | TEXT | NOT NULL | 'room', 'bed', 'floor', 'facility' |
| `entity_id` | INTEGER | NOT NULL | ID of the target physical entity |
| `block_type` | TEXT | NOT NULL | Administrative, Maintenance, Quarantine, etc. |
| `reason` | TEXT | NOT NULL | Formal blocking justification |
| `start_date` | TEXT | NOT NULL | Operational start of block |
| `expected_end_date` | TEXT | | Projected restoration date |
| `status` | TEXT | DEFAULT 'Active' | 'Active', 'Resolved', 'Cancelled' |
| `blocked_by` | INTEGER | REFERENCES users(id) | Admin initiating the block |
| `resolution_notes` | TEXT | | Clearance and resolution justification |
| `resolved_by` | INTEGER | REFERENCES users(id) | Admin resolving the block |
| `resolved_at` | TEXT | | Timestamp when unblocked |

### 2.3 `facility_operational_status_history`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | History log ID |
| `entity_type` | TEXT | NOT NULL | Entity type |
| `entity_id` | INTEGER | NOT NULL | Entity ID |
| `previous_status`| TEXT | | Old operational status |
| `new_status` | TEXT | NOT NULL | Transitioned status |
| `reason` | TEXT | | Transition explanation |
| `changed_by` | INTEGER | REFERENCES users(id) | User who modified status |
| `created_at` | TEXT | DEFAULT CURRENT_TIMESTAMP | Audit timestamp |

### 2.4 `infrastructure_inspections`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Inspection record ID |
| `entity_type` | TEXT | NOT NULL | Inspected entity type |
| `entity_id` | INTEGER | NOT NULL | Inspected entity ID |
| `inspector_user_id`| INTEGER | REFERENCES users(id) | Inspector user ID |
| `inspection_date`| TEXT | NOT NULL | Date of physical audit |
| `condition_rating`| TEXT | NOT NULL | Excellent, Good, Fair, Poor, Critical |
| `risk_level` | TEXT | DEFAULT 'Low' | Low, Medium, High, Critical |
| `cleanliness_score`| INTEGER| | 1-5 cleanliness rating |
| `safety_compliance_score`| INTEGER| | 1-5 safety rating |
| `findings` | TEXT | | Narrative inspection findings |
| `defects_identified`| TEXT | | Specific defects or hazards |
| `recommended_action`| TEXT | | Required remediation |
| `status` | TEXT | DEFAULT 'Completed' | Completed, Follow_Up_Required |
| `maintenance_task_id`| INTEGER | REFERENCES maintenance_tasks(id) | Linked auto-spawned task |

### 2.5 `room_amenities_inventory`
| Column | Type | Constraints | Description |
|---|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Amenity inventory ID |
| `room_id` | INTEGER | REFERENCES rooms(id) | Associated room |
| `item_code` | TEXT | UNIQUE NOT NULL | Unique asset tag/code |
| `item_name` | TEXT | NOT NULL | Item name (Cot, Desk, Batten, etc.) |
| `category` | TEXT | NOT NULL | Furniture, Electrical, Fixture, etc. |
| `quantity` | INTEGER | DEFAULT 1 | Item quantity |
| `condition_rating`| TEXT | DEFAULT 'Good' | Current condition |
| `responsible_department`| TEXT | DEFAULT 'Maintenance'| Overseeing department |
| `asset_tag` | TEXT | | Physical barcode/tag |
| `maintenance_status`| TEXT | DEFAULT 'Operational'| Operational, Defective, Replaced |
| `is_active` | INTEGER | DEFAULT 1 | Active inventory flag |
