# Provider-Independent GPS Integration & Telemetry Adapter Guide
## Real-Time Tracking, Truthful Reporting & Geofence Architecture (Module 4.10)

---

### 1. Architectural Philosophy: The Non-Negotiable Truth Rule

Unlike commercial mockups that synthesize simulated vehicle movement when disconnected, the HMS Phase 25 architecture enforces a strict real-world engineering standard:
> **Never fake GPS coordinates. Never extrapolate vehicle positions or report historical data as live.**

When querying a vehicle's location via `/api/v1/transport/vehicles/{id}/location`:
- If no GPS hardware or telemetry feed exists, the API reports:
  ```json
  {
    "tracking_status": "Unavailable",
    "message": "No real GPS telemetry data received for this vehicle. Live tracking unverified.",
    "last_known_location": null
  }
  ```
- If coordinates exist, data freshness is evaluated against the current server timestamp:
  - If $\Delta t \le 15\text{ minutes}$, `data_freshness` is reported as `Live`.
  - If $\Delta t > 15\text{ minutes}$, `data_freshness` is reported as `Stale`.

---

### 2. Supported Telemetry Protocols & Providers

The system provides a standardized ingestion interface (`POST /api/v1/transport/gps/locations`) compatible with:
1. **Generic HTTP REST Push**: Standard JSON payloads emitted by onboard Linux/Android vehicle tablets or custom trackers.
2. **Teltonika FMB/FMx Family**: High-reliability commercial vehicle telematics units (FMB920, FMC130, FM3612).
3. **AIS140 Telematics Gateway**: Government-mandated automotive safety standard (India MoRTH AIS-140) featuring emergency panic buttons and dual-server push.
4. **Traccar Open Source GPS Server**: Integration with Traccar forwarding webhooks.
5. **Queclink Protocols**: GV50, GV300 OBD and hardwired asset trackers.
6. **Simulated Test Harness**: Explicitly isolated testing provider for development verification.

#### Standard Ingestion Schema
```json
{
  "device_imei": "860012345678901",
  "latitude": 12.9715987,
  "longitude": 77.5945627,
  "speed_kmh": 42.5,
  "heading_degrees": 180.0,
  "altitude_m": 920.0,
  "gps_timestamp": "2026-11-18 14:30:00",
  "trip_id": 104
}
```

---

### 3. Geofencing Engine & Event Auditing

Geofences represent spatial boundaries (circular radius or polygon vertices) around institutional campuses, student hostels, authorized stops, and prohibited zones:
- **Haversine Distance Evaluation**: On every telemetry ping, the service computes distance from active circular geofences:
$$d = 2R \arcsin\left(\sqrt{\sin^2\left(\frac{\Delta \phi}{2}\right) + \cos(\phi_1)\cos(\phi_2)\sin^2\left(\frac{\Delta \lambda}{2}\right)}\right)$$
- **Automated Event Detection**:
  - `Entry`: Vehicle crosses boundary into campus or terminal.
  - `Exit`: Vehicle leaves institutional premises.
  - `Unauthorized_Stop`: Vehicle dwells outside authorized stops for $>5$ minutes while on trip.
  - `Route_Deviation`: Vehicle coordinates drift $>500\text{m}$ away from scheduled stop trajectory.
Events are recorded in `transport_geofence_events` and surfaced on live dispatcher monitoring feeds.
