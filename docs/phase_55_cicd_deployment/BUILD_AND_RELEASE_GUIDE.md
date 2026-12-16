# Build, Packaging & Release Artifact Management Guide

## Overview
This guide defines the procedures for generating reproducible application releases, computing SHA-256 build artifact digests, validating client PWA assets, and registering releases in the institutional registry.

---

## 1. Release Packaging Procedure

1. **Tag the Target Commit**:
   ```bash
   git tag -a v2.5.0 -m "Release v2.5.0: Observability & System Health"
   ```
2. **Validate Static Web Assets**:
   - `frontend/manifest.json`: Confirms `standalone` mode and valid icons.
   - `frontend/service-worker.js`: Confirms versioned cache names (`hms-pwa-static-v2`).
   - `frontend/index.html`: Validates script inclusions and resource links.
3. **Compute Artifact Digest**:
   ```bash
   sha256sum frontend/service-worker.js frontend/manifest.json > build_artifacts.sha256
   ```
4. **Register in Release Registry**:
   - Dispatches `POST /api/v1/deployments/releases` with release metadata.

---

## 2. Release Registry Schema (`deployment_releases`)

```sql
CREATE TABLE deployment_releases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    release_id TEXT UNIQUE NOT NULL,
    version TEXT NOT NULL,
    git_commit_hash TEXT NOT NULL,
    git_branch TEXT NOT NULL,
    release_title TEXT NOT NULL,
    release_notes TEXT,
    schema_migration_version TEXT,
    build_artifact_hash TEXT,
    status TEXT DEFAULT 'RELEASED',
    created_by_user_id INTEGER,
    released_at TEXT NOT NULL
);
```

---

## 3. Promotion Pipeline

- **Staging Promotion**: Release is initially deployed to the staging environment and subjected to end-to-end integration tests.
- **Production Promotion**: Authorized release managers (`deployment.promote`) approve promotion to production after zero regressions are confirmed in staging.
