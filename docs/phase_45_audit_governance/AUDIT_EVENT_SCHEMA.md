# Hostel Management System (HMS) Enterprise Edition
## Enterprise Audit Event Schema Specification
### Document Reference: `AUDIT_EVENT_SCHEMA.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Unified Event Attribute Model

Every event captured by the Centralized Audit Engine adheres to the following canonical specification:

| Field Name | Type | Nullable | Description & Constraints |
| :--- | :--- | :---: | :--- |
| `id` | INTEGER | No | Auto-incrementing primary key |
| `event_reference` | TEXT | No | Unique business reference: `AUD-YYYYMM-XXXXXXXX` |
| `event_category` | TEXT | No | Category: `AUTHENTICATION`, `STUDENT_ADMISSION`, `FINANCE`, `HR`, `OPERATIONS`, `SECURITY_WELFARE`, `ADMINISTRATION`, `DATA_GOVERNANCE`, `SYSTEM` |
| `event_type` | TEXT | No | Granular event code (e.g. `LOGIN_SUCCESS`, `ROOM_TRANSFERRED`, `PAYMENT_CAPTURED`) |
| `actor_user_id` | INTEGER | Yes | Foreign key to `users(id)` |
| `actor_username` | TEXT | Yes | Snapshot username of the performing user |
| `actor_role` | TEXT | Yes | Primary active role at execution time |
| `institution_id` | INTEGER | Yes | Multi-tenant scope identifier (defaults to 1) |
| `campus_id` | INTEGER | Yes | Campus branch scope identifier (defaults to 1) |
| `module` | TEXT | No | Domain module name (e.g. `auth`, `finance`, `students`, `hr`) |
| `action` | TEXT | No | Action verb: `CREATE`, `READ`, `UPDATE`, `DELETE`, `APPROVE`, `REJECT`, `LOGIN`, `EXPORT`, `VERIFY`, `ARCHIVE` |
| `affected_entity_type`| TEXT | Yes | Target database table or domain entity (e.g. `students`, `invoices`) |
| `affected_entity_id` | TEXT | Yes | Primary key or code of affected entity |
| `record_reference` | TEXT | Yes | Human-readable business code (e.g. `26HMS001`, `INV-202611-0042`) |
| `outcome` | TEXT | No | Result status: `SUCCESS`, `FAILURE`, `WARNING`, `DENIED` |
| `reason` | TEXT | Yes | Justification, operational reason, or error description |
| `ip_address` | TEXT | Yes | Originating IPv4/IPv6 client address |
| `user_agent` | TEXT | Yes | Client browser or API agent string |
| `source_interface` | TEXT | No | `API`, `WEB_PORTAL`, `BACKGROUND_JOB`, `SYSTEM_CRON` |
| `correlation_id` | TEXT | Yes | End-to-end transaction correlation UUID |
| `workflow_id` | TEXT | Yes | Associated approval instance or orchestration run ID |
| `transaction_reference`| TEXT | Yes | Bank, PG, or external ERP reference |
| `before_state_json` | TEXT | Yes | JSON serialized state before mutation (masked for non-admins) |
| `after_state_json` | TEXT | Yes | JSON serialized state after mutation (masked for non-admins) |
| `metadata_json` | TEXT | Yes | Additional diagnostic context in key-value format |
| `previous_event_hash` | TEXT | Yes | SHA-256 hash of preceding event (or 64 zeroes for Genesis) |
| `event_hash` | TEXT | No | SHA-256 cryptographic checksum of this event |
| `is_tamper_flagged` | INTEGER| No | Tamper detection flag (0 = normal, 1 = flagged) |
| `created_at` | TIMESTAMP| No | Immutable UTC generation timestamp |

---

## 2. Canonical Hash Payload Tuple

The `event_hash` is computed deterministically using standard Python `hashlib.sha256`:

$$\text{Payload} = \text{ref} \parallel \text{cat} \parallel \text{type} \parallel \text{actor} \parallel \text{module} \parallel \text{action} \parallel \text{ent\_type} \parallel \text{ent\_id} \parallel \text{outcome} \parallel \text{prev\_hash}$$

```python
payload = f"{event_ref}|{category}|{event_type}|{actor_id}|{module}|{action}|{entity_type}|{entity_id}|{outcome}|{prev_hash}"
event_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

This guarantees that any retroactive modification of actor, action, target entity, outcome, or preceding history breaks the chain and triggers immediate security alerts.
