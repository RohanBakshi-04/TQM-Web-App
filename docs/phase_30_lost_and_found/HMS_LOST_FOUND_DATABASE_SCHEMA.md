# Database Schema Reference: Lost & Found Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**
*Milestone: Phase 30 / Migration 060 (`060_m415_lost_found_property_management`)*

---

## 1. Schema Architecture

Migration 060 introduced 11 normalized relational tables expanding the system from 466 to 477 tables:

```
+-----------------------------------+
|      lost_found_categories        |
+-----------------------------------+
| id (PK)                           |
| category_code (UQ)                |
| name, category_type               |
| is_high_value, default_holding    |
+-----------------+-----------------+
                  |
         +--------+--------+
         | 1:N             | 1:N
         v                 v
+--------+---------+   +---+--------------+
| lost_item_reports|   |   found_items    |
+------------------+   +------------------+
| id (PK)          |   | id (PK)          |
| report_number(UQ)|   | reference_num(UQ)|
| category_id (FK) |   | category_id (FK) |
| owner_id, status |   | custody_location |
| distinguishing   |   | qr_code_token(UQ)|
+--------+---------+   +---+-------+------+
         |                 |       |
         | 1:N         1:N |       | 1:N
         +--------+--------+       +--------+
                  |                         |
                  v                         v
+-----------------+----------------+  +-----+------------------+
|       lost_found_matches         |  | item_custody_transfers |
+----------------------------------+  +------------------------+
| id (PK), match_code (UQ)         |  | id (PK), transfer_code |
| lost_report_id, found_item_id    |  | from/to custodian      |
| match_score, confidence_level    |  | from/to location       |
+----------------------------------+  +------------------------+
                  |                         |
                  |                         v
                  |                   +-----+------------------+
                  |                   |      item_claims       |
                  |                   +------------------------+
                  |                   | id (PK), claim_code(UQ)|
                  |                   | found_item_id, claimant|
                  |                   | status, verified_by    |
                  |                   +-----+------------+-----+
                  |                         |            |
                  |                     1:N |        1:1 |
                  |                         v            v
                  |                   +-----+------+  +--+-------------+
                  |                   |item_dispute|  | item_handovers |
                  |                   +------------+  +----------------+
                  |                   | id (PK)    |  | id (PK)        |
                  |                   | claim_a/b  |  | receipt_number |
                  |                   | status     |  | digital_hash   |
                  |                   +------------+  +----------------+
                  |
                  v
+-----------------+----------------+
|  unclaimed_property_reviews      |
+----------------------------------+
| id (PK), found_item_id (FK)      |
| days_in_custody, recommendation  |
| approval_status, executed_at     |
+----------------------------------+
```

---

## 2. Table Specifications

### 2.1 `lost_found_categories`
Configurable categorization for personal, electronic, common, and high-value belongings.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `category_code`: TEXT NOT NULL UNIQUE (e.g. `CAT-LF-MOB`, `CAT-LF-WAL`)
- `name`: TEXT NOT NULL
- `category_type`: TEXT CHECK in (`Personal`, `Electronics`, `Common`, `Institutional`, `High_Value`)
- `is_high_value`: INTEGER DEFAULT 0 CHECK in (0, 1)
- `requires_serial_number`: INTEGER DEFAULT 0 CHECK in (0, 1)
- `default_holding_days`: INTEGER DEFAULT 60 CHECK >= 7
- `special_handling_notes`: TEXT DEFAULT ''

### 2.2 `lost_item_reports`
Resident and staff lost property reports.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `report_number`: TEXT NOT NULL UNIQUE (`LOST-YYYY-XXXXXX`)
- `reported_by_user_id`: INTEGER NOT NULL REFERENCES `users(id)`
- `owner_type`: TEXT CHECK in (`Student`, `Employee`, `Visitor`, `General`)
- `owner_id`: INTEGER NOT NULL
- `category_id`: INTEGER NOT NULL REFERENCES `lost_found_categories(id)`
- `title`, `description`, `distinguishing_marks`, `brand`, `model`, `colour`, `serial_number`
- `estimated_value_paise`: INTEGER DEFAULT 0 CHECK >= 0
- `date_lost`, `approximate_time`, `specific_location`
- `status`: TEXT DEFAULT 'Submitted' CHECK in (`Draft`, `Submitted`, `Under_Review`, `Searching`, `Potential_Match_Found`, `Recovered`, `Closed`, `Cancelled`)
- `linked_security_incident_id`: INTEGER REFERENCES `security_incidents(id)`

### 2.3 `found_items`
Institutional registry of found items in active custody.
- `id`: INTEGER PRIMARY KEY AUTOINCREMENT
- `reference_number`: TEXT NOT NULL UNIQUE (`FND-YYYY-XXXXXX`)
- `category_id`: INTEGER NOT NULL REFERENCES `lost_found_categories(id)`
- `title`, `description`, `identifying_characteristics`
- `date_found`, `time_found`, `specific_location`
- `received_by_user_id`: INTEGER NOT NULL REFERENCES `users(id)`
- `custody_location`: TEXT NOT NULL DEFAULT 'Hostel Security Desk'
- `storage_locker_ref`: TEXT DEFAULT ''
- `qr_code_token`: TEXT NOT NULL UNIQUE (`QR-FND-XXXXXXXXXX`)
- `status`: TEXT DEFAULT 'Received' CHECK in (`Reported`, `Received`, `In_Custody`, `Under_Identification`, `Claim_Pending`, `Returned`, `Disputed`, `Unclaimed`, `Disposed`)
- `is_sensitive`, `is_high_value`

### 2.4 Additional Tables
- `lost_found_matches`: Advisory heuristic matching scoring (0-100) and review notes.
- `item_custody_transfers`: Chain-of-custody transfer logs and locker reassignments.
- `item_claims`: Ownership claim petitions and Maker-Checker verification decisions.
- `item_disputes`: Formal multi-claimant dispute tracking and resolution awards.
- `item_handovers`: Release documentation with photo ID checks and digital acknowledgment hashes.
- `unclaimed_property_reviews`: Holding period review, donation/auction recommendations, and disposal approvals.
- `student_belongings`: Voluntary personal property pre-registration.
- `lost_found_audit_logs`: Operational audit trail for all property actions.
