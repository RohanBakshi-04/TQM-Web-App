# Git Branching, Tagging & Release Policy

## Overview
This document establishes the official source code management conventions, branch topology, commit standards, and tagging protocols for the Hostel Management System repository.

---

## 1. Branch Topology

```
main (Production Releases, Protected)
  ^
  | Pull Request with Test Gates & 2 Approvals
staging (Pre-Production Staging & User Acceptance Testing)
  ^
  | Merge
develop (Integration Branch)
  ^
  |-- feature/m440-cicd-pipeline
  |-- fix/room-occupancy-sync
  +-- refactor/audit-logger
```

### Branch Roles
- `main`: Production-ready, deployable code only. Every merge to `main` must carry a corresponding Git tag (`vX.Y.Z`). Direct pushes are blocked via branch protection.
- `staging`: Pre-release testing environment mirroring production configuration.
- `develop`: Primary development integration branch.
- `feature/<name>`: Feature development branches branched from `develop`.
- `fix/<issue-name>`: Bug fixes and remediations branched from `develop` or hotfixed from `main`.

---

## 2. Commit Message Standards (Conventional Commits)

Commit messages must adhere to the structured format:
`<type>(<scope>): <short description>`

### Valid Types:
- `feat`: A new user-facing or backend capability.
- `fix`: A bug fix or defect correction.
- `docs`: Documentation updates only.
- `style`: Formatting, missing semicolons, whitespace.
- `refactor`: Code change that neither fixes a bug nor adds a feature.
- `perf`: Code change that improves response time or reduces memory consumption.
- `test`: Adding or correcting tests.
- `chore`: Build process, dependencies, or toolchain changes.

---

## 3. Semantic Versioning & Release Tagging

The HMS follows [Semantic Versioning 2.0.0](https://semver.org/):
`v<MAJOR>.<MINOR>.<PATCH>`

- **MAJOR**: Incompatible architectural changes or substantial institutional redesigns.
- **MINOR**: Backward-compatible new modules, features, or schema additions (e.g., `v2.4.0` -> `v2.5.0`).
- **PATCH**: Backward-compatible bug fixes and quality patches (e.g., `v2.5.0` -> `v2.5.1`).

All releases are tagged via Git:
```bash
git tag -a v2.5.0 -m "Release v2.5.0: Observability, System Health & Prometheus Metrics"
git push origin v2.5.0
```
