# Continuous Integration (CI) Pipeline Guide

## Overview
The HMS Continuous Integration pipeline (`.github/workflows/ci.yml`) executes automated quality gates on every push and pull request to ensure that no defective code, unverified database migration, or security vulnerability enters the protected branches.

---

## 1. Pipeline Stages

```
[Trigger: Push / PR]
       |
       v
+-------------------------------------------------------+
| 1. Code Quality & Dependency Verification             |
|    - Verify dependency manifest (requirements.txt)    |
|    - Python compileall check (zero syntax errors)     |
+-------------------------------------------------------+
       |
       v
+-------------------------------------------------------+
| 2. Database Migration Validation                      |
|    - Validate migration script order                  |
|    - Verify PRAGMA foreign_key_check = 0 violations   |
|    - Confirm non-destructive expand-and-contract      |
+-------------------------------------------------------+
       |
       v
+-------------------------------------------------------+
| 3. Automated Test Gates & Regression                  |
|    - Execute unit tests                               |
|    - Execute API integration tests                    |
|    - Run security & audit suites                      |
|    - Confirm 100% test pass rate                      |
+-------------------------------------------------------+
       |
       v
+-------------------------------------------------------+
| 4. Artifact Packaging & Release Verification          |
|    - Validate PWA manifest & service worker           |
|    - Compute SHA-256 digests                          |
+-------------------------------------------------------+
```

---

## 2. Test Gate Rules

- **Zero Tolerance for Failures**: Any failed test in any suite aborts the pipeline immediately.
- **No Test Skipping**: Flaky tests must be investigated and remediated; silent skipping (`@pytest.mark.skip`) is prohibited for core institutional modules.
- **Invariant Preservation**: Automated test gates verify that the 7 system invariants (Cohort 250, Rooms 166, Occupied 250, Available 71, Total beds 321, Foreign keys 0, Integrity ok) remain valid after every test execution.
