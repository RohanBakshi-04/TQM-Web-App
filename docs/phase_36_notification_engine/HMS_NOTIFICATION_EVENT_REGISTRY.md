# Centralized Notification Engine: Event Registry Catalog

**Catalog Reference**: EVT-REG-M421  
**Module**: Centralized Notification Engine  

---

## 1. Canonical Event Definitions

The `notification_event_registry` serves as the centralized source of truth for all events triggered across the Hostel Management System modules:

| Event Code | Event Name | Source Module | Default Priority | Allowed Channels | Mandatory? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `FEE_INVOICE_GENERATED` | Fee Invoice Generated | Finance_Billing | High | `in_app,email,sms` | No |
| `FEE_PAYMENT_CONFIRMED` | Fee Payment Confirmed | Payment_Gateway | Normal | `in_app,email,sms` | No |
| `LEAVE_OUTPASS_APPROVED` | Leave Outpass Approved | Student_Movement | High | `in_app,sms,push` | No |
| `CURFEW_VIOLATION_FLAG` | Curfew Violation Flag | Gate_Security | Critical | `in_app,sms,email` | **Yes** |
| `ROOM_ALLOTMENT_CONFIRMED` | Room Allotment Confirmed | Admission_Allocation | Normal | `in_app,email` | No |
| `MAINTENANCE_WORK_ORDER_UPDATE` | Maintenance Status Update | Facilities | Normal | `in_app,push` | No |
| `EMERGENCY_EVACUATION_ALERT` | Emergency Evacuation Alert | Emergency_DR | Critical | `in_app,sms,push,email` | **Yes** |
| `DISCIPLINARY_SUMMONS` | Disciplinary Notice | Security_Investigation | High | `in_app,email` | **Yes** |
| `BULK_BROADCAST_ALERT` | Bulk Broadcast Announcement | Administration | Normal | `in_app,email,sms,push`| No |

---

## 2. Event Code Extensibility

Administrators and system services register custom events dynamically via `POST /api/v1/notifications/events` by submitting:
- `event_code`: Uppercase alphanumeric identifier with underscores (e.g., `LIBRARY_BOOK_OVERDUE`).
- `source_module`: Originating module identifier.
- `default_priority`: `Critical`, `High`, `Normal`, or `Low`.
- `allowed_channels`: Comma-separated list of enabled channels.
- `is_mandatory`: Boolean indicating if user quiet-hours and channel opt-outs must be bypassed.
