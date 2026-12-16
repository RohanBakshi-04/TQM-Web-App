# HMS Task Module Integration Guide

## 1. Non-Duplication Contract
The Centralized Task Engine acts as a cross-cutting service layer without copying or duplicating source-module entities:
- **Maintenance**: A maintenance work order retains its materials, parts, and cost records in `maintenance_work_orders`. A task record is generated with `source_module = 'Maintenance'`, `source_record_type = 'maintenance_work_order'`, and `source_record_id = order_id`.
- **Housekeeping**: Room cleaning logs reside in `cleaning_tasks`; task references track technician dispatch and quality inspection.
- **Procurement**: Purchase order items and quotes reside in `purchase_orders`; task references coordinate vendor inspection and warehouse receiving.
- **Security**: Detailed FIRs and evidence depositions reside in `security_incidents`; task references coordinate warden patrol checks.

---

## 2. Integration Code Example
```python
from backend.app.services.task_service import CentralizedTaskEngine
from backend.app.models.task_dto import TaskCreateDTO

task = CentralizedTaskEngine.create_task(
    TaskCreateDTO(
        title=f"Repair Electrical Socket Room {room_number}",
        description=complaint_details,
        category_code="Maintenance",
        source_module="Maintenance",
        source_record_type="maintenance_work_orders",
        source_record_id=work_order_id,
        source_reference=f"WO-{work_order_id}",
        priority="High",
        assigned_user_id=technician_user_id,
        requires_evidence=True
    ),
    current_user=warden_user
)
```

---

## 3. Bidirectional Status Synchronization
When a technician marks a task `Completed` in the Centralized Task Engine:
- The task transitions to `Awaiting_Verification`.
- The source module can inspect `task_records.status` to reflect active work progress.
- Once verified by the supervisor, the source work order can transition to `Closed`.
