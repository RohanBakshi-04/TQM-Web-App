# HMS Evacuation Planning & Route Management Guide

## 1. Overview & Regulatory Mandate
The **Evacuation Planning & Route Management** system establishes clear, unobstructed egress paths from every hostel floor and residential room to designated outdoor Assembly Points. In compliance with the National Building Code (NBC) Life Safety standards, each wing maintains approved Primary and Secondary evacuation routes.

---

## 2. Floor Plan Architecture & Egress Path Design
1. **Primary Route**: The most direct and accessible internal stairwell connecting residential corridors to exterior ground level doors.
2. **Secondary (Alternative) Route**: External fire escape stairs or opposite wing stairwell designed to provide safe escape if the primary path is compromised by smoke, fire, or debris.
3. **Emergency Panic Doors**: All exterior fire exit doors feature UL-listed panic push bars opening outward in the direction of travel, operating with zero latch keys or electronic dependencies.
4. **Signage & Emergency Lighting**: Photoluminescent exit directional arrows and battery-backed emergency LED lights illuminated for a minimum of 90 minutes during power outage.

---

## 3. Floor Clearance Procedure & Marshal Workflow
```
[Alarm Sounds]
       |
       v
[Evacuation Marshals Don High-Vis Vests]
       |
       v
[Floor Sweeping: Rapid Room Knock & Check]
       |-- Check Assistance Registry for Mobility-Impaired Occupants
       |-- Direct Residents to Nearest Safe Stairwell
       |-- Close Room Doors Behind (Contain Smoke/Heat)
       |
       v
[Clearance Status Update via HMS Mobile Portal]
       |-- Mark Floor Status: "In_Progress"
       |-- If Exit Blocked: Flag "Blocked" + Input Blocked Route Notes
       |-- When All Rooms Cleared: Mark "Completed"
       |
       v
[Marshal Departs Floor & Reports to Assembly Coordinator]
```

---

## 4. Designated Safe Assembly Points (Outdoor Safe Zones)
Assembly points are positioned at a safe distance exceeding 1.5 times building height, well clear of falling glass, overhead power lines, and emergency vehicle access routes:

| Assembly Code | Zone Name | Location Description | Capacity | Accessibility | Coordinator |
|:---|:---|:---|:---:|:---:|:---|
| `AP-NORTH-01` | Assembly Point Alpha | North Football Ground, 50m clear | 500 Persons | Fully Accessible | Chief Warden Anil |
| `AP-SOUTH-01` | Assembly Point Beta | South Basketball Courts, Main Gate 2 | 350 Persons | Fully Accessible | Senior Warden Priya |
| `AP-WEST-01` | Assembly Point Gamma | West Open Parking Courtyard | 250 Persons | Wheelchair Ramp | Security Sup. Rajesh |

---

## 5. Blocked Route Protocols & Dynamic Re-Routing
If an evacuation route is obstructed (e.g. dense smoke in East Stairwell):
1. Marshal inputs a Blocked Route Alert into HMS: `PATCH /api/v1/emergency-management/evacuation-progress/{id}` with `status = "Blocked"` and notes: *"East Stairwell smoke-filled at Floor 2 landing"*.
2. The Incident Commander immediately triggers an Emergency Broadcast update directing remaining occupants to the Western Fire Escape.
3. Turnstile override switches unlock all auxiliary bypass gates.
