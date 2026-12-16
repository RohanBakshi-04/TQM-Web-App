# Hostel Management System (HMS) Enterprise Edition
## Data Retention Schedules, Archival & Legal Hold Management Guide
### Document Reference: `DATA_RETENTION_AND_ARCHIVAL_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Statutory Retention Schedules & Policies

Educational and residential establishments are governed by university regulations, taxation laws, and state data protection mandates that mandate minimum retention periods for specific record classes.

The `data_retention_policies` table maintains active policy rules:

| Policy Code | Category | Target Entity | Retention Period | Archival Action | Regulatory Basis |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `RET-STUD-HIST` | Student Academic & Residency | `students` | 72 months (6 yrs) | `ARCHIVE_COLD` | Accreditation & Degree verification |
| `RET-FIN-LEDGER` | Financial Invoices & Ledger | `invoices` | 84 months (7 yrs) | `ARCHIVE_COLD` | Statutory Income Tax & Audit Act |
| `RET-VIS-LOGS` | Visitor Gate Access Records | `visitor_passes` | 12 months (1 yr) | `PURGE` | Campus Security standard |
| `RET-AUD-TRAIL` | Enterprise Audit Events Log | `enterprise_audit_events`| 60 months (5 yrs) | `ARCHIVE_COLD` | Institutional accountability policy |

---

## 2. Legal Hold & Investigation Freeze Mechanism

When a litigation, police inquiry, or internal disciplinary tribunal occurs, standard data purging schedules must be immediately suspended for affected records.

### Applying Legal Hold via API:
```http
POST /api/v1/governance/retention/legal-hold
Content-Type: application/json

{
  "policy_id": 2,
  "legal_hold_active": true,
  "legal_hold_reason": "Statutory GST audit inquiry for Fiscal Year 2026-27",
  "user_id": 1
}
```

### Operational Effects:
1. `legal_hold_active` flag is set to `1` in `data_retention_policies`.
2. Any automated or manual archival or purge job examining this category immediately aborts processing with an alert: `"ABORT: Active legal hold in effect"`.
3. An audit record is written to `data_retention_action_logs` and an enterprise audit event (`event_type: "LEGAL_HOLD_APPLIED"`) is chained into `enterprise_audit_events`.
4. Releasing the hold requires authorized Compliance Officer review and reasons recorded in the audit trail.
