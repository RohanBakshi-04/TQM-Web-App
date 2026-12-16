# HMS Security Incident, Investigation & Risk Management Documentation

## 1. Executive Summary & Purpose
The **Security Incident, Investigation & Risk Management Module** (Module 4.19 / Phase 34) provides a unified institutional defense and investigation system for the Hostel Management System (HMS) Enterprise Edition.
It enables transparent reporting, multi-level triage, formal investigations, cryptographic chain of custody, witness deposition management, institutional risk evaluation, and independent CAPA verification.

---

## 2. Core Architectural Principles
1. **Presumption of Innocence**: Allegations are classified as unverified claims until formal investigation findings are prepared, reviewed, and approved.
2. **Confidential Case Segregation**: Highly sensitive matters (such as sexual harassment allegations, statutory anti-ragging inquiries, and whistleblower reports) are flagged `is_confidential = 1`, restricting visibility strictly to authorized authorities.
3. **Segregation of Duties (SoD)**:
   - Lead investigators cannot approve their own investigation findings.
   - Responsible owners who execute corrective actions cannot perform independent verification.
   - Reporting officers cannot close High/Critical severity incidents.
4. **Non-Destructive Versioning**: Historical incident records, witness depositions, and physical evidence logs cannot be silently modified or overwritten.
5. **Verified System Telemetry Integration**: Chronological timelines clearly distinguish verified system events (CCTV footage requests, turnstile logs, outpasses) from manual observations.

---

## 3. High-Level System Architecture
```
+-----------------------------------------------------------------------------------+
|                        CENTRAL INCIDENT REGISTRY                                  |
|   - Security Incidents (Theft, Intrusion, Altercation, Suspicious Activity)       |
|   - Hostel Operational Incidents (Fire/Smoke, Electrical, Flooding, Collapse)     |
|   - Student Welfare & Conduct (Harassment, Ragging, Hazing, Misconduct)           |
|   - Emergency Incidents (Medical, Evacuation, Structural Failure)                 |
+-----------------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------------+
|                    TRIAGE & INVESTIGATION WORKSPACE                               |
|   - Severity & Risk Evaluation (Informational -> Critical)                        |
|   - Lead & Secondary Investigator Assignment                                      |
|   - 9-Stage Structured Workflow (Intake -> Findings -> Supervisory Review)        |
+-----------------------------------------------------------------------------------+
        |                                   |                              |
        v                                   v                              v
+-----------------------+       +------------------------+      +-------------------+
| EVIDENCE & CUSTODY    |       | WITNESS & STATEMENTS   |      | CAPA & RISK MGMT  |
| - SHA-256 Hashing     |       | - Sworn Statements     |      | - 5x5 Risk Matrix |
| - Unbroken Custody Log|       | - Protected Identity   |      | - CAPA Lifecycle  |
| - CCTV & Turnstile Ref|       | - Versioned Correction |      | - Verification SoD|
+-----------------------+       +------------------------+      +-------------------+
```

---

## 4. Key Metrics & TQM Standards
- **Gate Verification & Correlation Latency**: Under 10ms for linked turnstile and outpass logs.
- **Data Integrity**: Cryptographic digests (SHA-256) enforce non-repudiation across all physical/digital evidence.
- **SLA Escalation**: Configurable response deadlines with automatic multi-tier escalation to Supervisors, Chief Wardens, and the Campus Director.
