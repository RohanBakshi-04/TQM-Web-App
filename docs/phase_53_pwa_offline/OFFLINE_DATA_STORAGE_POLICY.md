# Offline Data Storage Policy & IndexedDB Architecture

## Overview
Offline data in the HMS PWA is governed by strict isolation, encryption, and lifecycle controls using client-side IndexedDB.

---

## 1. Database Schema (`hms_offline_db` v1)

The database consists of 4 specialized object stores:

```
+---------------------------------------------------------------------------------+
|                        hms_offline_db (IndexedDB Version 1)                     |
+----------------------+--------------------+-----------------+-------------------+
|  cached_references   |   offline_queue    | offline_drafts  |  sync_conflicts   |
|  (key: key)          |   (key: id)        | (key: draft_id) |  (key: conflict_id|
|                      |   Index: status    | Index: type     |  Index: status    |
|                      |   Index: timestamp |                 |                   |
+----------------------+--------------------+-----------------+-------------------+
```

### Store Descriptions
1. `cached_references`:
   - Holds read-only operational datasets (room listings, emergency contacts, hostel regulations).
   - Keyed by reference topic name (e.g., `"rooms"`, `"contacts"`).
   - Updated periodically upon successful network connection.

2. `offline_queue`:
   - Stores queued mutations pending dispatch to `/api/v1/pwa/sync`.
   - Records carry `operation_id`, `operation_type`, `payload`, `idempotency_key`, `client_timestamp`, and `status` (`PENDING`, `SYNCING`, `SYNCED`, `CONFLICT`).

3. `offline_drafts`:
   - Autosaved form drafts enabling users to pause and resume work offline.
   - Keyed by `draft_id` with `entity_type` (e.g., `outpass_draft`, `complaint_draft`).

4. `sync_conflicts`:
   - Local mirror of conflicts returned by the server sync engine.
   - Provides offline visibility of items requiring administrator or user resolution.

---

## 2. Storage Quota & Lifecycle Management

- **Storage Budget**: Reference payloads are compacted JSON objects (< 500 KB total), well within standard browser storage quotas (> 50 MB).
- **Session Termination / Logout**:
  - Upon user logout or token invalidation, `HMSOfflineStore.clearAll()` is executed.
  - This purges all drafts, queued operations, and cached references to prevent multi-user device leakage.
- **Data Persistence**:
  - The store requests persistent storage permissions via `navigator.storage.persist()` on supported browsers to prevent premature browser eviction during low-disk states.
