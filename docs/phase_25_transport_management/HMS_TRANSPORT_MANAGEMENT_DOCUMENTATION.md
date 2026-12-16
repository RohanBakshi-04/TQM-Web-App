# Enterprise Transport, Vehicle, Driver, Route & GPS Management System (Module 4.10)
## Comprehensive Architectural Specification & Operational Reference Manual

---

### 1. Executive Summary & Module Overview

The **Transport, Vehicle, Driver, Route & GPS Management Module** (Module 4.10 / Phase 25) establishes a high-reliability, multi-campus transit infrastructure for the Hostel Management System (HMS) Enterprise Edition v2.4.0. Designed to handle student commuting, staff transit, emergency medical evacuations, guest movements, and institutional logistics, this system orchestrates physical mobility while enforcing strict safety compliance, algorithmic capacity bounds, and live telemetry tracking.

Key architectural pillars include:
1. **Multi-Category Transport Services Master**: Unified catalog supporting 8 operational categories (`Student_Transport`, `Staff_Transport`, `Hostel_Shuttle`, `Campus_Shuttle`, `Emergency_Transport`, `Administrative_Transport`, `Institutional_Logistics`, `Other`).
2. **Vehicle Fleet Registry & Fixed Asset Integration**: Bidirectional sync with Prompt 20 Fixed Asset register (`fixed_assets`), lifecycle tracking, odometer tracking, and real-time operational status transitions (`Available`, `Assigned`, `On_Trip`, `Under_Maintenance`, `Out_Of_Service`, `Restricted`, `Retired`).
3. **Driver & Attendant Workforce Management**: Integrated with Prompt 16 HR records (`employee_profiles`) and `users`, licensing categories (`LMV`, `HMV`, `HGMV`, `Commercial_Passenger`, `Special_Hazardous`), RTO verification status, and real-time duty status.
4. **Route Planning & Stop Sequence Engine**: Ordered route networks with geocoded coordinates, scheduled time offsets, distance calculation, and route capacity ceilings.
5. **Capacity-Constrained Student Allocation**: Automated seat allocation with instant bus pass issuance, automated waitlisting when route capacity is reached, and billing integration in integer paise ($1\text{ INR} = 100\text{ paise}$).
6. **On-Demand Booking Request Engine**: Multi-tiered requisition workflows with approval gates, preserving backward compatibility with legacy `transport_requisitions` (43 rows).
7. **Pre-Trip Safety Gate & Inspection Checklists**: Standardized mechanical checklists (tyres, brakes, lights, mirrors, seatbelts, emergency equipment). Critical failures automatically flag the vehicle as `Under_Maintenance` and prevent trip dispatch.
8. **Trip Execution & Attendance Manifest**: Real-time departure/arrival logging, passenger boarding attendance via QR pass scanning, and odometer synchronization.
9. **Provider-Independent GPS Telemetry Adapter**: Real-time coordinate ingestion supporting `Generic_HTTP`, `Traccar`, `Teltonika`, `Queclink`, and `AIS140`. Non-negotiable safety invariant: **never fake GPS data**; vehicles without live tracking strictly report `Unavailable`.
10. **Geofencing & Movement Auditing**: Circular and polygon geofences with Haversine distance detection for entry/exit events and unauthorized stop auditing.
11. **Regulatory Document Expiry & Renewal Alerts**: Centralized storage for Registration Certificates, Insurance, Fitness Certificates, Pollution Under Control (PUC), and Road Tax with 30-day proactive alerts.
12. **Fuel Analytics & Operating Expenses**: Precision fuel tracking with automated consumption efficiency ($\text{km/L}$) and expense tracking (tolls, parking, repairs) in integer paise.
13. **Safety Incidents & Maintenance Dispatch**: Severity-rated incident management with automated corrective work order dispatch to Prompt 21 Facilities Maintenance (`work_orders`).
14. **Executive KPI Dashboard**: Centralized telemetry, fleet availability, active trips, compliance status, and operating financial metrics.

---

### 2. Architectural Blueprint & Data Flow

```mermaid
flowchart TD
    subgraph Admin_Portal["Transport Administration"]
        TS[Transport Services] --> VF[Vehicle Fleet Registry]
        DM[Driver Management] --> VF
        RM[Route & Stop Sequencer] --> SA[Student Allocations]
        BR[Booking Requests] --> TE[Trip Execution Engine]
    end

    subgraph Operations["Real-Time Operations"]
        TE --> PI[Pre-Trip Safety Checklist]
        PI -- Pass --> TD[Trip Departure & Dispatch]
        PI -- Fail --> WO[Prompt 21 Work Order Dispatch]
        TD --> BM[Boarding & QR Manifest]
        TD --> TC[Trip Completion & Odometer Update]
    end

    subgraph Telemetry["GPS & Compliance Engine"]
        GPS[GPS Devices & Feeds] --> TA[Provider-Independent Telemetry Adapter]
        TA --> GF[Geofence Entry/Exit Evaluator]
        TA --> LL[Live Location & Freshness Auditor]
        VD[Document Vault] --> EA[30-Day Expiry Alert Service]
        FL[Fuel & Expense Logs] --> FA[Fuel Efficiency & Paise Ledger]
        INC[Incident Reporter] --> WO
    end

    VF --> ASSET[Prompt 20 Fixed Assets]
    DM --> HR[Prompt 16 Employee Profiles]
    SA --> FIN[Prompt 11 Fee Billing]
```

---

### 3. Core Operational Workflows

#### 3.1 Vehicle Onboarding & Fixed Asset Linkage
When a vehicle is added to the fleet, the system automatically checks whether an existing `asset_id` is supplied. If omitted, the service creates a corresponding record in `fixed_assets` under `classification = 'Vehicle'` and `category_id = 10` (Campus Transport & Utility Vehicles), preserving asset capitalization history and depreciation schedules.

#### 3.2 Pre-Trip Safety Enforcement Gate
Before any scheduled or requisition trip can move to `In_Progress`, an authorized supervisor or driver must submit a vehicle inspection checklist. If any critical item (e.g. brakes, tyres, steering) is defective or marked `Failed`, the vehicle is immediately moved to `Under_Maintenance`, the trip departure is blocked, and an automated alert is routed to workshop management.

#### 3.3 Truthful Telemetry Ingestion
Adhering to strict enterprise safety standards, the telemetry layer distinguishes between:
- **Connected (Live)**: GPS fix received within the last 15 minutes.
- **Connected (Stale)**: Last known coordinates are older than 15 minutes.
- **Unavailable**: Vehicle has no GPS hardware or telemetry stream.
Coordinates and speeds are never synthesized or extrapolated.
