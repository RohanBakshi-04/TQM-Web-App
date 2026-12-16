# Emergency Release Rollback Runbook

## Overview
This runbook defines the emergency operational procedure for rolling back an unhealthy or regressed application release to a previously verified stable release.

---

## 1. Rollback Criteria & Authorization

A rollback must be authorized by an IT Administrator (`role 22`) or Super Admin (`role 1`) with `deployment.rollback` permission when:
1. `CRITICAL` alert triggers on core database connectivity or unhandled exceptions.
2. API error rate exceeds 15% across major stakeholder routes.
3. Post-deployment smoke tests detect severe regression in student movement, fees, or attendance.

---

## 2. Controlled Rollback Procedure

### Step 1: Submit Rollback Request
Execute via API or Management Console:
```json
POST /api/v1/deployments/rollback
{
  "deployment_id": "dep_20261119_abc12345",
  "target_version": "v2.4.0",
  "reason": "Elevated latency detected on room allocation endpoints post-release",
  "strategy": "EXPAND_CONTRACT",
  "confirmation": true
}
```

### Step 2: Automated Rollback Execution
1. The rollback engine records a rollback incident in `deployment_rollback_events`.
2. Marks the failed deployment status as `ROLLED_BACK`.
3. Activates the target release code (`v2.4.0`).
4. Re-evaluates post-rollback health checks against `/api/v1/observability/health/dependencies`.
5. Records the restoration deployment as `SUCCESS`.

---

## 3. Database Safety During Rollback

- **Zero Data Deletion**: Application code rollback does not drop tables or columns created by recent migrations.
- **Additive Compatibility**: Because database migrations follow the expand-and-contract policy, previously active application versions continue operating cleanly over the expanded schema.
- **No Manual SQL Drops**: Do not manually drop columns or tables during emergency rollbacks.
