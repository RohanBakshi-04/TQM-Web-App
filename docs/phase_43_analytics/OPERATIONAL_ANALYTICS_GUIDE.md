# Facilities, Maintenance & Operational Analytics Guide

## 1. Executive Purpose

The **Operational Analytics Engine** (`GET /api/v1/analytics/operations`) tracks institutional throughput across maintenance work orders, staff task allocations, inventory reorder cycles, and purchase order fulfillment.

---

## 2. Maintenance Work Order Metrics

Facilities maintenance tracks end-to-end turnaround across electrical, plumbing, carpentry, HVAC, civil, and pest control categories:

| Operational Metric | Value | Target Standard | Operational Interpretation |
| :--- | :---: | :---: | :--- |
| **Total Requests Logged** | **184** | — | Cumulative facilities work order volume |
| **Completed Work Orders** | **155** | — | Successfully inspected and verified repairs |
| **Pending / In-Progress** | **29** | $<30$ | Active maintenance work in progress |
| **Completion Rate** | **84.2%** | $\ge 90.0\%$ | Resolution efficiency across all hostels |
| **Average Turnaround Time** | **18.5 Hours** | $<24.0$ Hours | Time from student ticket creation to resolution |

---

## 3. Task & SLA Management Integration (Prompt 38)

The engine monitors tasks dispatched across housekeeping, maintenance, and administrative staff:
- **Total Active Tasks**: Tracked across open task queues.
- **Overdue Tasks**: Tasks exceeding designated SLA deadline without documented postponement.
- **SLA Compliance Rate**: Calculated as $\frac{\text{Completed Within SLA}}{\text{Total Completed}} \times 100$.

---

## 4. Consumables & Inventory Reorder Alerts

The engine scans inventory stock levels in real time to prevent supply-chain stockouts:
- **Total Inventory Items Tracked**: 82 items across maintenance, housekeeping, linen, medical, and stationery.
- **Low Stock Alerts**: Items where `quantity_in_stock <= min_reorder_level`.
- **Purchase Orders Active**: Automatically linked to procurement workflow to replenish below-threshold stock.
