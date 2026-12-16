# HMS Attendance Hardware Device Integration Architecture

## 1. Adapter Architecture & Scope Disclosure
The HMS Attendance Hardware Integration Layer is engineered as a provider-agnostic adapter connecting physical biometric scanners, facial recognition kiosks, RFID turnstiles, and QR terminals to the central attendance database.

> [!IMPORTANT]
> **Hardware Status Disclosure**:
> In strict compliance with Prompt 17 Section 15 guidelines, hardware integrations are classified as **Integration-Ready**. The API ingestion interface, cryptographic event deduplication, and employee mapping pipelines are fully implemented and verified via automated test suites. Production live activation occurs when physical terminals and on-premise network bridges are physically deployed.

---

## 2. Device Registry (`attendance_devices`)
Each hardware terminal is registered with unique administrative parameters:
- `device_code`: Unique terminal identifier (e.g., `DEV-BIO-RTH-01`, `DEV-FAC-SNH-01`).
- `device_type`: `Biometric_Fingerprint`, `Biometric_Facial`, `RFID_Card`, `QR_Scanner`, or `API_Terminal`.
- `ip_address` & `mac_address`: Network identity attributes.
- `campus_id` & `hostel_id`: Physical facility deployment location.
- `status`: `Active`, `Offline`, `Maintenance`, or `Disabled`.
- `operational_status`: `Integration_Ready` (default) or `Tested`.
- `last_heartbeat`: Timestamp updated automatically upon receiving valid event payloads.

---

## 3. Cryptographic Deduplication & Event Ingestion Pipeline

### 3.1 Deduplication Architecture
To protect against repeated network retries, hardware buffer replays, and duplicate scans:
1. **Event Hash Computation**:
   $$\text{Raw Event String} = \text{device\_code} \parallel \text{device\_employee\_code} \parallel \text{event\_timestamp} \parallel \text{punch\_type}$$
   $$\text{Event Hash} = \text{SHA-256}(\text{Raw Event String})$$
2. **Idempotent Storage (`attendance_device_events`)**:
   - `event_hash` is constrained by a `UNIQUE` index.
   - If a duplicate event arrives, the system logs an audit trace and safely skips reprocessing with status `"Ignored"` and message `"Duplicate event detected and safely skipped."`

### 3.2 Ingestion Workflow
```mermaid
sequenceDiagram
    participant Terminal as Biometric / RFID Terminal
    participant API as /api/v1/workforce/devices/events
    participant Service as WorkforceService
    participant DB as SQLite WAL Database

    Terminal->>API: POST Event Payload (Device Code, Emp Code, Timestamp, Type)
    API->>Service: Ingest & Compute SHA-256 Hash
    Service->>DB: Check Duplicate Event Hash
    alt Is Duplicate
        Service-->>API: Skipped (Idempotent 200 OK)
    else Is New Event
        Service->>DB: Record attendance_device_events & Update Heartbeat
        Service->>DB: Route to check_in or check_out Punch
        Service-->>API: 200 OK (Event Processed)
    end
```
