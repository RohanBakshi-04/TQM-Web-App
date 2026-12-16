# Progressive Web Application (PWA) UI/UX & Offline Consistency Guide
**Course**: BBAT104 Fundamentals of TQM | **Module**: 4.41 / Phase 56  
**Quality Goal**: Q05 - Seamless Offline Resilience & Transparent Synchronization  
**Standards**: PWA Standards, Web App Manifest, Service Worker Cache API & IndexedDB Sync

---

## 1. Overview & PWA Objectives

The HMS Progressive Web Application (PWA) enables authorized stakeholders (students, wardens, guards, facility technicians) to continue interacting with critical hostel functions even during total campus network outages or unstable connectivity.

The user interface explicitly communicates connection status, background caching freshness, pending mutations, and synchronization progress without misleading users about the persistence state of their actions.

---

## 2. PWA Interface Controls & Feedback

### 2.1 Connection Status Badge (`#pwa-network-badge`)
Located in the fixed application header, this badge delivers instant visual and programmatic status:
- **Online State**:
  - CSS: `bg-emerald-50 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-400 border-emerald-200`.
  - Icon: Glowing animated green dot (`bg-emerald-500 animate-pulse`).
  - Text: `Online`.
  - ARIA: `role="status"` with `aria-live="polite"`.
- **Offline State**:
  - CSS: `bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border-slate-300`.
  - Icon: Static amber dot (`bg-amber-500`).
  - Text: `Offline Mode`.
  - Accessibility Announcement: When connectivity is severed, `HMSComponents.announceToScreenReader("Network connection lost. Operating in offline cache mode.")` is automatically fired.

### 2.2 Pending Sync Queue Badge (`#pwa-pending-sync-badge`)
- When an offline user executes an authorized mutation (e.g. marking evening attendance, logging a gate entry, or submitting a repair work order), the transaction is captured in client-side IndexedDB (`hms_offline_queue`).
- The pending badge becomes visible in the header:
  - Label: `[N] Pending`.
  - Styling: Amber warning pill with spinning arrows icon (`fa-solid fa-arrows-rotate`).
  - Interaction: Tapping the badge triggers an immediate synchronization cycle via `window.HMSOfflineStore.syncQueue()`.
  - Confirmation Policy: The UI never marks an offline transaction as "Server Verified" until synchronization succeeds with an HTTP 200/201 response.

### 2.3 PWA Installation Prompt (`#pwa-install-btn`)
- Conforms to standard `beforeinstallprompt` event lifecycle.
- When the browser determines the user meets installation criteria, the `Install App` button is displayed in the header.
- Tapping triggers the native OS install dialog (Android APK wrapper, Windows desktop app, iOS home screen prompt).
- Once installed, the button automatically hides itself (`appinstalled` event handler).

---

## 3. Offline Data Freshness & Conflict Resolution

1. **Cache Freshness Timestamps**: Cached records displayed in offline mode display a subtle caption indicating the timestamp when the data was last fetched from the institutional server.
2. **Conflict Handling**: If an offline edit conflicts with a subsequent server-side modification (e.g. a bed was allocated by another admin during the outage), the conflict is placed in the user's notification center with a clear comparison diff and resolution options.
3. **Safe Area Inset Adaptation**: On mobile devices where the PWA runs in standalone full-screen mode, navigation bars and headers automatically respect device notches through CSS `env(safe-area-inset-top)` and `env(safe-area-inset-bottom)`.
