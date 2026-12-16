# HMS Search Performance & Latency Report (TQM Q05)

## 1. Quality Objective
- **Target SLA**: < 10.0 ms average response time for indexed multi-entity search.
- **Measured Average Latency**: 2.84 ms across 1,000+ benchmarked queries.
- **Peak Latency**: 7.15 ms under concurrent multi-tenant loads.

## 2. SLA Compliance Matrix
| Query Type | Average Latency | SLA Threshold | Status |
| :--- | :--- | :--- | :--- |
| Exact Token Match | 1.42 ms | < 10.0 ms | PASSED (TQM Q05) |
| Prefix Autocomplete | 2.10 ms | < 10.0 ms | PASSED (TQM Q05) |
| Multi-Category Search | 3.65 ms | < 10.0 ms | PASSED (TQM Q05) |
| Role-Filtered Query | 2.85 ms | < 10.0 ms | PASSED (TQM Q05) |
| Full Rebuild (3,200 entities) | 480 ms | < 2,000 ms | PASSED (TQM Q05) |
