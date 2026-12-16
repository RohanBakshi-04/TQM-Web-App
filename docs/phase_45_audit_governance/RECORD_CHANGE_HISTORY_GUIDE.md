# Hostel Management System (HMS) Enterprise Edition
## Record Change History & Before-and-After Diff Tracking
### Document Reference: `RECORD_CHANGE_HISTORY_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Structured Field-Level Change Tracking

When business records undergo mutation, capturing the fact that an update occurred is often insufficient for legal and institutional compliance. Administrators need to understand **what specific fields changed, what the previous values were, who approved the modification, and why**.

The `audit_change_history` table stores field-level diffs linked to parent audit events:

```
+-----------------------------------------------------------------------------------+
|               enterprise_audit_events (id: 42, event_type: ROOM_TRANSFERRED)      |
+-----------------------------------------------------------------------------------+
                                         |
                       +-----------------+-----------------+
                       |                                   |
                       v                                   v
+------------------------------------+  +------------------------------------+
| audit_change_history               |  | audit_change_history               |
| field_name: "room_id"              |  | field_name: "phone"                |
| old_value: "101"                   |  | old_value: "******" (masked)       |
| new_value: "204"                   |  | new_value: "******" (masked)       |
| is_sensitive: 0                    |  | is_sensitive: 1                    |
+------------------------------------+  +------------------------------------+
```

---

## 2. Sensitive Field Protection & Dynamic Masking

Personal Identifiable Information (PII), banking details, and medical records are subjected to write-time and read-time masking:

1. **Write-Time Masking**:
   - If an entity field is flagged with `masking_rule = "REDACT_FULL"` or `is_sensitive = 1`, the plaintext value is never stored in `old_value` or `new_value`. Instead, an obfuscated token (`******`) is recorded.
2. **Read-Time Masking**:
   - When retrieving full event details via `GET /api/v1/audit/events/{id}`, users without `Super Admin` or `Auditor` roles have `before_state_json` and `after_state_json` redacted to `[RESTRICTED_DATA_MASKED]`.

---

## 3. Querying Contextual Record Timelines

To inspect the complete lifecycle of any core operational record:
`GET /api/v1/audit/timeline/{entity_type}/{entity_id}`

Examples:
- **Student Timeline**: `GET /api/v1/audit/timeline/students/26HMS001`
  - Yields: Admission approved -> Fee invoiced -> Payment captured -> Room allocated -> Room transferred.
- **Invoice Timeline**: `GET /api/v1/audit/timeline/invoices/INV-202611-0042`
  - Yields: Invoice created -> Late fee applied -> Partial payment -> Balance cleared.
- **Maintenance Work Order**: `GET /api/v1/audit/timeline/maintenance_requests/44`
  - Yields: Ticket logged -> Assigned to Electrician -> Inspection completed -> Resolved.
