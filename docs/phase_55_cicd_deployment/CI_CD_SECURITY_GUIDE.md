# CI/CD Security, Secrets & Access Control Guide

## Overview
Continuous integration and deployment pipelines operate with elevated privileges to access repository code, database instances, and production hosts. This guide details the security controls governing the CI/CD pipeline and deployment engine.

---

## 1. Secrets Management Policy

1. **Zero Plaintext Secrets in Version Control**:
   - Committing API keys, passwords, database credentials, or JWT signing keys to Git is strictly prohibited.
   - Pre-commit scanning and CI lint checks verify that `.env` files and private key patterns are excluded.
2. **Environment Variable Injection**:
   - Production secrets are injected exclusively via secure secret managers / environment variables at container launch.
3. **No Secret Exposure in Logs**:
   - The structured logging engine (`redact_sensitive_value`) automatically masks keys matching `secret`, `key`, `token`, `password`, or `jwt` in all build and deployment logs.

---

## 2. RBAC Permissions for Release Operations

| Permission Name | Required Roles | Permitted Actions |
| :--- | :--- | :--- |
| `deployment.view` | Super Admin, IT Admin, Hostel Admin | View releases, deployment logs, and pre-flight check outcomes. |
| `deployment.manage` | Super Admin, IT Admin | Register releases, trigger deployments to dev/staging, run pre-flight gates. |
| `deployment.promote`| Super Admin, IT Admin | Authorize promotion of staging releases to production. |
| `deployment.rollback`| Super Admin, IT Admin | Authorize and execute emergency release rollbacks. |

---

## 3. Pull Request Safety
- Untrusted pull requests from forks cannot access staging or production deployment secrets.
- Required status checks (linting, migration verification, automated test gates) must pass before merging is permitted.
