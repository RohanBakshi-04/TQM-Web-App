# Hostel Management System (HMS) Enterprise Edition
## Data Quality Management & Automated Validation Rules Guide
### Document Reference: `DATA_QUALITY_MANAGEMENT_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Overview of Data Quality Framework

Data inconsistencies in an institutional hostel management system lead to room overbooking, billing disputes, inaccurate compliance filings, and audit penalties.

The HMS Data Quality Management Engine enforces integrity through two synchronized mechanisms:
1. **Preventive Database Constraints**: Strict foreign keys, checks, and unique indexes preventing illegal state transitions.
2. **Automated Detective Quality Scans**: Configurable rule engine (`data_quality_rules`) periodically scanning live tables to detect format anomalies, duplicate candidates, and logical inconsistencies.

---

## 2. Standard Quality Rules Catalog

| Rule Code | Rule Name | Target Entity | Issue Type | Severity | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `DQR-STUD-EMAIL` | Student Email Format & Duplicate Check | `students` | `INVALID_FORMAT` | HIGH | Flags null or malformed email strings |
| `DQR-ROOM-OCC` | Room Allocation vs Capacity Consistency | `rooms` | `INVALID_TRANSITION` | CRITICAL | Detects rooms where bed count exceeds capacity |
| `DQR-INV-BAL` | Invoice Status vs Paid Amount Consistency | `invoices` | `INVALID_TRANSITION` | HIGH | Flags invoices marked `PAID` where `paid_amount < total_amount` |
| `DQR-STAFF-ACTIVE` | Active Staff Department Association | `employee_profiles` | `ORPHANED_REFERENCE` | MEDIUM | Flags active personnel missing department assignment |

---

## 3. Discrepancy Resolution Lifecycle

When an issue is flagged by an automated scan:

```
[OPEN] ---> [INVESTIGATING] ---> [CORRECTED] (Discrepancy resolved in master data)
                             ---> [FALSE_POSITIVE] (Rule updated or waived)
                             ---> [WAIVED] (Authorized institutional exemption)
```

### Resolving Issues via API:
```http
PUT /api/v1/governance/quality/issues/12?resolution_status=CORRECTED&notes=Reconciled+payment+with+bank+statement
```
Every status transition records the resolving user ID, resolution timestamp, and explanatory notes into `data_quality_issues`.
