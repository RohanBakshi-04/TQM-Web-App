/**
 * Lightweight API Client for Hostel Management System Web App
 * High-Performance REST API Client for Hostel Management System
 */

// Module-level in-memory token storage (Zero persistence in localStorage or sessionStorage)
let _inMemoryAccessToken = null;
let _refreshPromise = null;

const API = {
    baseUrl: window.location.origin,

    setToken(token) {
        _inMemoryAccessToken = token || null;
        // Strict poka-yoke: purge any legacy persistent storage
        try {
            sessionStorage.removeItem("hms_access_token");
            localStorage.removeItem("hms_access_token");
            localStorage.removeItem("hms_refresh_token");
        } catch (_) {}
    },

    getRefreshToken() {
        // Refresh token is delivered and maintained exclusively in secure HttpOnly SameSite cookie
        return null;
    },

    getToken() {
        return _inMemoryAccessToken;
    },

    getHeaders(extraHeaders = {}) {
        const headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            ...extraHeaders
        };
        const token = this.getToken();
        if (token) {
            headers["Authorization"] = `Bearer ${token}`;
        }
        return headers;
    },

    async request(url, options = {}) {
        options.headers = this.getHeaders(options.headers || {});
        options.credentials = "include";

        let response = await fetch(url, options);

        if (response.status === 401 && !url.includes("/api/v1/auth/login") && !url.includes("/api/v1/auth/refresh") && !url.includes("/api/v1/auth/logout")) {
            // Attempt single silent automatic token refresh
            const refreshed = await this.refreshToken();
            if (refreshed && refreshed.access_token) {
                options.headers = this.getHeaders(options.headers || {});
                response = await fetch(url, options);
            }
        }
        return response;
    },

    formatErrorDetail(detail, fallback = "Request failed.") {
        if (!detail) return fallback;
        if (typeof detail === "string") return detail;
        if (Array.isArray(detail)) {
            const msgs = detail.map(item => {
                if (typeof item === "string") return item;
                if (item && typeof item === "object") {
                    const loc = Array.isArray(item.loc)
                        ? item.loc.filter(p => p !== "body" && p !== "query" && p !== "path").join(".")
                        : "";
                    const msg = String(item.msg || item.message || item.detail || JSON.stringify(item)).replace(/^Value error,\s*/i, "");
                    return loc ? `${loc}: ${msg}` : msg;
                }
                return String(item);
            }).filter(Boolean);
            return msgs.length ? msgs.join(" | ") : fallback;
        }
        if (typeof detail === "object") {
            return detail.message || detail.detail || detail.error || detail.msg || JSON.stringify(detail);
        }
        return String(detail);
    },

    /**
     * Fetch system health and latency telemetry from backend.
     */
    async checkHealth() {
        const t0 = performance.now();
        try {
            const response = await fetch(`${this.baseUrl}/api/health`, {
                headers: { "Accept": "application/json" }
            });
            const clientLatency = performance.now() - t0;
            const serverLatency = response.headers.get("X-Response-Time-Ms");

            if (!response.ok) {
                return {
                    status: "error",
                    clientLatencyMs: parseFloat(clientLatency.toFixed(2)),
                    serverLatencyMs: serverLatency ? parseFloat(parseFloat(serverLatency).toFixed(2)) : parseFloat(clientLatency.toFixed(2)),
                    detail: `HTTP ${response.status}`
                };
            }

            const data = await response.json();
            return {
                ...data,
                clientLatencyMs: parseFloat(clientLatency.toFixed(2)),
                serverLatencyMs: serverLatency ? parseFloat(parseFloat(serverLatency).toFixed(2)) : parseFloat(clientLatency.toFixed(2))
            };
        } catch (err) {
            return {
                status: "disconnected",
                clientLatencyMs: parseFloat((performance.now() - t0).toFixed(2)),
                error: err.message
            };
        }
    },

    /**
     * Authenticate user with credentials.
     */
    async login(usernameOrEmail, password) {
        const response = await fetch(`${this.baseUrl}/api/v1/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "Accept": "application/json" },
            credentials: "include",
            body: JSON.stringify({
                username_or_email: usernameOrEmail,
                password: password,
                device_info: "Web Browser - Desktop Client"
            })
        });

        const data = await response.json();
        if (!response.ok) {
            throw new Error(this.formatErrorDetail(data.detail, "Authentication failed."));
        }

        if (data && data.access_token) {
            this.setToken(data.access_token, data.refresh_token);
        }
        return data;
    },

    /**
     * Register a new user account (Student, Staff, Parent).
     */
    async register(registrationData) {
        const response = await fetch(`${this.baseUrl}/api/v1/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "Accept": "application/json" },
            credentials: "include",
            body: JSON.stringify(registrationData)
        });

        const data = await response.json();
        if (!response.ok) {
            let errorMsg = "Registration failed.";
            if (typeof data.detail === "string") {
                errorMsg = data.detail;
            } else if (Array.isArray(data.detail)) {
                errorMsg = data.detail.map(e => (e.msg || "").replace(/^Value error,\s*/i, "")).join(". ");
            }
            throw new Error(errorMsg);
        }

        this.setToken(data.access_token, data.refresh_token);
        return data;
    },


    /**
     * Rotate refresh token and update access token via secure HttpOnly cookie.
     */
    async refreshToken() {
        if (_refreshPromise) {
            return _refreshPromise;
        }
        _refreshPromise = (async () => {
            try {
                const response = await fetch(`${this.baseUrl}/api/v1/auth/refresh`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json", "Accept": "application/json" },
                    credentials: "include",
                    body: JSON.stringify({})
                });

                if (!response.ok) {
                    if (response.status === 401 || response.status === 403) {
                        this.setToken(null);
                    }
                    return null;
                }

                const data = await response.json();
                if (data && data.access_token) {
                    this.setToken(data.access_token);
                }
                return data;
            } catch (err) {
                return null;
            } finally {
                _refreshPromise = null;
            }
        })();
        return _refreshPromise;
    },

    /**
     * Revoke tokens and logout session.
     */
    async logout() {
        try {
            await this.request(`${this.baseUrl}/api/v1/auth/logout`, {
                method: "POST",
                headers: this.getHeaders(),
                credentials: "include",
                body: JSON.stringify({})
            });
        } finally {
            this.setToken(null);
        }
    },

    /**
     * Fetch current user identity.
     */
        /**
     * Switch active role for accounts with multiple authorized roles.
     */
    async switchRole(role) {
        const response = await this.request(`${this.baseUrl}/api/v1/auth/switch-role`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ role })
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(this.formatErrorDetail(data.detail, "Unauthorized role switch request."));
        }
        if (data.access_token) {
            this.setToken(data.access_token);
        }
        return data;
    },

    async getMe() {
        if (!_inMemoryAccessToken) {
            await this.refreshToken();
        }
        const response = await this.request(`${this.baseUrl}/api/v1/auth/me`, {
            headers: this.getHeaders(),
            credentials: "include"
        });

        if (response.status === 401) {
            // Attempt token refresh once
            const refreshed = await this.refreshToken();
            if (refreshed) {
                return this.getMe();
            }
            this.setToken(null);
            return null;
        }

        if (!response.ok) {
            return null;
        }

        return await response.json();
    },

    /**
     * List all 12 system roles.
     */
    async getRoles() {
        const response = await this.request(`${this.baseUrl}/api/v1/roles`, {
            headers: this.getHeaders()
        });
        if (!response.ok) return [];
        return await response.json();
    },

    _pendingRequests: new Map(),

    /**
     * Deduplicate identical in-flight GET requests to prevent redundant network traffic.
     */
    async deduplicatedFetch(url, options = {}) {
        const method = (options.method || "GET").toUpperCase();
        if (method !== "GET") {
            return fetch(url, options);
        }
        if (this._pendingRequests.has(url)) {
            return this._pendingRequests.get(url).then(res => res.clone());
        }
        const promise = fetch(url, options).finally(() => {
            this._pendingRequests.delete(url);
        });
        this._pendingRequests.set(url, promise);
        return promise.then(res => res.clone());
    },

    /**
     * Fetch SA-01 Super Admin Executive Overview with Q05 sub-10ms response guarantee.
     */
    async getExecutiveOverview(filters = {}, bypassCache = false) {
        const params = new URLSearchParams();
        if (filters.academic_session && filters.academic_session !== 'all') params.append("academic_session", filters.academic_session);
        if (filters.campus && filters.campus !== 'all') params.append("campus", filters.campus);
        if (filters.hostel_id && filters.hostel_id !== 'all') params.append("hostel_id", filters.hostel_id);
        if (filters.department && filters.department !== 'all') params.append("department", filters.department);
        if (filters.date_from) params.append("date_from", filters.date_from);
        if (filters.date_to) params.append("date_to", filters.date_to);
        if (bypassCache) params.append("bypass_cache", "true");

        const qs = params.toString();
        const url = `${this.baseUrl}/api/v1/dashboard/executive-overview${qs ? '?' + qs : ''}`;

        const response = await this.request(url, {
            headers: this.getHeaders()
        });
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(this.formatErrorDetail(err.detail, `HTTP ${response.status}`));
        }
        return await response.json();
    },

    /**
     * Fetch live SQLite drill-down records for Super Admin institutional cards.
     */
    async getInstitutionDetail(metricType, params = {}) {
        const q = new URLSearchParams();
        Object.entries(params || {}).forEach(([k, v]) => {
            if (v !== null && v !== undefined && v !== '') q.append(k, v);
        });
        const qs = q.toString();
        const response = await this.request(`${this.baseUrl}/api/v1/dashboard/institution-detail/${encodeURIComponent(metricType)}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load institutional details."));
        return body;
    },

    async verifyVisitorStudent(studentRef, hostelId = null) {
        const qs = hostelId ? `?hostel_id=${encodeURIComponent(hostelId)}` : '';
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/verify-student/${encodeURIComponent(String(studentRef).trim())}${qs}`, {
            headers: this.getHeaders()
        });
        const body = await response.json().catch(() => ({}));
        if (!response.ok) throw new Error(this.formatErrorDetail(body.detail, "Resident student verification failed."));
        return body;
    },

    /**
     * Fetch live or cached dashboard aggregation metrics.
     */
    async getDashboardStats(hostelId = null, bypassCache = false) {
        const params = new URLSearchParams();
        if (hostelId) params.append("hostel_id", hostelId);
        if (bypassCache) params.append("bypass_cache", "true");
        const qs = params.toString();
        const url = `${this.baseUrl}/api/v1/metrics/dashboard${qs ? '?' + qs : ''}`;

        try {
            const response = await this.deduplicatedFetch(url, {
                headers: this.getHeaders()
            });
            if (response.ok) return await response.json();
        } catch (e) {
            // Fallback to legacy endpoint if metrics router unavailable
        }

        const legacyResp = await this.request(`${this.baseUrl}/api/v1/dashboard/stats`, {
            headers: this.getHeaders()
        });
        if (!legacyResp.ok) return null;
        return await legacyResp.json();
    },

    /**
     * Retrieve cache operational statistics.
     */
    async getCacheStats() {
        const response = await this.request(`${this.baseUrl}/api/v1/metrics/cache/stats`, {
            headers: this.getHeaders()
        });
        if (!response.ok) return null;
        return await response.json();
    },

    /**
     * Flush in-memory cache.
     */
    async clearCache() {
        const response = await this.request(`${this.baseUrl}/api/v1/metrics/cache/clear`, {
            method: "POST",
            headers: this.getHeaders()
        });
        return await response.json();
    },

    /**
     * Fetch user list (Super Admin & Hostel Admin only).
     */
    async getUsers() {
        const response = await this.request(`${this.baseUrl}/api/v1/users`, {
            headers: this.getHeaders()
        });
        if (!response.ok) {
            const err = await response.json();
            throw new Error(this.formatErrorDetail(err.detail, "Failed to load user directory."));
        }
        return await response.json();
    },

    /**
     * Fetch student profile with strict isolation.
     */
    async getStudentProfile(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/profile`, {
            headers: this.getHeaders()
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(this.formatErrorDetail(data.detail, `Access Denied: HTTP ${response.status}`));
        }
        return data;
    },

    /**
     * Change current user's password.
     */
    async getAuthorizedHostels() {
        const response = await this.request(`${this.baseUrl}/api/v1/auth/authorized-hostels`);
        const data = await response.json();
        if (!response.ok) {
            throw new Error(this.formatErrorDetail(data.detail, "Failed to load authorized hostels."));
        }
        return data;
    },

    async changePassword(currentPassword, newPassword) {
        const response = await this.request(`${this.baseUrl}/api/v1/auth/change-password`, {
            method: "POST",
            headers: this.getHeaders(),
            credentials: "include",
            body: JSON.stringify({
                current_password: currentPassword,
                new_password: newPassword
            })
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(this.formatErrorDetail(data.detail, "Failed to change password."));
        }
        if (data.access_token) {
            this.setToken(data.access_token);
        }
        return data;
    },

    // ==================== HOSTEL & ALLOCATION APIS ====================

    async getHostels(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/hostels${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load hostels."));
        return await response.json();
    },

    async getAllocations(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/allocations${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load allocations."));
        return await response.json();
    },

    async getAllocation(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to fetch allocation."));
        return await response.json();
    },

    async createAllocation(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Allocation failed."));
        return res;
    },

    async getAvailableBeds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/available-beds${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to fetch available beds."));
        return await response.json();
    },

    async getAllocationSuggestions(studentId, preferredHostelId = null, preferredRoomType = null, floorPreference = null) {
        const params = new URLSearchParams({ student_id: studentId });
        if (preferredHostelId) params.append("preferred_hostel_id", preferredHostelId);
        if (preferredRoomType) params.append("preferred_room_type", preferredRoomType);
        if (floorPreference !== null && floorPreference !== undefined) params.append("floor_preference", floorPreference);

        const response = await this.request(`${this.baseUrl}/api/v1/allocations/suggestions?${params.toString()}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to fetch allocation suggestions."));
        return await response.json();
    },

    async checkinAllocation(allocationId, checkinDate = null) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/checkin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ checkin_date: checkinDate })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Check-in failed."));
        return res;
    },

    async checkoutAllocation(allocationId, checkoutDate = null, reason = "Academic Term Completion") {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/checkout`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ checkout_date: checkoutDate, reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Check-out failed."));
        return res;
    },

    async getUnallocatedStudents(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/unallocated-students${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load unallocated students."));
        return await response.json();
    },

    async recordHandover(allocationId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/handover`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Recording handover failed."));
        return res;
    },

    async getAllocationHandovers(allocationId) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/handovers`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load handovers."));
        return await response.json();
    },

    // ==================== ADMISSIONS & STUDENT DOSSIER APIS (M2.1) ====================

    async getAdmissions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admissions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load admission applications."));
        return await response.json();
    },

    async getAdmission(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to fetch admission application."));
        return await response.json();
    },

    async createAdmission(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit admission application."));
        return res;
    },

    async verifyAdmission(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify application."));
        return res;
    },

    async decideAdmission(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record admission decision."));
        return res;
    },

    async generateOffer(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/offer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to generate offer letter."));
        return res;
    },

    async acceptOffer(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/accept-offer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to accept admission offer."));
        return res;
    },

    async registerStudent(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/register`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to register student resident."));
        return res;
    },

    async getAdmissionStats() {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/stats/summary`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load admission statistics."));
        return await response.json();
    },

    async getAdmissionCycles(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/cycles${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load admission cycles."));
        return await response.json();
    },

    async createAdmissionCycle(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/cycles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create admission cycle."));
        return res;
    },

    async checkAdmissionDuplicates(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/duplicates/check${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to check duplicates."));
        return await response.json();
    },

    async getAdmissionDocuments(appId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${appId}/documents`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load documents."));
        return await response.json();
    },

    async evaluateAdmissionEligibility(appId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${appId}/evaluate-eligibility`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to evaluate eligibility."));
        return res;
    },

    async getMeritRankings(cycleId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/merit-list${cycleId ? '?cycle_id=' + cycleId : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load merit list."));
        return await response.json();
    },

    async getAdmissionWaitlist(cycleId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/waitlist${cycleId ? '?cycle_id=' + cycleId : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load waitlist."));
        return await response.json();
    },

    async checkAdmissionCapacity(institutionId = 1, campusId = null) {
        let url = `${this.baseUrl}/api/v1/admissions/capacity/check?institution_id=${institutionId}`;
        if (campusId) url += `&campus_id=${campusId}`;
        const response = await this.request(url, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to verify capacity."));
        return await response.json();
    },

    async enrollApplicant(appId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${appId}/enroll`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to enroll student."));
        return res;
    },

    async getStudents(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/students${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load student master records."));
        return await response.json();
    },

    async getStudentDossier(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load student dossier."));
        return await response.json();
    },

    async issueStudentLetter(studentId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/letters`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to issue student letter."));
        return res;
    },

    async getStudentLetters(studentId, letterType = null) {
        const qs = letterType ? `?letter_type=${encodeURIComponent(letterType)}` : '';
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/letters${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load student letters."));
        return await response.json();
    },

    async requestTransfer(allocationId, toBedId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/transfer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ to_bed_id: toBedId, reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Transfer request failed."));
        return res;
    },

    async getTransfers(statusFilter = null, studentId = null) {
        const params = new URLSearchParams();
        if (statusFilter) params.append("status_filter", statusFilter);
        if (studentId) params.append("student_id", studentId);
        const qs = params.toString();

        const response = await this.request(`${this.baseUrl}/api/v1/transfers${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load transfer requests."));
        return await response.json();
    },

    async reviewTransfer(transferId, action, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ action, remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Review action failed."));
        return res;
    },

    async getStudentAllocationHistory(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/allocation-history`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load student history."));
        return await response.json();
    },

    async getRoomOccupants(roomId) {
        const response = await this.request(`${this.baseUrl}/api/v1/rooms/${roomId}/occupants`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load room occupants."));
        return await response.json();
    },

    /**
     * Q05 Fast Search across students, hostels, rooms, allocations, complaints, maintenance, payments.
     */
    async search(query, category = "all", limit = 20, offset = 0) {
        const params = new URLSearchParams({
            q: query,
            category: category,
            limit: limit.toString(),
            offset: offset.toString()
        });
        const response = await this.request(`${this.baseUrl}/api/v1/search?${params.toString()}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) {
            const err = await response.json();
            throw new Error(this.formatErrorDetail(err.detail, "Search request failed."));
        }
        return await response.json();
    },

    async rebuildSearchIndex() {
        const response = await this.request(`${this.baseUrl}/api/v1/search/rebuild-index`, {
            method: "POST",
            headers: this.getHeaders()
        });
        if (!response.ok) {
            const err = await response.json();
            throw new Error(this.formatErrorDetail(err.detail, "Index rebuild failed."));
        }
        return await response.json();
    },

    // Phase 40: Global Search, Autocomplete & Filter Presets
    async getSearchSuggestions(query, limit = 5) {
        const params = new URLSearchParams({ q: query, limit: limit.toString() });
        const response = await this.request(`${this.baseUrl}/api/v1/search/suggestions?${params.toString()}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to fetch suggestions");
        return await response.json();
    },

    async saveUserSearch(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/search/saved`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!response.ok) throw new Error("Failed to save search");
        return await response.json();
    },

    async listUserSavedSearches() {
        const response = await this.request(`${this.baseUrl}/api/v1/search/saved`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to list saved searches");
        return await response.json();
    },

    async deleteSavedSearch(searchId) {
        const response = await this.request(`${this.baseUrl}/api/v1/search/saved/${searchId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to delete saved search");
        return await response.json();
    },

    async getUserSearchHistory(limit = 20) {
        const params = new URLSearchParams({ limit: limit.toString() });
        const response = await this.request(`${this.baseUrl}/api/v1/search/history?${params.toString()}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to get search history");
        return await response.json();
    },

    async clearUserSearchHistory() {
        const response = await this.request(`${this.baseUrl}/api/v1/search/history`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to clear search history");
        return await response.json();
    },

    async listSearchFilterPresets() {
        const response = await this.request(`${this.baseUrl}/api/v1/search/presets`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to list presets");
        return await response.json();
    },

    async createSearchFilterPreset(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/search/presets`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!response.ok) throw new Error("Failed to create preset");
        return await response.json();
    },

    async listSearchableEntities() {
        const response = await this.request(`${this.baseUrl}/api/v1/search/entities`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to list searchable entities");
        return await response.json();
    },

    async getSearchAnalyticsDashboard() {
        const response = await this.request(`${this.baseUrl}/api/v1/search/analytics/dashboard`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to fetch search analytics dashboard");
        return await response.json();
    },

    // ==================== PHASE 41: TQM & QUALITY MANAGEMENT ====================

    async listQualityPolicies(status = null) {
        const url = status ? `${this.baseUrl}/api/v1/tqm/policies?status=${encodeURIComponent(status)}` : `${this.baseUrl}/api/v1/tqm/policies`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list quality policies");
        return await res.json();
    },

    async createQualityPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to create quality policy");
        return await res.json();
    },

    async listQualityObjectives(policyId = null) {
        const url = policyId ? `${this.baseUrl}/api/v1/tqm/objectives?policy_id=${policyId}` : `${this.baseUrl}/api/v1/tqm/objectives`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list quality objectives");
        return await res.json();
    },

    async createQualityObjective(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/objectives`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to create quality objective");
        return await res.json();
    },

    async listQualityAudits(auditType = null, status = null) {
        const params = new URLSearchParams();
        if (auditType) params.append("audit_type", auditType);
        if (status) params.append("status", status);
        const qs = params.toString() ? `?${params.toString()}` : "";
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/audits${qs}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list quality audits");
        return await res.json();
    },

    async scheduleQualityAudit(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/audits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to schedule quality audit");
        return await res.json();
    },

    async getQualityAudit(auditId) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/audits/${auditId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to get quality audit details");
        return await res.json();
    },

    async updateAuditChecklist(checklistId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/audits/checklists/${checklistId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to update checklist item");
        return await res.json();
    },

    async completeQualityAudit(auditId, findingsSummary) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/audits/${auditId}/complete?findings_summary=${encodeURIComponent(findingsSummary)}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error("Failed to complete quality audit");
        return await res.json();
    },

    async listNonconformities(status = null, severity = null) {
        const params = new URLSearchParams();
        if (status) params.append("status", status);
        if (severity) params.append("severity", severity);
        const qs = params.toString() ? `?${params.toString()}` : "";
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/nonconformities${qs}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list nonconformities");
        return await res.json();
    },

    async createNonconformity(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/nonconformities`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to create nonconformity");
        return await res.json();
    },

    async getNonconformity(ncId) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/nonconformities/${ncId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to get nonconformity details");
        return await res.json();
    },

    async recordRootCauseAnalysis(ncId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/nonconformities/${ncId}/rca`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to record RCA");
        return await res.json();
    },

    async listCAPARecords(status = null) {
        const url = status ? `${this.baseUrl}/api/v1/tqm/capa?status=${encodeURIComponent(status)}` : `${this.baseUrl}/api/v1/tqm/capa`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list CAPA records");
        return await res.json();
    },

    async createCAPARecord(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/capa`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to create CAPA record");
        return await res.json();
    },

    async verifyCAPAEffectiveness(capaId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/capa/${capaId}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to verify CAPA");
        return await res.json();
    },

    async listContinuousImprovements(pdcaStage = null) {
        const url = pdcaStage ? `${this.baseUrl}/api/v1/tqm/improvements?pdca_stage=${encodeURIComponent(pdcaStage)}` : `${this.baseUrl}/api/v1/tqm/improvements`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list continuous improvements");
        return await res.json();
    },

    async submitContinuousImprovement(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/improvements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to submit continuous improvement");
        return await res.json();
    },

    async updatePDCAStage(initiativeId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/improvements/${initiativeId}/pdca`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to update PDCA stage");
        return await res.json();
    },

    async listSatisfactionSurveys(targetAudience = null) {
        const url = targetAudience ? `${this.baseUrl}/api/v1/tqm/surveys?target_audience=${encodeURIComponent(targetAudience)}` : `${this.baseUrl}/api/v1/tqm/surveys`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list surveys");
        return await res.json();
    },

    async createSatisfactionSurvey(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/surveys`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to create survey");
        return await res.json();
    },

    async submitSatisfactionResponse(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/surveys/responses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error("Failed to submit satisfaction response");
        return await res.json();
    },

    async listQ05Metrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/q05/metrics`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to list Q05 metrics");
        return await res.json();
    },

    async recordQ05Measurement(metricKey, actualMs, evidence) {
        const params = new URLSearchParams({ actual_measured_ms: actualMs.toString(), supporting_evidence: evidence });
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/q05/metrics/${metricKey}?${params.toString()}`, {
            method: "PUT",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error("Failed to record Q05 measurement");
        return await res.json();
    },

    async getTQMExecutiveDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/tqm/dashboard`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch TQM executive dashboard");
        return await res.json();
    },

    // ==================== PHASE 42: INSTITUTIONAL COMPLIANCE & REGULATORY MANAGEMENT ====================

    async getComplianceFrameworks(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/frameworks${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance frameworks");
        return await res.json();
    },

    async getComplianceFramework(frameworkId) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/frameworks/${frameworkId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance framework");
        return await res.json();
    },

    async createComplianceFramework(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/frameworks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to create compliance framework"));
        }
        return await res.json();
    },

    async updateComplianceFramework(frameworkId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/frameworks/${frameworkId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to update compliance framework"));
        }
        return await res.json();
    },

    async getComplianceCategories() {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/categories`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance categories");
        return await res.json();
    },

    async getComplianceRequirements(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/requirements${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance requirements");
        return await res.json();
    },

    async getComplianceRequirement(requirementId) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/requirements/${requirementId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance requirement");
        return await res.json();
    },

    async createComplianceRequirement(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/requirements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to create compliance requirement"));
        }
        return await res.json();
    },

    async updateComplianceRequirement(requirementId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/requirements/${requirementId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to update compliance requirement"));
        }
        return await res.json();
    },

    async getComplianceEvidence(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/evidence${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance evidence");
        return await res.json();
    },

    async submitComplianceEvidence(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/evidence`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to submit compliance evidence"));
        }
        return await res.json();
    },

    async verifyComplianceEvidence(evidenceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/evidence/${evidenceId}/verify`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to verify compliance evidence"));
        }
        return await res.json();
    },

    async getComplianceAudits(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/audits${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance audits");
        return await res.json();
    },

    async getComplianceAudit(auditId) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/audits/${auditId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance audit details");
        return await res.json();
    },

    async createComplianceAudit(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/audits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to create compliance audit"));
        }
        return await res.json();
    },

    async updateComplianceAudit(auditId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/audits/${auditId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to update compliance audit"));
        }
        return await res.json();
    },

    async addComplianceAuditAssessment(auditId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/audits/${auditId}/assessments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to record audit assessment"));
        }
        return await res.json();
    },

    async getComplianceRisks(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/risks${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance risks");
        return await res.json();
    },

    async getComplianceRisk(riskId) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/risks/${riskId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance risk");
        return await res.json();
    },

    async createComplianceRisk(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/risks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to create compliance risk"));
        }
        return await res.json();
    },

    async updateComplianceRisk(riskId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/risks/${riskId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to update compliance risk"));
        }
        return await res.json();
    },

    async getRegulatoryDeadlines(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/deadlines${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch regulatory deadlines");
        return await res.json();
    },

    async createRegulatoryDeadline(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/deadlines`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to create regulatory deadline"));
        }
        return await res.json();
    },

    async updateRegulatoryDeadline(deadlineId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/deadlines/${deadlineId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, "Failed to update regulatory deadline"));
        }
        return await res.json();
    },

    async getComplianceCalendar(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/calendar${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance calendar");
        return await res.json();
    },

    async getComplianceDashboard(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/compliance/dashboard${query ? '?' + query : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Failed to fetch compliance dashboard");
        return await res.json();
    },

    // ==================== COMPLAINTS ====================

    async submitComplaint(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit complaint."));
        return res;
    },

    async getMyComplaints(statusFilter = null, category = null) {
        const params = new URLSearchParams();
        if (statusFilter) params.append("status_filter", statusFilter);
        if (category) params.append("category", category);
        const qs = params.toString();

        const response = await this.deduplicatedFetch(`${this.baseUrl}/api/v1/complaints/my${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load my complaints.");
        return await response.json();
    },

    async getComplaintDetails(complaintId) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load complaint details.");
        return await response.json();
    },

    async addComplaintComment(complaintId, comment) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/comments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ comment })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to add comment."));
        return res;
    },

    async reopenComplaint(complaintId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/reopen`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reopen complaint."));
        return res;
    },

    async submitComplaintFeedback(complaintId, rating, comment = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/feedback`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ rating, comment })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit feedback."));
        return res;
    },

    async getComplaints(hostelId = null, statusFilter = null, category = null, severity = null, search = null, page = 1, pageSize = 20) {
        const params = new URLSearchParams();
        if (hostelId) params.append("hostel_id", hostelId);
        if (statusFilter && statusFilter !== 'all') params.append("status_filter", statusFilter);
        if (category && category !== 'all') params.append("category", category);
        if (severity && severity !== 'all') params.append("severity", severity);
        if (search) params.append("search", search);
        params.append("page", page);
        params.append("page_size", pageSize);

        const qs = params.toString();
        const response = await this.deduplicatedFetch(`${this.baseUrl}/api/v1/complaints${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load complaints list.");
        return await response.json();
    },

    async getComplaintAnalytics(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/analytics${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load complaint analytics.");
        return await response.json();
    },

    async assignComplaint(complaintId, assignedTo, priority = null, deadline = null, internalRemarks = "", affectsOccupancy = false) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/assign`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({
                assigned_to: assignedTo,
                priority,
                deadline,
                internal_remarks: internalRemarks,
                affects_occupancy: affectsOccupancy
            })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to assign complaint."));
        return res;
    },

    async escalateComplaint(complaintId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/escalate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to escalate complaint."));
        return res;
    },

    async rejectComplaint(complaintId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reject complaint."));
        return res;
    },

    async closeComplaint(complaintId, notes = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/close`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ notes })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to close complaint."));
        return res;
    },

    // ==================== MAINTENANCE WORK-ORDERS ====================
    async getMaintenanceTasks(statusFilter = null, priorityFilter = null, assignedTo = null, hostelId = null) {
        const params = new URLSearchParams();
        if (statusFilter && statusFilter !== 'all') params.append('status_filter', statusFilter);
        if (priorityFilter && priorityFilter !== 'all') params.append('priority_filter', priorityFilter);
        if (assignedTo) params.append('assigned_to', assignedTo);
        if (hostelId) params.append('hostel_id', hostelId);

        const qs = params.toString();
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load maintenance tasks.");
        return await response.json();
    },

    async getMaintenanceTask(taskId) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load maintenance task details.");
        return await response.json();
    },

    async createMaintenanceTask(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create maintenance task."));
        return res;
    },

    async acceptMaintenanceTask(taskId) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/accept`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to accept task."));
        return res;
    },

    async startMaintenanceTask(taskId) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/start`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to start task."));
        return res;
    },

    async updateMaintenanceTaskProgress(taskId, notes) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/progress`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ notes })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update progress."));
        return res;
    },

    async holdMaintenanceTask(taskId, holdReason, notes = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/hold`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ hold_reason: holdReason, notes })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to place task on hold."));
        return res;
    },

    async completeMaintenanceTask(taskId, resolutionNotes, actualCost = 0.0, completionPhotoUrl = null) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/complete`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({
                resolution_notes: resolutionNotes,
                actual_cost: parseFloat(actualCost) || 0.0,
                completion_photo_url: completionPhotoUrl
            })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to complete task."));
        return res;
    },

    async verifyMaintenanceTask(taskId, approved = true, verificationNotes = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({
                approved,
                verification_notes: verificationNotes
            })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify task."));
        return res;
    },

    async getStaffAvailability() {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/staff-availability`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load staff availability.");
        return await response.json();
    },

    // ==================== ATTENDANCE MANAGEMENT ====================
    async getAttendanceRecords(filters = {}) {
        const params = new URLSearchParams();
        if (filters.date) params.append('date', filters.date);
        if (filters.start_date) params.append('start_date', filters.start_date);
        if (filters.end_date) params.append('end_date', filters.end_date);
        if (filters.student_id) params.append('student_id', filters.student_id);
        if (filters.hostel_id) params.append('hostel_id', filters.hostel_id);
        if (filters.building_id) params.append('building_id', filters.building_id);
        if (filters.room_id) params.append('room_id', filters.room_id);
        if (filters.status) params.append('status', filters.status);
        if (filters.limit) params.append('limit', filters.limit);
        if (filters.offset) params.append('offset', filters.offset);

        const qs = params.toString();
        const response = await this.request(`${this.baseUrl}/api/v1/attendance${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load attendance records.");
        return await response.json();
    },

    async markAttendance(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/attendance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to mark attendance."));
        return res;
    },

    async bulkMarkAttendance(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/attendance/bulk`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        let res;
        try {
            res = await response.json();
        } catch (e) {
            const text = await response.text().catch(() => "");
            throw new Error(text || `Server returned error (${response.status})`);
        }
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit batch attendance."));
        return res;
    },

    async correctAttendance(attendanceId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/attendance/${attendanceId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to correct attendance."));
        return res;
    },

    async getDailyAttendanceSummary(date = null, hostelId = null) {
        const params = new URLSearchParams();
        if (date) params.append('date', date);
        if (hostelId) params.append('hostel_id', hostelId);
        const qs = params.toString();

        const response = await this.request(`${this.baseUrl}/api/v1/attendance/summary${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load attendance daily summary.");
        return await response.json();
    },

    async getAttendanceReports(startDate, endDate, hostelId = null) {
        const params = new URLSearchParams({ start_date: startDate, end_date: endDate });
        if (hostelId) params.append('hostel_id', hostelId);

        const response = await this.request(`${this.baseUrl}/api/v1/attendance/reports?${params.toString()}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to generate attendance report.");
        return await response.json();
    },


    async getMyAttendance() {
        const response = await this.request(`${this.baseUrl}/api/v1/attendance/my-attendance`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load personal attendance record.");
        return await response.json();
    },

        async getStudentAttendanceHistory(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/attendance/student/${studentId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load student attendance history.");
        return await response.json();
    },

    async getStudentsForMarking(date, hostelId = null, buildingId = null, floorId = null, roomId = null) {
        const params = new URLSearchParams({ date });
        if (hostelId) params.append('hostel_id', hostelId);
        if (buildingId) params.append('building_id', buildingId);
        if (floorId) params.append('floor_id', floorId);
        if (roomId) params.append('room_id', roomId);

        const response = await this.request(`${this.baseUrl}/api/v1/attendance/students-for-marking?${params.toString()}`);
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(this.formatErrorDetail(err.detail, "Failed to load resident students for marking."));
        }
        return await response.json();
    },

    // ==================== LEAVE & OUTPASS MANAGEMENT ====================
    async getLeaveApplications(filters = {}) {
        const params = new URLSearchParams();
        if (filters.status && filters.status !== 'all') params.append('status', filters.status);
        if (filters.leave_type && filters.leave_type !== 'all') params.append('leave_type', filters.leave_type);
        if (filters.hostel_id) params.append('hostel_id', filters.hostel_id);
        if (filters.start_date) params.append('start_date', filters.start_date);
        if (filters.end_date) params.append('end_date', filters.end_date);
        if (filters.limit) params.append('limit', filters.limit);
        if (filters.offset) params.append('offset', filters.offset);

        const qs = params.toString();
        const response = await this.request(`${this.baseUrl}/api/v1/leave${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load leave applications.");
        return await response.json();
    },

    async submitLeaveApplication(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/leave`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit leave application."));
        return res;
    },

    async getLeaveApplication(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/leave/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load leave application details.");
        return await response.json();
    },

    async updateLeaveApplication(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/leave/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update leave application."));
        return res;
    },

    async approveLeaveApplication(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/leave/${id}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to approve leave request."));
        return res;
    },

    async rejectLeaveApplication(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/leave/${id}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reject leave request."));
        return res;
    },

    async getOutpasses(filters = {}) {
        const params = new URLSearchParams();
        if (filters.status && filters.status !== 'all') params.append('status', filters.status);
        if (filters.outpass_number) params.append('outpass_number', filters.outpass_number);
        if (filters.limit) params.append('limit', filters.limit);
        if (filters.offset) params.append('offset', filters.offset);

        const qs = params.toString();
        const response = await this.request(`${this.baseUrl}/api/v1/outpasses${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load outpasses.");
        return await response.json();
    },

    async getOverdueOutpasses(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/outpasses/overdue${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load overdue outpasses.");
        return await response.json();
    },

    async verifyOutpassExit(ref, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/outpasses/${ref}/verify-exit`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify gate exit."));
        return res;
    },

    async verifyOutpassReturn(ref, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/outpasses/${ref}/verify-return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify gate return."));
        return res;
    },

    // ==================== VISITOR MANAGEMENT ====================
    async getVisitorLogs(filters = {}) {
        const params = new URLSearchParams();
        if (filters.status && filters.status !== 'all') params.append('status', filters.status);
        if (filters.hostel_id) params.append('hostel_id', filters.hostel_id);
        if (filters.date) params.append('date', filters.date);
        if (filters.search) params.append('search', filters.search);
        if (filters.limit) params.append('limit', filters.limit);
        if (filters.offset) params.append('offset', filters.offset);

        const qs = params.toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load visitor logs.");
        return await response.json();
    },

    async registerVisitor(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to register visitor."));
        return res;
    },

    async getVisitorLog(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load visitor details.");
        return await response.json();
    },

    async approveVisitor(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to approve visitor."));
        return res;
    },

    async rejectVisitor(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reject visitor."));
        return res;
    },

    async checkInVisitor(id, remarks = "", expectedExitTime = null) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/check-in`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks, expected_exit_time: expectedExitTime })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to check in visitor."));
        return res;
    },

    async checkOutVisitor(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/check-out`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to check out visitor."));
        return res;
    },

    async getActiveVisitors(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/active${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load active visitors.");
        return await response.json();
    },

    async getVisitorReports(startDate, endDate, hostelId = null) {
        const params = new URLSearchParams({ start_date: startDate, end_date: endDate });
        if (hostelId) params.append('hostel_id', hostelId);

        const response = await this.request(`${this.baseUrl}/api/v1/visitors/reports?${params.toString()}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load visitor reports.");
        return await response.json();
    },

    // --- Phase 31: Advanced Visitor, Gate, Vehicle & Contractor APIs ---
    async getVisitorCategories(activeOnly = true) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/categories?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load visitor categories.");
        return await response.json();
    },

    async createVisitorCategory(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create visitor category."));
        return res;
    },

    async getCampusGates(activeOnly = true) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/gates?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load campus gates.");
        return await response.json();
    },

    async createCampusGate(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/gates`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create campus gate."));
        return res;
    },

    async preRegisterVisitor(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/pre-register`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to pre-register visitor."));
        return res;
    },

    async getVisitorPreRegistrations(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/pre-registrations${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load pre-registrations.");
        return await response.json();
    },

    async approveVisitorPreRegistration(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/pre-registrations/${id}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to approve pre-registration."));
        return res;
    },

    async rejectVisitorPreRegistration(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/pre-registrations/${id}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reject pre-registration."));
        return res;
    },

    async issueVisitorPass(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/passes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to issue visitor pass."));
        return res;
    },

    async verifyVisitorPassQr(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/passes/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify visitor pass."));
        return res;
    },

    async getVisitorPasses(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/passes${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load visitor passes.");
        return await response.json();
    },

    async recordVisitorIdVerification(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/id-verifications`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record ID verification."));
        return res;
    },

    async recordGateMovement(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/movements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record gate movement."));
        return res;
    },

    async getGateMovements(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/movements${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load gate movements.");
        return await response.json();
    },

    async getParkingZones() {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/parking/zones`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load parking zones.");
        return await response.json();
    },

    async getParkingSlots(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/parking/slots${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load parking slots.");
        return await response.json();
    },

    async allocateParkingSlot(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/parking/allocate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to allocate parking slot."));
        return res;
    },

    async releaseParkingSlot(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/parking/release`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to release parking slot."));
        return res;
    },

    async registerGateVehicle(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/vehicles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to register gate vehicle."));
        return res;
    },

    async recordVehicleExit(vehicleId, exitGateId = 1) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/vehicles/${vehicleId}/exit?exit_gate_id=${exitGateId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record vehicle exit."));
        return res;
    },

    async getContractorOrgs(activeOnly = true) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/orgs?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load contractor organizations.");
        return await response.json();
    },

    async createContractorOrg(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/orgs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create contractor org."));
        return res;
    },

    async getContractorPersonnel(orgId = null) {
        const qs = orgId ? `?org_id=${orgId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/personnel${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load contractor personnel.");
        return await response.json();
    },

    async createContractorPersonnel(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/personnel`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create contractor personnel."));
        return res;
    },

    async getContractorPermits(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/permits${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load contractor permits.");
        return await response.json();
    },

    async createContractorPermit(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/permits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create contractor permit."));
        return res;
    },

    async recordContractorAttendance(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/contractors/attendance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record contractor attendance."));
        return res;
    },

    async receiveDelivery(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/deliveries`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to receive delivery parcel."));
        return res;
    },

    async getDeliveries(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/deliveries${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load delivery records.");
        return await response.json();
    },

    async collectDelivery(deliveryId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/deliveries/${deliveryId}/collect`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to collect delivery."));
        return res;
    },

    async createVisitorRestriction(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/restrictions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create visitor restriction."));
        return res;
    },

    async getVisitorRestrictions(activeOnly = true) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/restrictions?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load visitor restrictions.");
        return await response.json();
    },

    async revokeVisitorRestriction(id, reason = "Admin authorized revocation") {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/restrictions/${id}/revoke?revocation_reason=${encodeURIComponent(reason)}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to revoke visitor restriction."));
        return res;
    },

    async createGroupVisit(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/groups`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to schedule group visit."));
        return res;
    },

    async checkinGroupAttendee(attendeeId) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/groups/attendees/${attendeeId}/check-in`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to check in group attendee."));
        return res;
    },

    async captureEmergencySnapshot(reason = "Routine Safety Audit") {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/emergency/snapshot`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to capture emergency snapshot."));
        return res;
    },

    async getEmergencySnapshots(limit = 20) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/emergency/snapshots?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load emergency snapshots.");
        return await response.json();
    },

    async getVisitorAnalytics(endpointName, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/analytics/${endpointName}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(`Failed to load visitor analytics: ${endpointName}`);
        return await response.json();
    },

    // ==================== PHASE 33: CCTV, ACCESS CONTROL, BIOMETRIC & QR INTEGRATION ====================

    // 1. Security Devices Registry
    async getSecurityDevices(category = null, status = null, activeOnly = true) {
        let url = `${this.baseUrl}/api/v1/security-devices?active_only=${activeOnly}`;
        if (category) url += `&category=${encodeURIComponent(category)}`;
        if (status) url += `&status=${encodeURIComponent(status)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async registerSecurityDevice(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async getSecurityDevice(deviceId) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/${deviceId}`, {
            headers: this.getHeaders()
        });
        return response.json();
    },

    async updateSecurityDevice(deviceId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/${deviceId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async reportDeviceHeartbeat(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/telemetry/heartbeat`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    // 2. CCTV Cameras & Footage Requests
    async getCCTVCameras(category = null, activeOnly = true) {
        let url = `${this.baseUrl}/api/v1/security-devices/cctv/cameras?active_only=${activeOnly}`;
        if (category) url += `&category=${encodeURIComponent(category)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async registerCCTVCamera(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cctv/cameras`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async getCCTVCamera(cameraId) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cctv/cameras/${cameraId}`, {
            headers: this.getHeaders()
        });
        return response.json();
    },

    async getCameraLiveStreamToken(cameraId) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cctv/cameras/${cameraId}/stream-token`, {
            headers: this.getHeaders()
        });
        return response.json();
    },

    async requestCCTVFootage(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cctv/footage/requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async listCCTVFootageRequests(cameraId = null, status = null) {
        let url = `${this.baseUrl}/api/v1/security-devices/cctv/footage/requests?1=1`;
        if (cameraId) url += `&camera_id=${cameraId}`;
        if (status) url += `&status=${encodeURIComponent(status)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async adjudicateCCTVFootageRequest(requestId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cctv/footage/requests/${requestId}/adjudicate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async exportCCTVFootage(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cctv/footage/export`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    // 3. Electronic Access Points & Policies
    async getAccessPoints(locationType = null, activeOnly = true) {
        let url = `${this.baseUrl}/api/v1/security-devices/access-points?active_only=${activeOnly}`;
        if (locationType) url += `&location_type=${encodeURIComponent(locationType)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async createAccessPoint(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/access-points`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async getAccessPolicies(pointId = null, activeOnly = true) {
        let url = `${this.baseUrl}/api/v1/security-devices/access-policies?active_only=${activeOnly}`;
        if (pointId) url += `&point_id=${pointId}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async createAccessPolicy(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/access-policies`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    // 4. RFID / NFC Access Cards
    async getAccessCards(userId = null, status = null) {
        let url = `${this.baseUrl}/api/v1/security-devices/cards?1=1`;
        if (userId) url += `&user_id=${userId}`;
        if (status) url += `&status=${encodeURIComponent(status)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async issueAccessCard(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cards/issue`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async revokeAccessCard(cardId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cards/${cardId}/revoke`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async reportLostCard(cardId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/cards/${cardId}/report-lost`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    // 5. Biometric Profiles
    async getBiometricProfile(deviceId) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/biometric/${deviceId}`, {
            headers: this.getHeaders()
        });
        return response.json();
    },

    async configureBiometricProfile(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/biometric/configure`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async syncBiometricTerminal(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/biometric/sync`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    // 6. QR Access & Events
    async verifyQRAccess(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/qr/verify`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async ingestDeviceEvent(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/events/ingest`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async listAccessEvents(deviceId = null, eventType = null, verificationResult = null, limit = 50, offset = 0) {
        let url = `${this.baseUrl}/api/v1/security-devices/events?limit=${limit}&offset=${offset}`;
        if (deviceId) url += `&device_id=${deviceId}`;
        if (eventType) url += `&event_type=${encodeURIComponent(eventType)}`;
        if (verificationResult) url += `&verification_result=${encodeURIComponent(verificationResult)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    // 7. Emergency Overrides & Alerts
    async createEmergencyOverride(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/emergency/overrides`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async listEmergencyOverrides(activeOnly = true) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/emergency/overrides?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        return response.json();
    },

    async endEmergencyOverride(overrideId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/emergency/overrides/${overrideId}/end`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async listSecurityAlerts(severity = null, status = null) {
        let url = `${this.baseUrl}/api/v1/security-devices/alerts?1=1`;
        if (severity) url += `&severity=${encodeURIComponent(severity)}`;
        if (status) url += `&status=${encodeURIComponent(status)}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    async acknowledgeSecurityAlert(alertId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/alerts/${alertId}/acknowledge`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    async resolveSecurityAlert(alertId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/security-devices/alerts/${alertId}/resolve`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        return response.json();
    },

    // 8. Security Dashboard & Reports
    async getSecurityDashboardMetrics(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/security-devices/dashboard/metrics`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        return response.json();
    },

    // ==================== PHASE 32: STUDENT MOVEMENT, GATE PASS & CURFEW ====================

    async getMovementCategories(activeOnly = true) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/categories?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load movement categories.");
        return await response.json();
    },

    async createMovementCategory(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create movement category."));
        return res;
    },

    async getCurfewPolicies(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/movement/curfew/policies${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load curfew policies.");
        return await response.json();
    },

    async createCurfewPolicy(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/curfew/policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create curfew policy."));
        return res;
    },

    async updateCurfewPolicy(policyId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/curfew/policies/${policyId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update curfew policy."));
        return res;
    },

    async submitMovementRequest(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/requests`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit movement request."));
        return res;
    },

    async getMovementRequests(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/movement/requests${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load movement requests.");
        return await response.json();
    },

    async getMovementRequest(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/requests/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load movement request details.");
        return await response.json();
    },

    async approveMovementRequest(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/requests/${id}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to approve movement request."));
        return res;
    },

    async rejectMovementRequest(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/requests/${id}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reject movement request."));
        return res;
    },

    async processGuardianConsent(id, consentDecision, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/requests/${id}/guardian-consent`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ consent_decision: consentDecision, remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to process guardian consent."));
        return res;
    },

    async verifyStudentGateExit(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/passes/verify-exit`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify gate exit."));
        return res;
    },

    async verifyStudentGateReturn(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/passes/verify-return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to verify gate return."));
        return res;
    },

    async getCurfewViolations(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/movement/curfew/violations${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load curfew violations.");
        return await response.json();
    },

    async submitCurfewExplanation(violationId, explanation) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/curfew/violations/${violationId}/explanation`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ explanation })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit explanation."));
        return res;
    },

    async adjudicateCurfewViolation(violationId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/curfew/violations/${violationId}/adjudicate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to adjudicate violation."));
        return res;
    },

    async requestLeaveExtension(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/extensions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to request leave extension."));
        return res;
    },

    async adjudicateLeaveExtension(extensionId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/extensions/${extensionId}/adjudicate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to adjudicate extension."));
        return res;
    },

    async createMovementRestriction(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/restrictions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create movement restriction."));
        return res;
    },

    async getMovementRestrictions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/movement/restrictions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load movement restrictions.");
        return await response.json();
    },

    async revokeMovementRestriction(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/restrictions/${id}/revoke`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to revoke movement restriction."));
        return res;
    },

    async getStudentPresenceSummary(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/movement/presence/summary${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load student presence summary.");
        return await response.json();
    },

    async captureEmergencyPresenceSnapshot(reason = "Emergency Evacuation Roll-Call") {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/emergency/snapshot`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to capture presence snapshot."));
        return res;
    },

    async getStudentMovementTimeline(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/movement/timeline/${studentId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to load student movement timeline.");
        return await response.json();
    },

    async getMovementAnalytics(endpointName, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/movement/analytics/${endpointName}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(`Failed to load movement analytics: ${endpointName}`);
        return await response.json();
    },

    // ==================== FINANCIAL & FEE MANAGEMENT APIS ====================

    async getFeeStructures(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load fee structures."));
        return await response.json();
    },

    async createFeeStructure(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create fee structure."));
        return res;
    },

    async getFeeStructure(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load fee structure."));
        return await response.json();
    },

    async updateFeeStructure(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update fee structure."));
        return res;
    },

    async deleteFeeStructure(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to delete fee structure."));
        return res;
    },

    async getInvoices(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load invoices."));
        return await response.json();
    },

    async createInvoice(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create invoice."));
        return res;
    },

    async createBulkInvoices(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/bulk`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to generate bulk invoices."));
        return res;
    },

    async getInvoice(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load invoice details."));
        return await response.json();
    },

    async applyInvoiceDiscount(id, discountAmount, discountReason) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}/discount`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ discount_amount: discountAmount, discount_reason: discountReason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to apply discount."));
        return res;
    },

    async cancelInvoice(id, cancellationReason) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}/cancel`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ cancellation_reason: cancellationReason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to cancel invoice."));
        return res;
    },

    async getStudentInvoices(studentId, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/student/${studentId}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load student invoices."));
        return await response.json();
    },

    async getInvoiceReceipt(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}/receipt`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load invoice receipt."));
        return await response.json();
    },

    async getPayments(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load payments."));
        return await response.json();
    },

    async recordPayment(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record payment."));
        return res;
    },

    async getPayment(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load payment details."));
        return await response.json();
    },

    async reversePayment(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments/${id}/reverse`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reversal_reason: reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reverse payment."));
        return res;
    },

    async getRefunds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/refunds${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load refunds."));
        return await response.json();
    },

    async requestRefund(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/refunds`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create refund request."));
        return res;
    },

    async reviewRefund(id, action, reason = "", transactionRef = "") {
        const endpoint = action.toLowerCase();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/refunds/${id}/${endpoint}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ action, reason, transaction_reference: transactionRef })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, `Failed to ${action} refund.`));
        return res;
    },

    async getFinancialDashboard(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/fees/dashboard${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load financial dashboard."));
        return await response.json();
    },

    async getFinancialReports(reportType, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/reports/${reportType}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to generate financial report."));
        return await response.json();
    },

    async exportFinancialCsv(reportType, params = {}) {
        const allParams = { report_type: reportType, ...params };
        const qs = new URLSearchParams(allParams).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/reports/export?${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error("Failed to export financial CSV.");
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `finance_${reportType}_${new Date().toISOString().slice(0, 10)}.csv`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        a.remove();
        return true;
    },

    // ==================== MESS MANAGEMENT API ====================
    async getMessMenus(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load mess menus."));
        return await response.json();
    },

    async createMessMenu(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create mess menu."));
        return res;
    },

    async updateMessMenu(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update mess menu."));
        return res;
    },

    async deleteMessMenu(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to delete mess menu."));
        return res;
    },

    async getMessSubscriptions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/subscriptions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load mess subscriptions."));
        return await response.json();
    },

    async createMessSubscription(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/subscriptions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create mess subscription."));
        return res;
    },

    async updateMessSubscriptionStatus(id, action, reason = "") {
        const qs = new URLSearchParams({ reason }).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/subscriptions/${id}/${action}?${qs}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, `Failed to ${action} subscription.`));
        return res;
    },

    async getMealAttendance(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load meal attendance."));
        return await response.json();
    },

    async recordMealAttendance(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record meal attendance."));
        return res;
    },

    async verifyMealAttendanceQR(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance/qr-verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "QR verification failed."));
        return res;
    },

    async correctMealAttendance(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to correct attendance."));
        return res;
    },

    async getMessDashboard(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/mess/dashboard${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load mess dashboard."));
        return await response.json();
    },

    // ==================== INVENTORY & STOCK API ====================
    async getInventoryCategories() {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/categories`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load categories."));
        return await response.json();
    },

    async createInventoryCategory(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create category."));
        return res;
    },

    async getSuppliers(activeOnly = false) {
        const qs = activeOnly ? "?active_only=true" : "";
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/suppliers${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load suppliers."));
        return await response.json();
    },

    async createSupplier(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/suppliers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create supplier."));
        return res;
    },

    async updateSupplier(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/suppliers/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update supplier."));
        return res;
    },

    async getInventoryItems(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/items${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load items."));
        return await response.json();
    },

    async createInventoryItem(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/items`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create item."));
        return res;
    },

    async updateInventoryItem(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/items/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update item."));
        return res;
    },

    async recordStockInward(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/stock/inward`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record stock inward."));
        return res;
    },

    async recordStockOutward(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/stock/outward`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record stock outward."));
        return res;
    },

    async recordStockAdjustment(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/stock/adjustment`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record stock adjustment."));
        return res;
    },

    async getInventoryTransactions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/transactions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load transactions."));
        return await response.json();
    },

    async getInventoryDashboard() {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/dashboard`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load inventory dashboard."));
        return await response.json();
    },

    // ==================== M3.2: MESS REBATES API ====================
    async getMessRebates(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load mess rebates."));
        return await response.json();
    },

    async createMessRebate(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit mess rebate request."));
        return res;
    },

    async decideMessRebate(id, decision) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates/${id}/decision`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(decision)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to decide mess rebate."));
        return res;
    },

    async creditMessRebate(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates/${id}/credit`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to credit mess rebate."));
        return res;
    },

    // ==================== M3.2: KITCHEN RECIPES & BOM API ====================
    async getKitchenRecipes(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load kitchen recipes."));
        return await response.json();
    },

    async createKitchenRecipe(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create kitchen recipe."));
        return res;
    },

    async getKitchenRecipe(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load recipe details."));
        return await response.json();
    },

    async updateKitchenRecipe(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update kitchen recipe."));
        return res;
    },

    async calculateKitchenBOM(id, targetHeadcount) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes/${id}/calculate-bom`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ target_headcount: targetHeadcount })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to calculate BOM."));
        return res;
    },

    // ==================== M3.2: KITCHEN PRODUCTION LOGS API ====================
    async getKitchenProductionLogs(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/production-logs${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load kitchen production logs."));
        return await response.json();
    },

    async createKitchenProductionLog(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/production-logs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to record kitchen production log."));
        return res;
    },

    // ==================== M3.2: KITCHEN RATION REQUISITIONS API ====================
    async getKitchenRationRequisitions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load ration requisitions."));
        return await response.json();
    },

    async createKitchenRationRequisition(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit ration requisition."));
        return res;
    },

    async getKitchenRationRequisition(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load requisition details."));
        return await response.json();
    },

    async issueKitchenRationRequisition(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions/${id}/issue`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to issue ration requisition."));
        return res;
    },

    // ==================== M3.2: KITCHEN HYGIENE AUDITS API ====================
    async getKitchenHygieneAudits(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/hygiene-audits${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load hygiene audits."));
        return await response.json();
    },

    async createKitchenHygieneAudit(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/hygiene-audits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to submit kitchen hygiene audit."));
        return res;
    },

    // ==================== M3.2: PURCHASE ORDERS API ====================
    async getPurchaseOrders(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load purchase orders."));
        return await response.json();
    },

    async createPurchaseOrder(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create purchase order."));
        return res;
    },

    async getPurchaseOrder(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load purchase order details."));
        return await response.json();
    },

    async decidePurchaseOrder(id, decision) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders/${id}/decision`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(decision)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to decide purchase order."));
        return res;
    },

    async receivePurchaseOrderGoods(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders/${id}/receive`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to receive goods against purchase order."));
        return res;
    },

    // ==================== NOTIFICATIONS API ====================
    async getNotifications(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/notifications${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load notifications."));
        return await response.json();
    },

    async getUnreadNotificationCount() {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/unread-count`, {
            headers: this.getHeaders()
        });
        if (!response.ok) return { unread_count: 0 };
        return await response.json();
    },

    async markNotificationRead(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/${id}/read`, {
            method: "POST",
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to mark notification as read."));
        return await response.json();
    },

    async markAllNotificationsRead() {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/read-all`, {
            method: "POST",
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to mark all as read."));
        return await response.json();
    },

    async getNotificationPreferences() {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/preferences`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load notification preferences."));
        return await response.json();
    },

    async updateNotificationPreferences(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/preferences`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to update notification preferences."));
        return await response.json();
    },

    // ==================== ANNOUNCEMENTS API ====================
    async getAnnouncements(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/announcements${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load announcements."));
        return await response.json();
    },

    async createAnnouncement(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create announcement."));
        return res;
    },

    async getAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load announcement."));
        return await response.json();
    },

    async updateAnnouncement(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update announcement."));
        return res;
    },

    async publishAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/publish`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to publish announcement."));
        return res;
    },

    async archiveAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/archive`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to archive announcement."));
        return res;
    },

    async acknowledgeAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/acknowledge`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to acknowledge announcement."));
        return res;
    },

    async getAnnouncementViews(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/views`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load views."));
        return await response.json();
    },

    // ==================== SYSTEM ADMINISTRATION API ====================
    async getAdminSettings(category = null) {
        const url = `${this.baseUrl}/api/v1/admin/settings${category ? '?category=' + encodeURIComponent(category) : ''}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load system settings."));
        return await response.json();
    },

    async updateAdminSettings(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/settings`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update system settings."));
        return res;
    },

    async getAdminSettingsHistory(limit = 50) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/settings/history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load settings history."));
        return await response.json();
    },

    async getAdminUsers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load users directory."));
        return await response.json();
    },

    async getAdminUserDetail(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load user details."));
        return await response.json();
    },

    async updateAdminUserStatus(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/status`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update user status."));
        return res;
    },

    async updateAdminUserRoles(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update user roles."));
        return res;
    },

    async assignAdminUserRole(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/assign`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to assign user role."));
        return res;
    },

    async revokeAdminUserRole(id, roleName, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/${encodeURIComponent(roleName)}/revoke`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to revoke user role."));
        return res;
    },

    async suspendAdminUserRole(id, roleName, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/${encodeURIComponent(roleName)}/suspend`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to suspend user role."));
        return res;
    },

    async reactivateAdminUserRole(id, roleName, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/${encodeURIComponent(roleName)}/reactivate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reactivate user role."));
        return res;
    },

    async getAdminUserScopes(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/scopes`, {
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to fetch user scopes."));
        return res;
    },

    async assignAdminUserScope(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/scopes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to assign user scope."));
        return res;
    },

    async revokeAdminUserScope(id, scopeId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/scopes/${scopeId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to revoke user scope."));
        return res;
    },

    async getAdminSodRules() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/sod/rules`, {
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to fetch SoD rules."));
        return res;
    },

    async adminResetPassword(id, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/password-reset`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to reset password."));
        return res;
    },

    async getAdminRoles() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load roles."));
        return await response.json();
    },

    async createAdminRole(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create custom role."));
        return res;
    },

    async deleteAdminRole(roleId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles/${roleId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to delete role."));
        return res;
    },

    async getAdminPermissions() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/permissions`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load permissions."));
        return await response.json();
    },

    async getDepartments() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/departments`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load departments."));
        return await response.json();
    },

    async getDashboards() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/dashboards`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load dashboards."));
        return await response.json();
    },

    async getDashboardById(dashboardId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/dashboards/${dashboardId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, `Failed to load dashboard ${dashboardId}.`));
        return await response.json();
    },

    async getRoleHistory(limit = 100) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/role-history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load role history."));
        return await response.json();
    },

    async getPermissionHistory(limit = 100) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/permission-history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load permission history."));
        return await response.json();
    },

    async updateRolePermissions(roleId, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles/${roleId}/permissions`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to update role permissions."));
        return res;
    },

    async getAdminAuditLogs(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admin/audit-logs${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load audit logs."));
        return await response.json();
    },

    async getAdminAuditLogDetail(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/audit-logs/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load audit log."));
        return await response.json();
    },

    getAdminAuditLogsExportUrl(params = {}) {
        const qs = new URLSearchParams(params).toString();
        return `${this.baseUrl}/api/v1/admin/audit-logs/export${qs ? '?' + qs : ''}`;
    },

    async createBackup(note = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/backups${note ? '?note=' + encodeURIComponent(note) : ''}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to create database backup."));
        return res;
    },

    async listBackups() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/backups`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to list backups."));
        return await response.json();
    },

    async restoreBackup(backupFilename) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/backups/restore?backup_filename=${encodeURIComponent(backupFilename)}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to restore database backup."));
        return res;
    },

    async getPendingRegistrations() {
        const response = await this.request(`${this.baseUrl}/api/v1/registrations/pending`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error(this.formatErrorDetail((await response.json().catch(() => ({}))).detail, "Failed to load pending registrations."));
        return await response.json();
    },

    async processRegistrationAction(id, action, reason = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/registrations/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ action, reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(this.formatErrorDetail(res.detail, "Failed to process registration action."));
        return res;
    },

    // ==========================================
    // SA-02: Complete Infrastructure API Suite
    // ==========================================
    async getInstitution() {
        const res = await this.request(`${this.baseUrl}/api/v1/institutions`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load institution profile."));
        return await res.json();
    },

    async updateInstitution(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/institutions`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update institution profile."));
        return await res.json();
    },

    async updateInstitutionConfig(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/institutions/config`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update institution config."));
        return await res.json();
    },

    async getCampuses(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/campuses${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load campuses."));
        return await res.json();
    },

    async getCampus(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load campus details."));
        return await res.json();
    },

    async createCampus(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create campus."));
        return await res.json();
    },

    async updateCampus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update campus."));
        return await res.json();
    },

    async setCampusStatus(id, operatingStatus, isActive = 1) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ operating_status: operatingStatus, is_active: isActive })
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update campus status."));
        return await res.json();
    },

    async assignCampusAdmin(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}/admin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to assign campus admin."));
        return await res.json();
    },

    async deleteCampus(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete campus."));
        return await res.json();
    },

    async getHostelsExtended(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load hostels."));
        return await res.json();
    },

    async getHostelExtended(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load hostel details."));
        return await res.json();
    },

    async createHostelExtended(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create hostel."));
        return await res.json();
    },

    async updateHostelExtended(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update hostel."));
        return await res.json();
    },

    async assignHostelLeadership(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}/leadership`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update hostel leadership."));
        return await res.json();
    },

    async updateHostelCategory(id, category) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}/category`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ category })
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update hostel category."));
        return await res.json();
    },

    async deleteHostelExtended(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete hostel."));
        return await res.json();
    },

    async getBuildingsExtended(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load buildings."));
        return await res.json();
    },

    async createBuildingExtended(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create building."));
        return await res.json();
    },

    async updateBuildingExtended(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update building."));
        return await res.json();
    },

    async deleteBuildingExtended(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete building."));
        return await res.json();
    },

    async getBlocks(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/blocks${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load blocks."));
        return await res.json();
    },

    async createBlock(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/blocks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create block."));
        return await res.json();
    },

    async updateBlock(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/blocks/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update block."));
        return await res.json();
    },

    async deleteBlock(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/blocks/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete block."));
        return await res.json();
    },

    async getFloors(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/floors${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load floors."));
        return await res.json();
    },

    async createFloor(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/floors`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create floor."));
        return await res.json();
    },

    async updateFloor(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/floors/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update floor."));
        return await res.json();
    },

    async deleteFloor(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/floors/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete floor."));
        return await res.json();
    },

    async getRooms(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/rooms${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load rooms."));
        return await res.json();
    },

    async getRoom(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load room details."));
        return await res.json();
    },

    async createRoom(data, autoCreateBeds = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms?auto_create_beds=${autoCreateBeds}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create room."));
        return await res.json();
    },

    async updateRoom(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update room."));
        return await res.json();
    },

    async updateRoomCapacity(id, capacity) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}/capacity`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ capacity })
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update room capacity."));
        return await res.json();
    },

    async updateRoomMaintenance(id, maintenanceStatus, status = null) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}/maintenance`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ maintenance_status: maintenanceStatus, status })
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update room maintenance."));
        return await res.json();
    },

    async deleteRoom(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete room."));
        return await res.json();
    },

    async getBeds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/beds${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load beds."));
        return await res.json();
    },

    async getBed(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load bed details."));
        return await res.json();
    },

    async createBed(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to create bed."));
        return await res.json();
    },

    async updateBed(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update bed."));
        return await res.json();
    },

    async updateBedMaintenance(id, maintenanceStatus, status = null, notes = "") {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}/maintenance`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ maintenance_status: maintenanceStatus, status, notes })
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to update bed maintenance."));
        return await res.json();
    },

    async deleteBed(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to delete bed."));
        return await res.json();
    },

    async getInfrastructureHierarchy(campusId = null, hostelId = null) {
        const params = {};
        if (campusId) params.campus_id = campusId;
        if (hostelId) params.hostel_id = hostelId;
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hierarchy${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load infrastructure hierarchy."));
        return await res.json();
    },

    async getCapacityMetrics(campusId = null, hostelId = null) {
        const params = {};
        if (campusId) params.campus_id = campusId;
        if (hostelId) params.hostel_id = hostelId;
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/capacity${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load capacity metrics."));
        return await res.json();
    },

    async bulkImportInfrastructure(entityType, records, dryRun = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/import`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ entity_type: entityType, records, dry_run: dryRun })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(data.detail, "Bulk import failed."));
        return data;
    },

    async bulkExportInfrastructure(entityType, campusId = null, hostelId = null, format = "json") {
        const params = { entity_type: entityType, format };
        if (campusId) params.campus_id = campusId;
        if (hostelId) params.hostel_id = hostelId;
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/export?${qs}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error("Bulk export failed.");
        if (format.toLowerCase() === "csv") {
            return await res.text();
        }
        return await res.json();
    },

    // ==========================================
    // SA-03: Department Management API
    // ==========================================
    async getDepartmentsRegistry(filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load departments registry."));
        return await res.json();
    },

    async getDepartmentHierarchyTree() {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/hierarchy/tree`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load department hierarchy."));
        return await res.json();
    },

    async getDepartmentById(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, `Failed to load department ${id}.`));
        return await res.json();
    },

    async createDepartment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create department."));
        return body;
    },

    async updateDepartment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update department."));
        return body;
    },

    async updateDepartmentStatus(id, status) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ status })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update department status."));
        return body;
    },

    async deleteDepartment(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to delete department."));
        return body;
    },

    async getDepartmentStaff(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/staff`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load department staff."));
        return await res.json();
    },

    async assignDepartmentStaff(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/staff`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign staff."));
        return body;
    },

    async transferDepartmentStaff(deptId, userId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/staff/${userId}/transfer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to transfer staff."));
        return body;
    },

    async getDepartmentLeadership(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/leadership`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load leadership history."));
        return await res.json();
    },

    async appointDepartmentLeadership(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/leadership`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to appoint leader."));
        return body;
    },

    async getDepartmentResponsibilities(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/responsibilities`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load responsibilities."));
        return await res.json();
    },

    async createDepartmentResponsibility(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/responsibilities`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create responsibility."));
        return body;
    },

    async getDepartmentAnalyticsSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/analytics/summary`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load department analytics."));
        return await res.json();
    },

    // ==========================================
    // SA-04: Department Operations & Administration API
    // ==========================================
    async getDepartmentOperationsSummary(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/operations/summary`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load operations cockpit summary."));
        return await res.json();
    },

    async getDepartmentTasks(deptId, filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/tasks${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load department tasks."));
        return await res.json();
    },

    async createDepartmentTask(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/tasks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create task."));
        return body;
    },

    async updateDepartmentTask(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/tasks/${taskId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update task."));
        return body;
    },

    async getDepartmentTaskComments(taskId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/tasks/${taskId}/comments`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load task comments."));
        return await res.json();
    },

    async addDepartmentTaskComment(taskId, commentText) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/tasks/${taskId}/comments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ comment_text: commentText })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add task comment."));
        return body;
    },

    async getDepartmentApprovals(deptId, filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/approvals${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load department approvals."));
        return await res.json();
    },

    async createDepartmentApproval(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/approvals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit approval request."));
        return body;
    },

    async actionDepartmentApproval(approvalId, status, comments = "") {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/approvals/${approvalId}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ status, comments })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to action approval request."));
        return body;
    },

    async getDepartmentRequests(deptId, filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/requests${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load service desk requests."));
        return await res.json();
    },

    async createDepartmentRequest(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/requests`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit service desk request."));
        return body;
    },

    async updateDepartmentRequest(requestId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/requests/${requestId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update service desk request."));
        return body;
    },

    async getDepartmentAnnouncements(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/announcements`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load announcements."));
        return await res.json();
    },

    async createDepartmentAnnouncement(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/announcements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create announcement."));
        return body;
    },

    async getDepartmentResources(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/resources`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load resources."));
        return await res.json();
    },

    async createDepartmentResource(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/resources`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to register resource."));
        return body;
    },

    async updateDepartmentResource(resourceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/resources/${resourceId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update resource."));
        return body;
    },

    async getDepartmentSLAPolicies(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/sla`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load SLA policies."));
        return await res.json();
    },

    async upsertDepartmentSLAPolicy(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/sla`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to save SLA policy."));
        return body;
    },

    async getDepartmentMeetings(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/meetings`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load meetings."));
        return await res.json();
    },

    async createDepartmentMeeting(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/meetings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to schedule meeting."));
        return body;
    },

    async updateDepartmentMeeting(meetingId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/meetings/${meetingId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update meeting."));
        return body;
    },

    async getDepartmentDocuments(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/documents`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load documents."));
        return await res.json();
    },

    async createDepartmentDocument(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to upload document."));
        return body;
    },

    // =========================================================================
    // M1.2: INSTITUTIONAL GOVERNANCE & ADMINISTRATIVE MANAGEMENT
    // =========================================================================

    async getGovernanceSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/summary`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load governance summary."));
        return await res.json();
    },

    async getGovernanceHierarchy() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/hierarchy`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load governance hierarchy tree."));
        return await res.json();
    },

    async updateInstitutionStatus(instId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/institutions/${instId}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update institution status."));
        return body;
    },

    async getGovernanceActivity(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/institutions/1/activity?limit=${limit}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load activity log."));
        return await res.json();
    },

    async listGovernanceLeadership(entityType = "", entityId = "") {
        let url = `${this.baseUrl}/api/v1/governance/leadership`;
        const params = [];
        if (entityType) params.push(`entity_type=${entityType}`);
        if (entityId) params.push(`entity_id=${entityId}`);
        if (params.length) url += `?${params.join("&")}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load leadership roster."));
        return await res.json();
    },

    async appointLeadership(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/leadership`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to appoint leadership."));
        return body;
    },

    async listGovernanceStaff(entityType = "", entityId = "", status = "") {
        let url = `${this.baseUrl}/api/v1/governance/staff`;
        const params = [];
        if (entityType) params.push(`entity_type=${entityType}`);
        if (entityId) params.push(`entity_id=${entityId}`);
        if (status) params.push(`status=${status}`);
        if (params.length) url += `?${params.join("&")}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list staff."));
        return await res.json();
    },

    async assignGovernanceStaff(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/staff`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign staff."));
        return body;
    },

    async listGovernancePolicies(category = "", scopeType = "", status = "") {
        let url = `${this.baseUrl}/api/v1/governance/policies`;
        const params = [];
        if (category) params.push(`category=${category}`);
        if (scopeType) params.push(`scope_type=${scopeType}`);
        if (status) params.push(`status=${status}`);
        if (params.length) url += `?${params.join("&")}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list policies."));
        return await res.json();
    },

    async createGovernancePolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create policy draft."));
        return body;
    },

    async submitGovernancePolicy(policyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies/${policyId}/submit`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit policy."));
        return body;
    },

    async approveGovernancePolicy(policyId, data = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies/${policyId}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to approve policy."));
        return body;
    },

    async publishGovernancePolicy(policyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies/${policyId}/publish`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to publish policy."));
        return body;
    },

    async getEffectiveGovernanceConfigs(entityType, entityId) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/configs/effective/${entityType}/${entityId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load effective configs."));
        return await res.json();
    },

    async setGovernanceConfig(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/configs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to set config."));
        return body;
    },

    async listGovernanceCalendar(startDate = "", endDate = "", eventType = "") {
        let url = `${this.baseUrl}/api/v1/governance/calendar`;
        const params = [];
        if (startDate) params.push(`start_date=${startDate}`);
        if (endDate) params.push(`end_date=${endDate}`);
        if (eventType) params.push(`event_type=${eventType}`);
        if (params.length) url += `?${params.join("&")}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load calendar events."));
        return await res.json();
    },

    async listGovernanceInspections(status = "") {
        let url = `${this.baseUrl}/api/v1/governance/inspections`;
        if (status) url += `?status=${status}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load inspections."));
        return await res.json();
    },

    // ==================== M2.2: WARDEN OPERATIONS & COMMAND CENTER APIS ====================
    async getWardenDashboard(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/wardens/dashboard`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to load warden dashboard."));
        return await res.json();
    },

    async createShiftHandover(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/shift-handovers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create shift handover."));
        return body;
    },

    async ackShiftHandover(handoverId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/shift-handovers/${handoverId}/ack`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to acknowledge shift handover."));
        return body;
    },

    async listShiftHandovers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/wardens/shift-handovers${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list shift handovers."));
        return await res.json();
    },

    async recordRoomInspection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/room-inspections`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record room inspection."));
        return body;
    },

    async listRoomInspections(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/wardens/room-inspections${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list room inspections."));
        return await res.json();
    },

    async triggerParentAlerts(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/trigger-parent-alerts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to trigger parent alerts."));
        return body;
    },

    async triggerAttendanceParentAlerts(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/attendance/parent-alerts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to trigger attendance alerts."));
        return body;
    },

    async submitLeaveParentConsent(leaveId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/leaves/${leaveId}/parent-consent`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record parent consent."));
        return body;
    },

    // ==================== M2.2: DISCIPLINE & STUDENT CONDUCT APIS ====================
    async reportDisciplinaryIncident(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/incidents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to report incident."));
        return body;
    },

    async listDisciplinaryIncidents(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/discipline/incidents${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list disciplinary incidents."));
        return await res.json();
    },

    async getDisciplinaryIncident(incidentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/incidents/${incidentId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch incident details."));
        return await res.json();
    },

    async updateDisciplinaryIncident(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/incidents/${incidentId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update incident."));
        return body;
    },

    async issueDisciplinaryAction(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue disciplinary action."));
        return body;
    },

    async listDisciplinaryActions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/discipline/actions${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list disciplinary actions."));
        return await res.json();
    },

    async getDisciplinaryAction(actionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions/${actionId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch disciplinary action."));
        return await res.json();
    },

    async submitDisciplinaryAppeal(actionId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions/${actionId}/appeal`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit appeal."));
        return body;
    },

    async decideDisciplinaryAppeal(actionId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions/${actionId}/appeal-decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide appeal."));
        return body;
    },

    // ==================== M2.2: STUDENT WELFARE & ANTI-RAGGING APIS ====================
    async createWelfareRecord(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/records`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create welfare record."));
        return body;
    },

    async listWelfareRecords(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/welfare/records${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list welfare records."));
        return await res.json();
    },

    async getWelfareRecord(recordId) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/records/${recordId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch welfare record."));
        return await res.json();
    },

    async updateWelfareRecord(recordId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/records/${recordId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update welfare record."));
        return body;
    },

    async submitAntiRaggingComplaint(data) {
        const headers = { "Content-Type": "application/json" };
        if (this.token) {
            headers["Authorization"] = `Bearer ${this.token}`;
        }
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/anti-ragging`, {
            method: "POST",
            headers: headers,
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to lodge anti-ragging complaint."));
        return body;
    },

    async listAntiRaggingComplaints(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/welfare/anti-ragging${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list anti-ragging complaints."));
        return await res.json();
    },

    async getAntiRaggingComplaint(complaintId) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/anti-ragging/${complaintId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch anti-ragging complaint."));
        return await res.json();
    },

    async updateAntiRaggingInvestigation(complaintId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/anti-ragging/${complaintId}/investigate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update investigation."));
        return body;
    },

    // ==================== M3.1: TREASURY, CHALLANS, CASHIER & GATEWAY ====================
    async generateBankChallan(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/challans`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate bank challan."));
        return body;
    },

    async listBankChallans(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/fees/challans${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list bank challans."));
        return await res.json();
    },

    async getBankChallan(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/challans/${id}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch bank challan."));
        return await res.json();
    },

    async verifyBankChallan(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/challans/${id}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify bank challan."));
        return body;
    },

    async openCashierShift(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/open`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to open cashier shift."));
        return body;
    },

    async listCashierShifts(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/fees/cashier/shifts${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list cashier shifts."));
        return await res.json();
    },

    async getCashierShift(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/${id}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch cashier shift."));
        return await res.json();
    },

    async closeCashierShift(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/${id}/close`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to close cashier shift."));
        return body;
    },

    async reconcileCashierShift(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/${id}/reconcile`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to reconcile cashier shift."));
        return body;
    },

    async requestFeeWaiver(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/waivers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit fee waiver request."));
        return body;
    },

    async listFeeWaivers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/fees/waivers${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to list fee waivers."));
        return await res.json();
    },

    async getFeeWaiver(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/waivers/${id}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error(this.formatErrorDetail((await res.json().catch(() => ({}))).detail, "Failed to fetch fee waiver."));
        return await res.json();
    },

    async decideFeeWaiver(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/waivers/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record fee waiver decision."));
        return body;
    },

    async createGatewayOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/gateway/order`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create gateway order."));
        return body;
    },

    async captureGatewayPayment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/gateway/capture`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to capture gateway payment."));
        return body;
    },

    // =========================================================================
    // M4.1 SECURITY, SURVEILLANCE & EMERGENCY APIS
    // =========================================================================
    async getGateEntries(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/gate-entries?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch gate entry logs."));
        return body;
    },

    async createGateEntry(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/gate-entries`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to log gate entry."));
        return body;
    },

    async exitGateEntry(id, data = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/gate-entries/${id}/exit`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to log gate exit."));
        return body;
    },

    async getSecurityIncidents(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/incidents?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch security incidents."));
        return body;
    },

    async createSecurityIncident(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/incidents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to report security incident."));
        return body;
    },

    async actionSecurityIncident(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/incidents/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to action security incident."));
        return body;
    },

    async getNightPatrols(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/patrols?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch patrol logs."));
        return body;
    },

    async createNightPatrol(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/patrols`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to log night patrol."));
        return body;
    },

    async getBlacklist() {
        const res = await this.request(`${this.baseUrl}/api/v1/security/blacklist`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch blacklist."));
        return body;
    },

    async createBlacklist(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/blacklist`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to blacklist visitor."));
        return body;
    },

    async getEmergencySOS(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/sos?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch emergency SOS alarms."));
        return body;
    },

    async triggerEmergencySOS(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/sos`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to trigger emergency SOS."));
        return body;
    },

    async actionEmergencySOS(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/sos/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to action emergency SOS."));
        return body;
    },

    async getEmergencyBroadcasts(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/broadcasts?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch emergency broadcasts."));
        return body;
    },

    async createEmergencyBroadcast(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/broadcasts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create emergency broadcast."));
        return body;
    },

    // =========================================================================
    // M4.1 MEDICAL & HEALTHCARE APIS
    // =========================================================================
    async getStudentMedicalProfile(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/profiles/${studentId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch student medical profile."));
        return body;
    },

    async upsertStudentMedicalProfile(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/profiles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to save medical profile."));
        return body;
    },

    async getClinicOPDVisits(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/opd-visits?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch clinic OPD visits."));
        return body;
    },

    async getClinicOPDVisit(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/opd-visits/${id}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch OPD visit details."));
        return body;
    },

    async createClinicOPDVisit(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/opd-visits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record OPD consultation."));
        return body;
    },

    async getSickLeaveCertificates(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/certificates?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch medical certificates."));
        return body;
    },

    async createSickLeaveCertificate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/certificates`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue sick leave certificate."));
        return body;
    },

// ========================================================================
    // M4.12 MEDICAL, HEALTHCARE, PHARMACY & EMERGENCY MANAGEMENT (PHASE 27)
    // ========================================================================

    async getHealthcareDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/dashboard/metrics`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch healthcare dashboard metrics."));
        return body;
    },

    async getPharmacyDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/dashboard/metrics`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch pharmacy dashboard metrics."));
        return body;
    },

    async getPatientHealthcareProfiles(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch patient healthcare profiles."));
        return body;
    },

    async getPatientHealthcareProfile(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients/${id}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch patient healthcare profile."));
        return body;
    },

    async getPatientHealthcareProfileByUHID(uhid) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients/uhid/${encodeURIComponent(uhid)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch patient by UHID."));
        return body;
    },

    async createPatientHealthcareProfile(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create patient healthcare profile."));
        return body;
    },

    async updatePatientHealthcareProfile(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update patient healthcare profile."));
        return body;
    },

    async addPatientAllergy(profileId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients/${profileId}/allergies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record allergy."));
        return body;
    },

    async deletePatientAllergy(allergyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/allergies/${allergyId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to delete allergy."));
        return body;
    },

    async getHealthcareClinics(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/clinics?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch clinics."));
        return body;
    },

    async createHealthcareClinic(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/clinics`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to register clinic."));
        return body;
    },

    async getHealthcareStaff(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/staff?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch healthcare staff."));
        return body;
    },

    async createHealthcareStaff(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/staff`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to onboard healthcare staff."));
        return body;
    },

    async getClinicAppointments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/appointments?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch appointments."));
        return body;
    },

    async bookClinicAppointment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/appointments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to book appointment."));
        return body;
    },

    async updateClinicAppointmentStatus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/appointments/${id}/status`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update appointment status."));
        return body;
    },

    async getClinicConsultations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/consultations?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch consultations."));
        return body;
    },

    async createClinicConsultation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/consultations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record consultation."));
        return body;
    },

    async recordPatientVitals(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/vitals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record vitals."));
        return body;
    },

    async getPatientVitals(profileId, params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/patients/${profileId}/vitals?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch patient vitals."));
        return body;
    },

    async getPharmacyMedicines(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/medicines?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch pharmacy medicines."));
        return body;
    },

    async createPharmacyMedicine(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/medicines`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add medicine to pharmacy formulary."));
        return body;
    },

    async updatePharmacyMedicine(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/medicines/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update medicine."));
        return body;
    },

    async getPharmacyBatches(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/batches?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch pharmacy batches."));
        return body;
    },

    async createPharmacyBatch(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/batches`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to receive batch."));
        return body;
    },

    async getMedicalPrescriptions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/prescriptions?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch prescriptions."));
        return body;
    },

    async createMedicalPrescription(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/prescriptions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue prescription."));
        return body;
    },

    async dispensePharmacyMedicine(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/dispensations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to dispense medicine."));
        return body;
    },

    async getPharmacyDispensations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/pharmacy/dispensations?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch dispensations."));
        return body;
    },

    async getSickBayBeds(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/sickbay/beds?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch sick bay beds."));
        return body;
    },

    async createSickBayBed(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/sickbay/beds`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create sick bay bed."));
        return body;
    },

    async getSickBayAdmissions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/sickbay/admissions?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch sick bay admissions."));
        return body;
    },

    async admitToSickBay(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/sickbay/admissions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to admit patient to sick bay."));
        return body;
    },

    async dischargeFromSickBay(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/sickbay/admissions/${id}/discharge`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to discharge patient."));
        return body;
    },

    async getMedicalEmergencies(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/emergencies?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch emergencies."));
        return body;
    },

    async reportMedicalEmergency(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/emergencies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to report emergency."));
        return body;
    },

    async updateMedicalEmergencyTriage(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/emergencies/${id}/triage`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update emergency triage."));
        return body;
    },

    async getEmergencyTransports(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/emergencies/transports?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch emergency transports."));
        return body;
    },

    async dispatchEmergencyTransport(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/emergencies/transports`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to dispatch ambulance transport."));
        return body;
    },

    async updateEmergencyTransportHandover(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/emergencies/transports/${id}/handover`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update transport handover."));
        return body;
    },

    async getMedicalReferrals(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/referrals?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch medical referrals."));
        return body;
    },

    async createMedicalReferral(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/referrals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create medical referral."));
        return body;
    },

    async updateMedicalReferral(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/referrals/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update medical referral."));
        return body;
    },

    async getMedicalExpenses(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/expenses?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch medical expenses."));
        return body;
    },

    async createMedicalExpense(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/expenses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create medical expense."));
        return body;
    },

    async updateMedicalExpensePayment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/expenses/${id}/payment`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update medical expense payment."));
        return body;
    },

    async getHealthcareReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/reports/${encodeURIComponent(reportName)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch report ${reportName}.`));
        return body;
    },

    // ========================================================================
    // M4.2 FACILITY OPERATIONS (MAINTENANCE, HOUSEKEEPING, LAUNDRY, TRANSPORT & SPORTS)
    // ========================================================================
    async getPMSchedules(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/pm-schedules?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch PM schedules."));
        return body;
    },

    async createPMSchedule(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/pm-schedules`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create PM schedule."));
        return body;
    },

    async updatePMSchedule(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/pm-schedules/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update PM schedule."));
        return body;
    },

    async getRoomAssetAudits(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch room asset audits."));
        return body;
    },

    async recordRoomAssetAudit(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record room asset audit."));
        return body;
    },

    async getRoomAssetAudit(auditId) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits/${auditId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load room asset audit details."));
        return body;
    },

    async updateRoomAssetAudit(auditId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits/${auditId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update room asset audit."));
        return body;
    },

    async deleteRoomAssetAudit(auditId) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits/${auditId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to archive room asset audit."));
        return body;
    },

    async getSpareParts(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/spare-parts?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch spare parts."));
        return body;
    },

    async addSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/spare-parts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add spare part."));
        return body;
    },

    async consumeSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/spare-parts/consume`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record part consumption."));
        return body;
    },

    async getHousekeepingLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/logs?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping logs."));
        return body;
    },

    async createHousekeepingLog(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/logs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create housekeeping log."));
        return body;
    },

    async inspectHousekeepingLog(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/logs/${id}/inspect`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to inspect housekeeping log."));
        return body;
    },

    async getRoomTurnarounds() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/room-turnaround`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch room turnarounds."));
        return body;
    },

    async updateRoomTurnaround(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/room-turnaround`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update room turnaround."));
        return body;
    },

    async getLaundryBatches(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/batches?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch laundry batches."));
        return body;
    },

    async createLaundryBatch(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/batches`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create laundry batch."));
        return body;
    },

    async updateLaundryBatchStatus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/batches/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update laundry batch status."));
        return body;
    },

    async getLinenInventory(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/linen-inventory?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch linen inventory."));
        return body;
    },

    async upsertLinenInventory(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/linen-inventory`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update linen inventory."));
        return body;
    },

    async getCampusVehicles() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/vehicles`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch campus vehicles."));
        return body;
    },

    async createCampusVehicle(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/vehicles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to register vehicle."));
        return body;
    },

    async getTransportRoutes() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/routes`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch transport routes."));
        return body;
    },

    async createTransportRoute(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/routes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create transport route."));
        return body;
    },

    async getTransportRequisitions() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/requisitions`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch transport requisitions."));
        return body;
    },

    async submitTransportRequisition(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/requisitions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit transport requisition."));
        return body;
    },

    async actionTransportRequisition(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/requisitions/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to action transport requisition."));
        return body;
    },

    async getSportsEquipment(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/equipment?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch sports equipment."));
        return body;
    },

    async createSportsEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/equipment`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add sports equipment."));
        return body;
    },

    async getSportsIssuances(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/issuances?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch sports issuances."));
        return body;
    },

    async issueSportsEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/issuances`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue sports equipment."));
        return body;
    },

    async returnSportsEquipment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/issuances/${id}/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to return sports equipment."));
        return body;
    },

    async getSportsBookings(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/bookings?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch sports bookings."));
        return body;
    },

    async bookSportsFacility(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/bookings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to book sports facility."));
        return body;
    },

    // ========================================================================
    // M5.1 UNIFIED WORKFLOW, GRIEVANCE & NO-DUES CLEARANCE API
    // ========================================================================
    async createGrievance(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit grievance."));
        return body;
    },

    async getGrievances(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch grievances."));
        return body;
    },

    async scheduleGrievanceHearing(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/hearings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to schedule hearing."));
        return body;
    },

    async recordGrievanceWitnessStatement(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/witnesses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record witness statement."));
        return body;
    },

    async listWitnessStatements(grievanceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/${grievanceId}/witnesses`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch witness depositions."));
        return body;
    },

    async submitGrievanceATR(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/atr`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit Action Taken Report."));
        return body;
    },

    async listGrievanceATRs(grievanceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/${grievanceId}/atr`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load Action Taken Reports."));
        return body;
    },

    async updateGrievanceATR(atrId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/atr/${atrId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update Action Taken Report."));
        return body;
    },

    async concludeGrievanceATR(grievanceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/${grievanceId}/atr/conclude`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to conclude Action Taken Report."));
        return body;
    },

    async appealGrievanceVerdict(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/appeals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit grievance appeal."));
        return body;
    },

    async reviewGrievanceAppeal(appealId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/appeals/${appealId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to adjudicate grievance appeal."));
        return body;
    },

    async createNoDuesRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create No-Dues clearance request."));
        return body;
    },

    async getNoDuesRequest(requestId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues/${requestId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch No-Dues request."));
        return body;
    },

    async getNoDuesRequests(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list No-Dues requests."));
        return body;
    },

    async signOffNoDuesClearance(requestId, departmentName, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues/${requestId}/clearances/${encodeURIComponent(departmentName)}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to sign off clearance."));
        return body;
    },

    async triggerSLAEscalation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/sla/escalations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to trigger SLA escalation."));
        return body;
    },

    async getSLAEscalations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/sla/escalations${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch SLA escalations."));
        return body;
    },

    // ==========================================
    // PHASE 03: MASTER DATA MANAGEMENT (MDM) API
    // ==========================================
    async getMdmOverview() {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/overview`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch MDM overview."));
        return body;
    },

    async getMdmAcademicYears(activeOnly = false) {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-years?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch academic years."));
        return body;
    },

    async activateMdmAcademicYear(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-years/${id}/activate`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to activate academic year."));
        return body;
    },

    async getMdmAcademicSemesters(academicYearId = null) {
        const q = academicYearId ? `?academic_year_id=${academicYearId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-semesters${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch academic semesters."));
        return body;
    },

    async getMdmAcademicProgrammes(departmentId = null) {
        const q = departmentId ? `?department_id=${departmentId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-programmes${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch academic programmes."));
        return body;
    },

    async getMdmDesignations(departmentId = null) {
        const q = departmentId ? `?department_id=${departmentId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/designations${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch designations."));
        return body;
    },

    async getMdmServiceCatalog(trade = null) {
        const q = trade ? `?trade=${encodeURIComponent(trade)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/service-catalog${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch service catalog."));
        return body;
    },

    async getMdmHierarchyTree() {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/hierarchy/tree`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch hierarchy tree."));
        return body;
    },

    async detectMdmDuplicates(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/duplicates/detect`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to run duplicate detection."));
        return body;
    },

    async searchMdm(query, entityTypes = null) {
        let q = `?query=${encodeURIComponent(query)}`;
        if (entityTypes && entityTypes.length > 0) {
            entityTypes.forEach(t => q += `&entity_types=${encodeURIComponent(t)}`);
        }
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/search${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute MDM search."));
        return body;
    },

    // ==========================================
    // PHASE 04: ADVANCED RBAC, PAM & DELEGATION
    // ==========================================
    async getRbacPermissionsCatalog(module = null, sensitivity = null) {
        let q = '';
        const params = [];
        if (module) params.push(`module=${encodeURIComponent(module)}`);
        if (sensitivity) params.push(`sensitivity=${encodeURIComponent(sensitivity)}`);
        if (params.length > 0) q = '?' + params.join('&');

        const res = await this.request(`${this.baseUrl}/api/v1/rbac/permissions/catalog${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch permissions catalog."));
        return body;
    },

    async getRbacMatrix() {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/matrix`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch 32-role permission matrix."));
        return body;
    },

    async compareRbacRoles(roleNames) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/roles/compare`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ role_names: roleNames })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to compare roles."));
        return body;
    },

    async getUserRbacPermissions(userId) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/users/${userId}/permissions`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch user permissions."));
        return body;
    },

    async createRbacDelegation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/delegations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create delegation."));
        return body;
    },

    async listRbacDelegations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/delegations${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list delegations."));
        return body;
    },

    async revokeRbacDelegation(delegationId) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/delegations/${delegationId}/revoke`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to revoke delegation."));
        return body;
    },

    async grantRbacTemporaryAccess(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/temporary-access`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to grant temporary access."));
        return body;
    },

    async listRbacTemporaryAccess(userId = null) {
        const q = userId ? `?user_id=${userId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/temporary-access${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list temporary access grants."));
        return body;
    },

    async revokeRbacTemporaryAccess(grantId) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/temporary-access/${grantId}/revoke`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to revoke temporary access."));
        return body;
    },

    async requestBreakGlassAccess(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/pam/break-glass`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute break-glass request."));
        return body;
    },

    async listPrivilegedAccessLogs(isBreakGlass = null) {
        const q = isBreakGlass !== null ? `?is_break_glass=${isBreakGlass}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/pam/logs${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list privileged access logs."));
        return body;
    },

    async listAuthorizationAuditLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/audit-logs${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list authorization audit logs."));
        return body;
    },

    async getRbacSodRules() {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/sod/rules`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch Separation of Duties rules."));
        return body;
    },

    // =============================================================
    // PHASE 05: MULTI-INSTITUTION, CAMPUS & TENANCY API CLIENT
    // =============================================================

    async getTenantContext() {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/context`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to resolve tenant context."));
        return body;
    },

    async listTenancyInstitutions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list institutions."));
        return body;
    },

    async getTenancyInstitution(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch institution #${id}.`));
        return body;
    },

    async createTenancyInstitution(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to register institution."));
        return body;
    },

    async updateTenancyInstitution(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update institution."));
        return body;
    },

    async updateTenancyInstitutionStatus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update institution status."));
        return body;
    },

    async checkTenancyInstitutionReadiness(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}/readiness`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to audit institution readiness."));
        return body;
    },

    async listTenancyCampuses(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/campuses${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list campuses."));
        return body;
    },

    async createTenancyCampus(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/campuses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create campus."));
        return body;
    },

    async listTenancyHostels(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/hostels${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list hostels."));
        return body;
    },

    async createTenancyHostel(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/hostels`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create hostel."));
        return body;
    },

    async getTenancyHierarchy(instId = null) {
        const url = instId ? `${this.baseUrl}/api/v1/tenancy/hierarchy?institution_id=${instId}` : `${this.baseUrl}/api/v1/tenancy/hierarchy`;
        const res = await this.request(url, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load hierarchy tree."));
        return body;
    },

    async createTenancyTransfer(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate transfer."));
        return body;
    },

    async listTenancyTransfers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/transfers${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list transfers."));
        return body;
    },

    async reviewTenancyTransfer(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/transfers/${id}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review transfer."));
        return body;
    },

    async getTenancyComparativeAnalytics(entityType = "institution", ids = "") {
        const url = ids ? `${this.baseUrl}/api/v1/tenancy/analytics/comparative?entity_type=${entityType}&entity_ids=${ids}` : `${this.baseUrl}/api/v1/tenancy/analytics/comparative?entity_type=${entityType}`;
        const res = await this.request(url, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load comparative analytics."));
        return body;
    },

    async listTenancyDocuments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/documents${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list documents."));
        return body;
    },

    async createTenancyDocument(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to upload document."));
        return body;
    },

    // =========================================================================
    // Phase 07: Student Lifecycle, Academic Progression & Exit Management (M2.2)
    // =========================================================================
    async getStudent360(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/360`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load student 360 profile."));
        return body;
    },

    async changeStudentStatus(studentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/status`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update student status."));
        return body;
    },

    async getStudentStatusHistory(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/status-history`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load student status history."));
        return body;
    },

    async recordStudentProgression(studentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/progression`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record progression."));
        return body;
    },

    async getStudentProgressionHistory(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/progression`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load progression history."));
        return body;
    },

    async previewBulkPromotion(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/progression/bulk-preview`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate bulk promotion preview."));
        return body;
    },

    async executeBulkPromotion(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/progression/bulk-execute`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute bulk promotion."));
        return body;
    },

    async submitStudentTransfer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit transfer request."));
        return body;
    },

    async getStudentTransfers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/transfers${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load transfer requests."));
        return body;
    },

    async reviewStudentTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review transfer request."));
        return body;
    },

    async submitProgrammeChange(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/programme-changes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit programme change request."));
        return body;
    },

    async getProgrammeChanges(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/programme-changes${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load programme change requests."));
        return body;
    },

    async reviewProgrammeChange(changeId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/programme-changes/${changeId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review programme change request."));
        return body;
    },

    async submitInterruption(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit academic interruption."));
        return body;
    },

    async getInterruptions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load interruptions."));
        return body;
    },

    async reviewInterruption(interruptionId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions/${interruptionId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review interruption."));
        return body;
    },

    async requestRejoin(interruptionId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions/${interruptionId}/rejoin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit rejoining request."));
        return body;
    },

    async approveRejoin(interruptionId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions/${interruptionId}/approve-rejoin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to approve rejoining request."));
        return body;
    },

    async submitStudentExit(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit exit request."));
        return body;
    },

    async getStudentExits(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load student exits."));
        return body;
    },

    async updateExitClearance(exitId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits/${exitId}/clearance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update clearance status."));
        return body;
    },

    async finalizeStudentExit(exitId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits/${exitId}/finalize`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to finalize student exit."));
        return body;
    },

    async getStudentLifecycleTimeline(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/timeline`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load lifecycle timeline."));
        return body;
    },

    async getLifecycleDashboardKPIs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/lifecycle/kpis${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load lifecycle dashboard KPIs."));
        return body;
    },

    // --- Phase 08 (M3.1): Advanced Infrastructure & Facility Management ---

    async getInfrastructureCategories() {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/categories`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load infrastructure categories."));
        return body;
    },

    async createInfrastructureCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create infrastructure category."));
        return body;
    },

    async createFacilityBlock(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/blocks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to block facility."));
        return body;
    },

    async resolveFacilityBlock(blockId, payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/blocks/${blockId}/resolve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to resolve facility block."));
        return body;
    },

    async getFacilityBlocks(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/blocks${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load facility blocks."));
        return body;
    },

    async getFacilityOperationalStatusHistory(entityType, entityId, limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/status-history?entity_type=${entityType}&entity_id=${entityId}&limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load operational status history."));
        return body;
    },

    async recordInfrastructureInspection(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/inspections`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record infrastructure inspection."));
        return body;
    },

    async getInfrastructureInspections(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/inspections${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load inspections."));
        return body;
    },

    async getInfrastructureInspection(inspectionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/inspections/${inspectionId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load inspection details."));
        return body;
    },

    async getRoomAmenities(roomId) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/rooms/${roomId}/amenities`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load room amenities."));
        return body;
    },

    async addRoomAmenity(roomId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/rooms/${roomId}/amenities`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add room amenity."));
        return body;
    },

    async updateRoomAmenity(amenityId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/amenities/${amenityId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update room amenity."));
        return body;
    },

    async deleteRoomAmenity(amenityId) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/amenities/${amenityId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to delete room amenity."));
        return body;
    },

    async configureRoom(roomId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/rooms/${roomId}/configure`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to configure room."));
        return body;
    },

    async configureBed(bedId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/beds/${bedId}/configure`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to configure bed."));
        return body;
    },

    async getInfrastructureAnalyticsOverview() {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/analytics/overview`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load infrastructure analytics overview."));
        return body;
    },

    async getInfrastructureReport(reportType, format = "json") {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/reports/${reportType}?format=${format}`, {
            headers: this.getHeaders()
        });
        if (format.toLowerCase() === "csv") {
            const csvText = await res.text();
            if (!res.ok) throw new Error("Failed to generate CSV report.");
            return csvText;
        }
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate infrastructure report."));
        return body;
    },

    // --- Phase 09: Accommodation & Reservation Management ---
    async getAccommodationReservations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load reservations."));
        return body;
    },

    async createAccommodationReservation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create reservation."));
        return body;
    },

    async reviewAccommodationReservation(reservationId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations/${reservationId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review reservation."));
        return body;
    },

    async cancelAccommodationReservation(reservationId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations/${reservationId}/cancel`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to cancel reservation."));
        return body;
    },

    async convertAccommodationReservation(reservationId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations/${reservationId}/convert`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to convert reservation to allocation."));
        return body;
    },

    async validateAccommodationAvailability(bedId, startDate, endDate) {
        let url = `${this.baseUrl}/api/v1/accommodation/availability/validate?start_date=${encodeURIComponent(startDate)}`;
        if (bedId) url += `&bed_id=${bedId}`;
        if (endDate) url += `&end_date=${encodeURIComponent(endDate)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to validate availability."));
        return body;
    },

    async discoverAccommodationVacancies(hostelId = null, roomType = null) {
        let url = `${this.baseUrl}/api/v1/accommodation/vacancies?`;
        if (hostelId) url += `hostel_id=${hostelId}&`;
        if (roomType) url += `room_type=${encodeURIComponent(roomType)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to discover vacancies."));
        return body;
    },

    async getAccommodationTransfers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load accommodation transfers."));
        return body;
    },

    async createAccommodationTransfer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit transfer request."));
        return body;
    },

    async reviewAccommodationTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review transfer request."));
        return body;
    },

    async executeAccommodationTransfer(transferId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers/${transferId}/execute`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute transfer."));
        return body;
    },

    async getAccommodationOccupancyOverview() {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/occupancy/overview`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load occupancy overview."));
        return body;
    },

    async getAccommodationRoommates(roomId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/occupancy/roommates/${roomId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load roommate directory."));
        return body;
    },

    async getAccommodationWaitlist(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/waitlist?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to load waitlist."));
        return body;
    },

    async addAccommodationWaitlist(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/waitlist`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add waitlist entry."));
        return body;
    },

    async confirmAccommodationCheckin(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/checkin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to confirm check-in."));
        return body;
    },

    async getAccommodationReport(reportType, format = "json") {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reports/${reportType}?format=${format}`, {
            headers: this.getHeaders()
        });
        if (format.toLowerCase() === "csv") {
            const csvText = await res.text();
            if (!res.ok) throw new Error("Failed to generate CSV report.");
            return csvText;
        }
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate accommodation report."));
        return body;
    },

    // =========================================================================
    // PHASE 10: STUDENT CHECK-IN, CHECK-OUT, CLEARANCE & NO-DUES
    // =========================================================================

    async listCheckins(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/clearance/checkins${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch check-in records."));
        return body;
    },

    async scheduleCheckin(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to schedule check-in."));
        return body;
    },

    async getCheckinById(checkinId) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins/${encodeURIComponent(checkinId)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch check-in details."));
        return body;
    },

    async updateCheckinVerificationItem(checkinId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins/${encodeURIComponent(checkinId)}/verification-items`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update verification checklist."));
        return body;
    },

    async confirmCheckin(checkinId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins/${encodeURIComponent(checkinId)}/confirm`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to confirm check-in."));
        return body;
    },

    async listCheckouts(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/clearance/checkouts${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch check-out records."));
        return body;
    },

    async initiateCheckout(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate check-out."));
        return body;
    },

    async getCheckoutById(checkoutId) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch check-out details."));
        return body;
    },

    async reviewCheckoutAction(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review check-out."));
        return body;
    },

    async updateClearanceItem(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/clearances`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update departmental clearance."));
        return body;
    },

    async recordExitInspection(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/exit-inspection`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record exit inspection."));
        return body;
    },

    async executeFinalCheckout(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/execute`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute final check-out."));
        return body;
    },

    async verifyCertificate(codeOrHash) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/certificates/${encodeURIComponent(codeOrHash)}/verify`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify certificate."));
        return body;
    },

    async getCertificate(idOrNumber) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/certificates/${encodeURIComponent(idOrNumber)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch certificate."));
        return body;
    },

    async createTemporaryDeparture(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/temporary-departures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record temporary departure."));
        return body;
    },

    async confirmTemporaryReturn(departureId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/temporary-departures/${encodeURIComponent(departureId)}/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to confirm temporary return."));
        return body;
    },

    async getCheckinDashboard(hostelId = null) {
        const url = `${this.baseUrl}/api/v1/clearance/dashboards/checkin${hostelId ? '?hostel_id=' + hostelId : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch check-in dashboard."));
        return body;
    },

    async getCheckoutDashboard(hostelId = null) {
        const url = `${this.baseUrl}/api/v1/clearance/dashboards/checkout${hostelId ? '?hostel_id=' + hostelId : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch check-out dashboard."));
        return body;
    },

    async getClearanceReport(reportType, format = "json", params = {}) {
        const qParams = new URLSearchParams({ format, ...params }).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/reports/${encodeURIComponent(reportType)}?${qParams}`, {
            headers: this.getHeaders()
        });
        if (format.toLowerCase() === "csv") {
            const csvText = await res.text();
            if (!res.ok) throw new Error("Failed to generate CSV report.");
            return csvText;
        }
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate clearance report."));
        return body;
    },

    // ==========================================
    // PHASE 11: ADVANCED FEE BILLING & INVOICING
    // ==========================================

    async listFeeCategories(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/categories${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list fee categories."));
        return body;
    },

    async createFeeCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create fee category."));
        return body;
    },

    async updateFeeCategory(catId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/categories/${catId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update fee category."));
        return body;
    },

    async listAdvancedFeeStructures(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list fee structures."));
        return body;
    },

    async createAdvancedFeeStructure(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create fee structure."));
        return body;
    },

    async getAdvancedFeeStructure(fsId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures/${fsId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get fee structure details."));
        return body;
    },

    async updateAdvancedFeeStructure(fsId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures/${fsId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update fee structure."));
        return body;
    },

    async assignStudentFee(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/assignments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign student fee."));
        return body;
    },

    async bulkAssignStudentFee(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/assignments/bulk`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to bulk assign student fees."));
        return body;
    },

    async listStudentFeeAssignments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/assignments${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list student fee assignments."));
        return body;
    },

    async createBillingPeriod(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/periods`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create billing period."));
        return body;
    },

    async listBillingPeriods(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/periods${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list billing periods."));
        return body;
    },

    async previewBillingRun(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/runs/preview`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to preview billing run."));
        return body;
    },

    async executeBillingRun(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/runs/execute`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute billing run."));
        return body;
    },

    async createInvoiceInstallments(invoiceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/invoices/${invoiceId}/installments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create installment schedule."));
        return body;
    },

    async getInvoiceInstallments(invoiceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/invoices/${invoiceId}/installments`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get invoice installments."));
        return body;
    },

    async createLateFeeRule(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/rules`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create late fee rule."));
        return body;
    },

    async listLateFeeRules() {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/rules`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list late fee rules."));
        return body;
    },

    async assessLateFees(payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/assess`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assess late fees."));
        return body;
    },

    async waiveLateFee(assessmentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/assessments/${assessmentId}/waive`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to waive late fee."));
        return body;
    },

    async requestFeeAdjustment(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/adjustments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to request fee adjustment."));
        return body;
    },

    async listFeeAdjustments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/adjustments${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list fee adjustments."));
        return body;
    },

    async decideFeeAdjustment(adjId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/adjustments/${adjId}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record adjustment decision."));
        return body;
    },

    async allocatePayment(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/allocations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to allocate payment."));
        return body;
    },

    async updateInvoiceStatus(invoiceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/invoices/${invoiceId}/status`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update invoice status."));
        return body;
    },

    async getStudentFeePortalSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/portal/summary`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get student fee portal summary."));
        return body;
    },

    async getStudentFeeStatement(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/portal/statement/${studentId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get student fee statement."));
        return body;
    },

    async checkStudentFinancialClearance(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/clearance/check/${studentId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to check financial clearance."));
        return body;
    },

    async getFeeBillingDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get fee billing dashboard metrics."));
        return body;
    },

    async getFeeBillingReport(reportType, format = "json", params = {}) {
        const qParams = new URLSearchParams({ format, ...params }).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/reports/${encodeURIComponent(reportType)}?${qParams}`, {
            headers: this.getHeaders()
        });
        if (format.toLowerCase() === "csv") {
            const csvText = await res.text();
            if (!res.ok) throw new Error("Failed to generate CSV report.");
            return csvText;
        }
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate billing report."));
        return body;
    },

    // ==========================================
    // PHASE 12: ONLINE PAYMENT GATEWAY & RECONCILIATION
    // ==========================================

    async createPaymentGatewayConfig(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/configs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create gateway config."));
        return body;
    },

    async listPaymentGatewayConfigs(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/payments/configs${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list gateway configs."));
        return body;
    },

    async getPaymentGatewayConfig(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/configs/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get gateway config."));
        return body;
    },

    async updatePaymentGatewayConfig(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/configs/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update gateway config."));
        return body;
    },

    async validatePaymentGatewayConfig(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/configs/${id}/validate`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to validate gateway config."));
        return body;
    },

    async createPaymentOrder(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create payment order."));
        return body;
    },

    async listPaymentOrders(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list payment orders."));
        return body;
    },

    async getPaymentOrder(orderRef) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders/${encodeURIComponent(orderRef)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get payment order."));
        return body;
    },

    async initiateUPIPayment(orderRef, payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders/${encodeURIComponent(orderRef)}/upi-initiate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate UPI payment."));
        return body;
    },

    async verifyPayment(orderRef, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders/${encodeURIComponent(orderRef)}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify payment."));
        return body;
    },

    async refreshOrderStatus(orderRef) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders/${encodeURIComponent(orderRef)}/refresh-status`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to refresh order status."));
        return body;
    },

    async cancelPaymentOrder(orderRef, reason = "Cancelled by user") {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/orders/${encodeURIComponent(orderRef)}/cancel?reason=${encodeURIComponent(reason)}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to cancel payment order."));
        return body;
    },

    async initiateGatewayRefund(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/refunds`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate gateway refund."));
        return body;
    },

    async listGatewayRefunds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/payments/refunds${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list refunds."));
        return body;
    },

    async runPaymentReconciliation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/reconciliation/run`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to run reconciliation."));
        return body;
    },

    async listReconciliationBatches(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/reconciliation/batches?limit=${limit}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list reconciliation batches."));
        return body;
    },

    async getReconciliationBatch(batchId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/reconciliation/batches/${batchId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get reconciliation batch."));
        return body;
    },

    async resolveReconciliationRecord(recordId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/reconciliation/records/${recordId}/resolve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to resolve reconciliation discrepancy."));
        return body;
    },

    async recordSettlement(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/settlements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record settlement."));
        return body;
    },

    async listSettlements(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/settlements?limit=${limit}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list settlements."));
        return body;
    },

    async getPaymentReceipt(idOrRef) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/receipts/${encodeURIComponent(idOrRef)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get payment receipt."));
        return body;
    },

    async getStudentPaymentPortalSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/student/portal-summary`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get student payment portal summary."));
        return body;
    },

    async getPaymentDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get payment dashboard metrics."));
        return body;
    },

    async getPaymentReport(reportType) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/reports/${encodeURIComponent(reportType)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get payment report."));
        return body;
    },

    async exportPaymentReportCsv(reportType) {
        const res = await this.request(`${this.baseUrl}/api/v1/payments/reports/${encodeURIComponent(reportType)}/export`, { headers: this.getHeaders() });
        const csvText = await res.text();
        if (!res.ok) throw new Error("Failed to export payment CSV report.");
        return csvText;
    },

    // =========================================================================
    // PHASE 13: SCHOLARSHIP, CONCESSION & REFUND MANAGEMENT
    // =========================================================================

    async createFundingSource(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/funding-sources`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create funding source."));
        return body;
    },

    async listFundingSources(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/funding-sources${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list funding sources."));
        return body;
    },

    async getFundingSource(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/funding-sources/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get funding source."));
        return body;
    },

    async updateFundingSource(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/funding-sources/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update funding source."));
        return body;
    },

    async createScholarshipProgramme(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/programmes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create scholarship programme."));
        return body;
    },

    async listScholarshipProgrammes(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/programmes${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list scholarship programmes."));
        return body;
    },

    async getScholarshipProgramme(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/programmes/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get scholarship programme."));
        return body;
    },

    async updateScholarshipProgramme(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/programmes/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update scholarship programme."));
        return body;
    },

    async evaluateScholarshipEligibility(programmeId, studentId) {
        const q = studentId ? `?student_id=${encodeURIComponent(studentId)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/programmes/${programmeId}/evaluate-eligibility${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to evaluate scholarship eligibility."));
        return body;
    },

    async submitScholarshipApplication(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit scholarship application."));
        return body;
    },

    async listScholarshipApplications(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list scholarship applications."));
        return body;
    },

    async getScholarshipApplication(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get scholarship application."));
        return body;
    },

    async uploadApplicationDocument(appId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications/${appId}/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to upload document."));
        return body;
    },

    async verifyApplicationDocument(docId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications/documents/${docId}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify document."));
        return body;
    },

    async reviewScholarshipApplication(appId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications/${appId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review application."));
        return body;
    },

    async decideScholarshipApplication(appId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/applications/${appId}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide application."));
        return body;
    },

    async createScholarshipAward(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/awards`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create scholarship award."));
        return body;
    },

    async listScholarshipAwards(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/awards${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list scholarship awards."));
        return body;
    },

    async getScholarshipAward(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/awards/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get scholarship award."));
        return body;
    },

    async disburseScholarshipAward(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/disbursements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to disburse scholarship award."));
        return body;
    },

    async submitScholarshipRenewal(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/renewals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit renewal."));
        return body;
    },

    async decideScholarshipRenewal(renewalId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/renewals/${renewalId}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide renewal."));
        return body;
    },

    async createConcessionPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/concessions/policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create concession policy."));
        return body;
    },

    async listConcessionPolicies(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/concessions/policies${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list concession policies."));
        return body;
    },

    async submitConcessionRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/concessions/requests`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit concession request."));
        return body;
    },

    async listConcessionRequests(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/concessions/requests${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list concession requests."));
        return body;
    },

    async getConcessionRequest(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/concessions/requests/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get concession request."));
        return body;
    },

    async decideConcessionRequest(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/concessions/requests/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide concession request."));
        return body;
    },

    async createRefundPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create refund policy."));
        return body;
    },

    async listRefundPolicies(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/policies${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list refund policies."));
        return body;
    },

    async calculateRefundAmount(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/calculate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to calculate refund amount."));
        return body;
    },

    async submitRefundRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/requests`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit refund request."));
        return body;
    },

    async listRefundRequests(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/requests${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list refund requests."));
        return body;
    },

    async getRefundRequest(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/requests/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get refund request."));
        return body;
    },

    async decideRefundRequest(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/requests/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide refund request."));
        return body;
    },

    async processRefundRequest(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/refunds/requests/${id}/process`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to process refund request."));
        return body;
    },

    async getFinancialAssistanceDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get assistance dashboard metrics."));
        return body;
    },

    async getStudentAssistancePortalSummary(studentId) {
        const q = studentId ? `?student_id=${encodeURIComponent(studentId)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/student/portal-summary${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get student assistance portal summary."));
        return body;
    },

    async exportAssistanceReportCsv(reportType = "awards") {
        const res = await this.request(`${this.baseUrl}/api/v1/financial-aid/reports/export-csv?report_type=${encodeURIComponent(reportType)}`, { headers: this.getHeaders() });
        const csvText = await res.text();
        if (!res.ok) throw new Error("Failed to export assistance CSV report.");
        return csvText;
    },

    // ==================== PHASE 14: COMPLETE ACCOUNTING & GENERAL LEDGER API ====================
    async createFinancialYear(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/financial-years`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create financial year."));
        return body;
    },

    async getFinancialYears() {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/financial-years`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get financial years."));
        return body;
    },

    async getAccountingPeriods(financialYearId) {
        const q = financialYearId ? `?financial_year_id=${encodeURIComponent(financialYearId)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/periods${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get accounting periods."));
        return body;
    },

    async updateAccountingPeriodStatus(periodId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/periods/${periodId}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update period status."));
        return body;
    },

    async createChartOfAccount(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/coa`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create chart of account."));
        return body;
    },

    async getChartOfAccounts(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/coa${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get chart of accounts."));
        return body;
    },

    async getChartOfAccount(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/coa/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get chart of account."));
        return body;
    },

    async updateChartOfAccount(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/coa/${id}`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update chart of account."));
        return body;
    },

    async deleteChartOfAccount(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/coa/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to delete chart of account."));
        return body;
    },

    async createJournalEntry(data, autoPost = false) {
        const q = autoPost ? '?auto_post=true' : '';
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/journals${q}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create journal entry."));
        return body;
    },

    async getJournalEntries(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/journals${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get journal entries."));
        return body;
    },

    async getJournalEntry(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/journals/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get journal entry."));
        return body;
    },

    async submitJournalEntry(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/journals/${id}/submit`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit journal entry."));
        return body;
    },

    async decideJournalEntry(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/journals/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide journal entry."));
        return body;
    },

    async reverseJournalEntry(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/journals/${id}/reverse`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to reverse journal entry."));
        return body;
    },

    async getGeneralLedger(accountId, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/ledger/${accountId}${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get general ledger."));
        return body;
    },

    async getTrialBalance(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/trial-balance${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get trial balance."));
        return body;
    },

    async getProfitAndLoss(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/profit-loss${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get profit and loss."));
        return body;
    },

    async getBalanceSheet(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/balance-sheet${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get balance sheet."));
        return body;
    },

    async getCashFlowStatement(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/cash-flow${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get cash flow statement."));
        return body;
    },

    async createBankAccount(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/bank-accounts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create bank account."));
        return body;
    },

    async getBankAccounts() {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/bank-accounts`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get bank accounts."));
        return body;
    },

    async getBankAccount(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/bank-accounts/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get bank account."));
        return body;
    },

    async importBankStatement(bankId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/bank-accounts/${bankId}/statements/import`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to import bank statement."));
        return body;
    },

    async createBankReconciliation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/reconciliations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create bank reconciliation."));
        return body;
    },

    async getBankReconciliation(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/reconciliations/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get bank reconciliation."));
        return body;
    },

    async autoMatchBankReconciliation(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/reconciliations/${id}/auto-match`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to auto-match bank reconciliation."));
        return body;
    },

    async approveBankReconciliation(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/reconciliations/${id}/approve`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to approve bank reconciliation."));
        return body;
    },

    async postInvoiceJournal(invoiceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/integrations/invoice/${invoiceId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post invoice journal."));
        return body;
    },

    async postPaymentJournal(paymentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/integrations/payment/${paymentId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post payment journal."));
        return body;
    },

    async postScholarshipAdjustmentJournal(disbursementId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/integrations/scholarship-adjustment/${disbursementId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post scholarship adjustment journal."));
        return body;
    },

    async postScholarshipPayoutJournal(disbursementId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/integrations/scholarship-payout/${disbursementId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post scholarship payout journal."));
        return body;
    },

    async postConcessionJournal(concessionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/integrations/concession/${concessionId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post concession journal."));
        return body;
    },

    async postRefundJournal(refundRequestId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/integrations/refund/${refundRequestId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post refund journal."));
        return body;
    },

    async getReceivablesAgeing() {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/ageing/receivables`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get receivables ageing."));
        return body;
    },

    async getPayablesAgeing() {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/ageing/payables`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get payables ageing."));
        return body;
    },

    async getAccountingDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get accounting dashboard metrics."));
        return body;
    },

    async exportAccountingReportCsv(reportType = "trial_balance", accountId = null) {
        const q = accountId ? `&account_id=${encodeURIComponent(accountId)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/accounting/reports/export-csv?report_type=${encodeURIComponent(reportType)}${q}`, { headers: this.getHeaders() });
        const csvText = await res.text();
        if (!res.ok) throw new Error("Failed to export accounting CSV report.");
        return csvText;
    },

    // =========================================================================
    // Module 3.8 / Phase 15: Budgeting, Expenses, Vendor Payments & Auditing
    // =========================================================================

    async getBudgetCategories(isActive = null) {
        const q = isActive !== null ? `?is_active=${isActive}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/categories${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get budget categories."));
        return body;
    },

    async createBudgetCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/categories`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create budget category."));
        return body;
    },

    async getCostCentres(isActive = null) {
        const q = isActive !== null ? `?is_active=${isActive}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/cost-centres${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get cost centres."));
        return body;
    },

    async createCostCentre(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/cost-centres`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create cost centre."));
        return body;
    },

    async getBudgets(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        const q = params ? `?${params}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/budgets${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get budgets."));
        return body;
    },

    async getBudget(budgetId) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/budgets/${budgetId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get budget."));
        return body;
    },

    async createBudget(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/budgets`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create budget."));
        return body;
    },

    async decideBudgetApproval(budgetId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/budgets/${budgetId}/approval`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide budget approval."));
        return body;
    },

    async requestBudgetReallocation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reallocations`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to request budget reallocation."));
        return body;
    },

    async decideBudgetReallocation(reallocId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reallocations/${reallocId}/decision`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide reallocation."));
        return body;
    },

    async createBudgetCommitment(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/commitments`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create commitment."));
        return body;
    },

    async getExpenses(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        const q = params ? `?${params}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/expenses${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get expenses."));
        return body;
    },

    async getExpense(expenseId) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/expenses/${expenseId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get expense."));
        return body;
    },

    async createExpense(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/expenses`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create expense."));
        return body;
    },

    async decideExpense(expenseId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/expenses/${expenseId}/decision`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide expense."));
        return body;
    },

    async getReimbursements(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        const q = params ? `?${params}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reimbursements${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get reimbursements."));
        return body;
    },

    async createReimbursement(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reimbursements`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create reimbursement."));
        return body;
    },

    async decideReimbursement(reimbursementId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reimbursements/${reimbursementId}/decision`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide reimbursement."));
        return body;
    },

    async payReimbursement(reimbursementId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reimbursements/${reimbursementId}/pay`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to pay reimbursement."));
        return body;
    },

    async getAdvances(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        const q = params ? `?${params}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/advances${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get advances."));
        return body;
    },

    async createAdvance(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/advances`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create advance."));
        return body;
    },

    async decideAdvance(advanceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/advances/${advanceId}/decision`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide advance."));
        return body;
    },

    async disburseAdvance(advanceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/advances/${advanceId}/disburse`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to disburse advance."));
        return body;
    },

    async settleAdvance(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/advances/settlements`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to settle advance."));
        return body;
    },

    async getVendorInvoices(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        const q = params ? `?${params}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-invoices${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get vendor invoices."));
        return body;
    },

    async getVendorInvoice(invoiceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-invoices/${invoiceId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get vendor invoice."));
        return body;
    },

    async createVendorInvoice(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-invoices`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create vendor invoice."));
        return body;
    },

    async runThreeWayMatch(invoiceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-invoices/${invoiceId}/three-way-match`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to run 3-way match."));
        return body;
    },

    async approveVendorInvoice(invoiceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-invoices/${invoiceId}/approve`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to approve vendor invoice."));
        return body;
    },

    async getVendorPayments(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        const q = params ? `?${params}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-payments${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get vendor payment requests."));
        return body;
    },

    async createVendorPaymentRequest(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-payments`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create payment request."));
        return body;
    },

    async decideVendorPayment(paymentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-payments/${paymentId}/decision`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide payment request."));
        return body;
    },

    async settleVendorPayment(paymentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/vendor-payments/${paymentId}/settle`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to settle payment request."));
        return body;
    },

    async getBudgetVsActualReport(financialYearId = null) {
        const q = financialYearId ? `?financial_year_id=${financialYearId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reports/budget-vs-actual${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get budget vs actual report."));
        return body;
    },

    async exportBudgetVsActualCsv(financialYearId = null) {
        const q = financialYearId ? `?financial_year_id=${financialYearId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reports/budget-vs-actual/export-csv${q}`, { headers: this.getHeaders() });
        const csvText = await res.text();
        if (!res.ok) throw new Error("Failed to export budget vs actual CSV report.");
        return csvText;
    },

    async getVendorAgeingReport() {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/reports/vendor-ageing`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get vendor ageing report."));
        return body;
    },

    async getBudgetExpenseDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/budget-expenses/dashboard/overview`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to get budget expense dashboard."));
        return body;
    },

    // =========================================================================
    // Phase 16: HR & Employee Lifecycle Management APIs
    // =========================================================================

    async getHRDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/metrics/dashboard`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch HR dashboard metrics."));
        return body;
    },

    async listEmployees(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list employees."));
        return body;
    },

    async getEmployee(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch employee details."));
        return body;
    },

    async createEmployee(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create employee."));
        return body;
    },

    async updateEmployee(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update employee."));
        return body;
    },

    async getMyEmployeeProfile() {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees/me`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch self-service profile."));
        return body;
    },

    async updateMyEmployeeProfile(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees/me`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update self-service profile."));
        return body;
    },

    async getEmployeeServiceRecord(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees/${id}/service-record`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch service record."));
        return body;
    },

    async exportEmployeeMasterRegisterCsv() {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/employees/export/master-register`, { headers: this.getHeaders() });
        const text = await res.text();
        if (!res.ok) throw new Error("Failed to export employee master register CSV.");
        return text;
    },

    async listJobRequisitions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/requisitions${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list job requisitions."));
        return body;
    },

    async createJobRequisition(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/requisitions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create job requisition."));
        return body;
    },

    async decideJobRequisition(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/requisitions/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update job requisition status."));
        return body;
    },

    async listJobApplications(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/applications${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list job applications."));
        return body;
    },

    async createJobApplication(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/applications`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create job application."));
        return body;
    },

    async updateJobApplicationStage(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/applications/${id}/stage`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update job application stage."));
        return body;
    },

    async issueJobOffer(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/applications/${id}/offer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue job offer."));
        return body;
    },

    async scheduleInterview(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/interviews`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to schedule interview."));
        return body;
    },

    async recordInterviewFeedback(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/recruitment/interviews/${id}/feedback`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record interview feedback."));
        return body;
    },

    async listOnboardings(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/onboardings${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list onboarding records."));
        return body;
    },

    async createOnboarding(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/onboardings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate onboarding."));
        return body;
    },

    async updateOnboardingChecklist(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/onboardings/${id}/checklist`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update onboarding checklist."));
        return body;
    },

    async completeOnboarding(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/onboardings/${id}/complete`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to complete onboarding."));
        return body;
    },

    async listEmploymentContracts(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/contracts${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list contracts."));
        return body;
    },

    async createEmploymentContract(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/contracts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create employment contract."));
        return body;
    },

    async renewEmploymentContract(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/contracts/${id}/renew`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to renew contract."));
        return body;
    },

    async getExpiringContracts(daysAhead = 60) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/contracts/expiring?days_ahead=${daysAhead}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch expiring contracts."));
        return body;
    },

    async listEmployeeTransfers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/transfers${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list transfers."));
        return body;
    },

    async createEmployeeTransfer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate transfer."));
        return body;
    },

    async decideEmployeeTransfer(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/transfers/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to process transfer decision."));
        return body;
    },

    async listEmployeePromotions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/promotions${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list promotions."));
        return body;
    },

    async createEmployeePromotion(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/promotions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create promotion."));
        return body;
    },

    async decideEmployeePromotion(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/promotions/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to process promotion decision."));
        return body;
    },

    async listEmployeeDocuments(employeeId, category = null) {
        const q = category ? `&category=${category}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/hr/documents?employee_id=${employeeId}${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch employee documents."));
        return body;
    },

    async uploadEmployeeDocument(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record employee document."));
        return body;
    },

    async verifyEmployeeDocument(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/documents/${id}/verify`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify document."));
        return body;
    },

    async listTrainingProgrammes(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/training/programmes${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list training programmes."));
        return body;
    },

    async createTrainingProgramme(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/training/programmes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create training programme."));
        return body;
    },

    async enrollTrainingParticipant(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/training/participants`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to enroll training participant."));
        return body;
    },

    async recordTrainingScore(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/training/participants/${id}/score`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record training score."));
        return body;
    },

    async listPerformanceCycles(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/cycles${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list performance cycles."));
        return body;
    },

    async createPerformanceCycle(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/cycles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create performance cycle."));
        return body;
    },

    async listPerformanceReviews(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/reviews${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list performance reviews."));
        return body;
    },

    async createPerformanceReview(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/reviews`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate performance review."));
        return body;
    },

    async submitSelfReview(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/reviews/${id}/self-review`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit self review."));
        return body;
    },

    async submitManagerReview(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/reviews/${id}/manager-review`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit manager review."));
        return body;
    },

    async finalizePerformanceReview(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/performance/reviews/${id}/finalize`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to finalize performance review."));
        return body;
    },

    async listGrievances(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/grievances${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list grievances."));
        return body;
    },

    async createHrGrievance(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/grievances`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit grievance."));
        return body;
    },

    async investigateGrievance(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/grievances/${id}/investigate`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update grievance investigation."));
        return body;
    },

    async resolveGrievance(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/grievances/${id}/resolve`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to resolve grievance."));
        return body;
    },

    async listDisciplinaryRecords(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/disciplinary${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list disciplinary records."));
        return body;
    },

    async createDisciplinaryRecord(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/disciplinary`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to log disciplinary record."));
        return body;
    },

    async takeDisciplinaryAction(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/disciplinary/${id}/action`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to take disciplinary action."));
        return body;
    },

    async listEmployeeExits(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/hr/exits${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to list employee exits."));
        return body;
    },

    async initiateEmployeeExit(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/exits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to initiate exit."));
        return body;
    },

    async getEmployeeExit(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/exits/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch exit details."));
        return body;
    },

    async updateHrExitClearance(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/exits/clearances/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update exit clearance."));
        return body;
    },

    async finalizeEmployeeExit(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/hr/exits/${id}/finalize`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to finalize employee exit."));
        return body;
    },

    // =========================================================================
    // Phase 17: Employee Attendance, Shifts, Rosters & Leave Management
    // =========================================================================
    async getWorkforceShifts(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/shifts${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch shifts."));
        return body;
    },

    async createWorkforceShift(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/shifts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create shift."));
        return body;
    },

    async getWorkforceShiftById(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/shifts/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch shift details."));
        return body;
    },

    async getDutyRosters(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/rosters${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch duty rosters."));
        return body;
    },

    async createDutyRoster(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/rosters`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create duty roster."));
        return body;
    },

    async getDutyRosterById(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/rosters/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch roster details."));
        return body;
    },

    async publishDutyRoster(id, payload = { published_by_user_id: 1 }) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/rosters/${id}/publish`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to publish duty roster."));
        return body;
    },

    async getDutyRosterConflicts(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/rosters/${id}/conflicts`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to check roster conflicts."));
        return body;
    },

    async getShiftSwaps(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/shift-swaps${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch shift swaps."));
        return body;
    },

    async requestShiftSwap(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/shift-swaps`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to request shift swap."));
        return body;
    },

    async reviewShiftSwap(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/shift-swaps/${id}/review`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review shift swap."));
        return body;
    },

    async workforceCheckIn(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/attendance/check-in`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to check in."));
        return body;
    },

    async workforceCheckOut(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/attendance/check-out`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to check out."));
        return body;
    },

    async recordManualAttendance(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/attendance/manual`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record manual attendance."));
        return body;
    },

    async getWorkforceAttendance(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/attendance${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch attendance."));
        return body;
    },

    async getAttendanceRegularizations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/regularizations${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch regularizations."));
        return body;
    },

    async requestAttendanceRegularization(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/regularizations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit attendance regularization."));
        return body;
    },

    async reviewAttendanceRegularization(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/regularizations/${id}/review`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review attendance regularization."));
        return body;
    },

    async getLeaveTypes() {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leave-types`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch leave types."));
        return body;
    },

    async createLeaveType(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leave-types`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create leave type."));
        return body;
    },

    async getEmployeeLeaveBalances(employeeId, year = 2026) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leave-balances/${employeeId}?calendar_year=${year}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch leave balances."));
        return body;
    },

    async adjustLeaveBalance(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leave-balances/adjust`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to adjust leave balance."));
        return body;
    },

    async getWorkforceLeaveApplications(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leaves${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch leave applications."));
        return body;
    },

    async applyLeave(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leaves`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit leave application."));
        return body;
    },

    async reviewLeaveApplication(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/leaves/${id}/review`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review leave application."));
        return body;
    },

    async getOvertimeRecords(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/overtime${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch overtime records."));
        return body;
    },

    async requestOvertime(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/overtime`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to log overtime request."));
        return body;
    },

    async reviewOvertime(id, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/overtime/${id}/review`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review overtime request."));
        return body;
    },

    async getAttendanceDevices() {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/devices`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch attendance devices."));
        return body;
    },

    async registerAttendanceDevice(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/devices`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to register device."));
        return body;
    },

    async ingestWorkforceDeviceEvent(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/devices/events`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to ingest device event."));
        return body;
    },

    async getWorkforceAvailability(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/availability${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch workforce availability."));
        return body;
    },

    async getEmployeeESSDashboard(employeeId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/ess/${employeeId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch ESS dashboard."));
        return body;
    },

    async generatePayrollAttendanceSummary(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/payroll-summary/generate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate payroll attendance summary."));
        return body;
    },

    async lockPayrollAttendanceSummary(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/workforce/payroll-summary/lock`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to lock payroll attendance summary."));
        return body;
    },

    // =====================================================================
    // Phase 18: Payroll, Salary, Allowance & Statutory Deduction Management
    // =====================================================================
    async getSalaryStructures(activeOnly = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/structures?active_only=${activeOnly}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch salary structures."));
        return body;
    },

    async createSalaryStructure(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/structures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create salary structure."));
        return body;
    },

    async getSalaryStructure(structureId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/structures/${structureId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch salary structure."));
        return body;
    },

    async getPayrollProfiles(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/profiles${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch payroll profiles."));
        return body;
    },

    async createPayrollProfile(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/profiles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create payroll profile."));
        return body;
    },

    async getPayrollProfile(employeeId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/profiles/${employeeId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch payroll profile."));
        return body;
    },

    async getPayrollPeriods(status = null) {
        const q = status ? `?status=${encodeURIComponent(status)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/periods${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch payroll periods."));
        return body;
    },

    async createPayrollPeriod(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/periods`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create payroll period."));
        return body;
    },

    async getPayrollPeriod(periodId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/periods/${periodId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch payroll period."));
        return body;
    },

    async calculatePayroll(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/calculate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to calculate payroll."));
        return body;
    },

    async reviewPayroll(periodId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/review/${periodId}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review payroll."));
        return body;
    },

    async generateAndPublishPayslips(payrollPeriodId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/payslips/generate-and-publish?payroll_period_id=${payrollPeriodId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to generate and publish payslips."));
        return body;
    },

    async getEmployeePayslip(employeeId, periodId, currentUserId = 1) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/payslips/${employeeId}/${periodId}?current_user_id=${currentUserId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch employee payslip."));
        return body;
    },

    async createSalaryRevision(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/revisions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create salary revision."));
        return body;
    },

    async recordPayrollArrears(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/arrears`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record arrears."));
        return body;
    },

    async createPayrollRecoveryInstruction(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/recoveries`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create recovery instruction."));
        return body;
    },

    async createPayrollPaymentBatch(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/disbursements/batches`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create payment batch."));
        return body;
    },

    async settlePayrollPaymentBatch(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/disbursements/settle`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to settle payment batch."));
        return body;
    },

    async postPayrollJournal(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/accounting/post-journal`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to post payroll journal."));
        return body;
    },

    async updatePayrollBudget(payrollPeriodId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/budget/utilize?payroll_period_id=${payrollPeriodId}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update payroll budget."));
        return body;
    },

    async getPayrollRegister(periodId) {
        const res = await this.request(`${this.baseUrl}/api/v1/payroll/reports/register/${periodId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch payroll register."));
        return body;
    },

    // =====================================================================
    // Phase 19: Procurement, Vendor & Purchase Order Management
    // =====================================================================
    async getVendors(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/vendors${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch vendors."));
        return body;
    },

    async createVendor(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/vendors`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create vendor."));
        return body;
    },

    async getVendor(supplierId) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/vendors/${supplierId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch vendor."));
        return body;
    },

    async updateVendor(supplierId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/vendors/${supplierId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update vendor."));
        return body;
    },

    async uploadVendorDocument(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/vendors/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to upload vendor document."));
        return body;
    },

    async verifyVendor(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/vendors/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify vendor."));
        return body;
    },

    async getProcurementCategories() {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/categories`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch procurement categories."));
        return body;
    },

    async createProcurementCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create procurement category."));
        return body;
    },

    async getPurchaseRequisitions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/requisitions${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch purchase requisitions."));
        return body;
    },

    async createPurchaseRequisition(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/requisitions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create purchase requisition."));
        return body;
    },

    async getPurchaseRequisition(requisitionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/requisitions/${requisitionId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch purchase requisition."));
        return body;
    },

    async reviewPurchaseRequisition(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/requisitions/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review purchase requisition."));
        return body;
    },

    async getRFQs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/rfqs${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch RFQs."));
        return body;
    },

    async createRFQ(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/rfqs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create RFQ."));
        return body;
    },

    async getRFQ(rfqId) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/rfqs/${rfqId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch RFQ."));
        return body;
    },

    async inviteVendorsToRFQ(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/rfqs/invite`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to invite vendors to RFQ."));
        return body;
    },

    async getQuotationComparison(rfqId) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/rfqs/${rfqId}/comparison`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch quotation comparison."));
        return body;
    },

    async submitVendorQuotation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/quotations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit vendor quotation."));
        return body;
    },

    async evaluateQuotations(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/quotations/evaluate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to evaluate quotations."));
        return body;
    },

    async getProcurementPurchaseOrders(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/purchase-orders${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch purchase orders."));
        return body;
    },

    async createPOFromRequisition(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/purchase-orders/from-requisition`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create PO from requisition."));
        return body;
    },

    async getProcurementPurchaseOrder(poId) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/purchase-orders/${poId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch purchase order."));
        return body;
    },

    async decideProcurementPurchaseOrder(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/purchase-orders/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide purchase order."));
        return body;
    },

    async createPOAmendment(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/purchase-orders/amend`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to amend purchase order."));
        return body;
    },

    async createGoodsReceipt(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/goods-receipts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create goods receipt."));
        return body;
    },

    async executeQualityInspection(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/goods-receipts/inspect`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute quality inspection."));
        return body;
    },

    async createPurchaseReturn(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/returns`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create purchase return."));
        return body;
    },

    async settlePurchaseReturnCreditNote(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/returns/settle-credit-note`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to settle purchase return credit note."));
        return body;
    },

    async getVendorContracts(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/contracts${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch vendor contracts."));
        return body;
    },

    async createVendorContract(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/contracts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create vendor contract."));
        return body;
    },

    async getVendorPerformanceReviews(supplierId = null) {
        const q = supplierId ? `?supplier_id=${supplierId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/performance${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch vendor performance reviews."));
        return body;
    },

    async createVendorPerformanceReview(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/performance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create vendor performance review."));
        return body;
    },

    async getProcurementDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/procurement/dashboard`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch procurement dashboard."));
        return body;
    },

    // =========================================================================
    // PHASE 20: FIXED ASSET, EQUIPMENT & LIFECYCLE MANAGEMENT (MODULE 4.5)
    // =========================================================================
    async getAssetCategories(isActive = null) {
        const q = isActive !== null ? `?is_active=${isActive}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/assets/categories${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch asset categories."));
        return body;
    },

    async createAssetCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create asset category."));
        return body;
    },

    async getFixedAssets(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/assets${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch fixed assets."));
        return body;
    },

    async getFixedAsset(assetId) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/${assetId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch fixed asset details."));
        return body;
    },

    async createFixedAsset(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create fixed asset."));
        return body;
    },

    async registerAssetFromProcurement(params) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/assets/from-procurement?${q}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to register asset from procurement."));
        return body;
    },

    async capitalizeFixedAsset(assetId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/${assetId}/capitalize`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to capitalize fixed asset."));
        return body;
    },

    async assignFixedAsset(assetId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/${assetId}/assignments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign fixed asset."));
        return body;
    },

    async returnAssignedAsset(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/assignments/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to return assigned asset."));
        return body;
    },

    async requestAssetTransfer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to request asset transfer."));
        return body;
    },

    async reviewAssetTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to review asset transfer."));
        return body;
    },

    async dispatchAssetTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/transfers/${transferId}/dispatch`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to dispatch asset transfer."));
        return body;
    },

    async receiveAssetTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/transfers/${transferId}/receive`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to confirm receipt of asset transfer."));
        return body;
    },

    async addAssetWarranty(assetId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/${assetId}/warranties`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add asset warranty."));
        return body;
    },

    async addAssetInsurance(assetId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/${assetId}/insurances`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add asset insurance."));
        return body;
    },

    async recordAssetMaintenance(assetId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/${assetId}/maintenance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record asset maintenance."));
        return body;
    },

    async createAssetVerificationSession(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/verifications/sessions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create verification session."));
        return body;
    },

    async recordAssetVerificationItem(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/verifications/records`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record verification item."));
        return body;
    },

    async calculateAssetDepreciation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/depreciation/calculate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to run asset depreciation calculation."));
        return body;
    },

    async requestAssetDisposal(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/disposals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit asset disposal request."));
        return body;
    },

    async decideAssetDisposal(disposalId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/disposals/${disposalId}/decide`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide asset disposal."));
        return body;
    },

    async reportAssetIncident(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/incidents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to report asset incident."));
        return body;
    },

    async updateAssetIncident(incidentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/incidents/${incidentId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update asset incident."));
        return body;
    },

    async requestAssetReservation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/reservations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to request asset reservation."));
        return body;
    },

    async checkoutAssetReservation(reservationId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/reservations/${reservationId}/checkout`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to checkout asset reservation."));
        return body;
    },

    async checkinAssetReservation(reservationId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/reservations/${reservationId}/checkin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to checkin asset reservation."));
        return body;
    },

    async getAssetDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/assets/dashboard`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch asset dashboard."));
        return body;
    },

    // =========================================================================
    // MODULE 4.6 — PREVENTIVE, CORRECTIVE & EMERGENCY MAINTENANCE (PROMPT 21)
    // =========================================================================
    async getMaintenanceCategories(isActive = null) {
        let url = `${this.baseUrl}/api/v1/maintenance/categories`;
        if (isActive !== null) url += `?is_active=${isActive}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch maintenance categories."));
        return body;
    },

    async createMaintenanceCategory(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create maintenance category."));
        return body;
    },

    async getMaintenanceTeams(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/maintenance/teams`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch maintenance teams."));
        return body;
    },

    async createMaintenanceTeam(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/teams`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create maintenance team."));
        return body;
    },

    async addMaintenanceTeamMember(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/teams/members`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add maintenance team member."));
        return body;
    },

    async getTechnicianWorkload() {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/technicians/workload`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch technician workload."));
        return body;
    },

    async getMaintenanceRequests(statusFilter = null, priorityFilter = null, hostelId = null, limit = 100, offset = 0) {
        let url = `${this.baseUrl}/api/v1/maintenance/requests?limit=${limit}&offset=${offset}`;
        if (statusFilter) url += `&status_filter=${encodeURIComponent(statusFilter)}`;
        if (priorityFilter) url += `&priority_filter=${encodeURIComponent(priorityFilter)}`;
        if (hostelId) url += `&hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch maintenance requests."));
        return body;
    },

    async submitMaintenanceRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/requests`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit maintenance request."));
        return body;
    },

    async getMaintenanceRequest(requestId) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/requests/${requestId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch maintenance request."));
        return body;
    },

    async triageMaintenanceRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/requests/triage`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to triage maintenance request."));
        return body;
    },

    async decideMaintenanceRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/requests/decide`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to decide maintenance request."));
        return body;
    },

    async getPreventivePlans(hostelId = null, statusFilter = null) {
        let url = `${this.baseUrl}/api/v1/maintenance/preventive/plans?`;
        if (hostelId) url += `hostel_id=${hostelId}&`;
        if (statusFilter) url += `status_filter=${encodeURIComponent(statusFilter)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch preventive plans."));
        return body;
    },

    async createPreventivePlan(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/preventive/plans`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create preventive plan."));
        return body;
    },

    async getPreventivePlan(planId) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/preventive/plans/${planId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch preventive plan."));
        return body;
    },

    async postponePreventivePlan(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/preventive/plans/postpone`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to postpone preventive plan."));
        return body;
    },

    async runScheduledPreventiveMaintenance(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/preventive/schedule/run`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to execute preventive schedule run."));
        return body;
    },

    async getWorkOrders(statusFilter = null, priorityFilter = null, technicianId = null, hostelId = null, assetId = null, workType = null) {
        let url = `${this.baseUrl}/api/v1/maintenance/work-orders?`;
        if (statusFilter) url += `status_filter=${encodeURIComponent(statusFilter)}&`;
        if (priorityFilter) url += `priority_filter=${encodeURIComponent(priorityFilter)}&`;
        if (technicianId) url += `assigned_technician_id=${technicianId}&`;
        if (hostelId) url += `hostel_id=${hostelId}&`;
        if (assetId) url += `asset_id=${assetId}&`;
        if (workType) url += `work_type=${encodeURIComponent(workType)}&`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch work orders."));
        return body;
    },

    async createWorkOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/work-orders`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create work order."));
        return body;
    },

    async getWorkOrder(workOrderId) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/work-orders/${workOrderId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch work order details."));
        return body;
    },

    async assignWorkOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/work-orders/assign`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign work order."));
        return body;
    },

    async updateWorkOrderStatus(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/work-orders/status`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update work order status."));
        return body;
    },

    async completeWorkOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/work-orders/complete`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to complete work order."));
        return body;
    },

    async verifyWorkOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/work-orders/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to verify work order."));
        return body;
    },

    async getMaintenanceChecklists(categoryId = null) {
        let url = `${this.baseUrl}/api/v1/maintenance/checklists`;
        if (categoryId) url += `?category_id=${categoryId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch maintenance checklists."));
        return body;
    },

    async createMaintenanceChecklist(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/checklists`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create maintenance checklist."));
        return body;
    },

    async recordInspectionObservation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/inspections`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record inspection observation."));
        return body;
    },

    async reserveSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/parts/reserve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to reserve spare part."));
        return body;
    },

    async issueSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/parts/issue`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue spare part."));
        return body;
    },

    async consumeMaintenanceSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/parts/consume`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record spare part consumption."));
        return body;
    },

    async returnSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/parts/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to return spare part."));
        return body;
    },

    async submitEmergencyMaintenance(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/emergency`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit emergency maintenance."));
        return body;
    },

    async escalateMaintenance(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/escalations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to escalate maintenance."));
        return body;
    },

    async getMaintenanceSLAPolicies() {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/sla-policies`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch SLA policies."));
        return body;
    },

    async createMaintenanceSLAPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/maintenance/sla-policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create SLA policy."));
        return body;
    },

    async getMaintenanceDashboard(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/maintenance/dashboard`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch maintenance dashboard."));
        return body;
    },

    // =========================================================================
    // Module 4.7: Housekeeping, Cleaning & Hygiene Management (Prompt 22/60)
    // =========================================================================

    async getHousekeepingLocations(params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/housekeeping/locations${query ? '?' + query : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping locations."));
        return body;
    },

    async createHousekeepingLocation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/locations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create housekeeping location."));
        return body;
    },

    async getHousekeepingLocation(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/locations/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping location."));
        return body;
    },

    async updateHousekeepingLocation(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/locations/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update housekeeping location."));
        return body;
    },

    async getHousekeepingTeams(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/housekeeping/teams`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping teams."));
        return body;
    },

    async createHousekeepingTeam(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/teams`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create housekeeping team."));
        return body;
    },

    async addHousekeepingTeamMember(teamId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/teams/${teamId}/members`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to add housekeeping team member."));
        return body;
    },

    async getHousekeepingWorkloadMatrix() {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/workload-matrix`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping workload matrix."));
        return body;
    },

    async getCleaningChecklists(locationType = null) {
        let url = `${this.baseUrl}/api/v1/housekeeping/checklists`;
        if (locationType) url += `?location_type=${locationType}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch cleaning checklists."));
        return body;
    },

    async createCleaningChecklist(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/checklists`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create cleaning checklist."));
        return body;
    },

    async getCleaningChecklist(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/checklists/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch cleaning checklist details."));
        return body;
    },

    async createCleaningSchedule(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/schedules`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create cleaning schedule."));
        return body;
    },

    async postponeCleaningSchedule(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/schedules/${id}/postpone`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to postpone cleaning schedule."));
        return body;
    },

    async runCleaningSchedule(id, targetDate = null) {
        let url = `${this.baseUrl}/api/v1/housekeeping/schedules/${id}/run`;
        if (targetDate) url += `?target_date=${targetDate}`;
        const res = await this.request(url, { method: "POST", headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to run cleaning schedule."));
        return body;
    },

    async runDueCleaningSchedules(targetDate = null) {
        let url = `${this.baseUrl}/api/v1/housekeeping/schedules/run-due`;
        if (targetDate) url += `?target_date=${targetDate}`;
        const res = await this.request(url, { method: "POST", headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to run due cleaning schedules."));
        return body;
    },

    async getCleaningTasks(params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/housekeeping/tasks${query ? '?' + query : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch cleaning tasks."));
        return body;
    },

    async createCleaningTask(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create cleaning task."));
        return body;
    },

    async getCleaningTask(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch cleaning task."));
        return body;
    },

    async assignCleaningTask(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${id}/assign`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign cleaning task."));
        return body;
    },

    async updateCleaningTaskStatus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${id}/status`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to update cleaning task status."));
        return body;
    },

    async recordCleaningTaskChecklistItems(id, items) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${id}/checklist-items`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(items)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record checklist items."));
        return body;
    },

    async getHousekeepingInspections(params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/housekeeping/inspections${query ? '?' + query : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping inspections."));
        return body;
    },

    async createHousekeepingInspection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/inspections`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record housekeeping inspection."));
        return body;
    },

    async getDeepCleaningPlans(params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/housekeeping/deep-cleaning${query ? '?' + query : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch deep cleaning plans."));
        return body;
    },

    async createDeepCleaningPlan(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/deep-cleaning`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to create deep cleaning plan."));
        return body;
    },

    async getHygieneComplaints(params = {}) {
        const query = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/housekeeping/complaints${query ? '?' + query : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch hygiene complaints."));
        return body;
    },

    async submitHygieneComplaint(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/complaints`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to submit hygiene complaint."));
        return body;
    },

    async resolveHygieneComplaint(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/complaints/${id}/resolve`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to resolve hygiene complaint."));
        return body;
    },

    async escalateHygieneComplaint(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/complaints/${id}/escalate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to escalate hygiene complaint."));
        return body;
    },

    async requestCleaningMaterial(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${taskId}/materials/request`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to request cleaning material."));
        return body;
    },

    async issueCleaningMaterial(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${taskId}/materials/issue`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to issue cleaning material."));
        return body;
    },

    async returnCleaningMaterial(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/tasks/${taskId}/materials/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to return cleaning material."));
        return body;
    },

    async assignCleaningEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/equipment/assign`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to assign cleaning equipment."));
        return body;
    },

    async returnCleaningEquipment(assignmentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/equipment/${assignmentId}/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to return cleaning equipment."));
        return body;
    },

    async getPestControlRecords() {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/pest-control`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch pest control records."));
        return body;
    },

    async logPestControlRecord(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/pest-control`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to log pest control observation."));
        return body;
    },

    async recordPestControlTreatment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/housekeeping/pest-control/${id}/treatment`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to record pest control treatment."));
        return body;
    },

    async getHousekeepingDashboard(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/housekeeping/dashboard`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, "Failed to fetch housekeeping dashboard."));
        return body;
    }
,
// =========================================================================
    // Module 4.8: Laundry Management & QR Tracking API
    // =========================================================================

    async getLaundryServices(category = null, activeOnly = true) {
        let url = `${this.baseUrl}/api/v1/laundry/services?active_only=${activeOnly}`;
        if (category) url += `&category=${encodeURIComponent(category)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry services.'));
        return body;
    },

    async getLaundryService(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/services/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry service.'));
        return body;
    },

    async createLaundryService(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/services`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create laundry service.'));
        return body;
    },

    async updateLaundryService(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/services/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update laundry service.'));
        return body;
    },

    async getLaundryOrders(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/orders?${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry orders.'));
        return body;
    },

    async createLaundryOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/orders`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create laundry order.'));
        return body;
    },

    async getLaundryOrder(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/orders/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry order details.'));
        return body;
    },

    async intakeLaundryOrder(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/orders/${id}/intake`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to process laundry intake.'));
        return body;
    },

    async updateLaundryOrderStatus(id, status, notes = null) {
        let url = `${this.baseUrl}/api/v1/laundry/orders/${id}/status?status=${encodeURIComponent(status)}`;
        if (notes) url += `&notes=${encodeURIComponent(notes)}`;
        const res = await this.request(url, {
            method: 'PUT',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update laundry order status.'));
        return body;
    },

    async cancelLaundryOrder(id, reason = null) {
        let url = `${this.baseUrl}/api/v1/laundry/orders/${id}/cancel`;
        if (reason) url += `?reason=${encodeURIComponent(reason)}`;
        const res = await this.request(url, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to cancel laundry order.'));
        return body;
    },

    async generateLaundryQR(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/qr/generate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to generate laundry QR.'));
        return body;
    },

    async getLaundryQRInfo(token) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/qr/${encodeURIComponent(token)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch QR code info.'));
        return body;
    },

    async scanLaundryQR(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/qr/scan`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to process QR scan.'));
        return body;
    },

    async getLaundryProcessingBatches(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/batches?${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry batches.'));
        return body;
    },

    async createLaundryProcessingBatch(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/batches`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create laundry batch.'));
        return body;
    },

    async getLaundryBatch(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/batches/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch batch details.'));
        return body;
    },

    async updateLaundryBatch(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/batches/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update laundry batch.'));
        return body;
    },

    async getLaundryInspections(orderId = null) {
        let url = `${this.baseUrl}/api/v1/laundry/inspections`;
        if (orderId) url += `?order_id=${orderId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch inspections.'));
        return body;
    },

    async createLaundryInspection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/inspections`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit quality inspection.'));
        return body;
    },

    async getLaundryDeliveries(studentId = null) {
        let url = `${this.baseUrl}/api/v1/laundry/deliveries`;
        if (studentId) url += `?student_id=${studentId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry deliveries.'));
        return body;
    },

    async createLaundryDelivery(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/deliveries`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to process laundry delivery.'));
        return body;
    },

    async getLaundryExceptions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/exceptions?${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry exceptions.'));
        return body;
    },

    async createLaundryException(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/exceptions`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to report laundry exception.'));
        return body;
    },

    async updateLaundryException(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/exceptions/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update laundry exception.'));
        return body;
    },

    async getLaundryInvoices(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/invoices?${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry invoices.'));
        return body;
    },

    async createLaundryInvoice(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/invoices`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to generate laundry invoice.'));
        return body;
    },

    async getLaundryInvoice(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/invoices/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch invoice details.'));
        return body;
    },

    async updateLaundryInvoicePayment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/invoices/${id}/payment`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update invoice payment.'));
        return body;
    },

    async getLaundryEquipmentAssignments(status = null) {
        let url = `${this.baseUrl}/api/v1/laundry/equipment/assignments`;
        if (status) url += `?status=${encodeURIComponent(status)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch equipment assignments.'));
        return body;
    },

    async assignLaundryEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/equipment/assignments`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to checkout laundry equipment.'));
        return body;
    },

    async checkinLaundryEquipment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/equipment/assignments/${id}/checkin`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to checkin laundry equipment.'));
        return body;
    },

    async getLaundryMaterials(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/materials?${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry materials.'));
        return body;
    },

    async requestLaundryMaterial(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/materials/request`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to request laundry materials.'));
        return body;
    },

    async issueLaundryMaterial(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/materials/${id}/issue`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to issue laundry materials.'));
        return body;
    },

    async returnLaundryMaterial(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/materials/${id}/return`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to return laundry materials.'));
        return body;
    },

    async getLaundrySLAPolicies() {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/sla/policies`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch SLA policies.'));
        return body;
    },

    async createLaundrySLAPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/sla/policies`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create SLA policy.'));
        return body;
    },

    async updateLaundrySLAPolicy(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/sla/policies/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update SLA policy.'));
        return body;
    },

    async getLaundryDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/laundry/dashboard`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch laundry dashboard.'));
        return body;
    },

    // =========================================================================
    // Utilities, Electricity, Water & Facility Consumption (Phase 24)
    // =========================================================================

    async getUtilityTypes(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/types${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch utility types.'));
        return body;
    },

    async getUtilityType(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/types/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch utility type.'));
        return body;
    },

    async createUtilityType(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/types`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create utility type.'));
        return body;
    },

    async updateUtilityType(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/types/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update utility type.'));
        return body;
    },

    async getUtilityTariffs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/tariffs${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch tariffs.'));
        return body;
    },

    async getUtilityTariff(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/tariffs/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch tariff.'));
        return body;
    },

    async createUtilityTariff(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/tariffs`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create tariff.'));
        return body;
    },

    async updateUtilityTariff(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/tariffs/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update tariff.'));
        return body;
    },

    async calculateUtilityTariffCost(id, consumption) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/tariffs/${id}/calculate?consumption=${consumption}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to calculate tariff cost.'));
        return body;
    },

    async getUtilityMeters(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/meters${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch meters.'));
        return body;
    },

    async getUtilityMeter(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/meters/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch meter.'));
        return body;
    },

    async createUtilityMeter(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/meters`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create meter.'));
        return body;
    },

    async updateUtilityMeter(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/meters/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update meter.'));
        return body;
    },

    async replaceUtilityMeter(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/meters/${id}/replace`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to replace meter.'));
        return body;
    },

    async getUtilityReadings(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/readings${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch meter readings.'));
        return body;
    },

    async getUtilityReading(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/readings/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch reading.'));
        return body;
    },

    async recordUtilityReading(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/readings`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record meter reading.'));
        return body;
    },

    async verifyUtilityReading(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/readings/${id}/verify`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify meter reading.'));
        return body;
    },

    async correctUtilityReading(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/readings/${id}/correct`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to correct meter reading.'));
        return body;
    },

    async getUtilityAnomalies(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/anomalies${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch anomalies.'));
        return body;
    },

    async getUtilityAnomaly(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/anomalies/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch anomaly.'));
        return body;
    },

    async createUtilityAnomaly(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/anomalies`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create anomaly.'));
        return body;
    },

    async updateUtilityAnomaly(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/anomalies/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update anomaly.'));
        return body;
    },

    async getUtilityWaterDeliveries(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/water/deliveries${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch water deliveries.'));
        return body;
    },

    async createUtilityWaterDelivery(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/water/deliveries`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record water delivery.'));
        return body;
    },

    async getUtilityGeneratorLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/generator/logs${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch generator logs.'));
        return body;
    },

    async createUtilityGeneratorLog(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/generator/logs`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record generator log.'));
        return body;
    },

    async getUtilitySolarLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/solar/logs${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch solar logs.'));
        return body;
    },

    async createUtilitySolarLog(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/solar/logs`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record solar log.'));
        return body;
    },

    async getUtilityBills(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/bills${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch utility bills.'));
        return body;
    },

    async getUtilityBill(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/bills/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch utility bill.'));
        return body;
    },

    async createUtilityBill(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/bills`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create utility bill.'));
        return body;
    },

    async updateUtilityBill(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/bills/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update utility bill.'));
        return body;
    },

    async recordUtilityBillPayment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/bills/${id}/payment`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record bill payment.'));
        return body;
    },

    async getUtilityCostAllocations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/allocations${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch cost allocations.'));
        return body;
    },

    async createUtilityCostAllocation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/allocations`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record cost allocation.'));
        return body;
    },

    async getUtilityConservationTargets(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/targets${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch conservation targets.'));
        return body;
    },

    async createUtilityConservationTarget(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/targets`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create conservation target.'));
        return body;
    },

    async updateUtilityConservationTarget(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/targets/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update conservation target.'));
        return body;
    },

    async getUtilityDashboard(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/utilities/dashboard${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch utility dashboard.'));
        return body;
    },

    // =========================================================================
    // Transport, Vehicle, Driver, Route & GPS Management (Phase 25)
    // =========================================================================

    async getTransportServices(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/services${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch transport services.'));
        return body;
    },

    async getTransportService(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/services/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch transport service.'));
        return body;
    },

    async createTransportService(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/services`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create transport service.'));
        return body;
    },

    async updateTransportService(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/services/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update transport service.'));
        return body;
    },

    async getTransportVehicles(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/vehicles${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch transport vehicles.'));
        return body;
    },

    async getTransportVehicle(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/vehicles/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch vehicle.'));
        return body;
    },

    async createTransportVehicle(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/vehicles`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register vehicle.'));
        return body;
    },

    async updateTransportVehicle(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/vehicles/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update vehicle.'));
        return body;
    },

    async getTransportVehicleUtilization(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/vehicles/${id}/utilization`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch vehicle utilization.'));
        return body;
    },

    async getTransportDrivers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/drivers${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch drivers.'));
        return body;
    },

    async getTransportDriver(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/drivers/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch driver.'));
        return body;
    },

    async createTransportDriver(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/drivers`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to onboard driver.'));
        return body;
    },

    async updateTransportDriver(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/drivers/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update driver.'));
        return body;
    },

    async verifyTransportDriver(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/drivers/${id}/verify`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify driver licence.'));
        return body;
    },

    async getTransportAttendants(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/attendants${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch attendants.'));
        return body;
    },

    async createTransportAttendant(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/attendants`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create attendant.'));
        return body;
    },

    async getTransportFleetRoutes(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/routes${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch transport routes.'));
        return body;
    },

    async getTransportFleetRoute(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/routes/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch route.'));
        return body;
    },

    async createTransportFleetRoute(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/routes`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create route.'));
        return body;
    },

    async updateTransportFleetRoute(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/routes/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update route.'));
        return body;
    },

    async getTransportAllocations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/allocations${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch student allocations.'));
        return body;
    },

    async getTransportAllocation(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/allocations/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch allocation.'));
        return body;
    },

    async createTransportAllocation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/allocations`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to allocate student to route.'));
        return body;
    },

    async updateTransportAllocation(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/allocations/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update allocation.'));
        return body;
    },

    async getTransportRequests(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/requests${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch booking requests.'));
        return body;
    },

    async getTransportRequest(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/requests/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch booking request.'));
        return body;
    },

    async createTransportRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit transport request.'));
        return body;
    },

    async actionTransportRequest(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/requests/${id}/action`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to action transport request.'));
        return body;
    },

    async getTransportTrips(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch trips.'));
        return body;
    },

    async getTransportTrip(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch trip details.'));
        return body;
    },

    async createTransportTrip(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to schedule trip.'));
        return body;
    },

    async startTransportTrip(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips/${id}/start`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to start trip.'));
        return body;
    },

    async completeTransportTrip(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips/${id}/complete`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to complete trip.'));
        return body;
    },

    async boardTransportPassenger(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips/${id}/passengers`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record passenger boarding.'));
        return body;
    },

    async getTransportTripPassengers(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips/${id}/passengers`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch passengers.'));
        return body;
    },

    async getTransportInspections(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/inspections${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch vehicle inspections.'));
        return body;
    },

    async createTransportInspection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/inspections`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record vehicle inspection.'));
        return body;
    },

    async getTransportGPSDevices() {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/gps/devices`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch GPS devices.'));
        return body;
    },

    async registerTransportGPSDevice(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/gps/devices`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register GPS device.'));
        return body;
    },

    async ingestTransportGPSLocation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/gps/locations`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to ingest GPS location.'));
        return body;
    },

    async getTransportVehicleLiveLocation(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/vehicles/${id}/location`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch live vehicle location.'));
        return body;
    },

    async getTransportTripTrail(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/trips/${id}/trail`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch trip GPS trail.'));
        return body;
    },

    async getTransportGeofences(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/geofences${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch geofences.'));
        return body;
    },

    async createTransportGeofence(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/geofences`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create geofence.'));
        return body;
    },

    async getTransportGeofenceEvents(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/geofences/events${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch geofence events.'));
        return body;
    },

    async getTransportDocuments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/documents${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch vehicle documents.'));
        return body;
    },

    async createTransportDocument(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/documents`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to upload document.'));
        return body;
    },

    async verifyTransportDocument(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/documents/${id}/verify`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify vehicle document.'));
        return body;
    },

    async getTransportFuelLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/fuel${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch fuel logs.'));
        return body;
    },

    async createTransportFuelLog(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/fuel`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record fuel log.'));
        return body;
    },

    async getTransportExpenses(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/expenses${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch expenses.'));
        return body;
    },

    async createTransportExpense(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/expenses`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record transport expense.'));
        return body;
    },

    async getTransportIncidents(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/incidents${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch transport incidents.'));
        return body;
    },

    async createTransportIncident(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/incidents`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to report transport incident.'));
        return body;
    },

    async updateTransportIncident(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/transport/incidents/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update transport incident.'));
        return body;
    },

    async getTransportDashboard(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/transport/dashboard${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch transport dashboard.'));
        return body;
    },

    // =========================================================================
    // Module 4.11: Student & Parent/Guardian Self-Service Portals
    // =========================================================================

    async getStudentPortalDashboard(studentId = null) {
        const url = studentId ? `${this.baseUrl}/api/v1/portal/student/dashboard?student_id=${studentId}` : `${this.baseUrl}/api/v1/portal/student/dashboard`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch student portal dashboard.'));
        return body;
    },

    async getStudentPortalPreferences() {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/preferences`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch student preferences.'));
        return body;
    },

    async updateStudentPortalPreferences(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/preferences`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update preferences.'));
        return body;
    },

    async createProfileUpdateRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/profile-update-requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit profile update request.'));
        return body;
    },

    async listStudentProfileUpdateRequests(studentId = null) {
        const url = studentId ? `${this.baseUrl}/api/v1/portal/student/profile-update-requests?student_id=${studentId}` : `${this.baseUrl}/api/v1/portal/student/profile-update-requests`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list profile update requests.'));
        return body;
    },

    async createAttendanceDispute(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/attendance-disputes`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit attendance dispute.'));
        return body;
    },

    async listStudentAttendanceDisputes(studentId = null) {
        const url = studentId ? `${this.baseUrl}/api/v1/portal/student/attendance-disputes?student_id=${studentId}` : `${this.baseUrl}/api/v1/portal/student/attendance-disputes`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list attendance disputes.'));
        return body;
    },

    async createStudentServiceRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/service-requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit service request.'));
        return body;
    },

    async listStudentServiceRequests(studentId = null) {
        const url = studentId ? `${this.baseUrl}/api/v1/portal/student/service-requests?student_id=${studentId}` : `${this.baseUrl}/api/v1/portal/student/service-requests`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list service requests.'));
        return body;
    },

    async getStudentNotificationPreferences() {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/notifications/preferences`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch student notification preferences.'));
        return body;
    },

    async updateStudentNotificationPreferences(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/student/notifications/preferences`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update notification preferences.'));
        return body;
    },

    async registerGuardian(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/guardian/register`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register guardian.'));
        return body;
    },

    async submitGuardianVerification(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/guardian/verification`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit guardian verification.'));
        return body;
    },

    async getGuardianPortalDashboard(studentId = null) {
        const url = studentId ? `${this.baseUrl}/api/v1/portal/guardian/dashboard?student_id=${studentId}` : `${this.baseUrl}/api/v1/portal/guardian/dashboard`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch guardian portal dashboard.'));
        return body;
    },

    async createGuardianRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/guardian/requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit guardian inquiry.'));
        return body;
    },

    async listGuardianRequests(studentId = null) {
        const url = studentId ? `${this.baseUrl}/api/v1/portal/guardian/requests?student_id=${studentId}` : `${this.baseUrl}/api/v1/portal/guardian/requests`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list guardian requests.'));
        return body;
    },

    async getGuardianNotificationPreferences() {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/guardian/notifications/preferences`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch guardian notification preferences.'));
        return body;
    },

    async updateGuardianNotificationPreferences(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/guardian/notifications/preferences`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update notification preferences.'));
        return body;
    },

    async listAdminProfileRequests(statusFilter = 'Pending') {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/profile-update-requests?status_filter=${statusFilter}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list profile update requests.'));
        return body;
    },

    async reviewProfileUpdateRequest(requestId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/profile-update-requests/${requestId}/review`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to review profile update request.'));
        return body;
    },

    async listAdminAttendanceDisputes(statusFilter = 'Pending') {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/attendance-disputes?status_filter=${statusFilter}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list attendance disputes.'));
        return body;
    },

    async reviewAttendanceDispute(disputeId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/attendance-disputes/${disputeId}/review`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to review attendance dispute.'));
        return body;
    },

    async listGuardianVerifications(statusFilter = 'Pending') {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/guardian-verifications?status_filter=${statusFilter}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list guardian verifications.'));
        return body;
    },

    async reviewGuardianVerification(verificationId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/guardian-verifications/${verificationId}/review`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to review guardian verification.'));
        return body;
    },

    async linkStudentGuardian(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/links`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to link student to guardian.'));
        return body;
    },

    async revokeStudentGuardianLink(relationshipId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/links/${relationshipId}/revoke`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to revoke relationship link.'));
        return body;
    },

    async updateGuardianAccessScopes(relationshipId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/links/${relationshipId}/scopes`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update access consent scopes.'));
        return body;
    },

    async respondGuardianRequest(requestId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/guardian-requests/${requestId}/respond`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to respond to guardian inquiry.'));
        return body;
    },

    async listPortalAuditLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/portal/admin/audit-logs${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch portal audit logs.'));
        return body;
    },

    // =========================================================================
    // Module 4.13: Sports, Recreation & Facility Booking Management (Phase 28)
    // =========================================================================

    async listSportsFacilities(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/facilities${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports facilities.'));
        return body;
    },

    async getSportsFacility(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/facilities/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports facility.'));
        return body;
    },

    async createSportsFacility(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/facilities`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create sports facility.'));
        return body;
    },

    async updateSportsFacility(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/facilities/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update sports facility.'));
        return body;
    },

    async listSportsActivities(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/activities${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports activities.'));
        return body;
    },

    async getSportsFacilitySchedules(facilityId) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/facilities/${facilityId}/schedules`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch facility operating schedules.'));
        return body;
    },

    async getSportsFacilityAvailability(facilityId, targetDate) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/facilities/${facilityId}/availability?target_date=${encodeURIComponent(targetDate)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch facility availability.'));
        return body;
    },

    async createSportsFacilityClosure(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/closures`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create facility closure.'));
        return body;
    },

    async bookSportsComplexFacility(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/bookings`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to book sports facility.'));
        return body;
    },

    async listSportsBookings(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/bookings${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch facility bookings.'));
        return body;
    },

    async getSportsBooking(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/bookings/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch facility booking details.'));
        return body;
    },

    async actionSportsBooking(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/bookings/${id}/action`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to process booking action.'));
        return body;
    },

    async sportsFacilityCheckin(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/checkin`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to check-in to sports facility.'));
        return body;
    },

    async sportsFacilityCheckout(checkinId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/checkout/${checkinId}`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to check out of sports facility.'));
        return body;
    },

    async listSportsEquipment(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/equipment${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports equipment.'));
        return body;
    },

    async createSportsClubEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/equipment`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register sports equipment.'));
        return body;
    },

    async issueSportsClubEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/issuances`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to issue sports equipment.'));
        return body;
    },

    async returnSportsClubEquipment(issuanceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/issuances/${issuanceId}/return`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to return sports equipment.'));
        return body;
    },

    async listSportsClubs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/clubs${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports clubs.'));
        return body;
    },

    async enrollSportsMembership(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/memberships`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to enroll sports club membership.'));
        return body;
    },

    async listSportsTeams(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/teams${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports teams.'));
        return body;
    },

    async createSportsTeam(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/teams`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create sports team.'));
        return body;
    },

    async addSportsTeamMember(teamId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/teams/${teamId}/members`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to add sports team member.'));
        return body;
    },

    async listSportsTournaments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/tournaments${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch tournaments.'));
        return body;
    },

    async getSportsTournament(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/tournaments/${id}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch tournament details.'));
        return body;
    },

    async createSportsTournament(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/tournaments`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create tournament.'));
        return body;
    },

    async registerSportsTournamentTeam(tournamentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/tournaments/${tournamentId}/register`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register team for tournament.'));
        return body;
    },

    async createSportsTournamentMatch(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/matches`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create tournament match.'));
        return body;
    },

    async updateSportsMatchScore(matchId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/matches/${matchId}/score`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update match score.'));
        return body;
    },

    async createSportsInspection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/inspections`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to log facility inspection.'));
        return body;
    },

    async listSportsInspections(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/sports/inspections${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list facility inspections.'));
        return body;
    },

    async getSportsDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch sports dashboard metrics.'));
        return body;
    },

    async getSportsReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/sports/reports/${encodeURIComponent(reportName)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch sports report ${reportName}.`));
        return body;
    },

    // =========================================================================
    // DOCUMENT, CERTIFICATE & DIGITAL VERIFICATION MANAGEMENT (PHASE 29)
    // =========================================================================

    async listDocumentCategories(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/documents/categories${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list document categories.'));
        return body;
    },

    async createDocumentCategory(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/categories`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create document category.'));
        return body;
    },

    async updateDocumentCategory(catId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/categories/${catId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update document category.'));
        return body;
    },

    async getDocumentDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch document dashboard metrics.'));
        return body;
    },

    async getDocumentReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/reports/${encodeURIComponent(reportName)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch document report ${reportName}.`));
        return body;
    },

    async listDocuments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/documents${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list documents.'));
        return body;
    },

    async registerDocument(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register document.'));
        return body;
    },

    async getDocument(docId) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch document details.'));
        return body;
    },

    async updateDocument(docId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update document.'));
        return body;
    },

    async uploadDocumentVersion(docId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}/versions`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to upload document version.'));
        return body;
    },

    async getDocumentVersions(docId) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}/versions`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch document versions.'));
        return body;
    },

    async downloadDocument(docId, versionId = null) {
        const q = versionId ? `?version_id=${versionId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}/download${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to download document.'));
        return body;
    },

    async verifyDocument(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/verify`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify document.'));
        return body;
    },

    async getDocumentVerifications(docId) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}/verifications`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch document verifications.'));
        return body;
    },

    async createDocumentApprovalStep(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/approvals`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create document approval step.'));
        return body;
    },

    async listDocumentApprovals(docId = null) {
        const q = docId ? `?document_id=${docId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/documents/approvals${q}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list document approvals.'));
        return body;
    },

    async actionDocumentApproval(approvalId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/approvals/${approvalId}/action`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to action document approval.'));
        return body;
    },

    async grantDocumentAccess(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/grants`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to grant document access.'));
        return body;
    },

    async listDocumentAccessGrants(docId) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/${docId}/grants`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list document access grants.'));
        return body;
    },

    async revokeDocumentAccess(grantId, reason = 'Access revoked by administrator') {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/grants/${grantId}/revoke?reason=${encodeURIComponent(reason)}`, {
            method: 'PUT',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to revoke document access.'));
        return body;
    },

    async evaluateDocumentExpiries() {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/evaluate-expiries`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to evaluate document expiries.'));
        return body;
    },

    async listDocumentRetentionPolicies() {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/retention-policies`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list retention policies.'));
        return body;
    },

    async createDocumentRetentionPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/retention-policies`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create retention policy.'));
        return body;
    },

    async listDocumentDisposalRequests() {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/disposal-requests`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list document disposal requests.'));
        return body;
    },

    async createDocumentDisposalRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/disposal-requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit document disposal request.'));
        return body;
    },

    async actionDocumentDisposalRequest(dispId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/documents/disposal-requests/${dispId}/action`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to action document disposal request.'));
        return body;
    },

    // CERTIFICATES & SIGNATORIES

    async listCertificateSignatories(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/signatories${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list certificate signatories.'));
        return body;
    },

    async createCertificateSignatory(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/signatories`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create certificate signatory.'));
        return body;
    },

    async updateCertificateSignatory(sigId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/signatories/${sigId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update certificate signatory.'));
        return body;
    },

    async listCertificateTemplates(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/templates${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list certificate templates.'));
        return body;
    },

    async getCertificateTemplate(tplId) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/templates/${tplId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch certificate template.'));
        return body;
    },

    async createCertificateTemplate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/templates`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create certificate template.'));
        return body;
    },

    async updateCertificateTemplate(tplId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/templates/${tplId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update certificate template.'));
        return body;
    },

    async listCertificates(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/certificates${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list certificates.'));
        return body;
    },

    async generateCertificate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/generate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to generate certificate.'));
        return body;
    },

    async getIssuedCertificate(certId) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/${certId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch certificate.'));
        return body;
    },

    async revokeCertificate(certId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/${certId}/revoke`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to revoke certificate.'));
        return body;
    },

    async verifyCertificatePublic(verificationCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/verify/${encodeURIComponent(verificationCode)}`);
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify certificate.'));
        return body;
    },

    async listCertificateRequests(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/requests${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list certificate requests.'));
        return body;
    },

    async requestCertificate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit certificate request.'));
        return body;
    },

    async actionCertificateRequest(reqId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/certificates/requests/${reqId}/action`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to action certificate request.'));
        return body;
    },

    // =========================================================================
    // LOST & FOUND, STUDENT BELONGINGS & PERSONAL PROPERTY MANAGEMENT (PHASE 30)
    // =========================================================================

    async listLostFoundCategories(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/categories${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list lost & found categories.'));
        return body;
    },

    async createLostFoundCategory(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/categories`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create category.'));
        return body;
    },

    async updateLostFoundCategory(catId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/categories/${catId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update category.'));
        return body;
    },

    async getLostFoundDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch lost & found metrics.'));
        return body;
    },

    async getLostFoundReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/reports/${encodeURIComponent(reportName)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch report ${reportName}.`));
        return body;
    },

    async createLostReport(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/lost-reports`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit lost item report.'));
        return body;
    },

    async listLostReports(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/lost-reports${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list lost reports.'));
        return body;
    },

    async getLostReport(reportId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/lost-reports/${reportId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch lost report.'));
        return body;
    },

    async updateLostReport(reportId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/lost-reports/${reportId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update lost report.'));
        return body;
    },

    async registerFoundItem(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/found-items`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register found item.'));
        return body;
    },

    async listFoundItems(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/found-items${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list found items.'));
        return body;
    },

    async getFoundItem(itemId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/found-items/${itemId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch found item.'));
        return body;
    },

    async updateFoundItem(itemId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/found-items/${itemId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update found item.'));
        return body;
    },

    async getFoundItemByQr(qrToken) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/found-items/qr/${encodeURIComponent(qrToken)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch found item by QR.'));
        return body;
    },

    async listLostFoundMatches(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/matches${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list matches.'));
        return body;
    },

    async reviewLostFoundMatch(matchId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/matches/${matchId}/review`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to review match.'));
        return body;
    },

    async transferItemCustody(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/custody/transfers`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record custody transfer.'));
        return body;
    },

    async getFoundItemCustodyHistory(itemId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/found-items/${itemId}/custody-history`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch custody history.'));
        return body;
    },

    async submitItemClaim(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/claims`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit ownership claim.'));
        return body;
    },

    async listClaims(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/claims${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list claims.'));
        return body;
    },

    async getItemClaim(claimId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/claims/${claimId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch claim.'));
        return body;
    },

    async verifyItemClaim(claimId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/claims/${claimId}/verify`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify claim.'));
        return body;
    },

    async createItemDispute(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/disputes`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to log dispute.'));
        return body;
    },

    async listItemDisputes(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/disputes${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list disputes.'));
        return body;
    },

    async getItemDispute(disputeId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/disputes/${disputeId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch dispute.'));
        return body;
    },

    async resolveItemDispute(disputeId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/disputes/${disputeId}/resolve`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve dispute.'));
        return body;
    },

    async executeItemHandover(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/handovers`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute handover.'));
        return body;
    },

    async listItemHandovers() {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/handovers`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list handovers.'));
        return body;
    },

    async getItemHandover(handoverId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/handovers/${handoverId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch handover.'));
        return body;
    },

    async submitUnclaimedReview(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/unclaimed/reviews`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit unclaimed review.'));
        return body;
    },

    async listUnclaimedReviews() {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/unclaimed/reviews`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list unclaimed reviews.'));
        return body;
    },

    async getUnclaimedReview(reviewId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/unclaimed/reviews/${reviewId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch unclaimed review.'));
        return body;
    },

    async actionUnclaimedReview(reviewId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/unclaimed/reviews/${reviewId}/action`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to action unclaimed review.'));
        return body;
    },

    async registerStudentBelonging(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/belongings`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register personal belonging.'));
        return body;
    },

    async listStudentBelongings(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/belongings${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list student belongings.'));
        return body;
    },

    async getStudentBelonging(belId) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/belongings/${belId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch personal belonging.'));
        return body;
    },

    async updateStudentBelonging(belId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/belongings/${belId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update personal belonging.'));
        return body;
    },

    async escalateLostFoundToSecurity(itemType, itemId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/lost-found/escalate-security/${encodeURIComponent(itemType)}/${itemId}`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to escalate to security.'));
        return body;
    }
,

    // =========================================================================
    // PHASE 34: SECURITY INCIDENT, INVESTIGATION & RISK MANAGEMENT
    // =========================================================================
    async reportIncident(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to report incident.'));
        return body;
    },

    async listIncidents(params = {}) {
        let url = `${this.baseUrl}/api/v1/security-investigations/incidents?`;
        const q = [];
        if (params.status) q.push(`status=${encodeURIComponent(params.status)}`);
        if (params.severity) q.push(`severity=${encodeURIComponent(params.severity)}`);
        if (params.category) q.push(`category=${encodeURIComponent(params.category)}`);
        if (params.hostel_id) q.push(`hostel_id=${encodeURIComponent(params.hostel_id)}`);
        url += q.join('&');
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list incidents.'));
        return body;
    },

    async getIncident(incidentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch incident details.'));
        return body;
    },

    async triageIncident(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/triage`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to triage incident.'));
        return body;
    },

    async assignInvestigator(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/assign`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to assign investigator.'));
        return body;
    },

    async updateIncidentStatus(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/status`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update incident status.'));
        return body;
    },

    async addInvestigationNote(investigationId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/investigations/${investigationId}/notes`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to add investigation note.'));
        return body;
    },

    async submitInvestigationFindings(investigationId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/investigations/${investigationId}/findings`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit investigation findings.'));
        return body;
    },

    async reviewInvestigation(investigationId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/investigations/${investigationId}/review`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to review investigation.'));
        return body;
    },

    async registerIncidentEvidence(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/evidence`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register evidence.'));
        return body;
    },

    async transferEvidenceCustody(evidenceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/evidence/${evidenceId}/transfer`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to transfer evidence custody.'));
        return body;
    },

    async getEvidenceChainOfCustody(evidenceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/evidence/${evidenceId}/custody`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch chain of custody.'));
        return body;
    },

    async recordWitnessStatement(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/witnesses`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record witness statement.'));
        return body;
    },

    async correctWitnessStatement(statementId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/witnesses/${statementId}/correct`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to amend witness statement.'));
        return body;
    },

    async correlateIncidentEvent(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/correlate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to link correlated event.'));
        return body;
    },

    async getIncidentTimeline(incidentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/timeline`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch incident timeline.'));
        return body;
    },

    async createRiskEntry(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/risks`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create risk register entry.'));
        return body;
    },

    async listRisks(params = {}) {
        let url = `${this.baseUrl}/api/v1/security-investigations/risks?`;
        const q = [];
        if (params.category) q.push(`category=${encodeURIComponent(params.category)}`);
        if (params.level) q.push(`level=${encodeURIComponent(params.level)}`);
        url += q.join('&');
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list risks.'));
        return body;
    },

    async assessRisk(riskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/risks/${riskId}/assess`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to assess risk.'));
        return body;
    },

    async createCapaRecord(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/capa`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create CAPA record.'));
        return body;
    },

    async verifyCapaRecord(capaId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/capa/${capaId}/verify`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify CAPA record.'));
        return body;
    },

    async escalateIncident(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/escalate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to escalate incident.'));
        return body;
    },

    async closeIncident(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/close`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to close incident.'));
        return body;
    },

    async reopenIncident(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/incidents/${incidentId}/reopen`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to reopen incident.'));
        return body;
    },

    async getSecurityDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch security incident dashboard.'));
        return body;
    },

    async getIncidentAnalyticsReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/security-investigations/analytics/${encodeURIComponent(reportName)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch analytics report.'));
        return body;
    },

    // =========================================================================
    // PHASE 35: EMERGENCY RESPONSE, DISASTER RECOVERY & EVACUATION MANAGEMENT
    // =========================================================================
    async reportEmergency(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to report emergency incident.'));
        return body;
    },

    async listEmergencies(status, category) {
        let url = `${this.baseUrl}/api/v1/emergency-management/emergencies`;
        const params = new URLSearchParams();
        if (status) params.append('status', status);
        if (category) params.append('category', category);
        const queryStr = params.toString();
        if (queryStr) url += `?${queryStr}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch emergencies.'));
        return body;
    },

    async getEmergency(emergencyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch emergency record.'));
        return body;
    },

    async activateEmergency(emergencyId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/activate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to activate emergency protocol.'));
        return body;
    },

    async updateEmergencyStatus(emergencyId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/status`, {
            method: 'PATCH',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update emergency status.'));
        return body;
    },

    async closeEmergency(emergencyId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/close`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to close emergency.'));
        return body;
    },

    async getEmergencyTimeline(emergencyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/timeline`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch emergency timeline.'));
        return body;
    },

    async assignEmergencyResponseTeam(emergencyId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/teams`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to assign response team member.'));
        return body;
    },

    async issueEmergencyBroadcast(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/broadcasts`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to publish emergency broadcast.'));
        return body;
    },

    async createEvacuationPlan(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/evacuation-plans`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create evacuation plan.'));
        return body;
    },

    async listEvacuationPlans(hostelId) {
        let url = `${this.baseUrl}/api/v1/emergency-management/evacuation-plans`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list evacuation plans.'));
        return body;
    },

    async createAssemblyPoint(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/assembly-points`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create assembly point.'));
        return body;
    },

    async listAssemblyPoints(hostelId) {
        let url = `${this.baseUrl}/api/v1/emergency-management/assembly-points`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list assembly points.'));
        return body;
    },

    async initiateEvacuation(emergencyId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/evacuate`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to initiate evacuation.'));
        return body;
    },

    async updateEvacuationProgress(progressId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/evacuation-progress/${progressId}`, {
            method: 'PATCH',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update evacuation progress.'));
        return body;
    },

    async reconcileEmergencyAccountability(emergencyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/reconcile-accountability`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to reconcile accountability roll-call.'));
        return body;
    },

    async verifyRollCall(emergencyId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/emergencies/${emergencyId}/verify-rollcall`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify roll call.'));
        return body;
    },

    async registerPersonForAssistance(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/assistance-registry`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register person for assistance.'));
        return body;
    },

    async listAssistanceRegistry(hostelId) {
        let url = `${this.baseUrl}/api/v1/emergency-management/assistance-registry`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list assistance registry.'));
        return body;
    },

    async registerSafetyEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/safety-equipment`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register safety equipment.'));
        return body;
    },

    async logEquipmentInspection(equipmentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/safety-equipment/${equipmentId}/inspections`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to log safety equipment inspection.'));
        return body;
    },

    async scheduleEmergencyDrill(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/drills`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to schedule emergency drill.'));
        return body;
    },

    async completeEmergencyDrill(drillId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/drills/${drillId}/complete`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to complete emergency drill.'));
        return body;
    },

    async createDisasterRecoveryPlan(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/disaster-recovery/plans`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create DR plan.'));
        return body;
    },

    async executeDisasterRecoveryTest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/disaster-recovery/tests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record DR restore test.'));
        return body;
    },

    async getEmergencyDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch emergency dashboard.'));
        return body;
    },

    async getEmergencyAnalyticsReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/emergency-management/reports/${encodeURIComponent(reportName)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch emergency report.'));
        return body;
    },

    // =========================================================================
    // PHASE 36: CENTRALIZED MULTI-CHANNEL NOTIFICATION ENGINE
    // =========================================================================
    async registerNotificationEvent(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/events`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register notification event.'));
        return body;
    },

    async listNotificationEvents(sourceModule) {
        let url = `${this.baseUrl}/api/v1/notifications/events`;
        if (sourceModule) url += `?source_module=${encodeURIComponent(sourceModule)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list notification events.'));
        return body;
    },

    async createNotificationTemplate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/templates`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create notification template.'));
        return body;
    },

    async listNotificationTemplates(eventCode, language, channel) {
        let url = `${this.baseUrl}/api/v1/notifications/templates`;
        const params = new URLSearchParams();
        if (eventCode) params.append('event_code', eventCode);
        if (language) params.append('language', language);
        if (channel) params.append('channel', channel);
        const queryStr = params.toString();
        if (queryStr) url += `?${queryStr}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list notification templates.'));
        return body;
    },

    async previewNotificationTemplate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/templates/preview`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to preview template.'));
        return body;
    },

    async resolveNotificationRecipients(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/recipients/resolve`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve recipients.'));
        return body;
    },

    async dispatchNotification(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/dispatch`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to dispatch notification.'));
        return body;
    },

    async processNotificationQueue(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/queue/process?limit=${limit}`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to process notification queue.'));
        return body;
    },

    async retryFailedNotification(queueId) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/queue/${queueId}/retry`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to retry notification.'));
        return body;
    },

    async cancelQueuedNotification(queueId) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/queue/${queueId}`, {
            method: 'DELETE',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to cancel queued notification.'));
        return body;
    },

    async getUserNotificationPreferencesV2() {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/preferences/v2`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch user preferences v2.'));
        return body;
    },

    async updateUserNotificationPreferencesV2(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/preferences/v2`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update user preferences v2.'));
        return body;
    },

    async createBulkBroadcast(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/campaigns`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create bulk broadcast.'));
        return body;
    },

    async approveBulkBroadcast(campaignId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/campaigns/${campaignId}/approval`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to approve bulk broadcast.'));
        return body;
    },

    async acknowledgeNotification(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/acknowledge`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to acknowledge notification.'));
        return body;
    },

    async scheduleNotificationJob(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/scheduled-jobs`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to schedule notification job.'));
        return body;
    },

    async executeScheduledNotificationJob(jobId) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/scheduled-jobs/${jobId}/execute`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute scheduled job.'));
        return body;
    },

    async configureNotificationProvider(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/providers`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to configure provider.'));
        return body;
    },

    async listNotificationProviders() {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/providers`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list notification providers.'));
        return body;
    },

    async getNotificationDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch notification dashboard metrics.'));
        return body;
    },

    async getNotificationAnalyticsReport(reportName) {
        const res = await this.request(`${this.baseUrl}/api/v1/notifications/reports/${encodeURIComponent(reportName)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch notification report.'));
        return body;
    },

    // =========================================================================
    // PHASE 37: UNIVERSAL WORKFLOW, APPROVAL & DELEGATION ENGINE API
    // =========================================================================

    async listWorkflowDefinitions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/definitions${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list workflow definitions.'));
        return body;
    },

    async createWorkflowDefinition(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/definitions`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create workflow definition.'));
        return body;
    },

    async getWorkflowDefinition(identifier) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/definitions/${encodeURIComponent(identifier)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch workflow definition.'));
        return body;
    },

    async updateWorkflowDefinition(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/definitions/${id}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update workflow definition.'));
        return body;
    },

    async getWorkflowVersions(workflowId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/definitions/${workflowId}/versions`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch workflow versions.'));
        return body;
    },

    async listWorkflowTemplates(sourceModule = null) {
        const qs = sourceModule ? `?source_module=${encodeURIComponent(sourceModule)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/templates${qs}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list workflow templates.'));
        return body;
    },

    async createWorkflowTemplate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/templates`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create workflow template.'));
        return body;
    },

    async initiateWorkflow(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/instances`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to initiate workflow.'));
        return body;
    },

    async getWorkflowInstance(identifier) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/instances/${encodeURIComponent(identifier)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch workflow instance.'));
        return body;
    },

    async submitApprovalDecision(instanceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/instances/${instanceId}/decide`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit approval decision.'));
        return body;
    },

    async resubmitWorkflow(instanceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/instances/${instanceId}/resubmit`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resubmit workflow.'));
        return body;
    },

    async getWorkflowInbox(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/inbox${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch approval inbox.'));
        return body;
    },

    async listWorkflowDelegations(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/delegations${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list delegations.'));
        return body;
    },

    async createWorkflowDelegation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/delegations`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create delegation.'));
        return body;
    },

    async revokeWorkflowDelegation(delegationId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/delegations/${delegationId}`, {
            method: 'DELETE',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to revoke delegation.'));
        return body;
    },

    async reassignWorkflowApproval(assignmentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/assignments/${assignmentId}/reassign`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to reassign approval.'));
        return body;
    },

    async listApprovalAuthorityMatrix() {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/authority-matrix`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch authority matrix.'));
        return body;
    },

    async createApprovalAuthorityRule(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/authority-matrix`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create authority rule.'));
        return body;
    },

    async listMakerCheckerPolicies() {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/maker-checker`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list maker-checker policies.'));
        return body;
    },

    async getWorkflowDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch workflow dashboard metrics.'));
        return body;
    },

    async getWorkflowReport(reportType) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/reports/${encodeURIComponent(reportType)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch workflow report.'));
        return body;
    },

    // =========================================================================
    // Phase 38: Centralized Task, SLA, Escalation & Work Assignment Engine
    // =========================================================================
    async listTaskCategories(activeOnly = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/categories?active_only=${activeOnly}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list task categories.'));
        return body;
    },

    async createTask(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create task.'));
        return body;
    },

    async listTasks(filters = {}) {
        const queryParams = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tasks?${queryParams}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list tasks.'));
        return body;
    },

    async getTaskDetails(taskIdOrNumber) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${encodeURIComponent(taskIdOrNumber)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch task details.'));
        return body;
    },

    async transitionTaskStatus(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/transition`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to transition task status.'));
        return body;
    },

    async acceptTask(taskId) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/accept`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to accept task.'));
        return body;
    },

    async declineTask(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/decline`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to decline task.'));
        return body;
    },

    async startTaskWork(taskId) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/start`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to start task work.'));
        return body;
    },

    async updateTaskProgress(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/progress`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update task progress.'));
        return body;
    },

    async addTaskComment(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/comments`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to add task comment.'));
        return body;
    },

    async reassignTask(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/reassign`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to reassign task.'));
        return body;
    },

    async updateChecklistItem(itemId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/checklist-items/${itemId}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update checklist item.'));
        return body;
    },

    async uploadTaskEvidence(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/evidence`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to upload task evidence.'));
        return body;
    },

    async addTaskDependency(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/dependencies`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to add task dependency.'));
        return body;
    },

    async overrideTaskDependency(taskId, prereqId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/dependencies/${prereqId}/override`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to override task dependency.'));
        return body;
    },

    async verifyTaskCompletion(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/${taskId}/verify`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify task completion.'));
        return body;
    },

    async createRecurringTaskDefinition(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/recurring`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create recurring task definition.'));
        return body;
    },

    async triggerRecurringTasks() {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/recurring/trigger`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to trigger recurring tasks.'));
        return body;
    },

    async evaluateTaskEscalations() {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/escalations/evaluate`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to evaluate escalations.'));
        return body;
    },

    async getTaskDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch task dashboard metrics.'));
        return body;
    },

    async getTaskReport(reportType) {
        const res = await this.request(`${this.baseUrl}/api/v1/tasks/reports/${encodeURIComponent(reportType)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch task report.'));
        return body;
    },

    // =========================================================================
    // PHASE 39: EVENT-DRIVEN AUTOMATION & CROSS-MODULE INTEGRATION
    // =========================================================================

    async listEventRegistry(category = null, sourceModule = null, activeOnly = true) {
        const params = new URLSearchParams();
        if (category) params.append('category', category);
        if (sourceModule) params.append('source_module', sourceModule);
        params.append('active_only', activeOnly);
        const res = await this.request(`${this.baseUrl}/api/v1/events/registry?${params.toString()}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch event registry.'));
        return body;
    },

    async registerEvent(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/registry`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register event.'));
        return body;
    },

    async getEventDefinition(eventCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/registry/${encodeURIComponent(eventCode)}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch event definition.'));
        return body;
    },

    async publishEvent(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/publish`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to publish event.'));
        return body;
    },

    async listEventConsumers(activeOnly = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/consumers?active_only=${activeOnly}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch event consumers.'));
        return body;
    },

    async registerEventConsumer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/consumers`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register consumer.'));
        return body;
    },

    async listEventSubscriptions() {
        const res = await this.request(`${this.baseUrl}/api/v1/events/subscriptions`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch subscriptions.'));
        return body;
    },

    async subscribeEventConsumer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/subscriptions`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create subscription.'));
        return body;
    },

    async listAutomationRules(triggerEvent = null, module = null, activeOnly = true) {
        const params = new URLSearchParams();
        if (triggerEvent) params.append('trigger_event', triggerEvent);
        if (module) params.append('module', module);
        params.append('active_only', activeOnly);
        const res = await this.request(`${this.baseUrl}/api/v1/events/rules?${params.toString()}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch automation rules.'));
        return body;
    },

    async createAutomationRule(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/rules`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create automation rule.'));
        return body;
    },

    async getAutomationRule(ruleId) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/rules/${ruleId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch rule detail.'));
        return body;
    },

    async dryRunAutomationRule(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/rules/dry-run`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to dry-run automation rule.'));
        return body;
    },

    async listDeadLetterEvents() {
        const res = await this.request(`${this.baseUrl}/api/v1/events/dead-letters`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch dead letters.'));
        return body;
    },

    async replayEvent(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/replay`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to replay event.'));
        return body;
    },

    async listIntegrations() {
        const res = await this.request(`${this.baseUrl}/api/v1/events/integrations`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch integration registry.'));
        return body;
    },

    async registerIntegration(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/events/integrations`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register integration.'));
        return body;
    },

    async getEventMonitoringDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/events/monitoring/dashboard`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch event monitoring metrics.'));
        return body;
    },

    // =========================================================================
    // PHASE 43: ANALYTICS, KPI & EXECUTIVE INTELLIGENCE PLATFORM
    // =========================================================================

    async getAnalyticsKPIs(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/analytics/kpis${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch analytics KPIs.'));
        return body;
    },

    async getAnalyticsKPI(kpiCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/kpis/${encodeURIComponent(kpiCode)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch KPI: ${kpiCode}`));
        return body;
    },

    async createAnalyticsKPI(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/kpis`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create analytics KPI.'));
        return body;
    },

    async updateAnalyticsKPI(kpiCode, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/kpis/${encodeURIComponent(kpiCode)}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to update KPI: ${kpiCode}`));
        return body;
    },

    async getKPISnapshots(kpiCode, days = 30) {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/kpis/${encodeURIComponent(kpiCode)}/snapshots?days=${days}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch snapshots for KPI: ${kpiCode}`));
        return body;
    },

    async getExecutiveAnalyticsDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/dashboard/executive`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch executive analytics dashboard.'));
        return body;
    },

    async getStudentAdmissionsAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/students`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch student & admissions analytics.'));
        return body;
    },

    async getAccommodationAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/accommodation`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch accommodation analytics.'));
        return body;
    },

    async getFinancialAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/finance`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch financial analytics.'));
        return body;
    },

    async getHRWorkforceAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/hr`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch HR & workforce analytics.'));
        return body;
    },

    async getOperationalAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/operations`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch operational analytics.'));
        return body;
    },

    async getWelfareSecurityAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/welfare-security`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch welfare & security analytics.'));
        return body;
    },

    async getTQMComplianceAnalytics() {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/tqm-compliance`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch TQM & compliance analytics.'));
        return body;
    },

    async getRoleDashboard(roleName) {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/dashboards/${encodeURIComponent(roleName)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch role dashboard: ${roleName}`));
        return body;
    },

    async drilldownKPI(kpiCode, limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/analytics/drilldown/${encodeURIComponent(kpiCode)}?limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to drill down on KPI: ${kpiCode}`));
        return body;
    },

    // =========================================================================
    // PHASE 44: REPORTING, REPORT BUILDER & SCHEDULED EXPORT ENGINE
    // =========================================================================

    async getReportingDataSources() {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/data-sources`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch reporting data sources.'));
        return body;
    },

    async getReportTemplates(category = null) {
        const url = category ? `${this.baseUrl}/api/v1/reporting/templates?category=${encodeURIComponent(category)}` : `${this.baseUrl}/api/v1/reporting/templates`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch report templates.'));
        return body;
    },

    async getReportTemplate(templateCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/templates/${encodeURIComponent(templateCode)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch template: ${templateCode}`));
        return body;
    },

    async createReportTemplate(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/templates`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create report template.'));
        return body;
    },

    async updateReportTemplate(templateCode, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/templates/${encodeURIComponent(templateCode)}`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to update template: ${templateCode}`));
        return body;
    },

    async executeReport(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/execute`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute report.'));
        return body;
    },

    async exportReportCSV(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/export/csv`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, 'Failed to export CSV report.'));
        }
        return await res.text();
    },

    async exportReportHTML(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/export/html`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const body = await res.json();
            throw new Error(this.formatErrorDetail(body.detail, 'Failed to export HTML report.'));
        }
        return await res.text();
    },

    async getSavedReportConfigs() {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/saved-configs`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch saved report configs.'));
        return body;
    },

    async getSavedReportConfig(configCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/saved-configs/${encodeURIComponent(configCode)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch config: ${configCode}`));
        return body;
    },

    async createSavedReportConfig(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/saved-configs`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to save report configuration.'));
        return body;
    },

    async deleteSavedReportConfig(configCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/saved-configs/${encodeURIComponent(configCode)}`, {
            method: 'DELETE',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to delete config: ${configCode}`));
        return body;
    },

    async getReportSchedules(activeOnly = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/schedules?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch report schedules.'));
        return body;
    },

    async getReportSchedule(scheduleCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/schedules/${encodeURIComponent(scheduleCode)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch schedule: ${scheduleCode}`));
        return body;
    },

    async createReportSchedule(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/schedules`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create report schedule.'));
        return body;
    },

    async runReportScheduleNow(scheduleCode) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/schedules/${encodeURIComponent(scheduleCode)}/run`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to trigger schedule: ${scheduleCode}`));
        return body;
    },

    async getReportExecutionHistory(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/reporting/history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch report execution history.'));
        return body;
    },

    // =========================================================================
    // PHASE 45: CENTRALIZED AUDIT TRAIL, ACTIVITY HISTORY & DATA GOVERNANCE
    // =========================================================================

    async queryAuditEvents(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/audit/events?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to query audit events.'));
        return body;
    },

    async recordAuditEvent(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/audit/events`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record audit event.'));
        return body;
    },

    async getAuditEventDetail(eventId) {
        const res = await this.request(`${this.baseUrl}/api/v1/audit/events/${eventId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to fetch audit event: ${eventId}`));
        return body;
    },

    async getRecordTimeline(entityType, entityId) {
        const res = await this.request(`${this.baseUrl}/api/v1/audit/timeline/${encodeURIComponent(entityType)}/${encodeURIComponent(entityId)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch record timeline.'));
        return body;
    },

    async getUserActivity(userId, days = 30, limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/audit/user-activity/${userId}?days=${days}&limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch user activity.'));
        return body;
    },

    async verifyAuditTrailIntegrity() {
        const res = await this.request(`${this.baseUrl}/api/v1/audit/verify`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify audit trail integrity.'));
        return body;
    },

    async exportAuditTrail(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/audit/export`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to export audit trail.'));
        return body;
    },

    async listDataClassifications(entityType = '') {
        const q = entityType ? `?entity_type=${encodeURIComponent(entityType)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/governance/classifications${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list data classifications.'));
        return body;
    },

    async setDataClassification(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/classifications`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to set data classification.'));
        return body;
    },

    async listDataQualityRules(module = '') {
        const q = module ? `?module=${encodeURIComponent(module)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/governance/quality/rules${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list data quality rules.'));
        return body;
    },

    async runDataQualityScan() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/quality/scan`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to run data quality scan.'));
        return body;
    },

    async listDataQualityIssues(status = '') {
        const q = status ? `?status=${encodeURIComponent(status)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/governance/quality/issues${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list data quality issues.'));
        return body;
    },

    async resolveDataQualityIssue(issueId, resolutionStatus, notes = '') {
        const q = new URLSearchParams({ resolution_status: resolutionStatus, notes }).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/governance/quality/issues/${issueId}?${q}`, {
            method: 'PUT',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve data quality issue.'));
        return body;
    },

    async listDataRetentionPolicies() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/retention/policies`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list retention policies.'));
        return body;
    },

    async setRetentionLegalHold(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/retention/legal-hold`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to set legal hold.'));
        return body;
    },

    async getGovernanceDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/dashboard`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch governance dashboard.'));
        return body;
    },

    // =========================================================================
    // PHASE 46: AUTHENTICATION, MFA, SESSION & IDENTITY SECURITY
    // =========================================================================

    async enrollMFA() {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/mfa/enroll`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to initiate MFA enrollment.'));
        return body;
    },

    async confirmMFA(code) {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/mfa/confirm`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ code })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to confirm MFA.'));
        return body;
    },

    async verifyMFAChallenge(code, userId = null) {
        const q = userId ? `?user_id=${userId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/auth/mfa/verify${q}`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ code })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify MFA code.'));
        return body;
    },

    async disableMFA(currentPassword) {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/mfa/disable`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ current_password: currentPassword })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to disable MFA.'));
        return body;
    },

    async getMFAStatus() {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/mfa/status`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch MFA status.'));
        return body;
    },

    async regenerateRecoveryCodes() {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/mfa/recovery-codes/regenerate`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to regenerate recovery codes.'));
        return body;
    },

    async listUserSessions() {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/sessions`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list user sessions.'));
        return body;
    },

    async revokeSession(sessionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/sessions/${encodeURIComponent(sessionId)}`, {
            method: 'DELETE',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, `Failed to revoke session: ${sessionId}`));
        return body;
    },

    async revokeAllOtherSessions(reason = 'Logged out all other devices') {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/sessions/revoke-all`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to revoke other sessions.'));
        return body;
    },

    async getAuthSecurityPolicy() {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/security/policy`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch auth security policy.'));
        return body;
    },

    async updateAuthSecurityPolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/security/policy`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update auth security policy.'));
        return body;
    },

    async getIdentitySecurityDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/auth/security/dashboard`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch identity security dashboard.'));
        return body;
    },

    // ==================== PHASE 47: APPLICATION SECURITY & VULNERABILITY PROTECTION ====================
    async getSecurityPosture() {
        const res = await this.request(`${this.baseUrl}/api/v1/security/posture`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch application security posture.'));
        return body;
    },

    async validateSecurityInput(inputText, fieldName = 'generic_field') {
        const res = await this.request(`${this.baseUrl}/api/v1/security/validate-input`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ input_text: inputText, field_name: fieldName })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to validate security input.'));
        return body;
    },

    async scanFilePreflight(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/scan-file`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute preflight file scan.'));
        return body;
    },

    async listSecurityScans(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/scans?limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch security scans.'));
        return body;
    },

    // =========================================================================
    // Module 4.33: Data Privacy, Consent, Retention & Personal Data Management
    // =========================================================================

    async getPrivacyDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/dashboard`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch privacy governance dashboard.'));
        return body;
    },

    async listPersonalDataInventory() {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/inventory`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch personal data inventory.'));
        return body;
    },

    async getMyPrivacyConsents() {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/consents/me`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch user consents.'));
        return body;
    },

    async recordPrivacyConsent(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/consents`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to record processing consent.'));
        return body;
    },

    async withdrawPrivacyConsent(consentCode, reason) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/consents/${consentCode}/withdraw`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ withdrawal_reason: reason })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to withdraw consent.'));
        return body;
    },

    async getActivePrivacyNotice() {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/notices/active`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch active privacy notice.'));
        return body;
    },

    async acknowledgePrivacyNotice(noticeId) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/notices/${noticeId}/acknowledge`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to acknowledge privacy notice.'));
        return body;
    },

    async submitPrivacyRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/requests`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit privacy request.'));
        return body;
    },

    async getMyPrivacyRequests() {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/requests/me`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch user privacy requests.'));
        return body;
    },

    async reviewPrivacyRequest(requestCode, decisionData) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/requests/${requestCode}/review`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(decisionData)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to review privacy request.'));
        return body;
    },

    async submitDataCorrection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/corrections`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit data correction.'));
        return body;
    },

    async exportMyPersonalData(maskSensitive = false) {
        const res = await this.request(`${this.baseUrl}/api/v1/privacy/export-data/me?mask_sensitive=${maskSensitive}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to generate personal data export.'));
        return body;
    },

    // =========================================================================
    // MODULE 4.34: AUTOMATED BACKUP, DATABASE RECOVERY & DISASTER RECOVERY
    // =========================================================================

    async getDisasterRecoveryDashboard(targetRpo = 1440, targetRto = 30) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/dashboard?target_rpo_minutes=${targetRpo}&target_rto_minutes=${targetRto}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch disaster recovery dashboard.'));
        return body;
    },

    async triggerBackup(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/trigger`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to trigger backup.'));
        return body;
    },

    async listBackupRecords(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/records?limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list backup records.'));
        return body;
    },

    async getBackupDetails(backupId) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/records/${backupId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to get backup details.'));
        return body;
    },

    async verifyBackupIntegrity(backupId, checkType = 'FULL_INTEGRITY') {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/records/${backupId}/verify`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ check_type: checkType })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to verify backup integrity.'));
        return body;
    },

    async executeRestoreDrill(backupId, restoreType = 'DRILL_SANDBOX', confirmLive = false) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/records/${backupId}/restore`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({
                restore_type: restoreType,
                confirm_live_overwrite: confirmLive
            })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute restore drill.'));
        return body;
    },

    async updateBackupProtection(backupId, isProtected, reason = null) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/records/${backupId}/protection`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify({
                is_protected: isProtected,
                protection_reason: reason
            })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to update backup protection.'));
        return body;
    },

    async pruneExpiredBackups() {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/prune`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to prune expired backups.'));
        return body;
    },

    async listBackupDestinations() {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/destinations`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list backup destinations.'));
        return body;
    },

    async listBackupRetentionPolicies() {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/retention-policies`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list retention policies.'));
        return body;
    },

    async listBackupAlerts(unresolvedOnly = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/alerts?unresolved_only=${unresolvedOnly}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list backup alerts.'));
        return body;
    },

    async resolveBackupAlert(alertId, resolutionNotes) {
        const res = await this.request(`${this.baseUrl}/api/v1/backup/alerts/${alertId}/resolve`, {
            method: 'PUT',
            headers: this.getHeaders(),
            body: JSON.stringify({ resolution_notes: resolutionNotes })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve backup alert.'));
        return body;
    },

    // =========================================================================
    // MODULE 4.35: DATABASE INTEGRITY, CONCURRENCY & OPTIMIZATION
    // =========================================================================

    async getDatabaseHealth() {
        const res = await this.request(`${this.baseUrl}/api/v1/database/health`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch database health.'));
        return body;
    },

    async getDatabaseDiagnostics() {
        const res = await this.request(`${this.baseUrl}/api/v1/database/diagnostics`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch database diagnostics.'));
        return body;
    },

    async runDatabaseIntegrityAudit(checkType = 'FULL_INTEGRITY') {
        const res = await this.request(`${this.baseUrl}/api/v1/database/integrity-audit`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ check_type: checkType })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute database integrity audit.'));
        return body;
    },

    async executeDatabaseCheckpoint(mode = 'PASSIVE') {
        const res = await this.request(`${this.baseUrl}/api/v1/database/checkpoint`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ mode: mode })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute WAL checkpoint.'));
        return body;
    },

    async executeControlledVacuum(confirm = false) {
        const res = await this.request(`${this.baseUrl}/api/v1/database/vacuum`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ confirm: confirm })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute controlled vacuum.'));
        return body;
    },

    async runDatabaseBenchmarks(iterations = 5) {
        const res = await this.request(`${this.baseUrl}/api/v1/database/benchmarks`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ iterations: iterations })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to run query benchmarks.'));
        return body;
    },

    async acquireConcurrencyLock(resourceKey, lockType = 'EXCLUSIVE', expirySeconds = 30) {
        const res = await this.request(`${this.baseUrl}/api/v1/database/concurrency/lock`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({
                lock_resource: resourceKey,
                lock_type: lockType,
                expiry_seconds: expirySeconds
            })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to acquire concurrency lock.'));
        return body;
    },

    async releaseConcurrencyLock(resourceKey) {
        const res = await this.request(`${this.baseUrl}/api/v1/database/concurrency/unlock`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ lock_resource: resourceKey })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to release concurrency lock.'));
        return body;
    },

    async checkIdempotency(key, path, method = 'POST') {
        const res = await this.request(`${this.baseUrl}/api/v1/database/idempotency/check`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({
                idempotency_key: key,
                request_path: path,
                request_method: method
            })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to check idempotency token.'));
        return body;
    },

    // =========================================================================
    // Module 4.36: API Management, Versioning & External Integration (Phase 51)
    // =========================================================================

    async getAPIVersions() {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/versions`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch API version catalog.'));
        return body;
    },

    async getAPIDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/dashboard`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch API management dashboard.'));
        return body;
    },

    async createAPIKey(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/keys`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to generate API key.'));
        return body;
    },

    async listAPIKeys(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/api-management/keys${qs ? '?' + qs : ''}`;
        const res = await this.request(url, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list API keys.'));
        return body;
    },

    async revokeAPIKey(keyId, reason) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/keys/${keyId}/revoke`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to revoke API key.'));
        return body;
    },

    async rotateAPIKey(keyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/keys/${keyId}/rotate`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to rotate API key.'));
        return body;
    },

    async listExternalIntegrations(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/api-management/integrations${qs ? '?' + qs : ''}`;
        const res = await this.request(url, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list external integrations.'));
        return body;
    },

    async getIntegration(code) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/integrations/${code}`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch integration details.'));
        return body;
    },

    async syncIntegration(code, operation, payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/integrations/${code}/sync`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ operation, payload })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute integration operation.'));
        return body;
    },

    async listWebhookEndpoints() {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/webhooks/endpoints`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list webhook endpoints.'));
        return body;
    },

    async registerWebhookEndpoint(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/webhooks/endpoints`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register webhook endpoint.'));
        return body;
    },

    async testDispatchWebhook(eventType, payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/api-management/webhooks/test-dispatch`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ event_type: eventType, custom_payload: payload })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to test dispatch webhook.'));
        return body;
    },

    // Module 4.37 Background Jobs & Scheduling Engine
    async submitJob(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/submit`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to submit background job.'));
        return body;
    },

    async listJobs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/list?${q}`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list background jobs.'));
        return body;
    },

    async getJob(jobId) {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/${jobId}`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to get job details.'));
        return body;
    },

    async executeJob(jobId) {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/${jobId}/execute`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute job.'));
        return body;
    },

    async cancelJob(jobId, reason = '') {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/${jobId}/cancel?reason=${encodeURIComponent(reason)}`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to cancel job.'));
        return body;
    },

    async listJobSchedules() {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/schedules`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list job schedules.'));
        return body;
    },

    async createJobSchedule(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/schedules`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to create job schedule.'));
        return body;
    },

    async evaluateJobSchedules() {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/schedules/evaluate`, {
            method: 'POST',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to evaluate job schedules.'));
        return body;
    },

    async listDeadLetterJobs(status = null) {
        const url = status ? `${this.baseUrl}/api/v1/jobs/dead-letters?resolution_status=${status}` : `${this.baseUrl}/api/v1/jobs/dead-letters`;
        const res = await this.request(url, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list dead letter jobs.'));
        return body;
    },

    async resolveDeadLetterJob(dlqId, action, notes = '', confirmation = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/dead-letters/${dlqId}/resolve`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ resolution_action: action, notes: notes, confirmation: confirmation })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve dead letter job.'));
        return body;
    },

    async getJobDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/jobs/dashboard`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to get job dashboard summary.'));
        return body;
    },

    // Module 4.38 PWA Offline Operations & Synchronization
    async syncOfflineBatch(batchPayload) {
        const res = await this.request(`${this.baseUrl}/api/v1/pwa/sync`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(batchPayload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to process offline sync batch.'));
        return body;
    },

    async listOfflineConflicts() {
        const res = await this.request(`${this.baseUrl}/api/v1/pwa/conflicts`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to list offline sync conflicts.'));
        return body;
    },

    async resolveOfflineConflict(conflictId, action, notes = '', mergedPayload = null, confirmation = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/pwa/conflicts/${conflictId}/resolve`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({
                resolution_action: action,
                notes: notes,
                merged_payload: mergedPayload,
                confirmation: confirmation
            })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve offline sync conflict.'));
        return body;
    },

    async getOfflineReferences() {
        const res = await this.request(`${this.baseUrl}/api/v1/pwa/references`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to download offline references.'));
        return body;
    },

    async getPWAStatus() {
        const res = await this.request(`${this.baseUrl}/api/v1/pwa/status`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to get PWA status.'));
        return body;
    },

    // =========================================================================
    // Module 4.39: Observability, Monitoring & System Health APIs
    // =========================================================================

    async getSystemHealth() {
        const res = await this.request(`${this.baseUrl}/api/v1/observability/health`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch system health.'));
        return body;
    },

    async getObservabilityDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/observability/dashboard`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch observability dashboard.'));
        return body;
    },

    async getAPIMetrics(windowMinutes = 60) {
        const res = await this.request(`${this.baseUrl}/api/v1/observability/metrics/api?window_minutes=${windowMinutes}`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch API metrics.'));
        return body;
    },

    async getActiveAlerts() {
        const res = await this.request(`${this.baseUrl}/api/v1/observability/alerts/active`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch active alerts.'));
        return body;
    },

    async resolveAlert(alertId, notes, confirmation = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/observability/alerts/${alertId}/resolve`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ notes, confirmation })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to resolve alert.'));
        return body;
    },

    async searchStructuredLogs(params = {}) {
        const query = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/observability/logs?${query}`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to query logs.'));
        return body;
    },

    // =========================================================================
    // Module 4.40: CI/CD, Deployment, Release & Rollback APIs
    // =========================================================================

    async getReleases() {
        const res = await this.request(`${this.baseUrl}/api/v1/deployments/releases`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch releases.'));
        return body;
    },

    async createRelease(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/deployments/releases`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to register release.'));
        return body;
    },

    async getDeploymentDashboard() {
        const res = await this.request(`${this.baseUrl}/api/v1/deployments/dashboard`, {
            method: 'GET',
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to fetch deployment dashboard.'));
        return body;
    },

    async runDeploymentPreflight(environment = 'staging', releaseId = null) {
        const res = await this.request(`${this.baseUrl}/api/v1/deployments/preflight`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ environment, release_id: releaseId })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to run preflight checks.'));
        return body;
    },

    async triggerDeployment(releaseId, environment = 'staging') {
        const res = await this.request(`${this.baseUrl}/api/v1/deployments/deploy`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ release_id: releaseId, environment })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to trigger deployment.'));
        return body;
    },

    async triggerRollback(deploymentId, reason, confirmation = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/deployments/rollback`, {
            method: 'POST',
            headers: this.getHeaders(),
            body: JSON.stringify({ deployment_id: deploymentId, reason, confirmation })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(this.formatErrorDetail(body.detail, 'Failed to execute rollback.'));
        return body;
    }

};

window.API = API;
