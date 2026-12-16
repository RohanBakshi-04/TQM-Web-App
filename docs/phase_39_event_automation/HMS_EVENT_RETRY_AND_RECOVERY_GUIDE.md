# Phase 39 — Event Retry, Recovery & Dead-Letter Guide

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Milestone:** Module 4.24 — Event-Driven Automation & Cross-Module Integration Engine  

---

## 1. Transient Failure & Retry Policies

When a consumer or outbox delivery encounters a temporary failure:
- **Max Retries**: Default is 5 attempts.
- **Backoff Protocol**: Exponential backoff ($15s, 60s, 300s, 900s, 3600s$).
- **State Tracking**: Tracked in `event_outbox` and `event_consumption_history`.

---

## 2. Dead-Letter Queue (`event_dead_letter_records`)

When all retries are exhausted without successful acknowledgment:
1. Event is transitioned from `event_outbox` to `event_dead_letter_records`.
2. Preserves:
   - Original event payload and metadata.
   - Exact failure exception and stack trace.
   - Affected consumer or rule ID.
3. System Administrator notification is generated via Prompt 36 Notification Engine.

---

## 3. Controlled Event Replay Protocol

Authorized administrators with `events.replay` permission can replay dead-lettered or stalled events via `POST /api/v1/events/replay`.

### Replay Safeguards
1. **Audit Logging**: Every replay writes an immutable record to `event_replay_records` specifying `replayed_by`, `replay_reason`, and timestamps.
2. **Idempotency Protection**: Ensures downstream operations that already succeeded during the initial run are not duplicated.
3. **Status Synchronization**: The original event status updates to `Processed` upon successful replay verification.
