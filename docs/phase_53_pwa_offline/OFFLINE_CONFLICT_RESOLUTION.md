# Offline Conflict Resolution & Data Discrepancy Policy

## Overview
When offline changes conflict with online changes made in the interim, the HMS conflict resolution engine isolates the discrepancy into `offline_sync_conflicts` and requires explicit resolution.

---

## 1. Conflict Detection Logic

Conflicts occur when:
1. **Timestamp Drift**: A server entity was updated *after* the client captured its offline operation (`server.updated_at > client.client_timestamp`).
2. **State Divergence**: The entity's state on the server differs from the state expected by the client when the offline action was performed (e.g., student marked 'Absent' by warden while student marked 'Present' offline by floor supervisor).
3. **Draft Target Invalidation**: An offline work note references a task or ticket that was already cancelled or closed on the server.

---

## 2. Four Resolution Actions

Every conflict must be resolved using one of the following 4 deterministic actions:

| Action | Description | Resulting Status | Required Fields |
| :--- | :--- | :--- | :--- |
| `ACCEPT_SERVER` | Discards the offline change and retains current server state. | `RESOLVED_SERVER` | `confirmation=true`, optional notes. |
| `FORCE_CLIENT` | Overwrites server state with the client's offline payload. | `RESOLVED_CLIENT` | `confirmation=true`, mandatory audit notes. |
| `MERGE` | Combines non-overlapping fields from client and server into a new authoritative state. | `RESOLVED_MERGED` | `confirmation=true`, `merged_payload={...}`. |
| `DISCARD` | Marks the offline mutation as discarded/obsolete without affecting server state. | `DISCARDED` | `confirmation=true`. |

---

## 3. Resolution API (`POST /api/v1/pwa/conflicts/{id}/resolve`)

### Request
```json
{
  "resolution_action": "MERGE",
  "merged_payload": {
    "status": "Excused",
    "remarks": "Medical note submitted offline; confirmed by warden online."
  },
  "notes": "Merged attendance record after supervisor review",
  "confirmation": true
}
```

### Safety Rules
- Attempting resolution with `confirmation: false` or omitted will fail validation (`422 Unprocessable Entity`).
- Resolution requires permission `pwa.conflicts_manage`.
- All resolution actions log the resolving user ID and ISO timestamp in `offline_sync_conflicts`.
