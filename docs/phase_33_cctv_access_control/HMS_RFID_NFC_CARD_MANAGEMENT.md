# RFID & NFC Smartcard Management Guide
**Milestone:** Phase 33 / 60 — CCTV, Access Control, Biometric & QR Integration  
**Quality Goal:** Q05 — Real-Time Smartcard Lifecycle, Cryptographic Tokenization & Revocation  

---

## 1. Supported Smartcard Technologies

The module manages physical RFID and NFC credentials issued to students, staff, and contractors:
- **MIFARE Classic / EV1 / EV3 (13.56 MHz)**: Multi-sector contactless smartcards.
- **MIFARE DESFire EV2 / EV3**: High-security AES-128 cryptographic credentials for restricted research zones.
- **HID Prox / iCLASS (125 kHz / 13.56 MHz)**: Legacy physical proximity badges.
- **Virtual Mobile NFC**: NFC-enabled smartphones utilizing Host Card Emulation (HCE).

---

## 2. Chip UID Protection & SHA-256 Tokenization

To prevent credential cloning and unauthorized database leakage:
- Physical card serial numbers (UIDs) are **hashed on storage**:
  `card_uid_hash = SHA256(raw_chip_uid)`
- Application logs and frontend views display only the human-readable card serial: `CARD-RFID-YYYYMMDD-XXXX`.

---

## 3. Card Lifecycle Management

### 3.1 Issuance (`POST /api/v1/security-devices/cards/issue`)
- Associates a unique physical card with an enrolled student or employee record.
- Sets expiration date (standard 1 to 4 academic years).
- Status initializes to `Active`.

### 3.2 Immediate Revocation (`POST /api/v1/security-devices/cards/{id}/revoke`)
- Admin marks card status as `Revoked` with mandatory audit reason (e.g., student graduation, role transfer, disciplinary revocation).
- Immediate push to edge access controllers invalidates cached credentials within seconds.

### 3.3 Lost / Stolen Reporting (`POST /api/v1/security-devices/cards/{id}/report-lost`)
- Students or staff report misplaced badges via self-service portal or security desk.
- Card transitions to `Lost`. Any physical attempt to use a lost card triggers a `Revoked_Card_Attempt` security alert and logs the checkpoint camera timestamp.
