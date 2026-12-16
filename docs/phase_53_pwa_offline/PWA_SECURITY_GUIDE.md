# PWA Security, Session & Identity Protection Guide

## Overview
Because Progressive Web Applications execute in local client environments with cached assets, stringent security boundaries must be maintained to prevent unauthorized data access, privilege escalation, or multi-tenant leakage.

---

## 1. Authentication & Token Verification

1. **Bearer Token Authentication**:
   - Every sync request to `/api/v1/pwa/sync` requires a valid Bearer JWT.
   - If a token expired while the user was offline, the client queues operations locally until the user re-authenticates.
   - Synchronization will not proceed anonymously.

2. **Server-Side Permission Validation**:
   - The user's role and RBAC permissions are revalidated by the server on each sync operation:
     - `pwa.view`: Required to retrieve reference data.
     - `pwa.sync`: Required to dispatch batches to `/api/v1/pwa/sync`.
     - `pwa.conflicts_manage`: Required to resolve conflicts.
   - An offline queue submitted by a revoked or downgraded user is rejected at the server level.

---

## 2. Multi-User Device Protection & Logout Purge

Shared workstations and mobile devices represent a risk if local IndexedDB stores persist across different user sessions:
- On `auth.logout()`:
  - `HMSOfflineStore.clearAll()` is executed.
  - Clears `offline_queue`, `cached_references`, `offline_drafts`, and `sync_conflicts`.
  - Removes all sensitive offline tokens and cache representations.
- Prevents subsequent users on the same device from inspecting the predecessor's drafts or operational records.

---

## 3. Exclusion of High-Risk Endpoints

Sensitive operational paths are never cached or allowed offline:
- Payment transactions, invoices, fee modifications.
- Student admission status changes, disciplinary decisions.
- Role assignments and administrative credential changes.
- Password change and multi-factor setup flows.
