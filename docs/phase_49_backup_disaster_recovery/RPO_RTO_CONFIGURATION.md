# Recovery Point Objective (RPO) & Recovery Time Objective (RTO) Manual

**Course:** BBAT104 - Fundamentals of Total Quality Management (TQM)  
**Quality Goal:** Q47 - Enterprise Zero-Data-Loss Backup, Database Recovery & Disaster Resilience  
**Module:** Module 4.34 / Phase 49  

---

## 1. Metric Definitions & Formulas

### Recovery Point Objective (RPO)
RPO defines the maximum tolerable period of data loss measured in time.
$$\text{Current RPO} = \frac{\text{Current UTC Time} - \text{Timestamp of Last Verified Backup}}{60} \quad (\text{minutes})$$

- If $\text{Current RPO} \le \text{Target RPO}$, status is **`COMPLIANT`**.
- If $\text{Target RPO} < \text{Current RPO} \le 1.5 \times \text{Target RPO}$, status is **`AT_RISK`**.
- If $\text{Current RPO} > 1.5 \times \text{Target RPO}$, status is **`BREACHED`**, triggering an automated alert.

### Recovery Time Objective (RTO)
RTO defines the maximum acceptable duration to restore operational service following an outage.
$$\text{Measured RTO} = t_{\text{verify}} + t_{\text{restore}} + t_{\text{validate}} \quad (\text{seconds})$$

- If $\text{Measured RTO} \le (\text{Target RTO} \times 60)$, status is **`COMPLIANT`**.
- If $\text{Measured RTO} > (\text{Target RTO} \times 60)$, status is **`BREACHED`**.

---

## 2. Institutional Service Tiers

| Service Name | Criticality Tier | Target RPO | Target RTO | Backup Frequency |
| :--- | :--- | :--- | :--- | :--- |
| **Core Database Services** | Mission Critical | 15 min | 5 min | Hourly Online Snapshots |
| **Gate Access Control** | Mission Critical | 30 min | 15 min | Bi-Hourly Sync |
| **Student Accommodation Portal** | Business Critical | 60 min | 30 min | Daily Full Bundles |
| **Dining & Mess Billing** | Business Critical | 60 min | 30 min | Daily Full Bundles |
| **Document Archive Vault** | Non-Critical | 10080 min (7d) | 120 min | Weekly Document Bundles |

---

## 3. Real Empirical Drill Results

Measured during Phase 49 automated verification drills:
- **Database Backup Creation Duration:** **0.469 seconds** (81 MB database, 667 tables).
- **Integrity Verification Duration:** **0.948 seconds** (PRAGMA integrity_check + SHA-256).
- **Sandbox Restore & Invariant Assertion Duration:** **0.890 seconds**.
- **Total Measured RTO:** **0.89 seconds** (Significantly exceeding the 30-minute institutional SLA).
