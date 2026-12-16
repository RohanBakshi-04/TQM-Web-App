# Institutional Disaster Recovery Plan (DRP)

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Scope & Incident Classifications

This Disaster Recovery Plan covers 8 disruption scenarios across the Hostel Management System:

| Disruption Scenario | Threat Level | Primary Impact | Recovery Strategy | Target RTO | Target RPO |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Database Corruption** | High | Unreadable SQLite btree pages | Restore latest verified snapshot from local protected vault | 15 min | 60 min |
| **Accidental Data Deletion** | Medium | Truncated records / dropped tables | Restore sandbox replica, extract deleted records via SQL | 30 min | 60 min |
| **Hardware Failure** | Critical | Server motherboard/disk death | Deploy latest backup bundle to standby host cluster | 60 min | 1440 min |
| **Application Deployment Failure** | High | Faulty migration / syntax error | Rollback to pre-migration snapshot | 10 min | 0 min |
| **Storage Volume Outage** | High | Disk volume unmounted | Switch backup target to external mount / S3 vault | 15 min | 60 min |
| **Ransomware / Hostile Deletion**| Emergency | Encrypted filesystem | Wipe host, restore from air-gapped S3 cloud vault | 120 min | 1440 min |
| **Power / Campus Infrastructure**| Medium | Physical blackout | Gate passes switch to offline cache; sync on reboot | 30 min | 15 min |
| **Backup Destination Failure** | Medium | Target path full or unreachable | Automated failover to secondary destination | 5 min | 0 min |

---

## 2. Emergency Disaster Recovery Team & Roles

1. **Incident Commander (Super Admin - Role 1 / Institutional Admin - Role 44):**
   - Declares official disaster recovery emergency.
   - Authorizes live production database replacement.
2. **Database Recovery Lead (IT Admin - Role 22 / DBA):**
   - Selects target verified recovery point.
   - Executes restoration workflow and integrity validations.
3. **Quality & Compliance Verifier (Auditor - Role 12 / Grievance Officer):**
   - Inspects post-restore row counts and invariant compliance.
   - Signs off on disaster recovery test reports.

---

## 3. Feasibility Analysis of Point-in-Time Recovery (PITR) in SQLite

### Technical Reality & Granularity Declaration:
- SQLite WAL mode commits frames sequentially into `-wal` until periodic checkpoints truncate the file.
- Standalone SQLite does not inherently maintain continuous multi-day transaction logs or binary transaction logs (like PostgreSQL WAL shipping or MySQL binlogs) without external stream streaming tooling.
- **Available Recovery Granularity:**
  1. **Hourly Snapshot Recovery:** Discrete recovery points created every 60 minutes via the Online Backup API. Maximum data exposure is capped at 60 minutes (RPO = 60 min).
  2. **Audit Log Differential Replay:** In combination with Phase 45's append-only `enterprise_audit_events` and `audit_change_history`, individual field-level changes can be programmatically replayed after a snapshot restore.
- **Statutory Disclosure:** The application does **not** claim sub-second arbitrary continuous PITR. Recovery granularity is bounded by the configured snapshot interval (60 minutes default).
