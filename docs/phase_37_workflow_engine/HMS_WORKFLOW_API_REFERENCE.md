# HMS Workflow API Reference (FastAPI Endpoints)

## 1. Overview
All Phase 37 workflow operations are exposed under the `/api/v1/workflow` routing prefix in `backend/app/routers/workflow.py`.

---

## 2. API Endpoints Table

| Method | Endpoint | Description | Permission Required |
|:---|:---|:---|:---|
| `POST` | `/api/v1/workflow/definitions` | Create a new workflow definition | `manage_workflow_definitions` |
| `GET` | `/api/v1/workflow/definitions` | List all workflow definitions | `view_workflow_definitions` |
| `GET` | `/api/v1/workflow/definitions/{id}` | Get workflow definition with steps | `view_workflow_definitions` |
| `PUT` | `/api/v1/workflow/definitions/{id}` | Update definition & bump version | `manage_workflow_definitions` |
| `GET` | `/api/v1/workflow/templates` | List pre-packaged workflow templates | `view_workflow_definitions` |
| `POST` | `/api/v1/workflow/instances` | Initiate a new workflow instance | `initiate_workflows` |
| `GET` | `/api/v1/workflow/instances/{id_or_code}` | Get instance details & step progress | `view_workflow_instances` |
| `POST` | `/api/v1/workflow/instances/{id}/decision`| Submit approval, rejection, or return | `approve_workflow_steps` |
| `POST` | `/api/v1/workflow/instances/{id}/resubmit`| Resubmit returned instance | `initiate_workflows` |
| `GET` | `/api/v1/workflow/inbox` | Pending approval inbox for user | Authenticated |
| `POST` | `/api/v1/workflow/delegations` | Create temporary delegation window | `manage_workflow_delegations` |
| `GET` | `/api/v1/workflow/delegations` | List active & past delegations | Authenticated |
| `POST` | `/api/v1/workflow/delegations/{id}/revoke`| Revoke active delegation | `manage_workflow_delegations` |
| `POST` | `/api/v1/workflow/reassign` | Reassign pending task to new user | `manage_workflow_definitions` |
| `POST` | `/api/v1/workflow/authority-rules` | Create authority limit rule | `manage_workflow_authority` |
| `GET` | `/api/v1/workflow/authority-rules` | List authority matrix rules | `manage_workflow_authority` |
| `GET` | `/api/v1/workflow/dashboard/metrics` | Real-time workflow KPI metrics | `view_workflow_analytics` |
| `GET` | `/api/v1/workflow/reports/{report_type}` | Analytical reports (SLA, SoD, Bottlenecks)| `view_workflow_analytics` |
