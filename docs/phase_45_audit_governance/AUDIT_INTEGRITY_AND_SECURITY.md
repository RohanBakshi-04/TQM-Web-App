# Hostel Management System (HMS) Enterprise Edition
## Audit Log Integrity, Tamper-Resistance & Threat Model
### Document Reference: `AUDIT_INTEGRITY_AND_SECURITY.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Cryptographic Hash Chaining Mechanism

To ensure tamper evidence across the audit trail, HMS Enterprise uses forward cryptographic hash chaining inspired by blockchain ledger design:

```
[Genesis Block: ID 1]
  Hash: f2d724...
  Prev: 000000...
        |
        v
[Event: ID 2]
  Hash: 8a4b1c...
  Prev: f2d724... (matches ID 1 hash)
        |
        v
[Event: ID 3]
  Hash: 3c9e7f...
  Prev: 8a4b1c... (matches ID 2 hash)
```

Each event hash is computed over a canonical string representation:
$$\text{Hash}_n = \text{SHA-256}(\text{Ref}_n \parallel \text{Cat}_n \parallel \text{Type}_n \parallel \text{Actor}_n \parallel \text{Module}_n \parallel \text{Action}_n \parallel \text{Entity}_n \parallel \text{EntId}_n \parallel \text{Outcome}_n \parallel \text{Hash}_{n-1})$$

---

## 2. Threat Model & Security Boundaries

### What Hash Chaining Protects Against:
1. **Unauthorized Record Modification**: If an attacker or rogue administrator modifies the actor, action, timestamp, or outcome of an existing audit entry, the recomputed SHA-256 checksum fails.
2. **Record Deletion**: If an event row is removed from the middle of the table, the `previous_event_hash` of the subsequent event immediately breaks the sequence.
3. **Record Insertion / Splice Attacks**: An attacker cannot inject an event retroactively without recalculating the entire cryptographic chain forward to the newest block.

### Limitations & Non-Claims:
1. **Not a Hardware Security Module (HSM)**: Storing hashes in SQLite WAL mode provides tamper evidence, not mathematical immutability against an attacker with root OS access who rewrites both the data and the chain.
2. **Application-Level Enforcement**: The application strictly issues `INSERT` statements; `UPDATE` and `DELETE` on `enterprise_audit_events` are prohibited in business logic.
3. **Database Permissions**: In production multi-tier deployments, database write access to `enterprise_audit_events` is restricted to an isolated append-only audit service account.

---

## 3. Cryptographic Verification Service

Auditors can run full automated chain verification at any time via:
`GET /api/v1/audit/verify`

### Response Payload:
```json
{
  "total_events_checked": 245,
  "valid_chain_length": 245,
  "integrity_status": "VERIFIED",
  "broken_event_references": [],
  "checked_at": "2026-11-18T19:50:00.123456"
}
```

If any mismatch is detected:
- `integrity_status` transitions to `"TAMPER_DETECTED"`.
- Offending event references are returned in `broken_event_references`.
- An alert is automatically published to the Governance Dashboard.
