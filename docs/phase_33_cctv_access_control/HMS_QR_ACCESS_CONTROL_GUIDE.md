# HMS QR Access Control & Turnstile Integration Guide

## 1. Overview
The QR Access Control subsystem bridges electronic physical access points (optical turnstiles, speed gates, barrier arms) with digital passes issued across the Hostel Management System:
- **Phase 31 Visitor Passes** (`visitor_passes`, `visitors`)
- **Phase 32 Student Outpasses & Movement Passes** (`student_gate_passes`, `outpasses`)
- **Staff / Contractor Credentials** (`access_cards`, `security_device_events`)

This architecture enables frictionless, touchless entrance and egress while enforcing strict cryptographic and validity checks at electronic turnstiles.

---

## 2. Dynamic QR Token Specification
Digital passes issue time-bound, cryptographically verifiable tokens:
- **Format**: High-entropy token strings (`VP-QR-...` or `GP-QR-...`) mapped to database records.
- **TTL Window**: Dynamic expiration matching scheduled visitor appointment windows or approved outpass intervals.
- **Single-Use vs Multi-Entry**: Configurable entry modes based on pass classification:
  - *Day Pass*: Single entry and exit within specified hours.
  - *Multi-Day / Contractor*: Bound to specific time schedules and door policies.
  - *Emergency / Single-Use*: One-time ingress consumed immediately upon turnstile unlock signal.

---

## 3. Verification & Ingestion Flow
When an optical turnstile scanner scans a resident or visitor barcode:
1. Turnstile scanner posts verification payload to `/api/v1/security-devices/verify-qr`.
2. System identifies token prefix and locates corresponding pass record (`visitor_passes` or `student_gate_passes`).
3. Core rules evaluated:
   - Token status must be `Approved` / `Active`.
   - Current server timestamp must fall within `valid_from` and `valid_until`.
   - Access point association must match allowable zone (e.g., Main Gate vs Block Entrance).
   - Anti-passback rules verified against last recorded direction (`In` vs `Out`).
4. If approved:
   - Returns `{ "access_granted": true, "user_type": "Student" | "Visitor", "message": "Turnstile unlocked" }`.
   - Generates an immutable event record in `access_device_events`.
   - Logs audit trail in `security_device_audit_logs`.
5. If denied:
   - Returns `{ "access_granted": false, "reason": "Expired" | "Invalid_Pass" | "Unauthorized_Point" }`.
   - Generates security alert in `security_alerts` if repeated invalid attempts occur.

---

## 4. Hardware Scanner Integration
- **Opticon / Newland / Zebra Barcode Imagers**: Connected via Wiegand converter or USB-HID to the physical access controller.
- **Autonomous IP Scanners**: Transmit JSON scan events via REST API over local isolated IoT VLAN.
- **Offline Fallback**: Turnstile controllers cache active student UID hashes for emergency egress if central connectivity fails.
