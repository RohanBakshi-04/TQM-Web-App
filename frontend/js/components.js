/**
 * Reusable UI Components & Helpers
 * Hostel Management System Enterprise Edition
 * Course: BBAT104 Fundamentals of TQM | Module 4.41 / Phase 56
 * Quality Goal: Q05 - Sub-10ms UI/UX Response Time
 * Accessibility: WCAG 2.2 Level AA Compliant
 */

const HMSComponents = {
    /**
     * Map operational status strings to appropriate Tailwind / Design System badge classes
     */
    getStatusBadge(status) {
        if (!status) return { label: 'Unknown', class: 'bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700' };
        const s = status.toLowerCase();
        
        switch (s) {
            case 'active':
            case 'paid':
            case 'available':
            case 'approved':
            case 'verified':
            case 'resolved':
            case 'completed':
            case 'healthy':
            case 'success':
                return {
                    label: status,
                    class: 'bg-emerald-50 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800'
                };
            case 'pending':
            case 'under_review':
            case 'submitted':
            case 'in_progress':
            case 'partially_occupied':
            case 'warning':
                return {
                    label: status.replace(/_/g, ' '),
                    class: 'bg-amber-50 dark:bg-amber-950 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800'
                };
            case 'full':
            case 'occupied':
            case 'overdue':
            case 'rejected':
            case 'failed':
            case 'suspended':
            case 'critical':
            case 'error':
                return {
                    label: status,
                    class: 'bg-rose-50 dark:bg-rose-950 text-rose-700 dark:text-rose-300 border-rose-200 dark:border-rose-800'
                };
            case 'maintenance':
            case 'reserved':
            case 'vacated':
            case 'transferred':
            case 'cancelled':
            case 'inactive':
                return {
                    label: status,
                    class: 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700'
                };
            default:
                return {
                    label: status,
                    class: 'bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800'
                };
        }
    },

    /**
     * Generate an ultra-lightweight SVG sparkline with zero external dependencies
     * Accessible with ARIA attributes and role="img"
     */
    generateSparklineSVG(points, strokeColor = "#3b82f6", fillColor = "rgba(59, 130, 246, 0.1)", width = 120, height = 36, label = "Trend sparkline") {
        if (!points || points.length < 2) return "";
        const min = Math.min(...points);
        const max = Math.max(...points);
        const range = max - min || 1;
        const step = width / (points.length - 1);

        const coords = points.map((val, idx) => {
            const x = (idx * step).toFixed(1);
            const y = (height - ((val - min) / range) * (height - 8) - 4).toFixed(1);
            return `${x},${y}`;
        });

        const linePath = `M ${coords.join(" L ")}`;
        const areaPath = `M 0,${height} L ${coords.join(" L ")} L ${width},${height} Z`;

        return `
            <svg viewBox="0 0 ${width} ${height}" class="w-full h-full overflow-visible" preserveAspectRatio="none" role="img" aria-label="${label}">
                <path d="${areaPath}" fill="${fillColor}" />
                <path d="${linePath}" fill="none" stroke="${strokeColor}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
        `;
    },

    /**
     * Generate lightweight SVG mini bar chart with ARIA support
     */
    generateMiniBarChart(values, barColor = "#2563eb", width = 140, height = 40, label = "Distribution bar chart") {
        if (!values || values.length === 0) return "";
        const max = Math.max(...values, 1);
        const count = values.length;
        const barWidth = Math.max(3, Math.floor((width - (count * 3)) / count));
        const gap = 3;

        let bars = "";
        values.forEach((val, idx) => {
            const x = idx * (barWidth + gap);
            const barH = Math.max(2, Math.round((val / max) * (height - 6)));
            const y = height - barH;
            bars += `<rect x="${x}" y="${y}" width="${barWidth}" height="${barH}" rx="2" fill="${barColor}" class="transition-all duration-300 hover:opacity-80"/>`;
        });

        return `<svg viewBox="0 0 ${width} ${height}" class="w-full h-full" preserveAspectRatio="none" role="img" aria-label="${label}">${bars}</svg>`;
    },

    /**
     * Pagination calculator
     */
    paginate(items, currentPage = 1, pageSize = 5) {
        if (!items || !Array.isArray(items)) return { data: [], totalPages: 1, totalItems: 0, startIndex: 0, endIndex: 0 };
        const totalItems = items.length;
        const totalPages = Math.ceil(totalItems / pageSize) || 1;
        const page = Math.max(1, Math.min(currentPage, totalPages));
        const startIndex = (page - 1) * pageSize;
        const data = items.slice(startIndex, startIndex + pageSize);
        const endIndex = Math.min(startIndex + pageSize, totalItems);

        return {
            data,
            page,
            totalPages,
            totalItems,
            startIndex: totalItems > 0 ? startIndex + 1 : 0,
            endIndex,
            hasNext: page < totalPages,
            hasPrev: page > 1
        };
    },

    /**
     * Render an accessible Empty State container
     */
    renderEmptyState(options = {}) {
        const icon = options.icon || "fa-inbox";
        const title = options.title || "No records found";
        const description = options.description || "There is no information to display for this criteria.";
        const actionHtml = options.actionText && options.actionClick
            ? `<button type="button" @click="${options.actionClick}" class="mt-4 px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white font-semibold text-xs transition shadow-sm">${options.actionText}</button>`
            : "";

        return `
            <div class="hms-empty-state" role="status" aria-label="${title}">
                <div class="hms-empty-icon" aria-hidden="true">
                    <i class="fa-solid ${icon}"></i>
                </div>
                <h4 class="font-bold text-slate-800 dark:text-slate-200 text-sm mb-1">${title}</h4>
                <p class="text-xs text-slate-500 dark:text-slate-400 max-w-sm">${description}</p>
                ${actionHtml}
            </div>
        `;
    },

    /**
     * Render an accessible Error Boundary / State container
     */
    renderErrorState(options = {}) {
        const title = options.title || "Unable to load data";
        const message = options.message || "An unexpected error occurred while communicating with the server.";
        const retryHtml = options.retryAction
            ? `<button type="button" @click="${options.retryAction}" class="mt-2 text-xs font-bold text-rose-700 dark:text-rose-300 underline hover:no-underline">Retry request</button>`
            : "";

        return `
            <div class="hms-error-state" role="alert" aria-live="assertive">
                <i class="fa-solid fa-triangle-exclamation text-rose-500 text-base mt-0.5" aria-hidden="true"></i>
                <div>
                    <h5 class="font-bold text-xs text-rose-900 dark:text-rose-200">${title}</h5>
                    <p class="text-xs text-rose-700 dark:text-rose-300 mt-0.5">${message}</p>
                    ${retryHtml}
                </div>
            </div>
        `;
    },

    /**
     * Render accessible Loading Skeleton blocks
     */
    renderLoadingSkeleton(type = "card", count = 3) {
        let items = "";
        for (let i = 0; i < count; i++) {
            if (type === "card") {
                items += `
                    <div class="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-3">
                        <div class="hms-loading-skeleton h-4 w-1/3"></div>
                        <div class="hms-loading-skeleton h-6 w-3/4"></div>
                        <div class="hms-loading-skeleton h-3 w-1/2"></div>
                    </div>
                `;
            } else if (type === "table") {
                items += `
                    <tr class="animate-pulse">
                        <td class="py-3 px-4"><div class="hms-loading-skeleton h-4 w-20"></div></td>
                        <td class="py-3 px-4"><div class="hms-loading-skeleton h-4 w-32"></div></td>
                        <td class="py-3 px-4"><div class="hms-loading-skeleton h-4 w-24"></div></td>
                        <td class="py-3 px-4"><div class="hms-loading-skeleton h-4 w-16"></div></td>
                    </tr>
                `;
            } else {
                items += `<div class="hms-loading-skeleton h-8 w-full my-1.5"></div>`;
            }
        }
        return `<div role="status" aria-busy="true" aria-label="Loading content...">${items}</div>`;
    },

    /**
     * Currency formatter with INR default
     */
    formatCurrency(val, currency = "INR") {
        const num = Number(val) || 0;
        return new Intl.NumberFormat('en-IN', {
            style: 'currency',
            currency: currency,
            maximumFractionDigits: 2
        }).format(num);
    },

    /**
     * Date formatter (Indian English standard)
     */
    formatDate(dateStr, options = { year: 'numeric', month: 'short', day: 'numeric' }) {
        if (!dateStr) return "-";
        try {
            const d = new Date(dateStr);
            return isNaN(d.getTime()) ? String(dateStr) : d.toLocaleDateString('en-IN', options);
        } catch {
            return String(dateStr);
        }
    },

    /**
     * Number formatter with locale thousands separators
     */
    formatNumber(num) {
        const val = Number(num);
        return isNaN(val) ? "0" : new Intl.NumberFormat('en-IN').format(val);
    },

    /**
     * Compute aria-sort value for table column headers
     */
    getAriaSort(currentSortCol, targetCol, sortDir) {
        if (currentSortCol !== targetCol) return "none";
        return sortDir === "asc" ? "ascending" : "descending";
    },

    /**
     * Live region announcement for screen readers
     */
    announceToScreenReader(message, priority = "polite") {
        let announcer = document.getElementById("hms-announcer");
        if (!announcer) {
            announcer = document.createElement("div");
            announcer.id = "hms-announcer";
            announcer.className = "sr-only";
            announcer.setAttribute("aria-live", priority);
            announcer.setAttribute("aria-atomic", "true");
            document.body.appendChild(announcer);
        }
        announcer.textContent = "";
        setTimeout(() => {
            announcer.textContent = message;
        }, 50);
    },

    /**
     * Accessible Modal Focus Trapping (WCAG 2.2 AA Criteria 2.1.2 No Keyboard Trap)
     */
    trapFocus(modalElement, event) {
        if (!modalElement || event.key !== 'Tab') return;
        const focusableSelectors = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';
        const focusables = Array.from(modalElement.querySelectorAll(focusableSelectors))
            .filter(el => !el.hasAttribute('disabled') && el.offsetParent !== null);
        
        if (focusables.length === 0) return;

        const firstFocusable = focusables[0];
        const lastFocusable = focusables[focusables.length - 1];

        if (event.shiftKey) {
            if (document.activeElement === firstFocusable) {
                lastFocusable.focus();
                event.preventDefault();
            }
        } else {
            if (document.activeElement === lastFocusable) {
                firstFocusable.focus();
                event.preventDefault();
            }
        }
    }
};

window.HMSComponents = HMSComponents;
