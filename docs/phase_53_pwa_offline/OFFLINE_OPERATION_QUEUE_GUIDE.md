# Offline Operation Queue & Allowed Mutations Guide

## Overview
To maintain data integrity and prevent unauthorized offline state drift, the HMS PWA strictly whitelists operations permitted in offline mode. Unwhitelisted operations (such as fee processing, room allocations, or permission alterations) are prohibited while offline.

---

## 1. Whitelist of Allowed Offline Operations

| Operation Type | Purpose | Module | Validation / Safety Policy |
| :--- | :--- | :--- | :--- |
| `ATTENDANCE_RECORD` | Record student daily roll call status | Accommodation / Life | Requires `student_id`, `date`, `status` (`Present`, `Absent`, `Late`, `Excused`). |
| `MAINTENANCE_WORK_NOTE` | Append notes to existing assigned tasks | Maintenance & Facilities | Requires valid `task_id` and non-empty note string. |
| `MAINTENANCE_INSPECTION_CHECKLIST` | Record preventive maintenance checks | Maintenance & Facilities | Requires `item_id`, `is_checked` (0/1), and optional remarks. |
| `STUDENT_OUTPASS_DRAFT` | Save leave/movement requests | Student Movement | Stored as unapproved draft; transitions to pending review upon sync. |
| `COMPLAINT_DRAFT` | File facility or service issue | Complaints & Helpdesk | Captures category and description; submitted as open ticket upon sync. |
| `SECURITY_INCIDENT_DRAFT` | Log preliminary incident observation | Security & Emergency | Logs incident notes for supervisory review without immediate dispatch. |

---

## 2. Queue Mechanics (`offline-store.js`)

### Enqueuing an Operation
When a user performs an action while offline:
```javascript
await HMSOfflineStore.enqueueOperation({
  operation_type: 'ATTENDANCE_RECORD',
  entity_type: 'attendance',
  entity_id: studentId.toString(),
  payload: {
    student_id: studentId,
    date: '2026-11-19',
    status: 'Present',
    remarks: 'Marked offline during roll call'
  }
});
```

### Queue Record Structure
```json
{
  "id": "op_f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "operation_type": "ATTENDANCE_RECORD",
  "entity_type": "attendance",
  "entity_id": "104",
  "payload": { ... },
  "idempotency_key": "idem_1794794351955_479",
  "client_timestamp": "2026-11-19 19:30:00",
  "status": "PENDING",
  "retries": 0,
  "created_at": 1794794351955
}
```

---

## 3. Rejection of Unwhitelisted Operations

If a client attempts to enqueue or submit an operation outside this whitelist (e.g., `PAYMENT_TRANSACTION_MUTATION` or `ALLOCATION_CREATE`):
- Client displays an explicit modal: *"This action requires an active internet connection."*
- If forged or submitted via API, the backend server sync handler rejects the operation with status `REJECTED` and error `"Operation type <TYPE> is not permitted in offline sync"`.
