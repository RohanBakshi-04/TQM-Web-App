# HMS Timezone & Recurring Schedule Architecture
**Document**: TIMEZONE_AND_RECURRING_SCHEDULE_GUIDE.md  
**Module**: Module 4.37 — Background Jobs & Scheduling Engine  

---

## 1. Storage & Presentation Standards

- **Internal Database Storage**: All timestamps (`scheduled_at`, `created_at`, `started_at`, `completed_at`, `lease_expires_at`) are maintained strictly in **UTC** formatted as ISO standard strings (`YYYY-MM-DD HH:MM:SS`).
- **Configured Institutional Timezone**: Schedules maintain an explicit `timezone` attribute (defaulting to the institution's primary operating zone, e.g., `Asia/Kolkata` / UTC+05:30).
- **Execution Time Mapping**: Daily schedules configured at `execution_time="03:30"` are interpreted in the schedule's specified timezone and converted into UTC for database matching.

---

## 2. Daylight Saving Time (DST) & Clock Transition Safety

When evaluating recurring schedules across DST clock changes:
- Transitions avoid duplicate execution by maintaining a unique execution window key (`correlation_id` incorporating schedule code and target date).
- Next execution timestamp calculations always advance forward relative to the previous run rather than wall-clock wall leaps.
