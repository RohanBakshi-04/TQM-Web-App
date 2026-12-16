# HMS Security Device RBAC Matrix & Role-Based Permissions

## 1. Overview
Access control, surveillance, and biometric systems require stringent multi-tier authorization to safeguard resident safety, physical infrastructure, and personal privacy.

Phase 33 introduces 20 granular permissions mapped across the standard HMS Enterprise role hierarchy:
- `1: Super Admin / System Admin`
- `2: Warden / Chief Warden`
- `3: Security Admin / Head of Security`
- `4: Security Guard / Gate Officer`
- `5: Maintenance / Facilities Manager`
- `44: CCTV Surveillance Operator`
- `11: Student / Resident` (Self-service credentials)

---

## 2. Granular Permissions Definition
1. `cctv:view_live` — Stream live feed from authorized public cameras.
2. `cctv:manage_cameras` — Register, modify, calibrate, or decommission cameras.
3. `cctv:ptz_control` — Pan, tilt, and zoom PTZ-capable cameras.
4. `cctv:request_footage` — Submit formal footage retrieval requests for incident analysis.
5. `cctv:approve_footage` — Authorize footage access and issue export tokens.
6. `cctv:export_footage` — Download watermarked, tamper-evident video footage.
7. `access_control:manage_points` — Configure doors, gates, turnstiles, and interlocks.
8. `access_control:manage_policies` — Define door access rules, schedules, and MFA flags.
9. `access_control:view_events` — Audit real-time entrance and exit logs.
10. `access_control:emergency_override` — Execute fire evacuation unlocks or campus lockdowns.
11. `smartcard:issue` — Enroll and issue RFID/NFC smartcards to residents or staff.
12. `smartcard:revoke` — Revoke cards or blacklist stolen/lost credentials.
13. `biometric:enroll` — Enroll user templates on hardware edge readers.
14. `biometric:delete` — Wipe biometric profiles from hardware readers upon departure.
15. `security_device:register` — Add hardware controllers, cameras, and IoT sensors.
16. `security_device:heartbeat` — Post keep-alive status (automated device role).
17. `security_device:firmware_update` — Schedule and trigger device OTA firmware updates.
18. `security_device:view_health` — Monitor device uptime, latency, and battery states.
19. `qr_access:verify` — Turnstile endpoint verification for resident/visitor QR tokens.
20. `security_alerts:manage` — Acknowledge, investigate, and close device-triggered security alerts.

---

## 3. Role-to-Permission Mapping Matrix

| Permission | Super Admin (1) | Warden (2) | Security Admin (3) | Security Guard (4) | Facilities (5) | CCTV Operator (44) | Resident (11) |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `cctv:view_live` | ✅ | ✅ | ✅ | ✅ (Assigned Gates) | ❌ | ✅ | ❌ |
| `cctv:manage_cameras` | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `cctv:ptz_control` | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ |
| `cctv:request_footage` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| `cctv:approve_footage` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `cctv:export_footage` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `access_control:manage_points` | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ | ❌ |
| `access_control:manage_policies` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `access_control:view_events` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `access_control:emergency_override`| ✅ | ✅ | ✅ | ✅ (Gate Only) | ❌ | ❌ | ❌ |
| `smartcard:issue` | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `smartcard:revoke` | ✅ | ✅ | ✅ | ✅ (Report Lost) | ❌ | ❌ | ❌ |
| `biometric:enroll` | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `biometric:delete` | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `security_device:register` | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `security_device:heartbeat` | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| `security_device:firmware_update` | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| `security_device:view_health` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| `qr_access:verify` | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ |
| `security_alerts:manage` | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |

---

## 4. Audit & Compliance Safeguards
- All permission evaluations generate immutable audit records in `security_device_audit_logs`.
- Attempting to access camera streams or footage without permission returns `403 Forbidden` and increments security incident counters.
- Emergency overrides bypass routine schedule checks but immediately trigger audible campus alarms and automated SMS/email alerts to Wardens and the Security Director.
