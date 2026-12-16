# HMS Job Queue Architecture & Lifecycle
**Document**: JOB_QUEUE_ARCHITECTURE.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Queue Topology

The HMS background queue architecture utilizes an embedded, zero-dependency SQLite WAL design tuned to institutional concurrency limits:

| Queue Name | Priority Weight | Max Concurrency | Rate Limit (/min) | Purpose |
| :--- | :---: | :---: | :---: | :--- |
| `system` | 10 | 2 | 300 | High-priority engine heartbeats, curfew monitor, stuck job sweepers |
| `notifications` | 8 | 2 | 300 | Push, SMS, and Email alert processing |
| `backups` | 7 | 1 | 20 | Database snapshotting, integrity verification, and archival |
| `finance` | 6 | 1 | 60 | Payment reconciliation, invoice auto-generation, ledger sweeps |
| `maintenance` | 5 | 1 | 60 | Work order SLA evaluation and preventive maintenance tasks |
| `default` | 5 | 2 | 120 | General ad-hoc asynchronous computations |
| `reports` | 3 | 1 | 30 | Resource-intensive PDF/CSV report generation |

---

## 2. Job Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> Scheduled: scheduled_at > now
    [*] --> Queued: scheduled_at <= now
    [*] --> Pending: prerequisites unsatisfied

    Scheduled --> Queued: schedule time reached
    Pending --> Queued: all prerequisites Completed

    Queued --> Running: Worker claims job (lease acquired)
    Retry_Pending --> Running: Retry time reached & Worker claims

    Running --> Completed: Handler executes successfully
    Running --> Retry_Pending: Error caught & attempts < max_retries
    Running --> Dead_Letter: Error caught & attempts >= max_retries
    Running --> Retry_Pending: Worker lease expired (stuck job sweeper)

    Queued --> Cancelled: Administrative cancellation
    Scheduled --> Cancelled: Administrative cancellation
    Pending --> Cancelled: Administrative cancellation

    Dead_Letter --> Queued: Administrative Reprocess
    Dead_Letter --> Cancelled: Administrative Discard

    Completed --> [*]
    Cancelled --> [*]
```
