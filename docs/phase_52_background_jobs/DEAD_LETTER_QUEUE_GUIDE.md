# HMS Dead-Letter Queue (DLQ) & Remediation Guide
**Document**: DEAD_LETTER_QUEUE_GUIDE.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Dead-Letter Queue (DLQ) Concept

When a background job exceeds its maximum retry attempts, or when an unrecoverable exception is encountered, the job is not deleted. Instead:
1. The job's status in `background_jobs` transitions to `Dead Letter`.
2. A detailed incident record is created in `background_job_dead_letters` storing:
   - `failure_reason`: Human-readable summary of the error.
   - `stack_trace`: Complete Python exception traceback.
   - `resolution_status`: Set to `PENDING_REVIEW`.

---

## 2. Administrative Remediation Workflows

Authorized personnel (roles with permission `jobs.dlq_manage`) can inspect and resolve DLQ entries via `POST /api/v1/jobs/dead-letters/{id}/resolve`:

### 1. Reprocessing (`resolution_action="REPROCESS"`)
- Requires explicit `confirmation: true`.
- Resets the job's `status` to `Queued`, clears `error_details_json`, resets `attempt_count = 0`.
- Updates DLQ entry to `REPROCESSED` with admin audit notes and timestamp.

### 2. Discarding (`resolution_action="DISCARD"`)
- Requires explicit `confirmation: true`.
- Sets job `status` to `Cancelled`.
- Updates DLQ entry to `DISCARDED` with reason.
