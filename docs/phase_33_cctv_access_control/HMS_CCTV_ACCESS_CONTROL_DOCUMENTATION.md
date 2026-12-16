# Module 4.18 — CCTV, Access Control, Biometric & QR Integration Documentation
**Milestone:** Phase 33 / 60  
**Course Code:** BBAT104 — Fundamentals of Total Quality Management (TQM)  
**TQM Quality Objective:** Q05 — Zero-Defect Campus Security Invariants, Sub-10ms Gate Verification & Multi-Stakeholder Transparency  

---

## 1. Executive Summary & Purpose

The **CCTV, Access Control, Biometric & QR Integration Module** (Module 4.18) establishes a centralized, vendor-agnostic hardware integration and physical security layer for the Hostel Management System Enterprise Edition v2.4.0. It bridges electronic physical security infrastructure—including IP surveillance cameras, network video recorders (NVRs), access controllers, RFID/NFC smart readers, biometric terminals, and optical turnstiles—with existing campus life-safety, visitor management, and student movement workflows.

### Core Architectural Pillars
1. **Centralized Security Device Registry**:
   Manages all connected field hardware (`security_devices`) with standardized metadata, protocol adapters (ONVIF, RTSP, OSDP, Wiegand, REST API), network references, firmware telemetry, and connectivity status (`Online`, `Offline`, `Degraded`, `Maintenance`).
2. **Restricted CCTV Surveillance & Strict Privacy Boundaries**:
   Authorizes video surveillance across perimeter gates, hostel entrances, corridors, parking, and common areas. Enforces a strict architectural prohibition against cameras in bedrooms, bathrooms, and private living quarters.
3. **Controlled CCTV Footage Request & Export Workflow**:
   Prevents unauthorized viewing or exfiltration of recorded video. Authorized officers submit time-bounded requests with incident justifications (`FTG-REQ-YYYYMMDD-XXXX`), which generate temporary, watermarked playback and encrypted export tokens upon administrative approval.
4. **Electronic Access Points & Policy Engine**:
   Governs electronic access points (`access_points`) with customizable temporal schedules and role-based access policies (`access_policies`), decoupling software approvals from hardware door releases.
5. **Multi-Credential Authentication (RFID/NFC, Biometric, QR)**:
   Supports Mifare/DESFire smartcards, privacy-compliant device-side biometric matching (storing no raw templates in the database), and cryptographic QR code validation tied to student outpasses and visitor passes.
6. **Real-Time Event Ingestion & Threat Detection**:
   Ingests raw controller events (`access_device_events`) with idempotent deduplication. Anomalies like forced doors, doors held open, and tamper alarms trigger automated high-severity alerts (`security_alerts`).
7. **Emergency Fail-Safe Procedures**:
   Supports automated and manual emergency overrides (`emergency_access_overrides`) for fire evacuation (unlocking all doors fail-safe) and campus lockdowns (locking perimeter gates fail-secure).

---

## 2. Integrated Security Architecture

```
[Field Hardware Layer]
  ├── IP Cameras (ONVIF / RTSP) ──► [Camera Gateway / NVR]
  ├── Turnstiles & Smart Locks ──► [Access Controllers (OSDP / TCP)]
  ├── Biometric Terminals ──► [Device-Side Template Matching]
  └── QR Scanner Pods ──► [Optical Ingress Terminals]
               │
               ▼
[HMS Physical Security Integration Layer (Module 4.18)]
  ├── Device Registry & Telemetry Monitor (Heartbeat / Health Logs)
  ├── CCTV Stream Token Broker & Footage Request Adjudicator
  ├── Physical Access Policy Engine (Schedule & Role-Based Rules)
  ├── Smartcard Lifecycle Manager (Issue / Suspend / Revoke / Lost)
  ├── Device Event Ingestion Engine (Deduplication & Anti-Replay)
  └── Emergency Access Override Controller (Fire Unlock / Lockdown)
               │
               ▼
[Correlated HMS Workflows]
  ├── Student Movement & Curfew (Module 4.17 / Phase 32)
  ├── Visitor & Gate Management (Module 4.16 / Phase 31)
  ├── Workforce Attendance (Module 4.2 / Phase 17)
  └── Security Incidents & Emergency Roll-Calls (Phase 34 Readiness)
```
