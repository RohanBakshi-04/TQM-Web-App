# Module 4.38: PWA & Offline Operations Architecture (Phase 53 of 60)

## Executive Summary
Module 4.38 elevates the Hostel Management System (HMS) from a traditional web application into an enterprise-grade Progressive Web Application (PWA). The architecture establishes robust, resilient offline operations, local structured storage, secure background synchronization, and server-authoritative conflict resolution across desktop and mobile form factors.

---

## High-Level Architectural Diagram

```
+-----------------------------------------------------------------------------------+
|                            CLIENT PWA APPLICATION                                 |
|                                                                                   |
|  +--------------------+     +-----------------------+     +--------------------+  |
|  |   UI Components    | <-> |   Offline Store       | <-> |  IndexedDB Engine  |  |
|  | (Badges/Install)   |     | (offline-store.js)    |     | (hms_offline_db)   |  |
|  +--------------------+     +-----------------------+     +--------------------+  |
|             ^                           ^                                         |
|             |                           | Sync Listener                           |
|             v                           v                                         |
|  +--------------------------------------------------+                             |
|  |     Service Worker (service-worker.js)          |                             |
|  | - Precache Shell (hms-pwa-static-v2)             |                             |
|  | - Runtime Cache API (hms-pwa-runtime-v2)         |                             |
|  | - Security Bypass (NEVER_CACHE_PATTERNS)         |                             |
|  +--------------------------------------------------+                             |
+-----------------------------------------------------------------------------------+
                                         |
                              HTTPS / Background Sync
                                         |
                                         v
+-----------------------------------------------------------------------------------+
|                            BACKEND API & ENGINE                                   |
|                                                                                   |
|  +-----------------------------------------------------------------------------+  |
|  | POST /api/v1/pwa/sync       GET /api/v1/pwa/conflicts   POST /conflicts/resolve |  |
|  +-----------------------------------------------------------------------------+  |
|                                        |                                          |
|                                        v                                          |
|  +-----------------------------------------------------------------------------+  |
|  | PWASyncService (Batch processor, idempotency, versioning, conflict audit)   |  |
|  +-----------------------------------------------------------------------------+  |
|                                        |                                          |
|                                        v                                          |
|  +-----------------------------------------------------------------------------+  |
|  | SQLite Enterprise Database (Migration 083)                                  |  |
|  | - offline_sync_batches        - offline_sync_operations                        |  |
|  | - offline_sync_conflicts      - offline_client_registrations                   |  |
|  +-----------------------------------------------------------------------------+  |
+-----------------------------------------------------------------------------------+
```

---

## Architectural Pillars

### 1. Offline-First Resilience
- Critical lookup entities (rooms, emergency contacts, protocols, user drafts) are precached and available instantly offline.
- Operational field tasks (attendance marking, maintenance checklists, incident notes) queue locally in IndexedDB and survive application termination, browser reloads, and network drops.

### 2. Multi-Store IndexedDB Architecture (`hms_offline_db`)
- `cached_references`: Read-only reference copies of directory information.
- `offline_queue`: FIFO operational mutation queue indexed by `client_timestamp` and `status`.
- `offline_drafts`: Client work-in-progress forms (outpass applications, complaints, incident reports).
- `sync_conflicts`: Cached unresolved conflicts requiring user intervention.

### 3. Server-Authoritative Conflict Engine
- Strict timestamp and row version comparison prevents stale offline updates from silently overwriting recent online changes.
- Four deterministic resolution modes: `ACCEPT_SERVER`, `FORCE_CLIENT`, `MERGE`, and `DISCARD` with required confirmation.

### 4. Zero Data Loss Invariants
- All offline operations utilize cryptographic idempotency keys (`uuid4`).
- Duplicate submissions return `IGNORED` rather than duplicating state.
- Transactional commits ensure batch atomicity across SQLite tables.
