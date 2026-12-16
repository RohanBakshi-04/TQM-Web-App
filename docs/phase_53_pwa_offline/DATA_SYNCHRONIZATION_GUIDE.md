# Data Synchronization & Network Recovery Guide

## Overview
The synchronization engine governs the transmission of queued offline operations to the central server when network connectivity is established or restored.

---

## 1. Synchronization Triggers

Synchronization is initiated via three complementary mechanisms:
1. **Automated Online Event Listener**:
   - `window.addEventListener('online', ...)` fires when network returns.
   - Triggers `HMSOfflineStore.syncQueue()`.
2. **Background Sync API**:
   - Service worker registers a background sync tag `'hms-sync-queue'`.
   - On supported browsers, the service worker wakes up even if the tab was closed to process pending entries.
3. **Manual User Sync Button**:
   - In the header navigation, the "Sync" badge button allows the user to trigger immediate synchronization on demand.

---

## 2. Synchronization Flow

```
[Client IndexedDB]          [Frontend UI]             [Backend Server]
      |                           |                          |
      |-- 1. Read PENDING ops --->|                          |
      |                           |-- 2. POST /api/v1/pwa/sync ->
      |                           |   (Batch ID, ops, token) |
      |                           |                          |-- 3. Validate Token & Perms
      |                           |                          |-- 4. Check Idempotency Key
      |                           |                          |-- 5. Detect Timestamp Conflicts
      |                           |                          |-- 6. Execute Mutations Atomically
      |                           |                          |-- 7. Audit in DB Tables
      |                           |<- 8. SyncBatchResponse --|
      |                           |   (APPLIED, CONFLICT,    |
      |                           |    IGNORED, REJECTED)    |
      |<- 9. Update DB Status ----|                          |
      |   (Mark SYNCED/CONFLICT)  |                          |
      |                           |-- 10. Update UI Badge --|
```

---

## 3. API Contract (`POST /api/v1/pwa/sync`)

### Request Payload
```json
{
  "batch_id": "batch_9876543210",
  "client_id": "pwa_client_desktop_chrome_v1",
  "operations": [
    {
      "operation_id": "op_01",
      "operation_type": "ATTENDANCE_RECORD",
      "entity_type": "attendance",
      "entity_id": "104",
      "payload": {
        "student_id": 104,
        "date": "2026-11-19",
        "status": "Present"
      },
      "idempotency_key": "idem_1794794351955_479",
      "client_timestamp": "2026-11-19 19:30:00"
    }
  ]
}
```

### Response Payload
```json
{
  "batch_id": "batch_9876543210",
  "total_received": 1,
  "applied_count": 1,
  "conflict_count": 0,
  "rejected_count": 0,
  "ignored_count": 0,
  "status": "COMPLETED",
  "results": [
    {
      "operation_id": "op_01",
      "status": "APPLIED",
      "result": { "attendance_id": 501, "status": "SAVED" }
    }
  ]
}
```
