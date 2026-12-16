# HMS Security Device Integration API Reference

## 1. Base URL & Common Conventions
All endpoints are mounted under `/api/v1/security-devices` and adhere to RESTful conventions.
All requests require Bearer JWT authentication or hardware API Key headers (`X-Device-Token`) for device telemetry endpoints.

---

## 2. Security Device Registry Endpoints
- `GET /api/v1/security-devices/devices`
  - Query parameters: `device_type`, `status`, `zone`
  - Returns: Array of registered hardware devices (`security_devices`).
- `POST /api/v1/security-devices/devices`
  - Body: `SecurityDeviceCreate` (device_id, name, type, ip_address, mac_address, protocol, zone, location)
  - Returns: Created device object.
- `POST /api/v1/security-devices/devices/{device_id}/heartbeat`
  - Body: `DeviceHeartbeatRequest` (status, firmware_version, battery_percent, ip_address)
  - Updates: Status to `Online`, updates heartbeat timestamp, resets offline alert timer.

---

## 3. CCTV Camera Endpoints
- `GET /api/v1/security-devices/cctv/cameras`
  - Returns list of surveillance cameras with location, PTZ capability, retention days, and privacy flags.
- `POST /api/v1/security-devices/cctv/cameras`
  - Body: `CCTVCameraCreate` (camera_id, name, location, stream_url, zone, ptz_support, retention_days)
  - Prohibits deployment in private quarters (`Bedroom`, `Bathroom`, `Washroom`).
- `GET /api/v1/security-devices/cctv/cameras/{camera_id}/stream-token`
  - Generates single-use, 30-minute watermarked live streaming token (`VMS-LIVE-...`).
  - Hides underlying RTSP/ONVIF credentials from frontend clients.

---

## 4. CCTV Footage & Audit Endpoints
- `POST /api/v1/security-devices/cctv/footage/requests`
  - Body: `CCTVFootageRequestCreate` (camera_id, start_time, end_time, reason, incident_id)
  - Status defaults to `Pending`. Requires Chief Warden or Security Admin sign-off.
- `PUT /api/v1/security-devices/cctv/footage/requests/{request_id}/approve`
  - Generates 24-character secure export token (`FTG-TOKEN-...`).
- `POST /api/v1/security-devices/cctv/footage/export`
  - Validates token, increments export audit count, returns SHA-256 watermarked export package.

---

## 5. Access Control Points & Policy Endpoints
- `GET /api/v1/security-devices/access-points`
  - Returns all electronic gates, turnstiles, and electromagnetic doors.
- `POST /api/v1/security-devices/access-points`
  - Body: `AccessPointCreate` (point_id, name, controller_device_id, point_type, zone, allowed_methods)
- `POST /api/v1/security-devices/access-policies`
  - Body: `AccessPolicyCreate` (policy_name, user_type, allowed_points, time_windows, multi_factor_required)

---

## 6. Smartcards & Biometric Integration
- `POST /api/v1/security-devices/access-cards`
  - Body: `AccessCardCreate` (card_number, card_uid_hash, card_type, assigned_user_type, assigned_user_id, valid_until)
- `PUT /api/v1/security-devices/access-cards/{card_id}/revoke`
  - Body: `{ "revocation_reason": "Lost | Damaged | Expired" }`
- `POST /api/v1/security-devices/biometrics/enroll`
  - Enrolls user onto edge biometric terminal; records template metadata on terminal only.

---

## 7. Turnstile QR Verification & Device Telemetry
- `POST /api/v1/security-devices/verify-qr`
  - Body: `VerifyQRAccessRequest` (qr_token, access_point_id, device_id, direction)
  - Real-time grant/deny decision for speed gates and optical turnstiles.
- `POST /api/v1/security-devices/events/ingest`
  - Body: `AccessDeviceEventCreate` (event_id, device_id, access_point_id, event_type, result, credential_type)
  - Automatic escalation of `Door_Forced`, `Door_Held_Open`, and `Tamper_Alarm` into `security_alerts`.

---

## 8. Emergency Access Overrides
- `POST /api/v1/security-devices/emergency-overrides`
  - Body: `EmergencyOverrideCreate` (override_type: 'Fire_Evacuation' | 'Lockdown', affected_points, reason)
  - Triggers mass unlock (fail-safe) or mass lockout (fail-secure) across building controllers.
- `PUT /api/v1/security-devices/emergency-overrides/{override_id}/deactivate`
  - Returns controllers to normal policy schedules.
