# HMS API Telemetry & Analytics Guide

## Enterprise Edition — Module 4.36 (Phase 51 of 60)
**Course Alignment:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q05 - Response Time Reduction & Continuous Monitoring

---

### 1. Real-Time Telemetry Metrics

The API Management Dashboard aggregates real-time metrics accessible at:
```http
GET /api/v1/api-management/dashboard
```

```mermaid
graph TD
    M1[Total M2M Requests] --> AGG[API Telemetry Aggregator]
    M2[Avg Latency: 0.85ms] --> AGG
    M3[Integration Health: 14 Adapters] --> AGG
    M4[Webhook Delivery Rate: 100%] --> AGG
    AGG --> DASH[Authorized Admin Dashboard]
```

#### Diagnostic Signals Tracked
1. **Request Volume by Domain**: Categorizes API usage across Resident Movement, Facilities, Admissions, Finance, and Security.
2. **Response Code Distribution**: Real-time ratio of 2xx Success vs 4xx Client Errors vs 5xx Server Errors.
3. **P50 / P95 Latency Percentiles**: Continuous validation against the TQM Q05 10ms SLA.
4. **Rate Limit Throttling**: Tracks client IP addresses and API keys exceeding sliding window thresholds.
5. **Integration Health Matrix**: Monitors healthy vs degraded vs open circuit breaker states.
6. **Webhook Delivery Reliability**: Calculates outbound dispatch success rate and logs delivery retry counts.
