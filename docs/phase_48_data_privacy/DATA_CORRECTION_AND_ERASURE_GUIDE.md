# Data Correction & Controlled Erasure Guide
## Hostel Management System (HMS) — Module 4.33

---

### 1. Data Correction Workflow

To preserve audit integrity and prevent unvetted tampering with official institutional records, residents and employees cannot directly overwrite sensitive fields. Instead, all corrections pass through the controlled **Data Correction Workflow**:

```mermaid
sequenceDiagram
    participant User as Resident / Employee
    participant Portal as Privacy Portal API
    participant DB as SQLite DB
    participant Officer as Data Protection Officer
    participant Audit as Enterprise Audit Trail

    User->>Portal: POST /api/v1/privacy/corrections (field, proposed_value, evidence_ref)
    Portal->>DB: INSERT INTO privacy_data_corrections (Status: PENDING)
    Portal-->>User: Correction Code COR-YYYY-XXXXX
    Officer->>Portal: GET /api/v1/privacy/requests & corrections
    Officer->>Portal: POST /api/v1/privacy/corrections/{code}/review (APPROVED)
    Portal->>DB: UPDATE target table (phone, email, etc.)
    Portal->>DB: UPDATE privacy_data_corrections (Status: APPLIED)
    Portal->>Audit: log_event(PERSONAL_DATA_CORRECTED) with before & after state
    Portal-->>Officer: Applied confirmation
```

---

### 2. Supported Rectification Targets

Only safe, authorized entity fields are eligible for automated correction:
- `students`: `phone`, `email`, `emergency_contact_phone`, `emergency_contact_name`, `first_name`, `last_name`, `address`, `blood_group`.
- `parents`: `father_name`, `mother_name`, `phone`, `email`, `occupation`, `address`.
- `users`: `email`, `phone`, `first_name`, `last_name`.
- `employee_profiles`: `phone`, `email`, `emergency_contact`, `address`.

Structural identifiers (`student_id`, `id`, `room_id`, `enrollment_status`) cannot be modified via correction requests; they require administrative master data transactions.

---

### 3. Auditable Erasure vs. Anonymization

When an erasure request is lawfully approved (e.g. for a departed visitor whose statutory retention window has expired):
1. **Physical Purge**: Applicable for transient log tables (visitor entry logs older than retention period).
2. **Pseudonymization / Redaction**: For historical records with relational dependencies (e.g., historical fee ledger), names and identifiers are replaced with deterministic pseudonyms (`PSN-XXXXXXXX`) and phone/email values are redacted (`[REDACTED_CONFIDENTIAL]`), preserving referential integrity without retaining identifying attributes.
