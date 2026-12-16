# Physical Access Control Management Guide
**Milestone:** Phase 33 / 60 — CCTV, Access Control, Biometric & QR Integration  
**Quality Goal:** Q05 — Electronic Access Points, Dynamic Policy Engine & Fail-Safe Controls  

---

## 1. Access Point Hierarchy & Bindings

Every controlled doorway, turnstile, or vehicle barrier is modeled in `access_points`:
- **Point Code**: E.g. `AP-GATE-01`, `AP-HOSTEL-A`, `AP-SERVER-01`.
- **Location Classification**: Main Gate, Hostel Entrance, Floor Turnstile, Server Room, Admin Office, Laboratory, Storage Room, Restricted Area.
- **Hardware Bindings**:
  - `controller_device_id`: Associated multi-door access controller (ZKTeco, HID, Bosch).
  - `reader_device_id`: Associated card/biometric/QR reader.
- **Access Methods**: `RFID_Card`, `Biometric`, `QR_Code`, `Multi_Factor`, `Manual_Guard`, `PIN`.
- **Operating Default States**:
  - `Secured`: Normal access control; requires authenticated credential to unlock.
  - `Unlocked`: Door latch disengaged for free movement (open houses, daytime loading).
  - `Lockdown`: Physical hardware locked; all credentials denied except emergency first responders.
  - `Emergency_Release`: Electromagnetic lock released (fire evacuation fail-safe).

---

## 2. Access Policy Engine (`access_policies`)

Access authorization is evaluated dynamically based on multi-dimensional rules:
1. **User Identity & Role**: E.g. `student`, `security_guard`, `warden`, `staff`, `visitor`, `contractor`.
2. **Schedule Type**:
   - `24x7`: Unrestricted around-the-clock access.
   - `Business_Hours`: Standard daytime hours (e.g. 08:00 to 18:00).
   - `Curfew_Hours`: Governed by hostel curfew policies (Phase 32 integration).
   - `Custom_Schedule`: Specific day-of-week and time-window restrictions.
3. **Escort Requirements**: High-security locations (e.g. Server Rooms) can enforce `requires_escort = 1` requiring simultaneous staff presence.

---

## 3. Discrepancy Detection & Anomaly Logging

The engine cross-references physical events with logical states:
- **Tailgating / Multiple Entries**: Reader scan without subsequent door cycle.
- **Forced Door**: Door position sensor opens without an authorized grant. Automatically flags `Door_Forced` and raises a Critical alert.
- **Held Door**: Door held open beyond configurable threshold (default 45s). Automatically flags `Door_Held_Open` and alerts floor guard.
- **Curfew Breach**: Attempted egress or ingress outside authorized policy hours. Denied with `Denied_Curfew`.
