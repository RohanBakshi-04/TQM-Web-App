# Vehicle Gate Tracking & Parking Management

## 1. Overview
Campus vehicle management requires rigorous logging of registration numbers, driver credentials, vehicle types, entry/exit gates, and allocated parking zones (`parking_zones`, `parking_slots`, `gate_vehicles`, `parking_allocations`).

```mermaid
flowchart TD
    A[Vehicle Approaches Boom Barrier] --> B[Security Records Vehicle & Driver]
    B --> C{Parking Required?}
    C -->|Yes| D[Query Available Parking Slot in Zone]
    D --> E[Assign Slot & Increment Occupied Count]
    C -->|No - Drop-off| F[Issue Temporary Transit Pass]
    E --> G[Raise Barrier / Log Movement Entry]
    F --> G
    G --> H[Vehicle Departs]
    H --> I[Log Movement Exit & Auto-Release Slot]
```

## 2. Parking Zone & Slot Allocation
- **Zone Types**: `Visitor_Parking`, `Staff_Parking`, `Student_Parking`, `Commercial_Loading`, `Emergency_Only`.
- **Slot Types**: `Standard`, `Accessible`, `VIP`, `EV_Charging`, `Emergency`.
- **Occupancy Invariant**: When a slot is allocated, `parking_slots.is_occupied = 1` and `parking_zones.occupied_slots` increments. Upon departure, slot is released and zone counter decrements.

## 3. Vehicle Categories
- `Two_Wheeler`: Motorcycles, scooters, bicycles.
- `Car`: Visitor sedans, hatchbacks, SUVs, taxis.
- `Bus`: Institutional transit buses, excursion coaches.
- `Delivery_Vehicle`: Courier vans, food delivery bikes.
- `Commercial_Vehicle`: Heavy supply trucks, construction dumpers.
- `Service_Vehicle`: Campus maintenance buggies, utility repair vans.
- `Emergency_Vehicle`: Fire tenders, police PCRs, emergency ambulances.
