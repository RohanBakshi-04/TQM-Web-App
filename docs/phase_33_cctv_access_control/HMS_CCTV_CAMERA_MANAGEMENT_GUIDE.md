# CCTV Camera & Stream Management Guide
**Milestone:** Phase 33 / 60 — CCTV, Access Control, Biometric & QR Integration  
**Quality Goal:** Q05 — Restricted Video Surveillance, Stream Tokenization & Footage Auditing  

---

## 1. Camera Registry & Classifications

The CCTV sub-layer manages fixed and PTZ surveillance cameras across campus.

### Approved Camera Categories
- `Main_Gate`: Checkpoint entrance/exit vehicular lanes and pedestrian turnstiles.
- `Hostel_Entrance`: Hostel foyer, security desk, and external portico.
- `Building_Entrance`: Academic and administrative building entrance doors.
- `Corridor`: Public common hallways and stairwells.
- `Parking`: Student, employee, and visitor parking zones.
- `Reception`: Guest waiting lounges and public enquiry desks.
- `Common_Area`: Dining hall entries, recreation arenas, and campus quads.
- `Perimeter_Fence`: External boundary walls and remote corners.
- `Server_Room`: Telecommunications facilities, server racks, and network closets.
- `Restricted_Area`: Electrical substations and hazardous chemical storage.

---

## 2. Strict Privacy Protections & Spatial Boundaries

In compliance with international data privacy standards and institutional ethics:
1. **Absolute Prohibitions**:
   Surveillance cameras are **strictly prohibited** inside:
   - Student bedrooms and dormitories.
   - Restrooms, toilets, and washroom cubicles.
   - Changing areas, locker rooms, and shower facilities.
   - Medical examination rooms and counseling suites.
2. **Architectural Poka-Yoke Validation**:
   The `register_camera` API validates camera names and coverage descriptions. Any configuration referencing bedrooms, washrooms, or personal private spaces is rejected with `400 Bad Request: Privacy Violation`.
3. **Digital Privacy Masking**:
   Cameras positioned near residential buildings mandate configured digital privacy masking zones (`privacy_zone_masked = 1`) to block windows of student living quarters.

---

## 3. Provider-Independent Stream Abstraction

1. **Tokenized Stream Access**:
   Raw camera IP addresses and RTSP URLs containing credentials (`rtsp://admin:pass@ip...`) are never exposed to client applications.
2. **Temporary Playback Session Tokens**:
   Authorized security users request stream tokens via `GET /api/v1/security-devices/cctv/cameras/{id}/stream-token`.
   The service returns a short-lived token (`VMS-LIVE-<UUID16>`) and a secure stream relay endpoint (`/relay/{token}.m3u8`).
3. **Dynamic Watermarking**:
   Stream feeds overlay dynamic watermark text showing the logged-in officer's ID, username, and timestamp to deter unauthorized photography or leakage.

---

## 4. CCTV Footage Access & Export Protocol

```
[Security Incident / Investigation]
               │
               ▼
[Footage Access Request]
(POST /api/v1/security-devices/cctv/footage/requests)
- Camera ID, Time Window, Justification, Incident ID
               │
               ▼
[Warden / Admin Adjudication]
(POST /api/v1/security-devices/cctv/footage/requests/{id}/adjudicate)
   ├── Rejected ──► Status = Rejected (Audit logged)
   └── Approved ──► Status = Approved
                    Access Token Issued: FTG-TOKEN-<UUID24>
                    Token Validity: 12-24 Hours
               │
               ▼
[Authorized Encrypted Export]
(POST /api/v1/security-devices/cctv/footage/export)
- Increments export_count
- Computes SHA-256 integrity checksum
- Generates secure download URL
```
