# HMS Incident Escalation Policy & SLA Response Guidelines

## 1. SLA Standards by Severity Tier
The system defines default Service Level Agreement (SLA) response windows for incident categories:

| Severity Level | Response SLA | Target Triage Time | Investigation Target | Escalation Threshold |
|---|:---:|:---:|:---:|:---:|
| **Critical** | 1 Hour | 15 Minutes | 24 Hours | 2 Hours unacknowledged |
| **High** | 6 Hours | 1 Hour | 72 Hours | 6 Hours unacknowledged |
| **Moderate** | 24 Hours | 4 Hours | 7 Days | 24 Hours unacknowledged |
| **Low** | 48 Hours | 12 Hours | 14 Days | 48 Hours unacknowledged |
| **Informational** | 72 Hours | 24 Hours | As Needed | None |

---

## 2. Multi-Tier Escalation Levels
When an SLA is breached, or an incident presents acute immediate risks, authorized personnel can trigger formal escalation (`incident_escalations`):
- **Level 1 (Operational Supervisor)**: Security Shift Supervisor / Deputy Warden.
- **Level 2 (Executive Warden)**: Chief Warden / Head of Security.
- **Level 3 (Institutional Director)**: Campus Director / Provost / Vice Chancellor.

---

## 3. Escalation Logging & Non-Repudiation
Every escalation captures:
- `escalation_level` (1, 2, or 3)
- `escalated_from_user_id` and `escalated_to_user_id`
- `escalation_reason`
- `sla_breach_hours`
- Immediate status transition of incident to `Escalated`
- Automated addition of an immutable milestone into the incident timeline.
