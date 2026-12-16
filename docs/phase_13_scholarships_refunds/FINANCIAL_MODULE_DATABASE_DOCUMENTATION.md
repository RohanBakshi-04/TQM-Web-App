# Financial Assistance & Refunds Database Schema Documentation

## 1. Migration Overview

Migration `043_m36_scholarship_concession_refund_management` establishes 11 relational tables to manage funding sources, scholarship schemes, applications, verification documents, awards, disbursements, renewals, concession policies, concession requests, refund policies, and refund requests.

---

## 2. Table Data Dictionary

### 2.1 `funding_sources`
Tracks capital allocations from university endowments, government bodies, and external benefactors.
- `id` (INTEGER, PK, Autoincrement)
- `source_code` (TEXT, UNIQUE, NOT NULL) — e.g. `FND-SRC-2026-INST`
- `name` (TEXT, NOT NULL)
- `source_type` (TEXT, NOT NULL) — `Institutional`, `Government`, `Endowment`, `External_Donor`
- `institution_id` (INTEGER, FK -> `institutions.id`)
- `total_allocated_paise` (INTEGER, NOT NULL)
- `total_disbursed_paise` (INTEGER, NOT NULL DEFAULT 0)
- `fiscal_year` (TEXT, NOT NULL)
- `status` (TEXT, NOT NULL DEFAULT 'Active')

### 2.2 `scholarship_programmes`
Institutional schemes governing aid distribution.
- `id` (INTEGER, PK, Autoincrement)
- `programme_code` (TEXT, UNIQUE, NOT NULL) — e.g. `SCH-PROG-2026-MERIT`
- `name` (TEXT, NOT NULL)
- `category` (TEXT, NOT NULL) — `Merit`, `Need_Based`, `Sports`, `Special_Category`, `Research_Fellowship`
- `funding_source_id` (INTEGER, FK -> `funding_sources.id`)
- `total_budget_paise` (INTEGER, NOT NULL)
- `award_amount_paise` (INTEGER, NOT NULL)
- `slots_available` (INTEGER, NOT NULL)
- `slots_awarded` (INTEGER, NOT NULL DEFAULT 0)
- `eligibility_criteria_json` (TEXT)
- `required_documents_json` (TEXT)
- `status` (TEXT, NOT NULL DEFAULT 'Draft') — `Draft`, `Published`, `Active`, `Closed`

### 2.3 `scholarship_applications`
Student submissions for aid.
- `id` (INTEGER, PK, Autoincrement)
- `application_number` (TEXT, UNIQUE, NOT NULL) — `HMS-SCH-APP-YYYYMM-XXXXXX`
- `programme_id` (INTEGER, FK -> `scholarship_programmes.id`)
- `student_id` (INTEGER, FK -> `students.id`)
- `academic_year` (TEXT, NOT NULL)
- `semester` (INTEGER, NOT NULL)
- `cgpa` (REAL)
- `attendance_percentage` (REAL)
- `annual_family_income_paise` (INTEGER)
- `status` (TEXT, NOT NULL DEFAULT 'Submitted') — `Draft`, `Submitted`, `Under_Review`, `Approved`, `Rejected`, `Awarded`, `Cancelled`

### 2.4 `scholarship_application_documents`
Cryptographically audited supporting verification documents.
- `id` (INTEGER, PK, Autoincrement)
- `application_id` (INTEGER, FK -> `scholarship_applications.id`)
- `document_type` (TEXT, NOT NULL)
- `document_name` (TEXT, NOT NULL)
- `file_path` (TEXT, NOT NULL)
- `file_hash_sha256` (TEXT)
- `verification_status` (TEXT, NOT NULL DEFAULT 'Submitted')

### 2.5 `scholarship_awards`
Formal financial assistance awards issued to students.
- `id` (INTEGER, PK, Autoincrement)
- `award_reference` (TEXT, UNIQUE, NOT NULL) — `HMS-SCH-AWD-YYYYMM-XXXXXX`
- `application_id` (INTEGER, FK -> `scholarship_applications.id`)
- `student_id` (INTEGER, FK -> `students.id`)
- `programme_id` (INTEGER, FK -> `scholarship_programmes.id`)
- `funding_source_id` (INTEGER, FK -> `funding_sources.id`)
- `total_awarded_paise` (INTEGER, NOT NULL)
- `disbursed_paise` (INTEGER, NOT NULL DEFAULT 0)
- `status` (TEXT, NOT NULL DEFAULT 'Active')

### 2.6 `scholarship_disbursements`
Individual payouts or invoice fee offsets against an award.
- `id` (INTEGER, PK, Autoincrement)
- `disbursement_reference` (TEXT, UNIQUE, NOT NULL) — `HMS-SCH-DISB-YYYYMM-XXXXXX`
- `award_id` (INTEGER, FK -> `scholarship_awards.id`)
- `disbursement_method` (TEXT, NOT NULL) — `Fee_Adjustment`, `Direct_Payout`
- `amount_paise` (INTEGER, NOT NULL)
- `invoice_id` (INTEGER, FK -> `invoices.id`)
- `bank_transaction_utr` (TEXT)
- `status` (TEXT, NOT NULL DEFAULT 'Processed')

### 2.7 `scholarship_renewals`
Progression tracking for ongoing multi-year scholarship commitments.
- `id` (INTEGER, PK, Autoincrement)
- `renewal_reference` (TEXT, UNIQUE, NOT NULL) — `HMS-SCH-RNW-YYYYMM-XXXXXX`
- `original_award_id` (INTEGER, FK -> `scholarship_awards.id`)
- `student_id` (INTEGER, FK -> `students.id`)
- `target_academic_year` (TEXT, NOT NULL)
- `target_semester` (INTEGER, NOT NULL)
- `status` (TEXT, NOT NULL DEFAULT 'Requested')

### 2.8 `concession_policies` & `concession_requests`
Policies and student requests for institutional fee reductions.
- Enforces invoice balance validation and automatic discount recalculation.

### 2.9 `refund_policies` & `refund_requests`
Institutional refund rules, elapsed time deduction slabs, and payment gateway settlement logging.
- Foreign keys link to `payments`, `invoices`, and `refund_transactions`.
