# HMS Job Scheduling Configuration Guide
**Document**: JOB_SCHEDULING_CONFIGURATION.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Supported Recurrence Types

The unified scheduling engine supports 8 frequency patterns:
- `ONE_TIME`: Runs once at `execution_time` or `scheduled_at`, then deactivates.
- `INTERVAL`: Evaluates every `N` seconds (e.g. 60s for curfew monitor, 300s for maintenance SLA).
- `DAILY`: Executes daily at specified local time (e.g. `03:30` for backup verification).
- `WEEKLY`: Runs once per 7-day period.
- `MONTHLY`: Runs every 30 days.
- `QUARTERLY`: Evaluates every 90 days.
- `ANNUAL`: Runs once per academic/financial year (365 days).
- `CRON`: Standard 5-field cron parsing for complex calendar patterns.

---

## 2. Standard System Schedules Seeded

```json
[
  {
    "schedule_code": "SCHED-SYS-CURFEW-01",
    "schedule_name": "Hostel Visitor Curfew Monitor",
    "job_type": "curfew_monitor",
    "queue_name": "system",
    "frequency_type": "INTERVAL",
    "interval_seconds": 60,
    "timezone": "Asia/Kolkata"
  },
  {
    "schedule_code": "SCHED-OPS-MAINT-SLA",
    "schedule_name": "Maintenance & Task SLA Evaluation",
    "job_type": "maintenance_sla_sweep",
    "queue_name": "maintenance",
    "frequency_type": "INTERVAL",
    "interval_seconds": 300,
    "timezone": "Asia/Kolkata"
  },
  {
    "schedule_code": "SCHED-COMM-NOTIF-SWEEP",
    "schedule_name": "Notification Queue Dispatcher",
    "job_type": "notification_queue_sweep",
    "queue_name": "notifications",
    "frequency_type": "INTERVAL",
    "interval_seconds": 60,
    "timezone": "Asia/Kolkata"
  },
  {
    "schedule_code": "SCHED-DATA-SEARCH-SYNC",
    "schedule_name": "Search Index Reconciliation",
    "job_type": "search_sync",
    "queue_name": "default",
    "frequency_type": "INTERVAL",
    "interval_seconds": 600,
    "timezone": "Asia/Kolkata"
  },
  {
    "schedule_code": "SCHED-INFRA-BACKUP-VERIFY",
    "schedule_name": "Daily Automated Backup Verification",
    "job_type": "backup_verification",
    "queue_name": "backups",
    "frequency_type": "DAILY",
    "execution_time": "03:30",
    "timezone": "Asia/Kolkata"
  },
  {
    "schedule_code": "SCHED-FIN-PAY-RECON",
    "schedule_name": "Nightly Payment Reconciliation Sweep",
    "job_type": "payment_reconciliation",
    "queue_name": "finance",
    "frequency_type": "DAILY",
    "execution_time": "01:00",
    "timezone": "Asia/Kolkata"
  },
  {
    "schedule_code": "SCHED-SYS-HEALTH-SWEEP",
    "schedule_name": "System Health & Stuck Job Sweeper",
    "job_type": "stuck_job_sweeper",
    "queue_name": "system",
    "frequency_type": "INTERVAL",
    "interval_seconds": 120,
    "timezone": "Asia/Kolkata"
  }
]
```
