# Module 4.9: Utilities, Electricity, Water & Facility Consumption Management
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-01*  
*Prompt Reference: Prompt 24/60*  
*Target Audience: Facilities Directors, Chief Engineers, Maintenance Managers, Accountants, Hostel Administrators*

---

## 1. Executive Summary & Purpose

The **Utilities, Electricity, Water & Facility Consumption Management Module** (Module 4.9 / Phase 24) establishes a centralized, high-precision telemetry, audit, and financial accounting framework for institutional resources across all campus facilities. Built upon a 13-table normalized relational schema and enterprise REST microservice layer, the module tracks:

1. **Multi-Utility Master Catalog**: Grid electricity, municipal water, borewell water, private water tankers, commercial LPG cylinders, diesel fuel for back-up generators, rooftop solar PV generation, and vehicle petrol.
2. **Flexible Tariff Engines**: Flat-rate, tiered slab-based (block rate), and time-of-use tariffs, supporting fixed demand charges, municipal surcharges, and statutory goods & services taxes (GST) recorded in integer paise ($1\text{ INR} = 100\text{ paise}$).
3. **Hierarchical Meter Infrastructure**: Tree-structured meter hierarchy connecting campus main incomers to distribution transformers, hostel panels, floor distribution boards, and individual room submeters.
4. **Meter Reading Verification & Rollover Handling**: Support for multi-digit dial rollovers, instrument transformer multipliers (CT/PT ratios), photo evidence attachments, supervisor verification workflows, and immutable audit logs.
5. **Real-Time Anomaly & Leakage Detection**: Statistical baseline deviation checks, negative consumption traps, overnight excess alerts, and automated dispatch of corrective maintenance work orders into Prompt 21 facilities queues.
6. **Auxiliary Energy & Water Logistics**: Water tanker deliveries with volume/cost tracking, diesel generator run logs with fuel-to-power generation efficiency metrics ($\text{kWh/Litre}$), and solar PV rooftop generation logs with grid feed-in tracking.
7. **Institutional Utility Billing & Settlement**: Centralized provider bill registration, line-item audits, verification approvals, payment settlement tracking, and multi-entity cost allocations across hostel wings, floors, and departments.
8. **Resource Conservation & ESG Governance**: Target consumption caps, budget limits, historical monthly trends, and an executive telemetry dashboard.

---

## 2. Architectural Blueprint

The module follows the enterprise clean architecture established throughout the HMS platform:

```mermaid
flowchart TD
    subgraph Data Layer [SQLite3 Normalized Storage (13 Tables)]
        UT[utility_types]
        TF[utility_tariffs]
        UM[utility_meters]
        MR[utility_meter_replacements]
        RD[utility_meter_readings]
        AN[utility_anomalies]
        WD[utility_water_deliveries]
        GL[utility_generator_logs]
        SL[utility_solar_generation_logs]
        UB[utility_bills]
        CA[utility_cost_allocations]
        CT[utility_conservation_targets]
        AL[utility_audit_logs]
    end

    subgraph Service Layer [utility_service.py]
        S_Tariff[Tariff Engine & Slab Calculator]
        S_Meter[Meter Lifecycle & Hierarchy Manager]
        S_Reading[Reading Ingestion, Rollover & Multiplier Logic]
        S_Anomaly[Anomaly Engine & Work Order Dispatcher]
        S_Logistics[Water, Diesel & Solar Logs Manager]
        S_Bill[Billing Settlement & Cost Allocator]
        S_Dash[Telemetry & KPI Aggregator]
    end

    subgraph API Router [utilities.py]
        R_Types["/types"]
        R_Tariffs["/tariffs"]
        R_Meters["/meters"]
        R_Readings["/readings"]
        R_Anom["/anomalies"]
        R_Aux["/water, /generator, /solar"]
        R_Bills["/bills & /allocations"]
        R_Dash["/dashboard & /targets"]
    end

    subgraph Integrations [Cross-Module Handshakes]
        P21[Prompt 21: Corrective Maintenance Work Orders]
        P20[Prompt 20: Generator & Solar Fixed Assets]
        P14[Prompt 14/15: General Ledger & Vendor Payments]
        P08[Prompt 08: Infrastructure Rooms & Hostels]
    end

    UT --> S_Tariff
    TF --> S_Tariff
    UM --> S_Meter
    MR --> S_Meter
    RD --> S_Reading
    AN --> S_Anomaly
    WD --> S_Logistics
    GL --> S_Logistics
    SL --> S_Logistics
    UB --> S_Bill
    CA --> S_Bill
    CT --> S_Dash
    AL --> S_Reading

    S_Anomaly --> P21
    S_Meter --> P20
    S_Meter --> P08
    S_Bill --> P14

    S_Tariff --> R_Tariffs
    S_Meter --> R_Meters
    S_Reading --> R_Readings
    S_Anomaly --> R_Anom
    S_Logistics --> R_Aux
    S_Bill --> R_Bills
    S_Dash --> R_Dash
```

