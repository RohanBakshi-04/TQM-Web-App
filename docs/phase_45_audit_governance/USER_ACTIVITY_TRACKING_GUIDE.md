# Hostel Management System (HMS) Enterprise Edition
## User Activity Tracking & Institutional Accountability Guide
### Document Reference: `USER_ACTIVITY_TRACKING_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 45 of 60

---

## 1. Governance Principles & Privacy Boundaries

User activity tracking in HMS Enterprise is designed strictly for **institutional security, forensic investigation, and regulatory audit compliance**, rather than intrusive staff surveillance.

### Key Governance Policies
1. **Legitimate Institutional Purpose**: Activity tracking records only high-value administrative, financial, disciplinary, and data mutation actions.
2. **Access Restrictions**: Access to user activity logs is strictly limited to authorized Compliance Officers, Super Administrators, and Institutional Auditors.
3. **Audit of Auditors**: Any search or export of user activity itself generates a corresponding audit event (`event_type: "AUDIT_LOGS_ACCESSED"`).
4. **No Password / Secret Logging**: User passwords, session tokens, TOTP secrets, and encryption keys are strictly omitted from all activity records.

---

## 2. Tracked Activity Categories

### 1. Authentication & Session Security
- `LOGIN_SUCCESS`: Timestamp, username, IP address, user agent, correlation ID.
- `LOGIN_FAILED`: Failed attempt counter, attempted username, source IP, reason code.
- `LOGOUT`: Clean session termination timestamp.
- `PASSWORD_CHANGED`: Self-service or administrative password resets.
- `SESSION_REVOKED`: Forced session termination by administrator.

### 2. Privileged Access & Administration
- `ROLE_ASSIGNED`: Role grant event, assigned user, authorizer, effective timestamp.
- `PERMISSION_CHANGED`: Role permission modifications.
- `POLICY_MODIFIED`: Security or governance policy adjustments.

### 3. Data Modification & Approvals
- `ROOM_ALLOCATED` / `ROOM_TRANSFERRED`: Physical resident movement.
- `INVOICE_GENERATED` / `PAYMENT_CAPTURED`: Financial operations.
- `DISCIPLINARY_RECORD_CREATED`: Resident conduct entries.
- `MAINTENANCE_APPROVED`: Facilities expenditure approvals.

### 4. Bulk Export & Data Retrieval
- `DATA_EXPORTED`: User ID, export format (CSV, HTML, JSON), data source, row counts, filter parameters.

---

## 3. Retrieving User Activity Timelines

Authorized administrators can retrieve user-centric activity profiles via:
`GET /api/v1/audit/user-activity/{user_id}?days=30&limit=50`

```json
[
  {
    "id": 104,
    "event_reference": "AUD-202611-C1A2B3C4",
    "event_category": "FINANCE",
    "event_type": "PAYMENT_CAPTURED",
    "module": "finance",
    "action": "CREATE",
    "affected_entity_type": "payments",
    "affected_entity_id": "105",
    "outcome": "SUCCESS",
    "ip_address": "192.168.1.10",
    "created_at": "2026-11-18 19:45:10"
  }
]
```
