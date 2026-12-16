# Module 4.9: Field Operations & Meter Reading Manual
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-04*  
*Target Users: Electricians, Plumbers, Facilities Supervisors, Wardens*

---

## 1. Meter Reading Procedures

### 1.1 Physical Reading Walkthrough
Field maintenance personnel conduct scheduled reading cycles (daily, weekly, or monthly):
1. **Locate Meter**: Identify the meter code and serial number matching the physical nameplate on the distribution board or plumbing riser.
2. **Read Current Register**: Record all non-decimal whole number digits from left to right.
3. **Capture Photo Evidence**: Take a legible photograph of the dial register including the physical meter serial number for audit verification.
4. **Submit Ingestion**: Submit the reading via the HMS Web Interface or REST endpoint `POST /api/v1/utilities/readings`.

### 1.2 Handling Instrument Multipliers (CT/PT Ratios)
For high-voltage substations and main distribution panels, current transformers (CT) or potential transformers (PT) reduce the electrical flow to measurable ranges.
- **Meter Multiplier**: Stored in `utility_meters.meter_multiplier` (e.g., $10.0$ or $40.0$).
- **Calculated Consumption**:
  $$\text{Effective Consumption (kWh)} = (\text{Current Dial} - \text{Previous Dial}) \times \text{Multiplier}$$
The HMS backend automatically executes this multiplication, ensuring the field technician only needs to record the raw dial reading displayed on the device.

### 1.3 Handling Dial Rollovers (Counter Overflow)
When an electromechanical or digital meter reaches its maximum register value (e.g., $99,999$ on a 5-dial unit), the counter overflows back to $00,000$.
- **Rollover Flag**: When entering a reading where the new reading is lower than the previous reading due to a rollover, field staff must toggle `is_rollover = True`.
- **System Computation**:
  $$\text{Units} = [(\text{Maximum Dial Limit} - \text{Previous Reading}) + \text{New Reading}] \times \text{Multiplier}$$
- **Protection**: If a reading drops and `is_rollover` is not asserted, the system rejects the drop as a possible meter reversal or transcription error and flags an `Unexpected_Drop` anomaly.

---

## 2. Verification & Correction Workflows

### 2.1 Supervisor Verification
All submitted readings enter `Pending` status. Facilities managers review entries:
- Cross-check against photo attachments.
- Validate variance against historical consumption.
- Mark `Verified` or `Rejected`.

### 2.2 Authorized Administrative Corrections
If an erroneous reading is accepted, only users with `super_admin` or `hostel_admin` roles can apply a corrective adjustment via `PUT /api/v1/utilities/readings/{id}/correct`:
- The previous reading value, corrected value, and mandatory audit justification are recorded.
- System sets `verification_status = 'Corrected'` and `is_corrected = 1`.
- The physical meter's `current_reading` is synchronized.
- An immutable entry is written to `utility_audit_logs`.
