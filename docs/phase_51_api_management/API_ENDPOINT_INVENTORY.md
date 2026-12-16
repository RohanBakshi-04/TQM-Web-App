# HMS API Endpoint Inventory & Functional Domain Catalog

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Response Time Reduction & Standardized Integration Protocols

---

### 1. Endpoint Inventory Overview

As of Phase 51, the HMS FastAPI backend exposes **1,459 OpenAPI paths** and **1,890 operations** distributed across 89 modular routers. All primary transactional APIs reside under the `/api/v1` version prefix.

#### 1.1 HTTP Method Breakdown
| HTTP Method | Operation Count | Purpose & Usage |
| :--- | :--- | :--- |
| **GET** | 878 | Idempotent queries, lists, telemetry, dashboards, and detailed entity retrieval. |
| **POST** | 817 | Entity mutations, workflows, checkout clearings, integrations, and reports. |
| **PUT** | 154 | Complete entity state replacements and idempotent updates. |
| **DELETE** | 23 | Controlled archival, record deactivations, and resource removals. |
| **PATCH** | 18 | Targeted partial updates (e.g. status changes, priority toggles). |
| **Total** | **1,890** | **Complete Institutional API Suite** |

---

### 2. Domain Categorization (Top Functional Groups)

```mermaid
pie title "HMS API Operations by Functional Area"
    "Resident Movement & Security" : 230
    "HR, Workforce & Payroll" : 180
    "Finance, Fees & Billing" : 165
    "Healthcare & Sports" : 115
    "Facilities, Rooms & Maintenance" : 190
    "TQM, Audit & Governance" : 145
    "API Management & System Admin" : 865
```

#### 2.1 Core Operational Domains
1. **Admissions & Student Lifecycle:** Candidate registration, merit lists, biometric enrollment, and room check-in.
2. **Accommodation & Inventory:** Room allocation, bed vacancy search, furniture inspection, and stock deduction.
3. **Finance & Payment Gateways:** Fee invoices, online payment orders, UPI intent generation, and GL synchronization.
4. **Resident Movement & Gate Pass:** Digital outpasses, night curfew verification, visitor logging, and ANPR vehicle tracking.
5. **Human Resources & Workforce:** Staff attendance, shift rosters, payroll generation, and leave approvals.
6. **Healthcare & Emergency Services:** Clinic visits, prescription dispensing, emergency incident triggers, and notifications.
7. **TQM, Compliance & Audits:** Quality audits, CAPA tracking, regulatory compliance, and immutable audit logs.
8. **API Management & Integration:** M2M API key credentials, external integration adapters, webhooks, and telemetry.

---

### 3. API Management Endpoints (Module 4.36)

| Route Path | Method | Minimum Scope / Role | Description |
| :--- | :--- | :--- | :--- |
| `/api/v1/api-management/versions` | `GET` | Public / `api.view` | Retrieves official API version catalog and deprecation policies. |
| `/api/v1/api-management/dashboard` | `GET` | `api.analytics_view` | Live M2M throughput, integration adapter states, and webhook stats. |
| `/api/v1/api-management/keys` | `POST` | `api.keys_manage` | Generates a new M2M API key; returns plaintext secret once. |
| `/api/v1/api-management/keys` | `GET` | `api.view` | Lists active and revoked keys with masked prefixes. |
| `/api/v1/api-management/keys/{id}/revoke`| `POST`| `api.keys_manage` | Deactivates an API key with an administrative reason. |
| `/api/v1/api-management/keys/{id}/rotate`| `POST`| `api.keys_manage` | Rotates a key, revoking old and issuing a replacement. |
| `/api/v1/api-management/integrations` | `GET` | `api.view` | Lists external integration adapters across all 5 categories. |
| `/api/v1/api-management/integrations/{c}`| `GET` | `api.view` | Details of a specific integration adapter. |
| `/api/v1/api-management/integrations/{c}/sync`| `POST`| `api.integrations_manage`| Executes an on-demand operation or connectivity test. |
| `/api/v1/api-management/webhooks/endpoints` | `GET` | `api.view` | Lists registered outbound webhook endpoints. |
| `/api/v1/api-management/webhooks/endpoints` | `POST` | `api.webhooks_manage` | Registers a new outbound webhook subscription. |
| `/api/v1/api-management/webhooks/test-dispatch`| `POST`| `api.webhooks_manage` | Simulates an event dispatch to registered webhooks. |
| `/api/v1/api-management/webhooks/inbound/{p}`| `POST`| `api.inbound_receive` | Receives signed external webhook payloads. |
