# HMS Enterprise Edition 2.4.0 — Admission Database Schema & Data Dictionary
**Module**: M2.1 Admission Engine  
**Document Ref**: HMS-DOC-ADM-003  
**Database**: SQLite v3.50.4 (WAL mode, Foreign Keys Active)  
**Total Tables**: Exactly 165 Tables  

---

## 1. Schema Overview & Entity Relationships

```mermaid
erDiagram
    INSTITUTIONS ||--o{ ADMISSION_CYCLES : operates
    ADMISSION_CYCLES ||--o{ ADMISSION_APPLICATIONS : encompasses
    CAMPUSES ||--o{ ADMISSION_APPLICATIONS : hosts
    ADMISSION_APPLICATIONS ||--o{ ADMISSION_DOCUMENTS : submits
    ADMISSION_APPLICATIONS ||--o{ ADMISSION_MERIT_REVIEWS : evaluated_by
    ADMISSION_APPLICATIONS ||--o| STUDENTS : converts_to
    STUDENTS ||--o| USERS : credentials_for
    USERS ||--o{ AUDIT_LOGS : generates

    ADMISSION_CYCLES {
        INTEGER id PK
        INTEGER institution_id FK
        INTEGER campus_id FK
        TEXT cycle_code UK
        TEXT academic_year
        TEXT cycle_name
        TEXT application_start_date
        TEXT application_close_date
        TEXT merit_list_date
        TEXT admission_close_date
        INTEGER max_capacity
        INTEGER enrolled_count
        REAL application_fee
        TEXT eligibility_criteria_json
        TEXT required_documents_json
        TEXT status
    }

    ADMISSION_APPLICATIONS {
        INTEGER id PK
        TEXT application_number UK
        INTEGER cycle_id FK
        INTEGER institution_id FK
        INTEGER campus_id FK
        TEXT applicant_name
        TEXT email
        TEXT phone
        TEXT gender
        TEXT branch
        TEXT academic_year
        REAL merit_score
        TEXT application_status
        TEXT verification_status
        TEXT decision_status
        TEXT offer_letter_code
        TEXT offer_expiry_date
        TEXT offer_accepted_at
        TEXT offer_declined_at
        INTEGER registered_student_id FK
    }

    ADMISSION_DOCUMENTS {
        INTEGER id PK
        INTEGER application_id FK
        TEXT document_type
        TEXT document_name
        TEXT file_path
        TEXT file_hash
        TEXT verification_status
        TEXT verified_by
        TEXT rejection_reason
    }

    ADMISSION_MERIT_REVIEWS {
        INTEGER id PK
        INTEGER application_id FK
        INTEGER reviewer_user_id FK
        REAL academic_score
        REAL conduct_score
        REAL interview_score
        REAL composite_score
        TEXT review_notes
    }
```

---

## 2. Table Definitions & Column Specifications

### 2.1 `admission_cycles`
- **`id`**: INTEGER PRIMARY KEY AUTOINCREMENT
- **`institution_id`**: INTEGER NOT NULL DEFAULT 1 REFERENCES `institutions(id)`
- **`campus_id`**: INTEGER NULL REFERENCES `campuses(id)`
- **`cycle_code`**: TEXT NOT NULL UNIQUE (e.g. `ADM-CYC-2026-01`)
- **`academic_year`**: TEXT NOT NULL DEFAULT '2026-2027'
- **`cycle_name`**: TEXT NOT NULL
- **`application_start_date`**: TEXT NOT NULL
- **`application_close_date`**: TEXT NOT NULL
- **`merit_list_date`**: TEXT NULL
- **`admission_close_date`**: TEXT NOT NULL
- **`max_capacity`**: INTEGER NOT NULL DEFAULT 300 CHECK(`max_capacity` >= 0)
- **`enrolled_count`**: INTEGER NOT NULL DEFAULT 0 CHECK(`enrolled_count` >= 0)
- **`application_fee`**: REAL NOT NULL DEFAULT 500.0 CHECK(`application_fee` >= 0)
- **`eligibility_criteria_json`**: TEXT DEFAULT '{}'
- **`required_documents_json`**: TEXT DEFAULT '["ID_Proof","Previous_Marksheet","Medical_Fitness"]'
- **`status`**: TEXT NOT NULL DEFAULT 'Draft' CHECK(`status` IN ('Draft', 'Open', 'Closed', 'Archived'))
- **`created_at`** / **`updated_at`**: TIMESTAMP

### 2.2 `admission_applications`
Updated via Migration 036 with expanded check constraints:
- **`application_status`**: CHECK(`application_status` IN ('Draft', 'Submitted', 'Initial_Screening', 'Document_Verification', 'Eligibility_Review', 'Shortlisted', 'Selected', 'Waitlisted', 'Rejected', 'Offer_Issued', 'Accepted', 'Declined', 'Withdrawn', 'Approved', 'Enrollment_Completed'))
- **`verification_status`**: CHECK(`verification_status` IN ('Pending', 'Verified', 'Rejected', 'Incomplete'))
- **`decision_status`**: CHECK(`decision_status` IN ('Pending', 'Approved', 'Waitlisted', 'Rejected'))

### 2.3 `admission_documents`
- Stores candidate uploaded proofs with SHA-256 integrity hash:
  - `file_hash`: TEXT NULL (64-character hex SHA-256)
  - `verification_status`: CHECK(`verification_status` IN ('Pending', 'Verified', 'Rejected'))
  - `rejection_reason`: Mandatory when status is `Rejected`.

### 2.4 `admission_merit_reviews`
- Multi-reviewer rubric scoring table:
  - `reviewer_user_id`: REFERENCES `users(id)`
  - Composite score calculated as: `(academic * 0.6) + (conduct * 0.2) + (interview * 0.2)`.

---

## 3. Database Indexes

To maintain sub-50ms query latency across tens of thousands of applicants:
1. `idx_admission_cycles_inst`: `CREATE INDEX IF NOT EXISTS idx_admission_cycles_inst ON admission_cycles(institution_id, status);`
2. `idx_admission_cycles_dates`: `CREATE INDEX IF NOT EXISTS idx_admission_cycles_dates ON admission_cycles(application_start_date, application_close_date);`
3. `idx_admission_app_cycle`: `CREATE INDEX IF NOT EXISTS idx_admission_app_cycle ON admission_applications(cycle_id);`
4. `idx_admission_app_num`: `CREATE INDEX IF NOT EXISTS idx_admission_app_num ON admission_applications(application_number);`
5. `idx_admission_app_status`: `CREATE INDEX IF NOT EXISTS idx_admission_app_status ON admission_applications(application_status);`
6. `idx_adm_docs_app`: `CREATE INDEX IF NOT EXISTS idx_adm_docs_app ON admission_documents(application_id);`
7. `idx_adm_reviews_app`: `CREATE INDEX IF NOT EXISTS idx_adm_reviews_app ON admission_merit_reviews(application_id);`
