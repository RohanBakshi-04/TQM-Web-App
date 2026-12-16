# Biometric Device Integration Guide
**Milestone:** Phase 33 / 60 — CCTV, Access Control, Biometric & QR Integration  
**Quality Goal:** Q05 — Privacy-First Biometric Matching, No Raw Image Retention & Vendor-Agnostic Terminals  

---

## 1. Architectural Philosophy & Privacy Principles

Biometric integration in the Hostel Management System operates under a **Privacy-First Zero-Exposure** paradigm:
1. **No Raw Biometric Images or Templates in HMS Database**:
   The central SQLite/PostgreSQL database **never** stores raw fingerprint images, facial photographs, or proprietary vendor template binaries.
2. **Device-Side Matching**:
   Biometric verification is performed directly at the edge terminal (Suprema FaceStation, ZKTeco SilkBio, etc.). The device executes local 1:1 or 1:N matching and sends only a cryptographic verification result (`Success` / `Biometric_Failed`) and user ID token to HMS.
3. **Template Encryption & Standardization**:
   Where terminal-to-terminal synchronization is required, templates utilize ISO/IEC 19794 standardized minutiae formats, encrypted with AES-256 in transit and held in hardware secure elements.
4. **Consent & Fallback Non-Biometric Alternative**:
   Residents maintain the legal right to opt out of facial or fingerprint scanning. Every access point provides equal non-biometric alternative credentials (smartcard, QR token, or secure PIN).

---

## 2. Biometric Terminal Configuration (`biometric_device_profiles`)

| Field | Description | Standard Value |
|---|---|---|
| `device_id` | Foreign key referencing registered `security_devices` | Device ID |
| `biometric_type` | Supported modal authentication | `Fingerprint`, `Facial_Authentication`, `Iris_Scan` |
| `matching_location` | Edge vs Server verification locus | `Device_Side` |
| `template_format` | Cryptographic template representation | `ISO_19794` |
| `false_acceptance_rate` | Security matching tolerance | `0.0001%` (1 in 1,000,000) |
| `anti_spoofing_enabled` | Liveness detection & 3D infrared depth check | `1` (True) |
| `fallback_pin_enabled` | Local keypad fallback availability | `1` (True) |

---

## 3. Synchronization & Terminal Health

- **Sync Protocol**: `POST /api/v1/security-devices/biometric/sync` updates enrollment tallies and records synchronization timestamps (`last_sync_at`).
- **Offline Resiliency**: In the event of network disruption, biometric terminals cache up to 10,000 verification events locally and upload them in order upon reconnection.
