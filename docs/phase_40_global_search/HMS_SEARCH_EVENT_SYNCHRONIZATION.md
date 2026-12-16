# HMS Event-Driven Search Synchronization

## 1. Architecture
The search engine synchronizes changes via `search_sync_queue` integrated with Prompt 39's Event Integration Engine.

## 2. Event Handlers
- `STUDENT.CREATED` / `STUDENT.UPDATED` -> Updates FTS5 student record.
- `MAINTENANCE.COMPLAINT_LOGGED` -> Inserts complaint into `search_index_fts`.
- `TASK.CREATED` / `TASK.STATUS_UPDATED` -> Re-indexes task status and priority.
- `SECURITY.INCIDENT_REPORTED` -> Indexes incident severity and location.
