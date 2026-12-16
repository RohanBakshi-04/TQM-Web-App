# HMS Background Job API & Database Reference
**Document**: BACKGROUND_JOB_API_DATABASE_DOCUMENTATION.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. REST Endpoints Summary

| Method | Endpoint | Description | Required Permission |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/jobs/submit` | Ingest a new job into a priority queue | `jobs.trigger` |
| `GET` | `/api/v1/jobs/list` | List background jobs with pagination | `jobs.view` |
| `GET` | `/api/v1/jobs/types` | List registered executable job types | `jobs.view` |
| `GET` | `/api/v1/jobs/{job_id}` | Retrieve single job state & diagnostics | `jobs.view` |
| `POST` | `/api/v1/jobs/{job_id}/execute` | Trigger manual immediate execution | `jobs.trigger` |
| `POST` | `/api/v1/jobs/{job_id}/cancel` | Cancel pending or queued job | `jobs.cancel` |
| `POST` | `/api/v1/jobs/claim` | Atomic worker job claim | `jobs.admin` |
| `GET` | `/api/v1/jobs/schedules` | List recurring schedules | `jobs.view` |
| `POST` | `/api/v1/jobs/schedules` | Create a recurring schedule | `jobs.manage` |
| `PUT` | `/api/v1/jobs/schedules/{code}`| Update schedule definition | `jobs.manage` |
| `POST` | `/api/v1/jobs/schedules/evaluate` | Evaluate and spawn due schedules | `jobs.manage` |
| `GET` | `/api/v1/jobs/workers` | List active background worker nodes | `jobs.view` |
| `POST` | `/api/v1/jobs/workers/register` | Register a new worker node | `jobs.admin` |
| `POST` | `/api/v1/jobs/workers/heartbeat` | Renew worker heartbeat | `jobs.admin` |
| `POST` | `/api/v1/jobs/reclaim-stuck` | Run stuck job recovery sweeper | `jobs.admin` |
| `GET` | `/api/v1/jobs/dead-letters` | List dead-letter queue records | `jobs.dlq_manage` |
| `POST` | `/api/v1/jobs/dead-letters/{id}/resolve`| Reprocess or discard DLQ job | `jobs.dlq_manage` |
| `GET` | `/api/v1/jobs/dashboard` | Telemetry & queue metrics | `jobs.view` |

---

## 2. Database Schema (Migration 082)

The 8 new tables added in Migration 082:
1. `background_jobs`
2. `background_job_schedules`
3. `background_job_queues`
4. `background_workers`
5. `background_job_dependencies`
6. `background_job_logs`
7. `background_job_dead_letters`
8. `background_job_metrics_hourly`
