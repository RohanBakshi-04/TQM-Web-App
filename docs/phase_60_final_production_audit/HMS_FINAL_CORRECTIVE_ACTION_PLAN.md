# Hostel Management System (HMS) — Final Corrective Action & Operations Plan
**Document ID:** `HMS-AUD-60-CAP-012`  
**Classification:** Confidential — Enterprise Production Sign-Off  
**Auditor:** DevOps Lead & Principal Site Reliability Engineer  
**Audit Date:** November 19, 2026  
**Status:** **OPERATIONAL PLAN APPROVED**

---

## 1. Executive Summary

This Corrective Action and Operations Plan outlines the operational governance, Day-2 setup tasks, continuous monitoring architecture, and incident escalation pathways for the enterprise Hostel Management System (HMS). With zero blocking technical defects present in the application, this document details the transition from development completion to sustained, high-reliability campus operations.

---

## 2. Day-0 / Day-1 Host Provisioning & Setup Tasks

| Action Item | Responsible Party | Verification Gate | Target Completion |
| :--- | :--- | :--- | :---: |
| **CA-01: Production Secret Key Generation** | Security Architect | Inspect `.env.production` for 64-char hex key | Day 0 (Pre-Launch) |
| **CA-02: Reverse Proxy & TLS Configuration** | DevOps Engineer | `curl -I https://hostel.institution.edu` returns 200 + HSTS | Day 0 (Pre-Launch) |
| **CA-03: SMTP Relay Credentials Injection** | Campus IT Admin | Send test notification to admin inbox | Day 0 (Pre-Launch) |
| **CA-04: Systemd Service Autostart** | Systems Admin | `systemctl is-enabled hms-backend` -> `enabled` | Day 0 (Pre-Launch) |
| **CA-05: Automated Snapshot Cron Activation** | Database SRE | Check local `/data/backups/` after 1st hour | Day 1 (Go-Live) |

---

## 3. Continuous Telemetry & Alerting Thresholds

The HMS application exports Prometheus metrics and structured JSON logs. Operations monitoring is configured with automated alerts:

```
+--------------------------+-----------------------+-----------------------+
| Metric Monitored         | Warning Threshold     | Critical Alert        |
+--------------------------+-----------------------+-----------------------+
| API Error Rate (5xx)     | > 0.5% for 5 mins     | > 2.0% for 2 mins     |
| p95 API Response Time    | > 150 ms              | > 350 ms              |
| SQLite Lock Wait Time    | > 5,000 ms            | > 15,000 ms           |
| Server NVMe Disk Headroom| < 20% Free Space      | < 10% Free Space      |
| Background Sync DLQ Depth| > 10 Pending Events   | > 50 Pending Events   |
| Daily Backup Success     | Not run within 24h    | Restoration Check Fail|
+--------------------------+-----------------------+-----------------------+
```

---

## 4. Incident Response & Escalation Matrix

In the event of an operational degradation:

```
[ Tier 1: Campus IT Helpdesk ]
- First-line student & staff password resets
- Device PWA caching guidance
- Ticket triage & initial verification
        | (Unresolved in 15 mins)
        v
[ Tier 2: Systems Administration & SRE ]
- Server resource inspection (CPU/RAM/Disk)
- ASGI process health check (`systemctl restart hms-backend`)
- Reverse proxy error inspection
        | (Defect or data integrity incident)
        v
[ Tier 3: Core Engineering & Database Architect ]
- Hotfix deployment via Git tagged release
- Database restoration from verified snapshot
- Architecture and schema patch execution
```

---

## 5. Post-Deployment Verification Gates

- **T+1 Hour**: Verify 0 error entries in backend logs; verify successful initial logins from Warden, Student, and Super Admin.
- **T+24 Hours**: Verify automated backup execution and integrity check; verify mess attendance and gate pass logging transactions.
- **T+7 Days**: First weekly operational review with Dean of Student Affairs; evaluate database growth metrics and cache hit ratios.

---

## 6. Corrective Action Sign-Off

The corrective action procedures and operational monitoring plans provide comprehensive operational resilience.

**OPERATIONAL ACTION PLAN VERDICT:** **APPROVED**
