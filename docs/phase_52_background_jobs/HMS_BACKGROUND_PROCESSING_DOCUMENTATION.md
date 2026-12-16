# HMS Background Processing Documentation (Module 4.37)
**System Version**: Enterprise Edition 4.37 (Phase 52 of 60)  
**Standard**: Total Quality Management (TQM) Quality Goal Q02 - Zero Downtime & High Availability  
**Scope**: Centralized Background Jobs, Queues, Workers, Schedulers, and Reliable Processing Engine  

---

## 1. System Overview

Module 4.37 introduces a centralized background job and scheduling platform for the Hostel Management System (HMS). It unifies previously disparate background tasks (visitor curfew sweeps, notification dispatch, scheduled report generation, database backup verification, maintenance SLA evaluations, and full-text search indexing) into a coordinated engine.

### Key Capabilities
- **Priority Queue Routing**: 7 purpose-built queues (`system`, `notifications`, `backups`, `finance`, `maintenance`, `reports`, `default`) with fine-grained concurrency thresholds.
- **Atomic Job Claiming**: Leverages SQLite WAL mode and atomic `IMMEDIATE` transaction claiming with lease timeouts to prevent double execution across multi-worker environments.
- **Configurable Recurrence Engine**: Timezone-aware cron and interval schedulers supporting `ONE_TIME`, `INTERVAL`, `DAILY`, `WEEKLY`, `MONTHLY`, `QUARTERLY`, and `ANNUAL` execution patterns.
- **Resilient Execution & DLQ**: Configurable exponential backoff retries and an administrative Dead-Letter Queue (DLQ) for permanently failed tasks.
- **Registry Pattern Security**: Strict whitelist of registered job handlers eliminating arbitrary code execution risks.
- **DAG Job Dependencies**: Parent-child job prerequisites that guarantee ordered pipeline execution.
