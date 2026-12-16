# HMS Safety Inspections & Simulation Drill Management Guide

## 1. Overview & Simulation Strategy
To ensure operational readiness during real crises, institutional fire drills and disaster simulations are conducted on a scheduled semester cadence.

The **Emergency Drills & Simulation Management Engine** (`emergency_drills_and_inspections`) automates:
- Pre-scheduled drill notification and warden team assignments.
- Precision stopwatch clearance time measurement.
- Egress bottleneck identification and corrective action tracking.
- Quantitative speed benchmark scoring against life safety standards.

---

## 2. Drill Types & Frequency Cadence

| Drill Type | Target Frequency | Target Clearance Time | Primary Objective |
|:---|:---:|:---:|:---|
| `Fire_Evacuation` | Semester Start (Twice Yearly) | 180 Seconds (3 Minutes) | Full building evacuation via fire stairs to Assembly Alpha |
| `Earthquake_Duck_Cover` | Annually | 240 Seconds (4 Minutes) | Drop, Cover & Hold On drill followed by orderly outdoor assembly |
| `Night_Curfew_Evacuation`| Annually (Unannounced) | 210 Seconds (3.5 Minutes)| Unannounced night evacuation testing emergency lighting and sleepy egress |
| `Medical_Mass_Casualty` | Annually | N/A | Triage tent setup, stretcher transfer, ambulance arrival drill |
| `Chemical_Spill` | Annually | 120 Seconds | Containment and windward evacuation of science lab/kitchen wings |

---

## 3. Clearance Speed Assessment Metrics
Drill completion logs compute an automated clearance efficiency score:

$$\text{Clearance Speed Ratio} = \frac{\text{Actual Evacuation Time}}{\text{Target Evacuation Time}}$$

- **Ratio $\le 0.90$**: `Excellent - Target Exceeded`
- **Ratio $0.91 - 1.00$**: `Target Met - Standard Compliance`
- **Ratio $1.01 - 1.20$**: `Marginal - Remedial Briefing Required`
- **Ratio $> 1.20$**: `Unacceptable - Mandatory Re-Drill within 14 Days`

---

## 4. Post-Drill Evaluation & Corrective Action Governance
Following every drill:
1. Lead evaluators enter participant counts, observed congestion bottlenecks, and evacuation times:
   `POST /api/v1/emergency-management/drills/{drill_id}/complete`
2. Corridors with identified obstructions (e.g., shoe racks, loose bicycles, storage boxes) trigger automated custodial work orders under the Zero-Obstruction Egress Mandate.
3. Summary reports are presented to the Institutional Safety Committee and archived for statutory fire safety audit compliance.
