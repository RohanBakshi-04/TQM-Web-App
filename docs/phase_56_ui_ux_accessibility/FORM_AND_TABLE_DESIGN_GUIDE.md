# Form & Data Table Design Guide
**Course**: BBAT104 Fundamentals of TQM | **Module**: 4.41 / Phase 56  
**Quality Goal**: Q05 - Zero Data Entry Friction & High-Density Operational Legibility  
**Standards**: WCAG 2.2 AA Form Controls & Responsive Data Grids

---

## 1. Form Design System & Ergonomics

Forms are the primary operational conduit through which institutional records (registrations, room allocations, leave applications, maintenance work orders, fee payments) enter the system.

### 1.1 Form Anatomy & Structure
Every form field follows a standardized structure:
```html
<div class="hms-field-group">
    <label for="student-email-input" class="hms-label">
        Institutional Email Address
        <span aria-hidden="true" class="text-rose-500 font-bold">*</span>
        <span class="sr-only">(required)</span>
    </label>
    <input id="student-email-input"
           type="email"
           class="hms-input"
           placeholder="student@institution.edu"
           required
           aria-required="true"
           aria-describedby="student-email-help student-email-error"
           :aria-invalid="errors.email ? 'true' : 'false'" />
    <p id="student-email-help" class="hms-field-help">Must be your authorized institutional domain address.</p>
    <p id="student-email-error" class="hms-field-error" x-show="errors.email" role="alert">
        <i class="fa-solid fa-circle-exclamation" aria-hidden="true"></i>
        <span x-text="errors.email"></span>
    </p>
</div>
```

### 1.2 Form Validation & Submission Rules
1. **Explicit Association**: Every input control must carry an `id` that matches the `<label for="...">` attribute.
2. **Required Markers**: Required fields display a red asterisk marked `aria-hidden="true"`, accompanied by an `.sr-only` text alternative `(required)`.
3. **Poka-Yoke Double-Click Prevention**: Submit buttons automatically disable during processing (`:disabled="loading"`) and render an animated spinner icon.
4. **Preservation of User Input**: If server-side validation rejects a submission, entered values remain in the form fields; data is never silently cleared.
5. **Confirmation on Destructive Actions**: Actions resulting in irreversible data modifications (e.g. bed clearance, user deactivation, lease termination) must open the confirmation modal before API invocation.

---

## 2. Data Table & Grid Architecture

Operational tables across HMS (such as Student 360, Fee Invoices, Gate Logs, and Room Inventories) are designed for dense data scanning, rapid sorting, and cross-column filtering.

### 2.1 Table Anatomy
```html
<div class="hms-table-container" role="region" aria-label="Student Directory Table" tabindex="0">
    <table class="hms-table">
        <thead>
            <tr>
                <th class="hms-th" scope="col">Student ID</th>
                <th class="hms-th" scope="col">Full Name</th>
                <th class="hms-th" scope="col">Hostel Block</th>
                <th class="hms-th" scope="col">Room / Bed</th>
                <th class="hms-th text-center" scope="col">Status</th>
                <th class="hms-th text-right" scope="col">Outstanding Dues</th>
                <th class="hms-th text-right" scope="col">Actions</th>
            </tr>
        </thead>
        <tbody class="divide-y divide-slate-100 dark:divide-slate-800">
            <template x-for="row in paginatedItems.data" :key="row.id">
                <tr class="hms-tr-hover transition-colors">
                    <td class="hms-td font-mono font-bold text-slate-900 dark:text-white" x-text="row.student_id"></td>
                    <td class="hms-td font-semibold text-slate-800 dark:text-slate-200" x-text="row.name"></td>
                    <td class="hms-td" x-text="row.hostel"></td>
                    <td class="hms-td font-mono" x-text="row.room_bed"></td>
                    <td class="hms-td text-center">
                        <span :class="getStatusBadge(row.status).class" class="hms-badge" x-text="getStatusBadge(row.status).label"></span>
                    </td>
                    <td class="hms-td text-right font-mono" x-text="formatCurrency(row.dues)"></td>
                    <td class="hms-td text-right">
                        <button type="button" class="hms-btn hms-btn-ghost hms-btn-sm" aria-label="View record details">
                            <i class="fa-solid fa-eye" aria-hidden="true"></i>
                        </button>
                    </td>
                </tr>
            </template>
        </tbody>
    </table>
</div>
```

### 2.2 Table Interaction Standards
1. **Column Alignment**:
   - Primary Identifiers & Names: Left-aligned (`text-left`).
   - Status & Category Badges: Centered (`text-center`).
   - Monetary Amounts & Numeric Quantities: Right-aligned (`text-right`) with monospace font.
   - Row Actions: Right-aligned (`text-right`).
2. **Keyboard Scrolling**: The wrapper `div.hms-table-container` carries `tabindex="0"` and `role="region"` so keyboard users can scroll wide tables with horizontal arrow keys.
3. **Empty States**: If `paginatedItems.totalItems === 0`, render `HMSComponents.renderEmptyState` rather than leaving an empty table body.
4. **Loading States**: During server-side filtering, render skeleton rows using `HMSComponents.renderLoadingSkeleton('table', 5)`.
