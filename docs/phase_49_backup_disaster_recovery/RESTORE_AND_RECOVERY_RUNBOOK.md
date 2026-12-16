# Database Restore & Disaster Recovery Runbook

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Controlled Restore Workflow

The recovery system enforces a strict 9-step restoration protocol to prevent accidental production overwrite or data loss:

```mermaid
flowchart TD
    Step1["1. Select Backup Record\n(Review catalog & timestamp)"]
    Step2["2. Automated Verification\n(SHA-256 + PRAGMA integrity_check)"]
    Step3["3. Authorization Check\n(Verify role permissions)"]
    Step4["4. Destination Selection\n(SANDBOX vs PRODUCTION)"]
    Step5{"Production Restore?"}
    Step6["5. Emergency Snapshot\n(hostel_web_pre_restore_emergency.db)"]
    Step7["6. Execute Online Restore API\n(Consistent page copy)"]
    Step8["7. Post-Restore Integrity Verification\n(Schema & Invariant check)"]
    Step9["8. Telemetry & Audit Logging\n(Record RTO/RPO achieved)"]

    Step1 --> Step2 --> Step3 --> Step4 --> Step5
    Step5 -- Yes --> Step6 --> Step7
    Step5 -- No (Sandbox) --> Step7
    Step7 --> Step8 --> Step9
```

---

## 2. Scenario 1: Isolated Sandbox Restore Drill (Routine Testing)

To conduct a compliance audit or disaster recovery drill without affecting production:
```bash
POST /api/v1/backup/records/{backup_id}/restore
Payload:
{
  "restore_type": "DRILL_SANDBOX",
  "confirm_live_overwrite": false
}
```
1. Decrypts and unpacks the target backup replica.
2. Restores the database into `data/backups/isolated_restore/sandbox_{restore_code}/restored_hostel_web.db`.
3. Runs `PRAGMA integrity_check` on the replica.
4. Executes test queries on tables `users`, `students`, `rooms`, `beds` to verify operational read capability.
5. Measures and records achieved RTO and achieved RPO.
6. Updates `disaster_recovery_plans.test_result = 'Passed'`.

---

## 3. Scenario 2: Guarded Production Recovery (Emergency Incident)

In the event of physical host corruption or catastrophic hardware failure:
```bash
POST /api/v1/backup/records/{backup_id}/restore
Payload:
{
  "restore_type": "LIVE_PRODUCTION",
  "confirm_live_overwrite": true,
  "authorized_by": "Authorized by CIO / IT Director under Incident INC-2026-XXXX"
}
```

### Safety Protections:
- `confirm_live_overwrite=True` is strictly required; requests omitting it fail immediately with HTTP 403 / `PermissionError`.
- Before overwriting, the service automatically creates an emergency snapshot of the current live database file: `data/hostel_web_pre_restore_{restore_code}.db`.
- The live database is safely updated using the SQLite Online Backup API.
- If post-restore integrity fails, the service can instantly roll back to the pre-restore snapshot.
- All actions are permanently recorded in `enterprise_audit_events`.
