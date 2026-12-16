# Background Job & Asynchronous Worker Monitoring Guide

## Overview
This guide defines the observability architecture for background jobs, queues, worker heartbeats, and dead-letter queues (DLQ), integrating with Module 4.37 (Phase 52).

---

## 1. Monitored Job Subsystems

1. **Queue Depth by Priority**:
   - `system`, `notifications`, `backups`, `finance`, `maintenance`, `reports`, `default`.
   - Tracks counts of jobs in `PENDING`, `CLAIMED`, `PROCESSING`, `COMPLETED`, `FAILED`, and `CANCELLED` states.
2. **Worker Fleet Telemetry**:
   - Registered worker nodes, worker hostnames, process IDs, and heartbeat freshness.
   - Detects offline or hung workers whose heartbeat has lapsed beyond threshold (e.g., > 60 seconds).
3. **Dead-Letter Queue (DLQ)**:
   - Tracks persistently failing jobs exhausted after max retry attempts.
   - Requires administrative confirmation for re-execution or discarding.
4. **DAG Dependency Progression**:
   - Evaluates whether downstream pipeline jobs are waiting on prerequisite job completions.

---

## 2. API Endpoints

- `GET /api/v1/jobs/dashboard`: Detailed queue and worker dashboard metrics (from Module 4.37).
- `GET /api/v1/observability/health/dependencies`: Includes queue backlog and DLQ status in the unified dependency report.
- `GET /api/v1/jobs/dead-letters`: Lists unprocessed dead-letter entries.

---

## 3. Operational Alerts for Background Jobs

The observability engine evaluates two primary job alert rules:
1. `RULE_JOB_DEAD_LETTER`: Triggers with `ERROR` severity if `dead_letter_count > 0`.
2. `RULE_NO_ACTIVE_WORKERS`: Triggers with `CRITICAL` severity if `active_worker_count < 1`.
