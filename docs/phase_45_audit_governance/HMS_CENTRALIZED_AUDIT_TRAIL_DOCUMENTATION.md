# Hostel Management System (HMS) Enterprise Edition
## Module 4.30: Centralized Audit Trail, Activity History & Data Governance
### Document Reference: `HMS_CENTRALIZED_AUDIT_TRAIL_DOCUMENTATION.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Executive Summary & Architecture

The **Centralized Audit Trail, Activity History & Data Governance Framework** provides an immutable, cryptographically verifiable, and role-governed accountability spine for the Hostel Management System (HMS).

In an institutional residential setting spanning 250 residents, 166 rooms, extensive financial transactions, healthcare records, security incidents, staff duty rosters, and statutory inspections, accountability is foundational. Phase 45 elevates and centralizes all disparate operational logs into a unified, high-integrity governance infrastructure without disrupting historical records or creating competing logging silos.

### Core Architecture Highlights
1. **Unified Enterprise Audit Event Model**: Standardized 17-attribute event schema spanning Authentication, Student & Admissions, Financial Operations, HR & Workforce, Operations, Security & Welfare, Administration, and Data Governance.
2. **Cryptographic Hash Chaining**: Every audit entry computes a SHA-256 hash incorporating the previous event's hash (`previous_event_hash`), creating an unbroken tamper-evident ledger starting from the Genesis Block (`GENESIS_PREV_HASH`).
3. **Structured Before-and-After Change History**: Detailed field-level diffs (`audit_change_history`) with automatic redaction/masking of sensitive values (`is_sensitive`, `is_masked`).
4. **Data Classification & Privacy Tiers**: 4-level classification hierarchy (`Public`, `Internal`, `Confidential`, `Highly Restricted`) enforcing masking rules (`PARTIAL_PHONE`, `PARTIAL_EMAIL`, `REDACT_FULL`, `HASH`).
5. **Automated Data Quality Management**: Configurable rule engine identifying invalid formats, duplicate entries, over-allocation conflicts, and invoice balance discrepancies.
6. **Data Retention & Legal Hold Framework**: Dynamic lifecycle management enforcing institutional archival and statutory retention rules, with freeze controls for legal and regulatory investigations.
7. **Complete Backward Compatibility**: Retains seamless dual-logging into `audit_logs` (11,600+ records) ensuring uninterrupted operation of legacy modules.

---

## 2. Architectural Data Flow Diagram

```
+-----------------------------------------------------------------------------------+
|                        APPLICATION MODULES & MUTATION EVENTS                      |
|  Auth | Students | Rooms | Invoices | Payments | Staff | Maintenance | Security   |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                       ENTERPRISE AUDIT & GOVERNANCE SERVICE                       |
|  +-----------------------------------------------------------------------------+  |
|  | EVENT CANONICALIZER & CLASSIFIER                                            |  |
|  | - Assigns unique event reference (AUD-YYYYMM-XXXXXXXX)                      |  |
|  | - Masks sensitive fields via data_classification_catalog                    |  |
|  | - Fetches latest block hash (previous_event_hash)                           |  |
|  | - Computes SHA-256 event_hash over canonical payload tuple                  |  |
|  +-----------------------------------------------------------------------------+  |
|                                        |                                          |
|         +------------------------------+------------------------------+           |
|         |                                                             |           |
|         v                                                             v           |
|  +---------------------------+                               +-----------------+  |
|  | ENTERPRISE AUDIT LEDGER   |                               | LEGACY SYNC     |  |
|  | - enterprise_audit_events |                               | - audit_logs    |  |
|  | - audit_change_history    |                               |   (11,600+ rows)|  |
|  +---------------------------+                               +-----------------+  |
+-----------------------------------------------------------------------------------+
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                           DATA GOVERNANCE & INTEGRITY                             |
|  +-------------------------+ +-----------------------+ +------------------------+ |
|  | Cryptographic Audit     | | Data Quality Engine   | | Retention & Legal Hold | |
|  | Chain Verifier          | | Automated rule scans  | | Archival schedules     | |
|  | (VERIFIED / TAMPER)     | | & issue tracker       | | & freeze action logs   | |
|  +-------------------------+ +-----------------------+ +------------------------+ |
+-----------------------------------------------------------------------------------+
```

---

## 3. Operational Integration Points

- **Authentication & Security (Prompt 04, 34)**: Failed login logging, session revocation, privileged role assignments, and security incident investigations.
- **Financial Ledger (Prompt 11, 12, 14)**: Invoice generation, fee concessions, payment receipts, refund allocations, and journal adjustments.
- **Student Lifecycle & Accommodation (Prompt 06, 07, 08, 09)**: Room transfers, check-ins/check-outs, discipline notes, and cohort movements.
- **Quality & Statutory Compliance (Prompt 41, 42)**: Quality audits, nonconformities, regulatory filings, and CAPA life cycles.
- **Analytics & Reporting (Prompt 43, 44)**: Feed executive intelligence dashboards with audit volumes, failed logins, quality scores, and export activity.
