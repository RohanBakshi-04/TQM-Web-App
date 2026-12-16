# Centralized Notification Engine: Queue & Exponential Retry Guide

**Guide Reference**: QUEUE-OPS-M421  
**Module**: Centralized Notification Engine  

---

## 1. Outbox Queue Pattern

All outbound external communications (email, SMS, push) are persisted into `notification_queue` inside the active transactional context before being sent. This guarantees that:
- Network latency or remote provider outages do not degrade FastAPI response times.
- System crashes or restarts do not cause lost notification records.

---

## 2. Exponential Backoff Retry Policy

When an outbound transmission fails (e.g., HTTP 503 from SMS gateway or SMTP timeout):
1. `attempt_count` is incremented.
2. If `attempt_count <= max_retries` (default: 5):
   $$\text{Backoff Delay (seconds)} = 2^{\text{attempt\_count}} \times 60$$
   - Attempt 1: 120 seconds (2 minutes)
   - Attempt 2: 240 seconds (4 minutes)
   - Attempt 3: 480 seconds (8 minutes)
   - Attempt 4: 960 seconds (16 minutes)
   - Attempt 5: 1920 seconds (32 minutes)
3. The queue record status is set to `Retry_Scheduled` with `scheduled_at` set to current time plus backoff delay.
4. If maximum attempts are exhausted, status transitions to `Dead_Letter`.
5. Administrators can re-arm dead letter entries via `POST /api/v1/notifications/queue/{id}/retry`.
