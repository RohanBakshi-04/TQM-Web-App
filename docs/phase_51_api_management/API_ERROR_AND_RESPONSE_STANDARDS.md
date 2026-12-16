# HMS API Error & Response Standards

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Standard:** RFC 7807 Problem Details & Consistent JSON Envelopes

---

### 1. Standard Success Response Envelope

All API endpoints follow a standardized, predictable envelope:

```json
{
  "success": true,
  "data": {
    "student_id": "26HMS001",
    "name": "Rohan Sharma",
    "room_number": "A-101",
    "allocation_status": "Active"
  },
  "meta": {
    "total": 250,
    "page": 1,
    "page_size": 25
  },
  "correlation_id": "REQ-20261119-91C08301",
  "timestamp": "2026-11-19T05:50:00Z"
}
```

#### Envelope Fields
- `success`: Boolean indicating operational status.
- `data`: Typed entity or collection payload.
- `meta`: Optional pagination, filtering, and query metadata.
- `correlation_id`: Unique request tracing identifier (`X-Correlation-ID`).
- `timestamp`: UTC ISO-8601 server generation timestamp.

---

### 2. Standard Error Response Structure

Error responses follow RFC 7807 principles, stripping internal stack traces while providing actionable machine-readable codes:

```json
{
  "success": false,
  "error": {
    "code": "RESOURCE_LOCKED",
    "message": "Bed 104 is currently locked by another active allocation transaction.",
    "field": "bed_id"
  },
  "request_id": "REQ-20261119-8F22A144",
  "timestamp": "2026-11-19T05:50:00Z"
}
```

---

### 3. Canonical Error Codes

| HTTP Status | Error Code | Description & Client Action |
| :--- | :--- | :--- |
| `400 Bad Request` | `VALIDATION_FAILED` | Input payload failed Pydantic schema validation. |
| `401 Unauthorized` | `AUTH_TOKEN_EXPIRED` | Bearer token has expired or is invalid. |
| `401 Unauthorized` | `API_KEY_INVALID` | M2M API key hash not found or revoked. |
| `403 Forbidden` | `SCOPE_INSUFFICIENT` | User or API key lacks required permission scope. |
| `404 Not Found` | `RESOURCE_NOT_FOUND` | Target entity does not exist. |
| `409 Conflict` | `IDEMPOTENCY_IN_FLIGHT` | Duplicate request is currently executing. |
| `423 Locked` | `ADVISORY_LOCK_BUSY` | Resource is locked by concurrent transaction; retry with backoff. |
| `429 Too Many Requests` | `RATE_LIMIT_EXCEEDED` | Request volume exceeded sliding window limit. |
| `503 Unavailable` | `CIRCUIT_BREAKER_OPEN`| External provider is down; circuit breaker is open. |
