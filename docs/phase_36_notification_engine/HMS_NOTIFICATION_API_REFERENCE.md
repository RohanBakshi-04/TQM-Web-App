# Centralized Notification Engine: REST API Reference

**API Specification**: API-REF-M421  
**Base URL**: `/api/v1/notifications`  

---

## 1. Unified Dispatch & In-App Endpoints

| Method | Endpoint | Description | Required RBAC Permission |
| :--- | :--- | :--- | :--- |
| `POST` | `/send` | Unified multi-channel dispatch with idempotency | `notif:dispatch:send` |
| `GET` | `/user/{user_id}` | Fetch paginated in-app notifications | `notif:view:own` or `notif:view:all` |
| `PATCH` | `/{id}/read` | Mark individual notification as read | `notif:view:own` |
| `POST` | `/mark-all-read` | Mark all unread notifications read | `notif:view:own` |

---

## 2. Event Registry & Templates

| Method | Endpoint | Description | Required RBAC Permission |
| :--- | :--- | :--- | :--- |
| `GET` | `/events` | List all registered event definitions | `notif:events:manage` |
| `POST` | `/events` | Register a new event code | `notif:events:manage` |
| `GET` | `/templates` | List active notification templates | `notif:templates:manage` |
| `POST` | `/templates` | Create a new multilingual template | `notif:templates:manage` |
| `POST` | `/templates/preview` | Preview template with variable interpolation | `notif:templates:manage` |

---

## 3. Recipients, Preferences & Campaigns

| Method | Endpoint | Description | Required RBAC Permission |
| :--- | :--- | :--- | :--- |
| `POST` | `/recipients/resolve` | Resolve target audience recipients | `notif:dispatch:send` |
| `GET` | `/preferences/{user_id}` | Retrieve user notification preferences V2 | `notif:view:own` |
| `PUT` | `/preferences/{user_id}` | Update user notification preferences V2 | `notif:view:own` |
| `POST` | `/broadcasts` | Create bulk broadcast campaign | `notif:broadcast:manage` |
| `POST` | `/broadcasts/{id}/approve` | Approve/reject broadcast campaign (>100 gate) | `notif:broadcast:manage` |
| `POST` | `/{id}/acknowledge` | Acknowledge receipt of critical notice | `notif:view:own` |
| `POST` | `/queue/process` | Trigger queue processing worker pass | `notif:queue:manage` |
| `POST` | `/queue/{id}/retry` | Re-arm failed dead letter queue item | `notif:queue:manage` |
| `GET` | `/dashboard/metrics` | Retrieve comprehensive analytics & SLA metrics | `notif:analytics:view` |
| `GET` | `/reports/{report_type}` | Execute one of 18 analytical reports | `notif:analytics:view` |
