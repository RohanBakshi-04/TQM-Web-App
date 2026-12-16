# Multi-Gate Entry, Exit & Movement Tracking

## 1. Overview & Topologies
Campus perimeters feature diverse physical gate configurations. Module 4.16 models each gate explicitly (`campus_gates`) and logs all transitions (`gate_movements`).

```mermaid
flowchart TD
    subgraph Campus Perimeter
        G1[Gate 1: Main Campus Entrance - Pedestrian & Vehicle]
        G2[Gate 2: North Logistics Gate - Heavy Vehicles]
        G3[Gate 3: East Pedestrian Turnstiles - RFID/QR]
        G4[Gate 4: Hostel Block A Gate - Internal Barrier]
    end

    V[Visitor / Vehicle / Contractor / Delivery] -->|Scans / Verified at Any Gate| GM[gate_movements Table]
    GM --> DB[(Central Database Engine)]
```

## 2. Gate Types Supported
- **Main_Gate**: Mixed pedestrian and light vehicle ingress/egress.
- **Pedestrian_Turnstile**: High-throughput automated turnstiles for badge/QR tap.
- **Vehicle_Gate**: Boom-barrier automated gates for cars, buses, and supply trucks.
- **Service_Gate**: Dedicated gates for maintenance teams, waste disposal, and utility tankers.
- **Hostel_Gate**: Secondary inner barriers restricting entry into residential hostel quads.

## 3. Database Schema
- Table: `campus_gates`
  - `id`: INTEGER PRIMARY KEY AUTOINCREMENT
  - `gate_code`: TEXT UNIQUE NOT NULL
  - `gate_name`: TEXT NOT NULL
  - `gate_type`: TEXT CHECK(Main_Gate, Pedestrian_Turnstile, Vehicle_Gate, Service_Gate, Hostel_Gate)
  - `is_vehicle_accessible`: INTEGER DEFAULT 0
  - `is_active`: INTEGER DEFAULT 1

- Table: `gate_movements`
  - `id`: INTEGER PRIMARY KEY AUTOINCREMENT
  - `movement_reference`: TEXT UNIQUE NOT NULL (MOV-YYYYMMDD-XXXX)
  - `gate_id`: INTEGER NOT NULL REFERENCES campus_gates(id)
  - `entity_type`: TEXT CHECK(Visitor, Vehicle, Contractor, Delivery, Group_Attendee)
  - `entity_reference_id`: INTEGER NOT NULL
  - `direction`: TEXT CHECK(Entry, Exit)
  - `security_officer_id`: INTEGER NOT NULL REFERENCES users(id)
  - `verification_method`: TEXT CHECK(QR_Scan, RFID_Tap, Manual_Desk, ANPR_Visual)
  - `entry_decision`: TEXT CHECK(Allowed, Denied)
  - `denial_reason`: TEXT
