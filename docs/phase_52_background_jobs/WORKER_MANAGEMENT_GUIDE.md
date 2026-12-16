# HMS Background Worker Management Guide
**Document**: WORKER_MANAGEMENT_GUIDE.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Worker Lifecycle & Registration

Worker nodes are autonomous execution threads or subprocesses that claim jobs from the queues:
1. **Registration**: Worker registers on startup via `POST /api/v1/jobs/workers/register` providing hostname, PID, and concurrency capacity.
2. **Heartbeats**: Worker renews its heartbeat via `POST /api/v1/jobs/workers/heartbeat` every 30 seconds.
3. **Lease Renewal**: While executing long tasks, worker extends its lease timestamp (`lease_expires_at`).
4. **Draining & Shutdown**: Graceful shutdown transitions status to `DRAINING`, allowing active tasks to complete before termination.

---

## 2. Stuck Job Recovery Sweeper

If a worker crashes, experiences host termination, or drops out without releasing its claimed jobs:
- The `stuck_job_sweeper` (scheduled every 120s) scans for jobs in `Running` status where `lease_expires_at < CURRENT_TIMESTAMP`.
- If `attempt_count < max_retries`, the job is reclaimed and placed into `Retry Pending` with `worker_id = NULL`.
- If attempts are exhausted, the job is moved to `Dead Letter` queue.
- This prevents orphaned tasks from remaining locked indefinitely.
