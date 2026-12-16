# Module 4.32: API Security & Defensive Middleware Guide

### 1. Architectural Middleware Pipeline

The HMS employs a multi-tiered middleware pipeline ensuring request hygiene, rate limiting, and defensive response headers:

```mermaid
flowchart TD
    Client([HTTP Client / Browser]) --> RLM[1. RateLimiterMiddleware]
    RLM -->|Quota Exceeded| ThrottleResp[HTTP 429 Too Many Requests]
    RLM -->|Within Quota| RSLM[2. RequestSizeLimiterMiddleware]
    
    RSLM -->|Payload > 2MB / 20MB| SizeResp[HTTP 413 Payload Too Large]
    RSLM -->|Payload OK| SHM[3. SecurityHeadersMiddleware]
    
    SHM --> CORS[4. CORSMiddleware]
    CORS --> Telemetry[5. Telemetry & Exception Sanitizer]
    Telemetry --> Router[6. FastAPI Endpoint Execution]

    Router --> PostSanitize[Exception Sanitizer Masks DB & Traceback]
    PostSanitize --> SHM_Out[Inject CSP, XFO, HSTS, XCTO]
    SHM_Out --> Client
```

---

### 2. Rate Limiting Specifications

The sliding-window in-memory rate limiter enforces distinct quotas based on endpoint criticality:

| Route Pattern | Maximum Quota | Window Duration | Protective Objective |
| :--- | :---: | :---: | :--- |
| `/api/v1/auth/login` | 10 requests | 60 seconds | Brute-force & credential stuffing defense. |
| `/api/v1/auth/mfa/verify` | 15 requests | 60 seconds | TOTP code guessing mitigation. |
| `/api/v1/auth/register` | 5 requests | 60 seconds | Automated account creation prevention. |
| `/api/v1/documents/upload` | 20 requests | 60 seconds | Storage abuse and DoS defense. |
| Default (all other APIs) | 120 requests | 60 seconds | General API availability and stability. |

When a client IP exceeds its allocation, the system returns `HTTP 429 Too Many Requests` accompanied by a standard `Retry-After: <seconds>` response header.

---

### 3. Payload Size Boundaries

1. **Standard JSON APIs**:
   - Limit: **2 MB** (2,097,152 bytes).
   - Enforced by examining the `Content-Length` header before buffering payload bytes in memory.
2. **Multipart Form Uploads**:
   - Limit: **20 MB** (20,971,520 bytes).
   - Allows legitimate documents, certificates, and student photos while discarding oversized payloads.

---

### 4. HTTP Defensive Security Headers

Every outgoing response is automatically fortified with the following headers:

- `X-Content-Type-Options: nosniff`: Prevents browsers from interpreting non-script MIME types as executable JavaScript.
- `X-Frame-Options: SAMEORIGIN`: Disallows framing by third-party origins, preventing clickjacking attacks.
- `X-XSS-Protection: 1; mode=block`: Activates browser legacy XSS reflection blocking.
- `Referrer-Policy: strict-origin-when-cross-origin`: Restricts referrer URL leakage on cross-origin requests.
- `Permissions-Policy: camera=(), microphone=(), geolocation=()`: Disables unwanted hardware sensors in browser contexts.
- `Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; ...`: Restricts script execution to authorized local and CDN domains.
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`: Injected automatically when running in production environments.
