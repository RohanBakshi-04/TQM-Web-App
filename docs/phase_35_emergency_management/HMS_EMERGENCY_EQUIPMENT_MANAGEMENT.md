# HMS Life Safety & Fire Emergency Equipment Management Guide

## 1. Overview & Regulatory Compliance
The **Life Safety & Fire Emergency Equipment Register** (`emergency_equipment_register`) provides complete lifecycle tracking of physical fire protection, early detection, and life safety assets throughout the hostel buildings.

All equipment tracking adheres to IS 2190 (Selection, Installation and Maintenance of First-Aid Fire Appliances) and NBC Life Safety standards.

---

## 2. Equipment Categories & Maintenance Protocols

| Equipment Category | Asset Prefix | Inspection Frequency | Key Inspection Criteria |
|:---|:---|:---:|:---|
| `Fire_Extinguisher` (CO2) | `FE-CO2-` | 30 Days | Pressure gauge green zone, seal intact, nozzle unobstructed |
| `Fire_Extinguisher` (ABC Dry Powder) | `FE-ABC-` | 30 Days | Powder free-flowing (invert test), safety pin and tag verified |
| `Fire_Alarm_Panel` | `FAP-` | 30 Days | AC power LED, battery backup voltage, horn strobe test |
| `Smoke_Detector` | `SD-` | 60 Days | Aerosol smoke simulation test, optical chamber clean |
| `Fire_Hose_Reel` | `FHR-` | 90 Days | Valve rotation, nozzle spray pattern, booster pump pressure |
| `Emergency_Lighting` | `EML-` | 30 Days | 90-minute battery drain test, bulb illumination |
| `First_Aid_Kit` | `FAK-` | 15 Days | Antiseptic expiry dates, sterile bandages, burn gel stock |
| `Evacuation_Chair` | `EVC-` | 90 Days | Track deployment, restraint harnesses, wheel braking |

---

## 3. Inspection Logging & Maintenance Workflow
```
[Periodic Inspection Cycle Triggered]
                 |
                 v
[Life Safety Inspector Conducts Physical Audit]
                 |
                 v
[HMS Inspection Logging: POST /api/v1/emergency-management/safety-equipment/{id}/inspections]
                 |
                 +---> Pass: Operational Condition confirmed
                 |           Next inspection date recalculated (+30/60/90 days)
                 |
                 +---> Defect Noted: Condition flagged "Degraded" or "Defective"
                             Automated maintenance work order generated
                             Immediate equipment replacement dispatched
```

---

## 4. Equipment Readiness Invariants & Defect Governance
1. **Zero Degraded Equipment Near High-Hazard Zones**: Kitchen utility areas, electrical substations, and server rooms must maintain 100% operational equipment ratings.
2. **Mandatory Pressure Gauge Recertification**: Hydrostatic pressure testing of CO2 and Dry Powder cylinders must be logged every 3 years.
3. **Audit Trail Immutability**: All physical equipment inspection logs are permanently stamped with the inspecting officer's user ID, timestamp, and verification remarks.
