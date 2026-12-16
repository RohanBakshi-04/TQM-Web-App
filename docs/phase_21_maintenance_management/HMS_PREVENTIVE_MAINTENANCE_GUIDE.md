# Preventive Maintenance Guide (Module 4.6 - Phase 21)
## Enterprise Hostel Management System (HMS)

---

## 1. Executive Summary & Purpose

Preventive Maintenance (PM) is a proactive facility engineering protocol designed to systematically inspect, service, calibrate, and repair hostel infrastructure and physical equipment before breakdown or failure occurs.

In the HMS Enterprise Edition, Preventive Maintenance:
1. **Preserves Institutional Assets**: Protects capital investments across electrical panels, HVAC units, diesel generators, RO water purification plants, biometric access turnstiles, and fire suppression systems.
2. **Minimizes Operational Downtime**: Eliminates unexpected disruption to student hostel living conditions.
3. **Ensures Regulatory & Life-Safety Compliance**: Fulfills statutory requirements under the National Building Code (NBC), local fire department mandates, and electrical safety standards.
4. **Optimizes Lifecycle Expenditure**: Reduces high-cost emergency corrective repairs by maintaining consistent operational efficiency.

---

## 2. Supported Frequencies & Scheduling Rules

The PM engine supports standard industrial recurrence frequencies:

| Recurrence Frequency | Typical Application | Inspection Interval | Auto-Lead Horizon |
| :--- | :--- | :--- | :--- |
| **Daily** | Water pump pressure checks, kitchen gas leak checks, server room temperature | 24 Hours | 1 Day |
| **Weekly** | Hostel block generator test run, RO water TDS testing, perimeter security lighting | 7 Days | 2 Days |
| **Monthly** | Lift/Elevator safety test, fire extinguisher pressure gauge, air conditioner filter cleaning | 30 Days | 5 Days |
| **Quarterly** | Solar water heating descaling, deep pest control, electrical distribution board thermography | 90 Days | 7 Days |
| **Half-Yearly** | Water overhead tank disinfection, lightning arrester ground resistance test | 180 Days | 14 Days |
| **Annually** | Transformer oil breakdown test, structural audit, boiler annual statutory inspection | 365 Days | 30 Days |
| **Custom** | Equipment run-hours based, seasonal pre-monsoon waterproofing, custom day intervals | Configurable | Configurable |

---

## 3. Idempotent Work Order Generation & Anti-Duplicate Mechanism

Preventive maintenance schedules generate work orders automatically via the engine endpoint:
`POST /api/v1/maintenance/preventive-plans/{plan_id}/run` or the system-wide batch runner `POST /api/v1/maintenance/preventive-plans/run-due`.

### Idempotency Invariants:
1. **Lookahead Window**: Evaluates `next_schedule_date <= target_date`.
2. **Anti-Duplicate Check**: Before generating a new work order, the engine checks:
   ```sql
   SELECT id FROM work_orders 
   WHERE preventive_plan_id = ? 
     AND status IN ('Draft', 'Scheduled', 'Assigned', 'In_Progress', 'On_Hold', 'Awaiting_Parts')
   ```
   If an open work order already exists for the plan, the engine flags `Work order already pending` and skips generation without failure.
3. **Next Date Calculation**:
   Upon successful work order generation or manual execution:
   - `Daily`: Current date + 1 day
   - `Weekly`: Current date + 7 days
   - `Monthly`: Current date + 30 days
   - `Quarterly`: Current date + 90 days
   - `Half-Yearly`: Current date + 180 days
   - `Annually`: Current date + 365 days
   - `Custom`: Current date + custom interval days

---

## 4. Postponement & Schedule Adjustment Protocol

Facility administrators can postpone scheduled preventive maintenance when operational conditions require it (e.g., student examinations, severe weather, public holidays).

### Postponement Rules:
- Endpoint: `POST /api/v1/maintenance/preventive-plans/{plan_id}/postpone`
- Parameters:
  - `new_schedule_date`: Must be strictly in the future (`> today`).
  - `reason`: Mandatory non-empty string explaining why maintenance is deferred.
- Auditing: Generates an immutable entry in `maintenance_audit_logs` recording:
  - `action`: `Preventive_Plan_Postponed`
  - `performed_by`: User ID of supervisor
  - `details`: Old date, new date, postponement justification

---

## 5. Standard Operating Procedures (SOP) & Checklists

Every preventive maintenance plan is linked to a standardized, reusable `maintenance_checklists` record.

### Example: Quarterly HVAC Preventive Checklist
1. Inspect compressor refrigerant suction and discharge pressures (`Check`).
2. Measure blower motor operating current and compare against rated FLA (`Measurement`, 4.5A - 6.2A).
3. Wash electrostatic air filters and disinfect evaporator coils (`Visual`).
4. Test condensate drain line flow and verify absence of stagnant water (`Check`).
5. Measure air supply temperature differential ($\Delta T \ge 10^\circ\text{C}$) (`Measurement`).

Any failure on a critical checklist item prevents closure of the resulting work order until resolved or explicitly overridden with documented authorization.
