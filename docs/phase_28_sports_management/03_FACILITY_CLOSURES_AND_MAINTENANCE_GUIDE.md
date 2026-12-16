# Module 4.13: Facility Closures & Maintenance Scheduling Guide
## Enterprise Edition v2.4.0 — Phase 28/60

---

### 1. Overview & Closure Types

Facility closures prevent student injury, avoid equipment damage, and maintain infrastructure quality by blocking bookings during unavailable periods.

| Closure Type | Primary Cause | Lead Time | Booking Impact |
|---|---|---|---|
| **Maintenance** | Preventive turf aerating, court resurfacing, lighting replacement | 48 hours | All overlapping slots blocked (HTTP 400) |
| **Emergency** | Water leakage, net tear, structural or glass hazard | Immediate | Immediate cancellation of active bookings |
| **Weather** | Heavy monsoon rains, waterlogging, severe lightning alert | 2–6 hours | Automatic rainout status update |
| **Official_Event** | Annual Sports Meet, Convocation, Inter-Collegiate Tournaments | 1–2 weeks | Dedicated tournament booking allocation |

---

### 2. Closure Lifecycle & Automated Booking Blocking

```mermaid
flowchart TD
    A[Closure Request / Safety Alert] --> B{Inspection or Maintenance Task?}
    B -->|Yes| C[Link maintenance_task_id]
    B -->|No| D[Direct Administrative Closure]
    C --> E[Insert into facility_closure_schedules]
    D --> E
    E --> F[Generate Unique CLOSURE-XXXXXX Code]
    F --> G[Evaluate Active Bookings in Range]
    G --> H[Update Booking Engine State]
    H --> I[Prospective Bookings Blocked with HTTP 400]
```

#### API Endpoint: `POST /api/v1/sports/closures`
Authorized Roles: `super_admin`, `hostel_admin`, `sports_coordinator`, `warden`, `maintenance_supervisor`

```json
{
  "facility_id": 2,
  "closure_type": "Maintenance",
  "title": "Flooring Resurfacing & Varnishing",
  "reason": "Annual preventive floor coat application as per TQM maintenance cycle.",
  "start_time": "2026-12-10T08:00:00",
  "end_time": "2026-12-10T14:00:00",
  "affected_areas": "Court 2 Complete Floor Area",
  "is_emergency": false,
  "prevent_booking": true
}
```

When a user attempts to book during this window, the service rejects the request with HTTP 400:
`Cannot book facility: closed for Flooring Resurfacing & Varnishing (Annual preventive floor coat application as per TQM maintenance cycle.).`
