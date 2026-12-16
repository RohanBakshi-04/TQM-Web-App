# Global Application Layout & Navigation Guide
**Course**: BBAT104 Fundamentals of TQM | **Module**: 4.41 / Phase 56  
**Quality Goal**: Q05 - Zero Navigation Friction & Sub-10ms Route Transition  
**Standards**: WCAG 2.2 Level AA Navigation Architecture & Responsive App Shell

---

## 1. Application Shell Architecture

The HMS single-page application uses a responsive application shell divided into four primary structural regions:

```
+-------------------------------------------------------------------------------+
| SKIP LINK: [Skip to main content] (Hidden until focused via Tab key)           |
+-------------------------------------------------------------------------------+
| SCREEN READER ANNOUNCER: <div id="hms-announcer" aria-live="polite"></div>   |
+-------------------------------------------------------------------------------+
| SIDEBAR ASIDE              | HEADER (role="banner")                            |
| (role="navigation")        | - Mobile Hamburger Toggle                         |
| - Institution Brand Mark   | - Dynamic Breadcrumb Navigation Trail             |
| - Collapse Toggle (Desktop)| - PWA Network Status & Pending Sync Badge         |
| - Dynamic Role Menu        | - Quick Search Trigger (Ctrl+K)                   |
| - Response Time Telemetry  | - Live DB Ping Telemetry Pill                     |
|                            | - Light / Dark Theme Toggle                       |
|                            | - Notification Flyout Dropdown                    |
|                            | - Stakeholder Profile & Role Context Menu         |
|                            +--------------------------------------------------+
|                            | MAIN CONTENT (role="main", id="main-content")     |
|                            | - Active Section View (Welcome, Login, Dashboard)|
|                            | - 32 Stakeholder Role Dashboards                  |
|                            | - 46 Operational Module Workspaces               |
+----------------------------+--------------------------------------------------+
```

---

## 2. Header Region (`<header role="banner">`)

The header remains fixed at the top of the viewport (`h-16 sticky top-0 z-30`) to provide continuous navigational context and instant operational feedback:

1. **Mobile Menu Toggle**: Visible only on mobile screens (`md:hidden`), toggling `mobileMenuOpen` to reveal the full-height navigation drawer.
2. **Breadcrumb Trail (`aria-label="Breadcrumb navigation"`)**: Dynamically computes navigation depth using the `breadcrumbs` getter in `app.js`. Automatically traces from `Home` -> `Stakeholder Portal` -> `[Active Module/Role]`.
3. **PWA Network Badge (`#pwa-network-badge`)**: Real-time connection monitor with animated pulse dot showing `Online` or `Offline`.
4. **PWA Pending Sync Badge (`#pwa-pending-sync-badge`)**: Displays count of uncommitted offline transactions, providing manual one-click synchronization via `window.HMSOfflineStore.syncQueue()`.
5. **Fast Search Trigger (`Ctrl + K`)**: Accessible button triggering the global spotlight modal with keyboard shortcut affordance.
6. **Live Telemetry Pill**: Displays real-time database query roundtrip time in milliseconds (Target: `<10ms` per TQM Q05 goal).
7. **Theme Toggle Button**: Switches between light and dark modes, persisting user choice to `localStorage.getItem("hms_theme")`.
8. **Notification Dropdown**: Shows unread alerts count with red badge dot and flyout panel containing chronological alerts.
9. **User Profile Dropdown**: Accessible menu presenting user full name, assigned role, student/staff ID badge, direct dashboard shortcuts, and sign-out action.

---

## 3. Sidebar Navigation (`<aside role="navigation">`)

The sidebar adapts between desktop and mobile environments:

### 3.1 Desktop Mode (`md:flex`)
- **Expanded Width**: `md:w-64` (256px), displaying full role labels, section badges, and icon indicators.
- **Collapsed Width**: `md:w-20` (80px), collapsing navigation links to centered icon buttons with tooltip hints, maximizing main workspace area.
- **Toggle Mechanism**: Managed via `toggleSidebar()` with smooth CSS cubic-bezier transitions (`0.25s cubic-bezier(0.4, 0, 0.2, 1)`).

### 3.2 Mobile Drawer Mode (`md:hidden`)
- Off-screen by default (`-translate-x-full`).
- Slides into view (`translate-x-0`) when mobile hamburger is tapped, accompanied by a semi-transparent backdrop overlay (`bg-slate-900/50 backdrop-blur-xs`).
- Tapping outside the drawer or selecting any navigation link automatically dismisses the drawer (`mobileMenuOpen = false`).

### 3.3 Dynamic Role-Aware Menus
The sidebar automatically renders only the modules authorized for the currently active stakeholder role via `authorizedNavItems`:
- **Super Admin**: Unrestricted administrative, facility, and audit access.
- **Warden / Asst Warden**: Welfare, roll-call, room allocation, leaves, and outpasses.
- **Student Resident**: Personal room details, daily attendance, fee ledger, mess menu, and outpass requests.
- **Security Guard**: Gate logbook, outpass scanner, visitor check-in, and emergency notices.
- **Maintenance / Housekeeping / Laundry**: Work order triaging, shift schedules, and room inventory.

---

## 4. Keyboard Navigation & Focus Management

The global application layout supports full keyboard traversal:
- **`Tab` / `Shift + Tab`**: Sequentially traverses from Skip Link -> Header Actions -> Sidebar Navigation Links -> Main Content controls.
- **`Ctrl + K`**: Instantly focuses and opens the Quick Search Spotlight Modal from anywhere in the application.
- **`Escape`**: Closes any open modal (Search, Confirm, Metric Detail, Attendance Timeline, or Password Reset) and returns focus to the trigger control.
- **Visible Focus Indicator**: All interactive elements render a distinct 2px solid outline with 2px offset (`var(--hms-border-focus)`), satisfying WCAG 2.2 AA Criteria 2.4.7.
