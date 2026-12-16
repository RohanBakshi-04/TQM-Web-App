# Reusable UI Component Library Documentation
**Course**: BBAT104 Fundamentals of TQM | **Module**: 4.41 / Phase 56  
**Quality Goal**: Q05 - Zero Redundancy & Sub-10ms UI Helper Execution  
**Source Locations**: `frontend/css/styles.css` & `frontend/js/components.js`

---

## 1. Overview & Architecture

The HMS Component Library provides lightweight, zero-dependency design primitives and JavaScript helpers that standardize user feedback, typography, status badges, micro-visualizations, modal interactions, and pagination across all 32 stakeholder dashboards.

All components are accessible out-of-the-box, conforming strictly to WCAG 2.2 Level AA requirements.

---

## 2. JavaScript Component Helpers (`window.HMSComponents`)

### 2.1 `getStatusBadge(status)`
Maps operational status strings to semantic Tailwind badge styles.
- **Parameters**: `status` (`String` e.g. `'active'`, `'pending'`, `'full'`, `'maintenance'`).
- **Returns**: `{ label: String, class: String }`.
- **Usage**:
  ```javascript
  const badge = HMSComponents.getStatusBadge("under_review");
  // Returns: { label: "under review", class: "bg-amber-50 dark:bg-amber-950 text-amber-700..." }
  ```

### 2.2 `generateSparklineSVG(points, strokeColor, fillColor, width, height, label)`
Generates an inline SVG sparkline path with zero external charting dependencies in `<0.1ms`.
- **Parameters**:
  - `points` (`Array<Number>`): Numeric trend series (e.g. `[10, 15, 8, 22, 18, 30]`).
  - `strokeColor` (`String`): Hex or CSS color (default: `"#3b82f6"`).
  - `fillColor` (`String`): Area background fill (default: `"rgba(59, 130, 246, 0.1)"`).
  - `width` (`Number`): SVG viewBox width (default: `120`).
  - `height` (`Number`): SVG viewBox height (default: `36`).
  - `label` (`String`): Accessible description for screen readers (default: `"Trend sparkline"`).
- **Returns**: Valid HTML `<svg role="img" aria-label="...">` string.

### 2.3 `generateMiniBarChart(values, barColor, width, height, label)`
Generates an ultra-lightweight SVG bar distribution chart with rounded pill rects.
- **Parameters**:
  - `values` (`Array<Number>`): Bar magnitudes.
  - `barColor` (`String`): Bar color.
  - `width` / `height` (`Number`): Viewport dimensions.
  - `label` (`String`): Screen-reader accessible name.
- **Returns**: `<svg role="img" aria-label="...">` string.

### 2.4 `paginate(items, currentPage, pageSize)`
Universal array pagination calculator.
- **Parameters**:
  - `items` (`Array`): Source array.
  - `currentPage` (`Number`): Target page index (1-based).
  - `pageSize` (`Number`): Items per page (default: `5`).
- **Returns**:
  ```javascript
  {
    data: Array,          // Sliced item records
    page: Number,         // Clamped current page
    totalPages: Number,   // Total pages available
    totalItems: Number,   // Total records in dataset
    startIndex: Number,   // First item ordinal in view
    endIndex: Number,     // Last item ordinal in view
    hasNext: Boolean,     // True if subsequent page exists
    hasPrev: Boolean      // True if prior page exists
  }
  ```

### 2.5 `renderEmptyState(options)`
Generates semantic empty state card markup when zero records exist.
- **Options**: `{ icon, title, description, actionText, actionClick }`.
- **Returns**: HTML string with `role="status"` and accessible layout.

### 2.6 `renderErrorState(options)`
Generates accessible error boundary container markup with retry action.
- **Options**: `{ title, message, retryAction }`.
- **Returns**: HTML string with `role="alert"` and `aria-live="assertive"`.

### 2.7 `renderLoadingSkeleton(type, count)`
Generates pulsating placeholder skeletons matching card or table row dimensions.
- **Parameters**: `type` (`"card" | "table" | "line"`), `count` (`Number`).
- **Returns**: HTML string with `role="status"` and `aria-busy="true"`.

### 2.8 `formatCurrency(val, currency = 'INR')`
Formats raw monetary values with Indian Rupee symbol and commas (`₹ 25,000.00`).

### 2.9 `formatDate(dateStr, options)`
Formats ISO timestamps into locale date strings (`19 Nov 2026`).

### 2.10 `formatNumber(num)`
Formats raw numbers with standard thousands separators (`1,148`).

### 2.11 `announceToScreenReader(message, priority = 'polite')`
Injects text into `#hms-announcer` to trigger immediate non-disruptive screen-reader announcements.

### 2.12 `trapFocus(modalElement, event)`
Constrains keyboard `Tab` traversal strictly within the boundaries of an open modal.

---

## 3. CSS Component Classes Reference

| Category | Class Name | Function |
|---|---|---|
| **Buttons** | `.hms-btn` | Base flex button with standard padding, typography, and focus ring. |
| | `.hms-btn-primary` | High-contrast brand blue primary action button. |
| | `.hms-btn-secondary` | Subtle surface-alt button with neutral border. |
| | `.hms-btn-danger` | Semantic red button for irreversible destructive actions. |
| | `.hms-btn-outline` | Bordered transparent action button. |
| | `.hms-btn-ghost` | Borderless subtle action button. |
| | `.hms-btn-sm` | Compact variant for table action cells. |
| **Cards** | `.hms-card` | Surface container with rounded corners and border. |
| | `.hms-card-interactive` | Card with elevation hover lift (`translateY(-2px)`). |
| | `.hms-card-header` | Standardized card title and action bar. |
| | `.hms-card-body` | Padding wrapper for card content. |
| | `.hms-card-footer` | Subtle bottom status or action bar. |
| **Badges** | `.hms-badge` | Pill badge with bold uppercase tracking. |
| | `.hms-badge-success` | Emerald green success badge. |
| | `.hms-badge-warning` | Amber yellow warning badge. |
| | `.hms-badge-danger` | Rose red error badge. |
| | `.hms-badge-info` | Sky blue informational badge. |
| | `.hms-badge-neutral` | Slate gray neutral badge. |
| **Forms** | `.hms-field-group` | Vertical layout for label, input, help text, and error. |
| | `.hms-input` | Standardized text, email, number, date input. |
| | `.hms-select` | Standardized select dropdown. |
| | `.hms-textarea` | Standardized multi-line text field. |
| | `.hms-field-error` | Accessible inline error message container. |
| **Tables** | `.hms-table-container` | Responsive overflow wrapper with border. |
| | `.hms-table` | Border-collapsed table with consistent spacing. |
| | `.hms-th` | Table header cell with uppercase font and sticky support. |
| | `.hms-td` | Table body data cell. |
| | `.hms-tr-hover` | Row hover highlight effect. |
| **States** | `.hms-empty-state` | Dashed border container for zero-state feedback. |
| | `.hms-loading-skeleton` | Shimmer pulse gradient placeholder. |
| | `.hms-error-state` | High-visibility error notification block. |
