# Backup Retention, Archival & Pruning Policy

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Configured Retention Tiers

The retention engine implements a grandfather-father-son rolling retention schedule:

```text
Tier 1: Daily Operational Backups (Grandson)
  Retention Window: 7 Days
  Frequency: Daily at 02:00 UTC
  Scope: Fast recovery for recent operational regressions

Tier 2: Weekly Milestone Backups (Father)
  Retention Window: 28 Days (4 Weeks)
  Frequency: Sundays at 03:00 UTC
  Scope: Rollback point for weekly migration and software releases

Tier 3: Monthly Institutional Archival (Grandfather)
  Retention Window: 365 Days (12 Months)
  Frequency: 1st of every month
  Scope: Statutory compliance, fiscal audits, and longitudinal historical reporting
```

---

## 2. Immutable Protection Rules

### Rule 1: Immunity of the Last Known Verified Recovery Point
> [!IMPORTANT]
> The automated pruning engine (`prune_expired_backups`) will **NEVER** delete the latest verified backup replica, even if its retention duration has expired. If only one verified backup exists on storage, pruning operations exit safely without removing it.

### Rule 2: Protection Flag & Legal Hold Integration
- Any backup record flagged with `is_protected = 1` is completely immune from automated pruning.
- Integrates seamlessly with Prompt 48's Data Privacy and Legal Hold framework: If `data_retention_policies` has active legal holds (`legal_hold_active = 1`), pruning across all system backup records is automatically paused until the legal hold is formally dismissed by a designated Data Protection Officer (DPO).

### Rule 3: Secure Deletion
When a non-protected, expired backup is pruned:
1. Physical disk files are removed from storage.
2. The record status is marked `PRUNED` in `backup_records`.
3. The destination's `used_capacity_bytes` counter is safely decremented.
4. An audit event is generated in `enterprise_audit_events`.
