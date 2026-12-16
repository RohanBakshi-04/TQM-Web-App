# HMS API Versioning & Deprecation Policy

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Predictable Backward Compatibility & Consumer Safety

---

### 1. API Versioning Strategy

HMS adheres to a URL-path versioning paradigm:
```http
https://hms.campus.edu/api/{version}/{domain}/{resource}
```
- Current Production Version: `/api/v1`
- Next Major Generation: `/api/v2` (Planned for multi-campus federation)

#### 1.1 Non-Breaking vs Breaking Changes
To protect existing frontend SPA, mobile clients, and third-party integrations, breaking changes trigger major version increments:

| Change Type | Classification | Policy & Treatment |
| :--- | :--- | :--- |
| Adding optional request fields | Non-Breaking | Applied directly to `/api/v1` |
| Adding new response payload fields | Non-Breaking | Applied directly to `/api/v1` |
| Adding new endpoints or query filters | Non-Breaking | Applied directly to `/api/v1` |
| Removing or renaming fields | **Breaking** | Prohibited in v1; staged for v2 with 6-month deprecation |
| Changing field datatypes or enums | **Breaking** | Prohibited in v1; staged for v2 with 6-month deprecation |
| Modifying URL resource structure | **Breaking** | Maintained with alias routes or staged for v2 |

---

### 2. Formal Deprecation Lifecycle

When an API endpoint or payload is superseded, HMS enforces an RFC 8594 compliant deprecation lifecycle:

```mermaid
stateDiagram-v2
    [*] --> Active: API Release (v1)
    Active --> Deprecated: Superseding Endpoint Introduced
    note right of Deprecated
        HTTP Headers Injected:
        - Deprecation: true
        - Sunset: Wed, 01 Jul 2026 00:00:00 GMT
        - Link: <url>; rel="successor-version"
    end note
    Deprecated --> Sunset: 6-Month Deprecation Window Closes
    Sunset --> Decommissioned: Route Returns HTTP 410 Gone
    Decommissioned --> [*]
```

#### 2.1 Standard Deprecation HTTP Headers
When a client requests a deprecated route, the response automatically includes:
```http
HTTP/1.1 200 OK
Deprecation: true
Sunset: Wed, 01 Jul 2026 00:00:00 GMT
Link: </api/v2/students/search>; rel="successor-version"
Warning: 299 - "This endpoint is deprecated and will be decommissioned on 2026-07-01. Please migrate to /api/v2/students/search."
```

---

### 3. Version Catalog API

Clients can programmatically query the active version lifecycle via:
```http
GET /api/v1/api-management/versions
```
**Response:**
```json
{
  "current_version": "v1",
  "available_versions": [
    {
      "version": "v1",
      "status": "ACTIVE",
      "release_date": "2026-01-15",
      "documentation_url": "/docs"
    },
    {
      "version": "v2",
      "status": "PLANNED",
      "release_date": "2027-01-01",
      "documentation_url": "/api/v2/docs"
    }
  ],
  "deprecation_policy_summary": "HMS enforces a minimum 6-month deprecation notice policy prior to endpoint retirement."
}
```
