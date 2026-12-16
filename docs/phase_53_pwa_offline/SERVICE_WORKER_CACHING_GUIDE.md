# Service Worker Caching & Lifecycle Guide

## Overview
The HMS service worker (`frontend/service-worker.js`) manages precaching of essential UI shells, runtime caching of reference datasets, and strict security exclusions for sensitive transaction paths.

---

## 1. Cache Versioning

The cache names are explicitly versioned to guarantee atomic upgrades and avoid stale asset contamination:
- **Static Cache**: `hms-pwa-static-v2`
- **Runtime Cache**: `hms-pwa-runtime-v2`

When a new service worker is installed:
1. `install` event triggers precaching of all core static assets.
2. `skipWaiting()` promotes the new worker immediately.
3. `activate` event purges obsolete cache versions (`v1`, previous builds) via `caches.keys()`.
4. `clients.claim()` assumes control of all active tabs without requiring user refresh.

---

## 2. Precaching Strategy

Core application shell assets are pre-loaded during the `install` phase:
- `/` (Home root)
- `/index.html`
- `/css/styles.css`
- `/js/app.js`
- `/js/api.js`
- `/js/offline-store.js`
- `/manifest.json`

---

## 3. Runtime Caching & Stale-While-Revalidate

For non-sensitive GET reference APIs, the service worker applies a **Stale-While-Revalidate** strategy:
- Serves the cached response immediately for sub-millisecond offline renders.
- Asynchronously queries the network and updates the runtime cache with fresh data.
- Enabled for:
  - `/api/v1/pwa/references`
  - Static icons and images (`/icons/*.png`, SVG assets)
  - CDN stylesheet dependencies

---

## 4. Strict Security & Never-Cache Policies

The service worker enforces an immutable `NEVER_CACHE_PATTERNS` regex filter. Any request matching the following routes is directed to **Network Only** and will fail cleanly if offline rather than leaking sensitive credentials or state:
- Authentication endpoints: `/api/v1/auth/`
- Multi-factor authentication: `/api/v1/mfa/`
- Payment gateways and checkout: `/api/v1/payments/gateway`
- Password reset and token validation: `/api/v1/auth/password-reset`
- User session verification: `/api/v1/auth/me`

Mutation methods (`POST`, `PUT`, `DELETE`, `PATCH`) are never intercepted by the service worker cache; they are handled by `offline-store.js` write queuing.
