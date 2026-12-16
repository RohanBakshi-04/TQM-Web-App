# HMS SLA Policy Configuration Specification

## 1. SLA Policy Architecture
Service-Level Agreements (SLAs) guarantee operational responsiveness, service quality, and regulatory compliance. The SLA engine evaluates four discrete operational milestones for every registered task:

1. **Response Target (`response_target_minutes`)**: Maximum duration from creation to formal acknowledgment or acceptance.
2. **Start Target (`start_target_minutes`)**: Maximum duration from acceptance to active execution (`In_Progress`).
3. **Resolution Target (`resolution_target_minutes`)**: Total allowed duration from creation to completion (`Completed`).
4. **Verification Target (`verification_target_minutes`)**: Maximum duration for supervisory sign-off (`Verified`).

---

## 2. Seeded Enterprise SLA Policies
Seeded in `sla_policies`:

| Policy Code | Name | Target Category | Priority | Response | Resolution | Calendar Mode |
|:---|:---|:---|:---:|:---:|:---:|:---|
| `SLA-MAINT-CRITICAL` | Emergency Gas/Water Breach | Maintenance | Critical | 15 mins | 4 hours | Calendar_Hours (24/7) |
| `SLA-MAINT-NORMAL` | Routine Maintenance | Maintenance | Medium | 2 hours | 48 hours | Business_Hours (09:00–18:00) |
| `SLA-HK-DAILY` | Daily Sanitation & Cleaning | Housekeeping | Medium | 1 hour | 8 hours | Business_Hours (08:00–17:00) |
| `SLA-SEC-INCIDENT` | Security Incident Triage | Security | High | 10 mins | 3 hours | Calendar_Hours (24/7) |
| `SLA-GEN-DEFAULT` | General Operational Task | Administration | Medium | 2 hours | 48 hours | Business_Hours (09:00–18:00) |
| `SLA-EMERGENCY-DISPATCH` | Immediate Disaster Dispatch | Emergency | Critical | 5 mins | 1 hour | Calendar_Hours (24/7) |

---

## 3. Dynamic Policy Resolution
When a task is created:
1. If `sla_policy_code` is explicitly provided, the system assigns that policy.
2. Otherwise, the engine queries `sla_policies` matching `task_category_id` and `priority`.
3. If no category-specific policy exists, the global fallback `SLA-GEN-DEFAULT` is applied.
