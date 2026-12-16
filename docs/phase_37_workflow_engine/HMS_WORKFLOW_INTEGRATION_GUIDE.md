# HMS Workflow Module Integration Guide

## 1. Integrating Host Modules with the Universal Workflow Engine
Any business module (Leave, Maintenance, Procurement, Grievances, Fee Concession) can integrate with the Universal Workflow Engine through a simple 3-step contract:

### Step 1: Register Workflow Definition or Template
Define the workflow code (e.g. `WF-STUDENT-LEAVE`) and its step hierarchy via `create_workflow_definition` or migration seeding.

### Step 2: Trigger Instance on Event
In the host module's service method:
```python
from backend.app.services.workflow_service import UniversalWorkflowEngine
from backend.app.models.workflow_dto import WorkflowInitiateDTO

instance = UniversalWorkflowEngine.initiate_workflow(
    WorkflowInitiateDTO(
        workflow_code="WF-STUDENT-LEAVE",
        entity_type="LEAVE_APPLICATION",
        entity_id=leave_record_id,
        priority="Normal",
        context_data={
            "days_requested": 3,
            "leave_type": "Medical",
            "hostel_id": 1
        }
    ),
    current_user=student_user
)
# Store instance["tracking_code"] or instance["id"] in the host module table
```

### Step 3: Listen or Query Status
The host module can query status at any time:
```python
details = UniversalWorkflowEngine.get_workflow_instance(tracking_code)
if details["status"] == "Approved":
    # Fulfill leave application
```

---

## 2. Backward Compatibility with Legacy Workflows
Legacy workflow endpoints remain 100% active and functional:
- Grievance hearings & inquiries (`/grievances`, `/hearings`, `/witnesses`, `/atr`, `/appeals`)
- No Dues clearance (`/no-dues`)
- Escalations (`/sla/escalations`)
Existing frontend screens continue interacting seamlessly without breaking changes.
