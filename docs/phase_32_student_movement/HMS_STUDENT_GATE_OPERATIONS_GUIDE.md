# Student Gate Operations Guide
**Milestone:** Phase 32 / 60 — Student Movement, Gate Pass & Curfew Management  
**Quality Goal:** Q05 — Real-Time Checkpoint Ingress/Egress & Emergency Accountability  

---

## 1. Checkpoint Setup & Equipment

Campus security checkpoints operate 24/7 at all designated gates:
- **Gate 01**: Main Campus North Entrance (Vehicular & Pedestrian Turnstile)
- **Gate 02**: North Academic Pedestrian Turnstile
- **Gate 03**: Service & Commercial Delivery Gate
- **Gate 04**: Block A Residential Checkpoint

Each terminal runs the HMS Gate Operations Portal with integrated 2D barcode scanner and offline-capable pass validator.

---

## 2. Standard Operating Procedures (SOP)

### SOP-GATE-01: Processing Student Departure (Exit)
1. **Request Pass**: Guard asks student to present their digital pass QR code on mobile device or printed copy.
2. **Scan QR**: Guard points scanner at `QR-STU-<UUID16>` token.
3. **Verify Identity**: Screen displays:
   - Student Full Name, Roll Number, and Photo
   - Hostel Name, Room Number
   - Destination, Category, Authorized Return Date/Time
4. **Authorize Departure**:
   - Green indicator confirms exit approval.
   - Guard validates physical student against displayed profile.
   - Resident departs campus. System switches status to `Checked_Out` and `is_physically_outside = 1`.

### SOP-GATE-02: Processing Student Return (Entry)
1. **Scan Return QR**: Guard scans student QR token upon re-entry.
2. **System Evaluation**:
   - If on-time: Screen displays green checkmark: "Normal Return Verified".
   - If late: Screen displays yellow alert: "Late Return Detected: XX Minutes Overdue. Violation logged to Warden Review."
3. **Authorize Entry**:
   - Resident enters campus.
   - Status switches to `Returned` and `is_physically_outside = 0`.

### SOP-GATE-03: Emergency Evacuation & Roll-Call Trigger
In case of campus emergency (fire alarm, seismic tremor, severe storm):
1. Security Supervisor triggers Emergency Snapshot:
   - Endpoint: `POST /api/v1/movement/emergency/snapshot`
2. Instantaneous report generated (`EMG-STU-YYYYMMDD-XXXX`) showing:
   - Total Enrolled Cohort: 250 residents
   - Physically Inside Campus: Count of residents present
   - Physically Outside Campus: Count of residents checked out
   - Overdue Residents: Count of residents with unreturned passes
3. Printable manifest handed immediately to First Responders.
