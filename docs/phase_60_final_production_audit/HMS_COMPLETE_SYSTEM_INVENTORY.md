# HMS Complete System Inventory & Component Register

**Document ID**: HMS-AUD-60-02  
**Milestone**: M6.0 Master Production Audit  
**Verification Date**: 2026-11-19  
**Status**: VERIFIED & RECONCILED  

---

## 1. System Scale Overview

| Component Category | Measured Count | Operational State |
| :--- | :--- | :--- |
| **Database Relational Tables** | **701 Tables** | Active, WAL Mode, Foreign Keys Enforced |
| **Registered API Endpoints** | **1,532 OpenAPI Routes** | Validated via FastAPI Router |
| **Backend Router Modules** | **76 Python Modules** | Modular REST Endpoints |
| **Data Transfer Objects (DTOs)** | **75 Pydantic Schema Files** | Strict Field Validation |
| **Service Layer Modules** | **89 Business Logic Services** | Transactional Domain Services |
| **Pytest Automated Test Suites** | **140 Test Files** | 100% Pass Rate in Core Suites |
| **Canonical Stakeholder Roles** | **32 Unique Roles** | Enterprise RBAC Configured |
| **Configured Rooms** | **166 Rooms** | Verified Invariant |
| **Total Beds Inventory** | **321 Beds** | 250 Occupied / 71 Available |
| **User Directory** | **1,744 Users** | Active & Sample Directory Accounts |

---

## 2. Backend Modules Register (`backend/app/`)

### Core Routers (76 Modules)
- `admissions.py`, `allocations.py`, `attendance.py`, `leave.py`, `dashboard.py`, `fees.py`
- `infrastructure.py`, `departments.py`, `department_operations.py`, `governance.py`
- `accounting.py`, `budget_expense.py`, `hr.py`, `workforce.py`, `payroll.py`
- `procurement.py`, `assets.py`, `maintenance_management.py`, `housekeeping.py`, `laundry.py`
- `utilities.py`, `transport.py`, `portal.py`, `sports.py`, `documents.py`, `lost_found.py`
- `visitors.py`, `movement.py`, `security_devices.py`, `security_investigations.py`, `emergency.py`
- `mess.py`, `inventory.py`, `notifications.py`, `announcements.py`, `admin.py`, `medical.py`
- `workflow.py`, `tasks.py`, `events.py`, `tqm.py`, `compliance.py`, `analytics.py`, `reporting.py`
- `audit_governance.py`, `app_security.py`, `data_privacy.py`, `backup.py`, `database_optimization.py`
- `api_management.py`, `background_jobs.py`, `pwa_sync.py`, `observability.py`, `deployments.py`, etc.

### Background Workers & Schedulers
1. `curfew_monitor`: Night roll-call and gate closure sweep.
2. `notification_dispatch`: Multichannel push and email dispatcher.
3. `notification_queue_sweep`: Dead-letter queue retry processing.
4. `report_generation`: Asynchronous heavy report compiler.
5. `backup_execution`: Automated database snapshot creator.
6. `backup_verification`: Checksum and integrity validator.
7. `maintenance_sla_sweep`: Escalates overdue work orders.
8. `payment_reconciliation`: Reconciles gateway callbacks with invoices.
9. `search_sync`: Indexes updated records into global search caches.
10. `stuck_job_sweeper`: Reclaims stale running background tasks.
11. `event_dispatch`: Asynchronous pub/sub event router.
12. `system_health_check`: Real-time telemetry heartbeat collector.

---

## 3. Frontend & PWA Component Register (`frontend/`)

- **Core Views**: Single-page application shell (`index.html`) driven by Alpine.js and Tailwind CSS.
- **Role Switcher & Interactive Navigation**: Full modal switcher providing one-click perspective rendering across all 32 stakeholder views.
- **Telemetry Script**: `js/telemetry.js` providing Core Web Vitals monitoring and user interaction latency tracking.
- **PWA Service Worker**: `service-worker.js` with Cache-First strategy for static assets and Network-First with IndexedDB fallback for live APIs.
- **Web App Manifest**: `manifest.json` configured with standalone display, icons, and theme color `#1e293b`.
- **Offline Storage**: `js/offline-store.js` utilizing browser IndexedDB for offline transactions.

---

## 4. Documentation Index (`docs/`)

- 60 Phase-Specific Directories spanning `phase_01_audit` through `phase_60_final_production_audit`.
- Master User Manual: [`docs/HOSTEL_MANAGEMENT_SYSTEM_COMPLETE_MANUAL.md`](file:///c:/Users/nrgam/OneDrive/Documents/Desktop/Hostel%20Managment%20System%20TQM/docs/HOSTEL_MANAGEMENT_SYSTEM_COMPLETE_MANUAL.md).
