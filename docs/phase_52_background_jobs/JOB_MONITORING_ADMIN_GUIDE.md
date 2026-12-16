# HMS Background Job Monitoring & Admin Guide
**Document**: JOB_MONITORING_ADMIN_GUIDE.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Monitoring Dashboard Endpoint (`GET /api/v1/jobs/dashboard`)

The monitoring endpoint aggregates comprehensive telemetry across all processing queues:

```json
{
  "total_jobs": 142,
  "pending_jobs": 2,
  "scheduled_jobs": 7,
  "queued_jobs": 4,
  "running_jobs": 1,
  "completed_jobs": 124,
  "failed_jobs": 0,
  "retry_pending_jobs": 1,
  "cancelled_jobs": 3,
  "dead_letter_jobs": 1,
  "active_workers": 2,
  "average_duration_ms": 142.5,
  "queues": [
    {
      "queue_name": "system",
      "display_name": "System & Health Queue",
      "priority_weight": 10,
      "max_concurrency": 2,
      "is_paused": false,
      "pending_count": 0,
      "running_count": 0,
      "completed_count": 32
    }
  ],
  "recent_failures": []
}
```

---

## 2. Queue Control & Administration

Administrators can pause/resume queues or tune concurrency without restarting the FastAPI server:
- `is_paused`: Halts claiming from that queue during scheduled maintenance.
- `max_concurrency`: Dynamic throttle to reduce database load during peak academic periods.
