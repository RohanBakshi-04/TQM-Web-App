# Production Deployment Runbook & Standard Operating Procedure

## Overview
This runbook provides step-by-step operating instructions for deploying a tested software release into the live production environment.

---

## 1. Pre-Deployment Preparation (T - 60 minutes)

1. **Verify Release Candidate in Staging**:
   - Ensure the release candidate has executed cleanly in the staging environment.
   - Confirm all 56 multi-phase regression suites passed with 0 failures.
2. **Execute Pre-Flight Checks**:
   - Call `POST /api/v1/deployments/preflight` with `environment: "production"`.
   - Confirm `overall_status == "PASS"`.
3. **Verify Automated Database Backup**:
   - Verify that an automated database snapshot exists within the last 2 hours.
   - Run manual backup snapshot if needed.
4. **Notify Stakeholders**:
   - Post an administrative advisory informing staff of the deployment window.

---

## 2. Deployment Execution (T - 0)

1. **Trigger Deployment**:
   - Via GitHub Actions: Select `deploy.yml`, select environment `production`, and input release tag (e.g., `v2.5.0`).
   - Via REST API:
     ```json
     POST /api/v1/deployments/deploy
     {
       "release_id": "rel_v2_5_0_observability",
       "environment": "production",
       "run_preflight": true,
       "run_post_health": true
     }
     ```
2. **Monitor Deployment Logs**:
   - Check `deployment_history` record for status transition from `IN_PROGRESS` to `SUCCESS`.

---

## 3. Post-Deployment Verification (T + 15 minutes)

1. **Verify Liveness and Readiness**:
   - Query `GET /api/v1/observability/health/liveness` -> HTTP 200.
   - Query `GET /api/v1/observability/health/readiness` -> HTTP 200 (database connected).
2. **Verify 11 Subsystem Dependencies**:
   - Query `GET /api/v1/observability/health/dependencies` -> `overall_status == "HEALTHY"`.
3. **Verify PWA Service Worker & Static Assets**:
   - Confirm `/manifest.json` and `/service-worker.js` load with HTTP 200 and version `hms-pwa-static-v2`.
4. **Sign-Off & Close Deployment Window**:
   - Record formal sign-off in `deployment_history`.