---

## 3. Core Operational Workflows

### 3.1 Meter Reading Ingestion & Dial Rollover Protocol
1. **Direct Ingestion**: A technician records the current dial reading via `/api/v1/utilities/readings`.
2. **Rollover Detection**: If the reading value is smaller than the prior reading, the system inspects `is_rollover`:
   - If `is_rollover = True`, consumption is computed via the dial rollover formula:
     $$\text{Consumption} = [(\text{Rollover Limit} - \text{Previous Reading}) + \text{Current Reading}] \times \text{Multiplier}$$
   - If `is_rollover = False`, the system flags an `Unexpected_Drop` anomaly and suppresses erroneous consumption.
3. **Multiplier Adjustment**: Instrument transformers (CT ratio $\times$ PT ratio) are automatically factored into the effective consumption.
4. **Verification Status**: Reading is saved with `verification_status = 'Pending'`. Facilities managers review and approve via `/readings/{id}/verify`.
5. **Authorized Corrections**: Administrative corrections are strictly audited via `/readings/{id}/correct`, updating the reading, recalculating consumption, and recording an immutable record in `utility_audit_logs`.

### 3.2 Anomaly Detection & Poka-Yoke Work Order Dispatch
1. **Automated Baselines**: When a reading exceeds $200\%$ of historical baseline, an anomaly record is immediately created in `utility_anomalies`.
2. **Manual Anomaly Flagging**: Field inspections flagging burst pipes or excessive overnight flow submit anomaly records (`Sudden_Spike`, `Water_Leak_Suspected`).
3. **Closed-Loop Maintenance Dispatch**: Marking `dispatch_maintenance = True` automatically generates a **Corrective** work order in Prompt 21 (`work_orders`) with `severity = 'High'`, `status = 'Assigned'`, and links `maintenance_work_order_id` for automated status tracking.

### 3.3 Water Deliveries, Generator Runs & Solar Generation
- **Water Deliveries**: Records water tankers received from private vendors, logging kilolitres, vehicle registrations, delivery challans, and cost in paise.
- **Generator Logs**: Captures run hours, diesel litres consumed, electrical units generated ($\text{kWh}$), and computed fuel efficiency ($\text{kWh/Litre}$).
- **Solar PV Logs**: Tracks solar rooftop gross generation, self-consumption within hostel facilities, and clean units exported back to the state electricity grid.

### 3.4 Institutional Utility Bills & Cost Allocation
- **Bill Registration**: Utility provider bills are captured with consumption units, base energy charges, fixed demand charges, taxes, and due date.
- **Cost Allocation**: Institutional master bills can be apportioned across hostels, wings, floors, or departments using four flexible distribution methods:
  1. `Submeter_Reading`: Proportional to verified submeter consumption.
  2. `Fixed_Percentage`: Custom percentage distribution (e.g., $60\%$ Floor 1, $40\%$ Floor 2).
  3. `Floor_Area`: Apportioned by occupied square footage.
  4. `Occupancy_Beds`: Apportioned by resident student bed count.
- **Settlement**: Recording payment logs transaction references (`TXN-NEFT-...`), transitions payment status to `Paid`, and prepares accounting reconciliation.
