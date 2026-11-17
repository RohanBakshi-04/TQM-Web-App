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
            throw new Error(data.detail || "Authentication failed.");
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
            throw new Error(data.detail || "Unauthorized role switch request.");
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
            throw new Error(err.detail || `HTTP ${response.status}`);
        }
        return await response.json();
    },

    /**
     * Fetch live or cached dashboard aggregation metrics with Q05 sub-10ms acceleration.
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
            throw new Error(err.detail || "Failed to load user directory.");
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
            throw new Error(data.detail || `Access Denied: HTTP ${response.status}`);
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
            throw new Error(data.detail || "Failed to load authorized hostels.");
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
            throw new Error(data.detail || "Failed to change password.");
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
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load hostels.");
        return await response.json();
    },

    async getAllocations(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/allocations${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load allocations.");
        return await response.json();
    },

    async getAllocation(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to fetch allocation.");
        return await response.json();
    },

    async createAllocation(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Allocation failed.");
        return res;
    },

    async getAvailableBeds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/available-beds${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to fetch available beds.");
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
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to fetch allocation suggestions.");
        return await response.json();
    },

    async checkinAllocation(allocationId, checkinDate = null) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/checkin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ checkin_date: checkinDate })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Check-in failed.");
        return res;
    },

    async checkoutAllocation(allocationId, checkoutDate = null, reason = "Academic Term Completion") {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/checkout`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ checkout_date: checkoutDate, reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Check-out failed.");
        return res;
    },

    async getUnallocatedStudents(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/unallocated-students${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load unallocated students.");
        return await response.json();
    },

    async recordHandover(allocationId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/handover`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Recording handover failed.");
        return res;
    },

    async getAllocationHandovers(allocationId) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/handovers`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load handovers.");
        return await response.json();
    },

    // ==================== ADMISSIONS & STUDENT DOSSIER APIS (M2.1) ====================

    async getAdmissions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admissions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load admission applications.");
        return await response.json();
    },

    async getAdmission(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to fetch admission application.");
        return await response.json();
    },

    async createAdmission(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to submit admission application.");
        return res;
    },

    async verifyAdmission(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to verify application.");
        return res;
    },

    async decideAdmission(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record admission decision.");
        return res;
    },

    async generateOffer(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/offer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to generate offer letter.");
        return res;
    },

    async acceptOffer(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/accept-offer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to accept admission offer.");
        return res;
    },

    async registerStudent(id, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${id}/register`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to register student resident.");
        return res;
    },

    async getAdmissionStats() {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/stats/summary`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load admission statistics.");
        return await response.json();
    },

    async getAdmissionCycles(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/cycles${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load admission cycles.");
        return await response.json();
    },

    async createAdmissionCycle(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/cycles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create admission cycle.");
        return res;
    },

    async checkAdmissionDuplicates(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/duplicates/check${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to check duplicates.");
        return await response.json();
    },

    async getAdmissionDocuments(appId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${appId}/documents`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load documents.");
        return await response.json();
    },

    async evaluateAdmissionEligibility(appId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${appId}/evaluate-eligibility`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to evaluate eligibility.");
        return res;
    },

    async getMeritRankings(cycleId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/merit-list${cycleId ? '?cycle_id=' + cycleId : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load merit list.");
        return await response.json();
    },

    async getAdmissionWaitlist(cycleId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/waitlist${cycleId ? '?cycle_id=' + cycleId : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load waitlist.");
        return await response.json();
    },

    async checkAdmissionCapacity(institutionId = 1, campusId = null) {
        let url = `${this.baseUrl}/api/v1/admissions/capacity/check?institution_id=${institutionId}`;
        if (campusId) url += `&campus_id=${campusId}`;
        const response = await this.request(url, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to verify capacity.");
        return await response.json();
    },

    async enrollApplicant(appId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/admissions/${appId}/enroll`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to enroll student.");
        return res;
    },

    async getStudents(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/students${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load student master records.");
        return await response.json();
    },

    async getStudentDossier(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load student dossier.");
        return await response.json();
    },

    async issueStudentLetter(studentId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/letters`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to issue student letter.");
        return res;
    },

    async getStudentLetters(studentId, letterType = null) {
        const qs = letterType ? `?letter_type=${encodeURIComponent(letterType)}` : '';
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/letters${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load student letters.");
        return await response.json();
    },

    async requestTransfer(allocationId, toBedId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/allocations/${allocationId}/transfer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ to_bed_id: toBedId, reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Transfer request failed.");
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
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load transfer requests.");
        return await response.json();
    },

    async reviewTransfer(transferId, action, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ action, remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Review action failed.");
        return res;
    },

    async getStudentAllocationHistory(studentId) {
        const response = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/allocation-history`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load student history.");
        return await response.json();
    },

    async getRoomOccupants(roomId) {
        const response = await this.request(`${this.baseUrl}/api/v1/rooms/${roomId}/occupants`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load room occupants.");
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
            throw new Error(err.detail || "Search request failed.");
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
            throw new Error(err.detail || "Index rebuild failed.");
        }
        return await response.json();
    },

    // ==================== COMPLAINTS ====================

    async submitComplaint(data) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to submit complaint.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to add comment.");
        return res;
    },

    async reopenComplaint(complaintId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/reopen`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reopen complaint.");
        return res;
    },

    async submitComplaintFeedback(complaintId, rating, comment = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/feedback`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ rating, comment })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to submit feedback.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to assign complaint.");
        return res;
    },

    async escalateComplaint(complaintId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/escalate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to escalate complaint.");
        return res;
    },

    async rejectComplaint(complaintId, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reject complaint.");
        return res;
    },

    async closeComplaint(complaintId, notes = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/complaints/${complaintId}/close`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ notes })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to close complaint.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to create maintenance task.");
        return res;
    },

    async acceptMaintenanceTask(taskId) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/accept`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to accept task.");
        return res;
    },

    async startMaintenanceTask(taskId) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/start`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to start task.");
        return res;
    },

    async updateMaintenanceTaskProgress(taskId, notes) {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/progress`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ notes })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update progress.");
        return res;
    },

    async holdMaintenanceTask(taskId, holdReason, notes = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/maintenance/tasks/${taskId}/hold`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ hold_reason: holdReason, notes })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to place task on hold.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to complete task.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to verify task.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to mark attendance.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to submit batch attendance.");
        return res;
    },

    async correctAttendance(attendanceId, data) {
        const response = await this.request(`${this.baseUrl}/api/v1/attendance/${attendanceId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to correct attendance.");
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
            throw new Error(err.detail || "Failed to load resident students for marking.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to submit leave application.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to update leave application.");
        return res;
    },

    async approveLeaveApplication(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/leave/${id}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to approve leave request.");
        return res;
    },

    async rejectLeaveApplication(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/leave/${id}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reject leave request.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to verify gate exit.");
        return res;
    },

    async verifyOutpassReturn(ref, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/outpasses/${ref}/verify-return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to verify gate return.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to register visitor.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to approve visitor.");
        return res;
    },

    async rejectVisitor(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/reject`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reject visitor.");
        return res;
    },

    async checkInVisitor(id, remarks = "", expectedExitTime = null) {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/check-in`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks, expected_exit_time: expectedExitTime })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to check in visitor.");
        return res;
    },

    async checkOutVisitor(id, remarks = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/visitors/${id}/check-out`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ remarks })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to check out visitor.");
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

    // ==================== FINANCIAL & FEE MANAGEMENT APIS ====================

    async getFeeStructures(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load fee structures.");
        return await response.json();
    },

    async createFeeStructure(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create fee structure.");
        return res;
    },

    async getFeeStructure(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load fee structure.");
        return await response.json();
    },

    async updateFeeStructure(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update fee structure.");
        return res;
    },

    async deleteFeeStructure(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/structures/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to delete fee structure.");
        return res;
    },

    async getInvoices(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load invoices.");
        return await response.json();
    },

    async createInvoice(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create invoice.");
        return res;
    },

    async createBulkInvoices(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/bulk`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to generate bulk invoices.");
        return res;
    },

    async getInvoice(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load invoice details.");
        return await response.json();
    },

    async applyInvoiceDiscount(id, discountAmount, discountReason) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}/discount`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ discount_amount: discountAmount, discount_reason: discountReason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to apply discount.");
        return res;
    },

    async cancelInvoice(id, cancellationReason) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}/cancel`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ cancellation_reason: cancellationReason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to cancel invoice.");
        return res;
    },

    async getStudentInvoices(studentId, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/student/${studentId}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load student invoices.");
        return await response.json();
    },

    async getInvoiceReceipt(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/invoices/${id}/receipt`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load invoice receipt.");
        return await response.json();
    },

    async getPayments(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load payments.");
        return await response.json();
    },

    async recordPayment(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record payment.");
        return res;
    },

    async getPayment(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load payment details.");
        return await response.json();
    },

    async reversePayment(id, reason) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/payments/${id}/reverse`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ reversal_reason: reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reverse payment.");
        return res;
    },

    async getRefunds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/refunds${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load refunds.");
        return await response.json();
    },

    async requestRefund(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/fees/refunds`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create refund request.");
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
        if (!response.ok) throw new Error(res.detail || `Failed to ${action} refund.`);
        return res;
    },

    async getFinancialDashboard(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/fees/dashboard${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load financial dashboard.");
        return await response.json();
    },

    async getFinancialReports(reportType, params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/fees/reports/${reportType}${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to generate financial report.");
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
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load mess menus.");
        return await response.json();
    },

    async createMessMenu(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create mess menu.");
        return res;
    },

    async updateMessMenu(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update mess menu.");
        return res;
    },

    async deleteMessMenu(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/menus/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to delete mess menu.");
        return res;
    },

    async getMessSubscriptions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/subscriptions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load mess subscriptions.");
        return await response.json();
    },

    async createMessSubscription(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/subscriptions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create mess subscription.");
        return res;
    },

    async updateMessSubscriptionStatus(id, action, reason = "") {
        const qs = new URLSearchParams({ reason }).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/subscriptions/${id}/${action}?${qs}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || `Failed to ${action} subscription.`);
        return res;
    },

    async getMealAttendance(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load meal attendance.");
        return await response.json();
    },

    async recordMealAttendance(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record meal attendance.");
        return res;
    },

    async verifyMealAttendanceQR(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance/qr-verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "QR verification failed.");
        return res;
    },

    async correctMealAttendance(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/attendance/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to correct attendance.");
        return res;
    },

    async getMessDashboard(hostelId = null) {
        const qs = hostelId ? `?hostel_id=${hostelId}` : "";
        const response = await this.request(`${this.baseUrl}/api/v1/mess/dashboard${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load mess dashboard.");
        return await response.json();
    },

    // ==================== INVENTORY & STOCK API ====================
    async getInventoryCategories() {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/categories`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load categories.");
        return await response.json();
    },

    async createInventoryCategory(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create category.");
        return res;
    },

    async getSuppliers(activeOnly = false) {
        const qs = activeOnly ? "?active_only=true" : "";
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/suppliers${qs}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load suppliers.");
        return await response.json();
    },

    async createSupplier(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/suppliers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create supplier.");
        return res;
    },

    async updateSupplier(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/suppliers/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update supplier.");
        return res;
    },

    async getInventoryItems(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/items${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load items.");
        return await response.json();
    },

    async createInventoryItem(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/items`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create item.");
        return res;
    },

    async updateInventoryItem(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/items/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update item.");
        return res;
    },

    async recordStockInward(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/stock/inward`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record stock inward.");
        return res;
    },

    async recordStockOutward(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/stock/outward`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record stock outward.");
        return res;
    },

    async recordStockAdjustment(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/stock/adjustment`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record stock adjustment.");
        return res;
    },

    async getInventoryTransactions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/transactions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load transactions.");
        return await response.json();
    },

    async getInventoryDashboard() {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/dashboard`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load inventory dashboard.");
        return await response.json();
    },

    // ==================== M3.2: MESS REBATES API ====================
    async getMessRebates(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load mess rebates.");
        return await response.json();
    },

    async createMessRebate(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to submit mess rebate request.");
        return res;
    },

    async decideMessRebate(id, decision) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates/${id}/decision`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(decision)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to decide mess rebate.");
        return res;
    },

    async creditMessRebate(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/rebates/${id}/credit`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to credit mess rebate.");
        return res;
    },

    // ==================== M3.2: KITCHEN RECIPES & BOM API ====================
    async getKitchenRecipes(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load kitchen recipes.");
        return await response.json();
    },

    async createKitchenRecipe(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create kitchen recipe.");
        return res;
    },

    async getKitchenRecipe(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load recipe details.");
        return await response.json();
    },

    async updateKitchenRecipe(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update kitchen recipe.");
        return res;
    },

    async calculateKitchenBOM(id, targetHeadcount) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/recipes/${id}/calculate-bom`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ target_headcount: targetHeadcount })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to calculate BOM.");
        return res;
    },

    // ==================== M3.2: KITCHEN PRODUCTION LOGS API ====================
    async getKitchenProductionLogs(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/production-logs${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load kitchen production logs.");
        return await response.json();
    },

    async createKitchenProductionLog(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/production-logs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to record kitchen production log.");
        return res;
    },

    // ==================== M3.2: KITCHEN RATION REQUISITIONS API ====================
    async getKitchenRationRequisitions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load ration requisitions.");
        return await response.json();
    },

    async createKitchenRationRequisition(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to submit ration requisition.");
        return res;
    },

    async getKitchenRationRequisition(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load requisition details.");
        return await response.json();
    },

    async issueKitchenRationRequisition(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/ration-requisitions/${id}/issue`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to issue ration requisition.");
        return res;
    },

    // ==================== M3.2: KITCHEN HYGIENE AUDITS API ====================
    async getKitchenHygieneAudits(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/hygiene-audits${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load hygiene audits.");
        return await response.json();
    },

    async createKitchenHygieneAudit(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/mess/kitchen/hygiene-audits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to submit kitchen hygiene audit.");
        return res;
    },

    // ==================== M3.2: PURCHASE ORDERS API ====================
    async getPurchaseOrders(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load purchase orders.");
        return await response.json();
    },

    async createPurchaseOrder(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create purchase order.");
        return res;
    },

    async getPurchaseOrder(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load purchase order details.");
        return await response.json();
    },

    async decidePurchaseOrder(id, decision) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders/${id}/decision`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(decision)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to decide purchase order.");
        return res;
    },

    async receivePurchaseOrderGoods(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/inventory/purchase-orders/${id}/receive`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to receive goods against purchase order.");
        return res;
    },

    // ==================== NOTIFICATIONS API ====================
    async getNotifications(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/notifications${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load notifications.");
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
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to mark notification as read.");
        return await response.json();
    },

    async markAllNotificationsRead() {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/read-all`, {
            method: "POST",
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to mark all as read.");
        return await response.json();
    },

    async getNotificationPreferences() {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/preferences`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load notification preferences.");
        return await response.json();
    },

    async updateNotificationPreferences(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/notifications/preferences`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to update notification preferences.");
        return await response.json();
    },

    // ==================== ANNOUNCEMENTS API ====================
    async getAnnouncements(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/announcements${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load announcements.");
        return await response.json();
    },

    async createAnnouncement(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create announcement.");
        return res;
    },

    async getAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load announcement.");
        return await response.json();
    },

    async updateAnnouncement(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update announcement.");
        return res;
    },

    async publishAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/publish`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to publish announcement.");
        return res;
    },

    async archiveAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/archive`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to archive announcement.");
        return res;
    },

    async acknowledgeAnnouncement(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/acknowledge`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to acknowledge announcement.");
        return res;
    },

    async getAnnouncementViews(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/announcements/${id}/views`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load views.");
        return await response.json();
    },

    // ==================== SYSTEM ADMINISTRATION API ====================
    async getAdminSettings(category = null) {
        const url = `${this.baseUrl}/api/v1/admin/settings${category ? '?category=' + encodeURIComponent(category) : ''}`;
        const response = await this.request(url, { headers: this.getHeaders() });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load system settings.");
        return await response.json();
    },

    async updateAdminSettings(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/settings`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update system settings.");
        return res;
    },

    async getAdminSettingsHistory(limit = 50) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/settings/history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load settings history.");
        return await response.json();
    },

    async getAdminUsers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load users directory.");
        return await response.json();
    },

    async getAdminUserDetail(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load user details.");
        return await response.json();
    },

    async updateAdminUserStatus(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/status`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update user status.");
        return res;
    },

    async updateAdminUserRoles(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update user roles.");
        return res;
    },

    async assignAdminUserRole(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/assign`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to assign user role.");
        return res;
    },

    async revokeAdminUserRole(id, roleName, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/${encodeURIComponent(roleName)}/revoke`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to revoke user role.");
        return res;
    },

    async suspendAdminUserRole(id, roleName, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/${encodeURIComponent(roleName)}/suspend`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to suspend user role.");
        return res;
    },

    async reactivateAdminUserRole(id, roleName, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/roles/${encodeURIComponent(roleName)}/reactivate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reactivate user role.");
        return res;
    },

    async getAdminUserScopes(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/scopes`, {
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to fetch user scopes.");
        return res;
    },

    async assignAdminUserScope(id, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/scopes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to assign user scope.");
        return res;
    },

    async revokeAdminUserScope(id, scopeId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/scopes/${scopeId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to revoke user scope.");
        return res;
    },

    async getAdminSodRules() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/sod/rules`, {
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to fetch SoD rules.");
        return res;
    },

    async adminResetPassword(id, payload = {}) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/users/${id}/password-reset`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to reset password.");
        return res;
    },

    async getAdminRoles() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load roles.");
        return await response.json();
    },

    async createAdminRole(payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to create custom role.");
        return res;
    },

    async deleteAdminRole(roleId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles/${roleId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to delete role.");
        return res;
    },

    async getAdminPermissions() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/permissions`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load permissions.");
        return await response.json();
    },

    async getDepartments() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/departments`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load departments.");
        return await response.json();
    },

    async getDashboards() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/dashboards`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load dashboards.");
        return await response.json();
    },

    async getDashboardById(dashboardId) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/dashboards/${dashboardId}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || `Failed to load dashboard ${dashboardId}.`);
        return await response.json();
    },

    async getRoleHistory(limit = 100) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/role-history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load role history.");
        return await response.json();
    },

    async getPermissionHistory(limit = 100) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/permission-history?limit=${limit}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load permission history.");
        return await response.json();
    },

    async updateRolePermissions(roleId, payload) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/roles/${roleId}/permissions`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to update role permissions.");
        return res;
    },

    async getAdminAuditLogs(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const response = await this.request(`${this.baseUrl}/api/v1/admin/audit-logs${qs ? '?' + qs : ''}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load audit logs.");
        return await response.json();
    },

    async getAdminAuditLogDetail(id) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/audit-logs/${id}`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load audit log.");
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
        if (!response.ok) throw new Error(res.detail || "Failed to create database backup.");
        return res;
    },

    async listBackups() {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/backups`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to list backups.");
        return await response.json();
    },

    async restoreBackup(backupFilename) {
        const response = await this.request(`${this.baseUrl}/api/v1/admin/backups/restore?backup_filename=${encodeURIComponent(backupFilename)}`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to restore database backup.");
        return res;
    },

    async getPendingRegistrations() {
        const response = await this.request(`${this.baseUrl}/api/v1/registrations/pending`, {
            headers: this.getHeaders()
        });
        if (!response.ok) throw new Error((await response.json()).detail || "Failed to load pending registrations.");
        return await response.json();
    },

    async processRegistrationAction(id, action, reason = "") {
        const response = await this.request(`${this.baseUrl}/api/v1/registrations/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ action, reason })
        });
        const res = await response.json();
        if (!response.ok) throw new Error(res.detail || "Failed to process registration action.");
        return res;
    },

    // ==========================================
    // SA-02: Complete Infrastructure API Suite
    // ==========================================
    async getInstitution() {
        const res = await this.request(`${this.baseUrl}/api/v1/institutions`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load institution profile.");
        return await res.json();
    },

    async updateInstitution(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/institutions`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update institution profile.");
        return await res.json();
    },

    async updateInstitutionConfig(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/institutions/config`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update institution config.");
        return await res.json();
    },

    async getCampuses(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/campuses${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load campuses.");
        return await res.json();
    },

    async getCampus(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load campus details.");
        return await res.json();
    },

    async createCampus(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create campus.");
        return await res.json();
    },

    async updateCampus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update campus.");
        return await res.json();
    },

    async setCampusStatus(id, operatingStatus, isActive = 1) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ operating_status: operatingStatus, is_active: isActive })
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update campus status.");
        return await res.json();
    },

    async assignCampusAdmin(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}/admin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to assign campus admin.");
        return await res.json();
    },

    async deleteCampus(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/campuses/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete campus.");
        return await res.json();
    },

    async getHostelsExtended(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load hostels.");
        return await res.json();
    },

    async getHostelExtended(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load hostel details.");
        return await res.json();
    },

    async createHostelExtended(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create hostel.");
        return await res.json();
    },

    async updateHostelExtended(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update hostel.");
        return await res.json();
    },

    async assignHostelLeadership(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}/leadership`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update hostel leadership.");
        return await res.json();
    },

    async updateHostelCategory(id, category) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}/category`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ category })
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update hostel category.");
        return await res.json();
    },

    async deleteHostelExtended(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hostels/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete hostel.");
        return await res.json();
    },

    async getBuildingsExtended(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load buildings.");
        return await res.json();
    },

    async createBuildingExtended(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create building.");
        return await res.json();
    },

    async updateBuildingExtended(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update building.");
        return await res.json();
    },

    async deleteBuildingExtended(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/buildings/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete building.");
        return await res.json();
    },

    async getBlocks(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/blocks${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load blocks.");
        return await res.json();
    },

    async createBlock(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/blocks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create block.");
        return await res.json();
    },

    async updateBlock(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/blocks/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update block.");
        return await res.json();
    },

    async deleteBlock(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/blocks/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete block.");
        return await res.json();
    },

    async getFloors(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/floors${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load floors.");
        return await res.json();
    },

    async createFloor(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/floors`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create floor.");
        return await res.json();
    },

    async updateFloor(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/floors/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update floor.");
        return await res.json();
    },

    async deleteFloor(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/floors/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete floor.");
        return await res.json();
    },

    async getRooms(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/rooms${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load rooms.");
        return await res.json();
    },

    async getRoom(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load room details.");
        return await res.json();
    },

    async createRoom(data, autoCreateBeds = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms?auto_create_beds=${autoCreateBeds}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create room.");
        return await res.json();
    },

    async updateRoom(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update room.");
        return await res.json();
    },

    async updateRoomCapacity(id, capacity) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}/capacity`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ capacity })
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update room capacity.");
        return await res.json();
    },

    async updateRoomMaintenance(id, maintenanceStatus, status = null) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}/maintenance`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ maintenance_status: maintenanceStatus, status })
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update room maintenance.");
        return await res.json();
    },

    async deleteRoom(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/rooms/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete room.");
        return await res.json();
    },

    async getBeds(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/beds${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load beds.");
        return await res.json();
    },

    async getBed(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load bed details.");
        return await res.json();
    },

    async createBed(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to create bed.");
        return await res.json();
    },

    async updateBed(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update bed.");
        return await res.json();
    },

    async updateBedMaintenance(id, maintenanceStatus, status = null, notes = "") {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}/maintenance`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ maintenance_status: maintenanceStatus, status, notes })
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to update bed maintenance.");
        return await res.json();
    },

    async deleteBed(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/beds/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to delete bed.");
        return await res.json();
    },

    async getInfrastructureHierarchy(campusId = null, hostelId = null) {
        const params = {};
        if (campusId) params.campus_id = campusId;
        if (hostelId) params.hostel_id = hostelId;
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/hierarchy${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load infrastructure hierarchy.");
        return await res.json();
    },

    async getCapacityMetrics(campusId = null, hostelId = null) {
        const params = {};
        if (campusId) params.campus_id = campusId;
        if (hostelId) params.hostel_id = hostelId;
        const qs = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/capacity${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load capacity metrics.");
        return await res.json();
    },

    async bulkImportInfrastructure(entityType, records, dryRun = true) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/import`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ entity_type: entityType, records, dry_run: dryRun })
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || "Bulk import failed.");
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
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load departments registry.");
        return await res.json();
    },

    async getDepartmentHierarchyTree() {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/hierarchy/tree`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load department hierarchy.");
        return await res.json();
    },

    async getDepartmentById(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || `Failed to load department ${id}.`);
        return await res.json();
    },

    async createDepartment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create department.");
        return body;
    },

    async updateDepartment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update department.");
        return body;
    },

    async updateDepartmentStatus(id, status) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify({ status })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update department status.");
        return body;
    },

    async deleteDepartment(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${id}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to delete department.");
        return body;
    },

    async getDepartmentStaff(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/staff`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load department staff.");
        return await res.json();
    },

    async assignDepartmentStaff(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/staff`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to assign staff.");
        return body;
    },

    async transferDepartmentStaff(deptId, userId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/staff/${userId}/transfer`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to transfer staff.");
        return body;
    },

    async getDepartmentLeadership(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/leadership`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load leadership history.");
        return await res.json();
    },

    async appointDepartmentLeadership(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/leadership`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to appoint leader.");
        return body;
    },

    async getDepartmentResponsibilities(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/responsibilities`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load responsibilities.");
        return await res.json();
    },

    async createDepartmentResponsibility(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/responsibilities`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create responsibility.");
        return body;
    },

    async getDepartmentAnalyticsSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/analytics/summary`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load department analytics.");
        return await res.json();
    },

    // ==========================================
    // SA-04: Department Operations & Administration API
    // ==========================================
    async getDepartmentOperationsSummary(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/operations/summary`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load operations cockpit summary.");
        return await res.json();
    },

    async getDepartmentTasks(deptId, filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/tasks${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load department tasks.");
        return await res.json();
    },

    async createDepartmentTask(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/tasks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create task.");
        return body;
    },

    async updateDepartmentTask(taskId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/tasks/${taskId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update task.");
        return body;
    },

    async getDepartmentTaskComments(taskId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/tasks/${taskId}/comments`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load task comments.");
        return await res.json();
    },

    async addDepartmentTaskComment(taskId, commentText) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/tasks/${taskId}/comments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ comment_text: commentText })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to add task comment.");
        return body;
    },

    async getDepartmentApprovals(deptId, filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/approvals${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load department approvals.");
        return await res.json();
    },

    async createDepartmentApproval(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/approvals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit approval request.");
        return body;
    },

    async actionDepartmentApproval(approvalId, status, comments = "") {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/approvals/${approvalId}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ status, comments })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to action approval request.");
        return body;
    },

    async getDepartmentRequests(deptId, filters = {}) {
        const qs = new URLSearchParams(filters).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/requests${qs ? '?' + qs : ''}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load service desk requests.");
        return await res.json();
    },

    async createDepartmentRequest(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/requests`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit service desk request.");
        return body;
    },

    async updateDepartmentRequest(requestId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/requests/${requestId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update service desk request.");
        return body;
    },

    async getDepartmentAnnouncements(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/announcements`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load announcements.");
        return await res.json();
    },

    async createDepartmentAnnouncement(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/announcements`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create announcement.");
        return body;
    },

    async getDepartmentResources(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/resources`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load resources.");
        return await res.json();
    },

    async createDepartmentResource(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/resources`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to register resource.");
        return body;
    },

    async updateDepartmentResource(resourceId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/resources/${resourceId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update resource.");
        return body;
    },

    async getDepartmentSLAPolicies(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/sla`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load SLA policies.");
        return await res.json();
    },

    async upsertDepartmentSLAPolicy(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/sla`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to save SLA policy.");
        return body;
    },

    async getDepartmentMeetings(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/meetings`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load meetings.");
        return await res.json();
    },

    async createDepartmentMeeting(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/meetings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to schedule meeting.");
        return body;
    },

    async updateDepartmentMeeting(meetingId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/meetings/${meetingId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update meeting.");
        return body;
    },

    async getDepartmentDocuments(deptId) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/documents`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load documents.");
        return await res.json();
    },

    async createDepartmentDocument(deptId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/departments/${deptId}/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to upload document.");
        return body;
    },

    // =========================================================================
    // M1.2: INSTITUTIONAL GOVERNANCE & ADMINISTRATIVE MANAGEMENT
    // =========================================================================

    async getGovernanceSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/summary`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load governance summary.");
        return await res.json();
    },

    async getGovernanceHierarchy() {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/hierarchy`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load governance hierarchy tree.");
        return await res.json();
    },

    async updateInstitutionStatus(instId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/institutions/${instId}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update institution status.");
        return body;
    },

    async getGovernanceActivity(limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/institutions/1/activity?limit=${limit}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load activity log.");
        return await res.json();
    },

    async listGovernanceLeadership(entityType = "", entityId = "") {
        let url = `${this.baseUrl}/api/v1/governance/leadership`;
        const params = [];
        if (entityType) params.push(`entity_type=${entityType}`);
        if (entityId) params.push(`entity_id=${entityId}`);
        if (params.length) url += `?${params.join("&")}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load leadership roster.");
        return await res.json();
    },

    async appointLeadership(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/leadership`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to appoint leadership.");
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
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list staff.");
        return await res.json();
    },

    async assignGovernanceStaff(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/staff`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to assign staff.");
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
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list policies.");
        return await res.json();
    },

    async createGovernancePolicy(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create policy draft.");
        return body;
    },

    async submitGovernancePolicy(policyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies/${policyId}/submit`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit policy.");
        return body;
    },

    async approveGovernancePolicy(policyId, data = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies/${policyId}/approve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to approve policy.");
        return body;
    },

    async publishGovernancePolicy(policyId) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/policies/${policyId}/publish`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to publish policy.");
        return body;
    },

    async getEffectiveGovernanceConfigs(entityType, entityId) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/configs/effective/${entityType}/${entityId}`, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load effective configs.");
        return await res.json();
    },

    async setGovernanceConfig(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/governance/configs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to set config.");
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
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load calendar events.");
        return await res.json();
    },

    async listGovernanceInspections(status = "") {
        let url = `${this.baseUrl}/api/v1/governance/inspections`;
        if (status) url += `?status=${status}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load inspections.");
        return await res.json();
    },

    // ==================== M2.2: WARDEN OPERATIONS & COMMAND CENTER APIS ====================
    async getWardenDashboard(hostelId = null) {
        let url = `${this.baseUrl}/api/v1/wardens/dashboard`;
        if (hostelId) url += `?hostel_id=${hostelId}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to load warden dashboard.");
        return await res.json();
    },

    async createShiftHandover(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/shift-handovers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create shift handover.");
        return body;
    },

    async ackShiftHandover(handoverId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/shift-handovers/${handoverId}/ack`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to acknowledge shift handover.");
        return body;
    },

    async listShiftHandovers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/wardens/shift-handovers${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list shift handovers.");
        return await res.json();
    },

    async recordRoomInspection(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/room-inspections`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record room inspection.");
        return body;
    },

    async listRoomInspections(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/wardens/room-inspections${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list room inspections.");
        return await res.json();
    },

    async triggerParentAlerts(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/wardens/trigger-parent-alerts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to trigger parent alerts.");
        return body;
    },

    async triggerAttendanceParentAlerts(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/attendance/parent-alerts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to trigger attendance alerts.");
        return body;
    },

    async submitLeaveParentConsent(leaveId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/leaves/${leaveId}/parent-consent`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record parent consent.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to report incident.");
        return body;
    },

    async listDisciplinaryIncidents(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/discipline/incidents${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list disciplinary incidents.");
        return await res.json();
    },

    async getDisciplinaryIncident(incidentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/incidents/${incidentId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch incident details.");
        return await res.json();
    },

    async updateDisciplinaryIncident(incidentId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/incidents/${incidentId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update incident.");
        return body;
    },

    async issueDisciplinaryAction(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to issue disciplinary action.");
        return body;
    },

    async listDisciplinaryActions(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/discipline/actions${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list disciplinary actions.");
        return await res.json();
    },

    async getDisciplinaryAction(actionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions/${actionId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch disciplinary action.");
        return await res.json();
    },

    async submitDisciplinaryAppeal(actionId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions/${actionId}/appeal`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit appeal.");
        return body;
    },

    async decideDisciplinaryAppeal(actionId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/discipline/actions/${actionId}/appeal-decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to decide appeal.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to create welfare record.");
        return body;
    },

    async listWelfareRecords(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/welfare/records${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list welfare records.");
        return await res.json();
    },

    async getWelfareRecord(recordId) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/records/${recordId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch welfare record.");
        return await res.json();
    },

    async updateWelfareRecord(recordId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/records/${recordId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update welfare record.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to lodge anti-ragging complaint.");
        return body;
    },

    async listAntiRaggingComplaints(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/welfare/anti-ragging${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list anti-ragging complaints.");
        return await res.json();
    },

    async getAntiRaggingComplaint(complaintId) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/anti-ragging/${complaintId}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch anti-ragging complaint.");
        return await res.json();
    },

    async updateAntiRaggingInvestigation(complaintId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/welfare/anti-ragging/${complaintId}/investigate`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update investigation.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to generate bank challan.");
        return body;
    },

    async listBankChallans(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/fees/challans${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list bank challans.");
        return await res.json();
    },

    async getBankChallan(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/challans/${id}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch bank challan.");
        return await res.json();
    },

    async verifyBankChallan(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/challans/${id}/verify`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to verify bank challan.");
        return body;
    },

    async openCashierShift(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/open`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to open cashier shift.");
        return body;
    },

    async listCashierShifts(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/fees/cashier/shifts${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list cashier shifts.");
        return await res.json();
    },

    async getCashierShift(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/${id}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch cashier shift.");
        return await res.json();
    },

    async closeCashierShift(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/${id}/close`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to close cashier shift.");
        return body;
    },

    async reconcileCashierShift(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/cashier/shifts/${id}/reconcile`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to reconcile cashier shift.");
        return body;
    },

    async requestFeeWaiver(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/waivers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit fee waiver request.");
        return body;
    },

    async listFeeWaivers(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/fees/waivers${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to list fee waivers.");
        return await res.json();
    },

    async getFeeWaiver(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/waivers/${id}`, {
            headers: this.getHeaders()
        });
        if (!res.ok) throw new Error((await res.json()).detail || "Failed to fetch fee waiver.");
        return await res.json();
    },

    async decideFeeWaiver(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/waivers/${id}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record fee waiver decision.");
        return body;
    },

    async createGatewayOrder(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/gateway/order`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create gateway order.");
        return body;
    },

    async captureGatewayPayment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/fees/gateway/capture`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to capture gateway payment.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to fetch gate entry logs.");
        return body;
    },

    async createGateEntry(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/gate-entries`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to log gate entry.");
        return body;
    },

    async exitGateEntry(id, data = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/gate-entries/${id}/exit`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to log gate exit.");
        return body;
    },

    async getSecurityIncidents(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/incidents?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch security incidents.");
        return body;
    },

    async createSecurityIncident(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/incidents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to report security incident.");
        return body;
    },

    async actionSecurityIncident(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/incidents/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to action security incident.");
        return body;
    },

    async getNightPatrols(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/patrols?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch patrol logs.");
        return body;
    },

    async createNightPatrol(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/patrols`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to log night patrol.");
        return body;
    },

    async getBlacklist() {
        const res = await this.request(`${this.baseUrl}/api/v1/security/blacklist`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch blacklist.");
        return body;
    },

    async createBlacklist(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/blacklist`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to blacklist visitor.");
        return body;
    },

    async getEmergencySOS(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/sos?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch emergency SOS alarms.");
        return body;
    },

    async triggerEmergencySOS(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/sos`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to trigger emergency SOS.");
        return body;
    },

    async actionEmergencySOS(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/sos/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to action emergency SOS.");
        return body;
    },

    async getEmergencyBroadcasts(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/broadcasts?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch emergency broadcasts.");
        return body;
    },

    async createEmergencyBroadcast(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/security/emergency/broadcasts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create emergency broadcast.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to fetch student medical profile.");
        return body;
    },

    async upsertStudentMedicalProfile(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/profiles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to save medical profile.");
        return body;
    },

    async getClinicOPDVisits(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/opd-visits?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch clinic OPD visits.");
        return body;
    },

    async getClinicOPDVisit(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/opd-visits/${id}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch OPD visit details.");
        return body;
    },

    async createClinicOPDVisit(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/opd-visits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record OPD consultation.");
        return body;
    },

    async getSickLeaveCertificates(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/medical/certificates?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch medical certificates.");
        return body;
    },

    async createSickLeaveCertificate(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/medical/certificates`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to issue sick leave certificate.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to fetch PM schedules.");
        return body;
    },

    async createPMSchedule(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/pm-schedules`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create PM schedule.");
        return body;
    },

    async updatePMSchedule(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/pm-schedules/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update PM schedule.");
        return body;
    },

    async getRoomAssetAudits(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch room asset audits.");
        return body;
    },

    async recordRoomAssetAudit(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/room-asset-audits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record room asset audit.");
        return body;
    },

    async getSpareParts(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/spare-parts?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch spare parts.");
        return body;
    },

    async addSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/spare-parts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to add spare part.");
        return body;
    },

    async consumeSparePart(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/spare-parts/consume`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record part consumption.");
        return body;
    },

    async getHousekeepingLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/logs?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch housekeeping logs.");
        return body;
    },

    async createHousekeepingLog(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/logs`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create housekeeping log.");
        return body;
    },

    async inspectHousekeepingLog(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/logs/${id}/inspect`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to inspect housekeeping log.");
        return body;
    },

    async getRoomTurnarounds() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/room-turnaround`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch room turnarounds.");
        return body;
    },

    async updateRoomTurnaround(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/housekeeping/room-turnaround`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update room turnaround.");
        return body;
    },

    async getLaundryBatches(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/batches?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch laundry batches.");
        return body;
    },

    async createLaundryBatch(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/batches`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create laundry batch.");
        return body;
    },

    async updateLaundryBatchStatus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/batches/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update laundry batch status.");
        return body;
    },

    async getLinenInventory(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/linen-inventory?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch linen inventory.");
        return body;
    },

    async upsertLinenInventory(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/laundry/linen-inventory`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update linen inventory.");
        return body;
    },

    async getCampusVehicles() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/vehicles`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch campus vehicles.");
        return body;
    },

    async createCampusVehicle(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/vehicles`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to register vehicle.");
        return body;
    },

    async getTransportRoutes() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/routes`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch transport routes.");
        return body;
    },

    async createTransportRoute(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/routes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create transport route.");
        return body;
    },

    async getTransportRequisitions() {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/requisitions`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch transport requisitions.");
        return body;
    },

    async submitTransportRequisition(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/requisitions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit transport requisition.");
        return body;
    },

    async actionTransportRequisition(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/transport/requisitions/${id}/action`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to action transport requisition.");
        return body;
    },

    async getSportsEquipment(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/equipment?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch sports equipment.");
        return body;
    },

    async createSportsEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/equipment`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to add sports equipment.");
        return body;
    },

    async getSportsIssuances(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/issuances?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch sports issuances.");
        return body;
    },

    async issueSportsEquipment(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/issuances`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to issue sports equipment.");
        return body;
    },

    async returnSportsEquipment(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/issuances/${id}/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to return sports equipment.");
        return body;
    },

    async getSportsBookings(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/bookings?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch sports bookings.");
        return body;
    },

    async bookSportsFacility(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/facility/sports/bookings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to book sports facility.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to submit grievance.");
        return body;
    },

    async getGrievances(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch grievances.");
        return body;
    },

    async scheduleGrievanceHearing(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/hearings`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to schedule hearing.");
        return body;
    },

    async recordWitnessStatement(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/witnesses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record witness statement.");
        return body;
    },

    async submitGrievanceATR(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/atr`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit Action Taken Report.");
        return body;
    },

    async appealGrievanceVerdict(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/appeals`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit grievance appeal.");
        return body;
    },

    async reviewGrievanceAppeal(appealId, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/grievances/appeals/${appealId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to adjudicate grievance appeal.");
        return body;
    },

    async createNoDuesRequest(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create No-Dues clearance request.");
        return body;
    },

    async getNoDuesRequest(requestId) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues/${requestId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch No-Dues request.");
        return body;
    },

    async getNoDuesRequests(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list No-Dues requests.");
        return body;
    },

    async signOffNoDuesClearance(requestId, departmentName, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/no-dues/${requestId}/clearances/${encodeURIComponent(departmentName)}`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to sign off clearance.");
        return body;
    },

    async triggerSLAEscalation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/sla/escalations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to trigger SLA escalation.");
        return body;
    },

    async getSLAEscalations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/workflow/sla/escalations${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch SLA escalations.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to fetch MDM overview.");
        return body;
    },

    async getMdmAcademicYears(activeOnly = false) {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-years?active_only=${activeOnly}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch academic years.");
        return body;
    },

    async activateMdmAcademicYear(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-years/${id}/activate`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to activate academic year.");
        return body;
    },

    async getMdmAcademicSemesters(academicYearId = null) {
        const q = academicYearId ? `?academic_year_id=${academicYearId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-semesters${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch academic semesters.");
        return body;
    },

    async getMdmAcademicProgrammes(departmentId = null) {
        const q = departmentId ? `?department_id=${departmentId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/academic-programmes${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch academic programmes.");
        return body;
    },

    async getMdmDesignations(departmentId = null) {
        const q = departmentId ? `?department_id=${departmentId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/designations${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch designations.");
        return body;
    },

    async getMdmServiceCatalog(trade = null) {
        const q = trade ? `?trade=${encodeURIComponent(trade)}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/service-catalog${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch service catalog.");
        return body;
    },

    async getMdmHierarchyTree() {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/hierarchy/tree`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch hierarchy tree.");
        return body;
    },

    async detectMdmDuplicates(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/mdm/duplicates/detect`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to run duplicate detection.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to execute MDM search.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to fetch permissions catalog.");
        return body;
    },

    async getRbacMatrix() {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/matrix`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch 32-role permission matrix.");
        return body;
    },

    async compareRbacRoles(roleNames) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/roles/compare`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify({ role_names: roleNames })
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to compare roles.");
        return body;
    },

    async getUserRbacPermissions(userId) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/users/${userId}/permissions`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch user permissions.");
        return body;
    },

    async createRbacDelegation(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/delegations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create delegation.");
        return body;
    },

    async listRbacDelegations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/delegations${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list delegations.");
        return body;
    },

    async revokeRbacDelegation(delegationId) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/delegations/${delegationId}/revoke`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to revoke delegation.");
        return body;
    },

    async grantRbacTemporaryAccess(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/temporary-access`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to grant temporary access.");
        return body;
    },

    async listRbacTemporaryAccess(userId = null) {
        const q = userId ? `?user_id=${userId}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/temporary-access${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list temporary access grants.");
        return body;
    },

    async revokeRbacTemporaryAccess(grantId) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/temporary-access/${grantId}/revoke`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to revoke temporary access.");
        return body;
    },

    async requestBreakGlassAccess(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/pam/break-glass`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to execute break-glass request.");
        return body;
    },

    async listPrivilegedAccessLogs(isBreakGlass = null) {
        const q = isBreakGlass !== null ? `?is_break_glass=${isBreakGlass}` : '';
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/pam/logs${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list privileged access logs.");
        return body;
    },

    async listAuthorizationAuditLogs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/audit-logs${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list authorization audit logs.");
        return body;
    },

    async getRbacSodRules() {
        const res = await this.request(`${this.baseUrl}/api/v1/rbac/sod/rules`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch Separation of Duties rules.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to resolve tenant context.");
        return body;
    },

    async listTenancyInstitutions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list institutions.");
        return body;
    },

    async getTenancyInstitution(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || `Failed to fetch institution #${id}.`);
        return body;
    },

    async createTenancyInstitution(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to register institution.");
        return body;
    },

    async updateTenancyInstitution(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update institution.");
        return body;
    },

    async updateTenancyInstitutionStatus(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}/status`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update institution status.");
        return body;
    },

    async checkTenancyInstitutionReadiness(id) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/institutions/${id}/readiness`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to audit institution readiness.");
        return body;
    },

    async listTenancyCampuses(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/campuses${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list campuses.");
        return body;
    },

    async createTenancyCampus(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/campuses`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create campus.");
        return body;
    },

    async listTenancyHostels(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/hostels${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list hostels.");
        return body;
    },

    async createTenancyHostel(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/hostels`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create hostel.");
        return body;
    },

    async getTenancyHierarchy(instId = null) {
        const url = instId ? `${this.baseUrl}/api/v1/tenancy/hierarchy?institution_id=${instId}` : `${this.baseUrl}/api/v1/tenancy/hierarchy`;
        const res = await this.request(url, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load hierarchy tree.");
        return body;
    },

    async createTenancyTransfer(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to initiate transfer.");
        return body;
    },

    async listTenancyTransfers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/transfers${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list transfers.");
        return body;
    },

    async reviewTenancyTransfer(id, data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/transfers/${id}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review transfer.");
        return body;
    },

    async getTenancyComparativeAnalytics(entityType = "institution", ids = "") {
        const url = ids ? `${this.baseUrl}/api/v1/tenancy/analytics/comparative?entity_type=${entityType}&entity_ids=${ids}` : `${this.baseUrl}/api/v1/tenancy/analytics/comparative?entity_type=${entityType}`;
        const res = await this.request(url, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load comparative analytics.");
        return body;
    },

    async listTenancyDocuments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/documents${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list documents.");
        return body;
    },

    async createTenancyDocument(data) {
        const res = await this.request(`${this.baseUrl}/api/v1/tenancy/documents`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(data)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to upload document.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to load student 360 profile.");
        return body;
    },

    async changeStudentStatus(studentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/status`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update student status.");
        return body;
    },

    async getStudentStatusHistory(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/status-history`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load student status history.");
        return body;
    },

    async recordStudentProgression(studentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/progression`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record progression.");
        return body;
    },

    async getStudentProgressionHistory(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/progression`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load progression history.");
        return body;
    },

    async previewBulkPromotion(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/progression/bulk-preview`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to generate bulk promotion preview.");
        return body;
    },

    async executeBulkPromotion(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/progression/bulk-execute`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to execute bulk promotion.");
        return body;
    },

    async submitStudentTransfer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit transfer request.");
        return body;
    },

    async getStudentTransfers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/transfers${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load transfer requests.");
        return body;
    },

    async reviewStudentTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review transfer request.");
        return body;
    },

    async submitProgrammeChange(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/programme-changes`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit programme change request.");
        return body;
    },

    async getProgrammeChanges(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/programme-changes${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load programme change requests.");
        return body;
    },

    async reviewProgrammeChange(changeId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/programme-changes/${changeId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review programme change request.");
        return body;
    },

    async submitInterruption(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit academic interruption.");
        return body;
    },

    async getInterruptions(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load interruptions.");
        return body;
    },

    async reviewInterruption(interruptionId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions/${interruptionId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review interruption.");
        return body;
    },

    async requestRejoin(interruptionId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions/${interruptionId}/rejoin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit rejoining request.");
        return body;
    },

    async approveRejoin(interruptionId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/interruptions/${interruptionId}/approve-rejoin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to approve rejoining request.");
        return body;
    },

    async submitStudentExit(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit exit request.");
        return body;
    },

    async getStudentExits(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load student exits.");
        return body;
    },

    async updateExitClearance(exitId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits/${exitId}/clearance`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update clearance status.");
        return body;
    },

    async finalizeStudentExit(exitId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/exits/${exitId}/finalize`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to finalize student exit.");
        return body;
    },

    async getStudentLifecycleTimeline(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/students/${studentId}/timeline`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load lifecycle timeline.");
        return body;
    },

    async getLifecycleDashboardKPIs(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/students/lifecycle/kpis${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load lifecycle dashboard KPIs.");
        return body;
    },

    // --- Phase 08 (M3.1): Advanced Infrastructure & Facility Management ---

    async getInfrastructureCategories() {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/categories`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load infrastructure categories.");
        return body;
    },

    async createInfrastructureCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create infrastructure category.");
        return body;
    },

    async createFacilityBlock(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/blocks`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to block facility.");
        return body;
    },

    async resolveFacilityBlock(blockId, payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/blocks/${blockId}/resolve`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to resolve facility block.");
        return body;
    },

    async getFacilityBlocks(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/blocks${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load facility blocks.");
        return body;
    },

    async getFacilityOperationalStatusHistory(entityType, entityId, limit = 50) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/status-history?entity_type=${entityType}&entity_id=${entityId}&limit=${limit}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load operational status history.");
        return body;
    },

    async recordInfrastructureInspection(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/inspections`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record infrastructure inspection.");
        return body;
    },

    async getInfrastructureInspections(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/inspections${q ? '?' + q : ''}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load inspections.");
        return body;
    },

    async getInfrastructureInspection(inspectionId) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/inspections/${inspectionId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load inspection details.");
        return body;
    },

    async getRoomAmenities(roomId) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/rooms/${roomId}/amenities`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load room amenities.");
        return body;
    },

    async addRoomAmenity(roomId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/rooms/${roomId}/amenities`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to add room amenity.");
        return body;
    },

    async updateRoomAmenity(amenityId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/amenities/${amenityId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update room amenity.");
        return body;
    },

    async deleteRoomAmenity(amenityId) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/amenities/${amenityId}`, {
            method: "DELETE",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to delete room amenity.");
        return body;
    },

    async configureRoom(roomId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/rooms/${roomId}/configure`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to configure room.");
        return body;
    },

    async configureBed(bedId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/beds/${bedId}/configure`, {
            method: "PATCH",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to configure bed.");
        return body;
    },

    async getInfrastructureAnalyticsOverview() {
        const res = await this.request(`${this.baseUrl}/api/v1/infrastructure/analytics/overview`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load infrastructure analytics overview.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to generate infrastructure report.");
        return body;
    },

    // --- Phase 09: Accommodation & Reservation Management ---
    async getAccommodationReservations(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load reservations.");
        return body;
    },

    async createAccommodationReservation(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create reservation.");
        return body;
    },

    async reviewAccommodationReservation(reservationId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations/${reservationId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review reservation.");
        return body;
    },

    async cancelAccommodationReservation(reservationId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations/${reservationId}/cancel`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to cancel reservation.");
        return body;
    },

    async convertAccommodationReservation(reservationId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/reservations/${reservationId}/convert`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to convert reservation to allocation.");
        return body;
    },

    async validateAccommodationAvailability(bedId, startDate, endDate) {
        let url = `${this.baseUrl}/api/v1/accommodation/availability/validate?start_date=${encodeURIComponent(startDate)}`;
        if (bedId) url += `&bed_id=${bedId}`;
        if (endDate) url += `&end_date=${encodeURIComponent(endDate)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to validate availability.");
        return body;
    },

    async discoverAccommodationVacancies(hostelId = null, roomType = null) {
        let url = `${this.baseUrl}/api/v1/accommodation/vacancies?`;
        if (hostelId) url += `hostel_id=${hostelId}&`;
        if (roomType) url += `room_type=${encodeURIComponent(roomType)}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to discover vacancies.");
        return body;
    },

    async getAccommodationTransfers(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load accommodation transfers.");
        return body;
    },

    async createAccommodationTransfer(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to submit transfer request.");
        return body;
    },

    async reviewAccommodationTransfer(transferId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers/${transferId}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review transfer request.");
        return body;
    },

    async executeAccommodationTransfer(transferId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/transfers/${transferId}/execute`, {
            method: "POST",
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to execute transfer.");
        return body;
    },

    async getAccommodationOccupancyOverview() {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/occupancy/overview`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load occupancy overview.");
        return body;
    },

    async getAccommodationRoommates(roomId) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/occupancy/roommates/${roomId}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load roommate directory.");
        return body;
    },

    async getAccommodationWaitlist(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/waitlist?${q}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to load waitlist.");
        return body;
    },

    async addAccommodationWaitlist(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/waitlist`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to add waitlist entry.");
        return body;
    },

    async confirmAccommodationCheckin(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/accommodation/checkin`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to confirm check-in.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to generate accommodation report.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to fetch check-in records.");
        return body;
    },

    async scheduleCheckin(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to schedule check-in.");
        return body;
    },

    async getCheckinById(checkinId) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins/${encodeURIComponent(checkinId)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch check-in details.");
        return body;
    },

    async updateCheckinVerificationItem(checkinId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins/${encodeURIComponent(checkinId)}/verification-items`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update verification checklist.");
        return body;
    },

    async confirmCheckin(checkinId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkins/${encodeURIComponent(checkinId)}/confirm`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to confirm check-in.");
        return body;
    },

    async listCheckouts(params = {}) {
        const qs = new URLSearchParams(params).toString();
        const url = `${this.baseUrl}/api/v1/clearance/checkouts${qs ? '?' + qs : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch check-out records.");
        return body;
    },

    async initiateCheckout(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to initiate check-out.");
        return body;
    },

    async getCheckoutById(checkoutId) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch check-out details.");
        return body;
    },

    async reviewCheckoutAction(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/review`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to review check-out.");
        return body;
    },

    async updateClearanceItem(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/clearances`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update departmental clearance.");
        return body;
    },

    async recordExitInspection(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/exit-inspection`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record exit inspection.");
        return body;
    },

    async executeFinalCheckout(checkoutId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/checkouts/${encodeURIComponent(checkoutId)}/execute`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to execute final check-out.");
        return body;
    },

    async verifyCertificate(codeOrHash) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/certificates/${encodeURIComponent(codeOrHash)}/verify`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to verify certificate.");
        return body;
    },

    async getCertificate(idOrNumber) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/certificates/${encodeURIComponent(idOrNumber)}`, {
            headers: this.getHeaders()
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch certificate.");
        return body;
    },

    async createTemporaryDeparture(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/temporary-departures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record temporary departure.");
        return body;
    },

    async confirmTemporaryReturn(departureId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/clearance/temporary-departures/${encodeURIComponent(departureId)}/return`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to confirm temporary return.");
        return body;
    },

    async getCheckinDashboard(hostelId = null) {
        const url = `${this.baseUrl}/api/v1/clearance/dashboards/checkin${hostelId ? '?hostel_id=' + hostelId : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch check-in dashboard.");
        return body;
    },

    async getCheckoutDashboard(hostelId = null) {
        const url = `${this.baseUrl}/api/v1/clearance/dashboards/checkout${hostelId ? '?hostel_id=' + hostelId : ''}`;
        const res = await this.request(url, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to fetch check-out dashboard.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to generate clearance report.");
        return body;
    },

    // ==========================================
    // PHASE 11: ADVANCED FEE BILLING & INVOICING
    // ==========================================

    async listFeeCategories(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/categories${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list fee categories.");
        return body;
    },

    async createFeeCategory(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/categories`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create fee category.");
        return body;
    },

    async updateFeeCategory(catId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/categories/${catId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update fee category.");
        return body;
    },

    async listAdvancedFeeStructures(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list fee structures.");
        return body;
    },

    async createAdvancedFeeStructure(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create fee structure.");
        return body;
    },

    async getAdvancedFeeStructure(fsId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures/${fsId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to get fee structure details.");
        return body;
    },

    async updateAdvancedFeeStructure(fsId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/structures/${fsId}`, {
            method: "PUT",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update fee structure.");
        return body;
    },

    async assignStudentFee(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/assignments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to assign student fee.");
        return body;
    },

    async bulkAssignStudentFee(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/assignments/bulk`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to bulk assign student fees.");
        return body;
    },

    async listStudentFeeAssignments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/assignments${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list student fee assignments.");
        return body;
    },

    async createBillingPeriod(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/periods`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create billing period.");
        return body;
    },

    async listBillingPeriods(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/periods${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list billing periods.");
        return body;
    },

    async previewBillingRun(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/runs/preview`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to preview billing run.");
        return body;
    },

    async executeBillingRun(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/runs/execute`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to execute billing run.");
        return body;
    },

    async createInvoiceInstallments(invoiceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/invoices/${invoiceId}/installments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create installment schedule.");
        return body;
    },

    async getInvoiceInstallments(invoiceId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/invoices/${invoiceId}/installments`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to get invoice installments.");
        return body;
    },

    async createLateFeeRule(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/rules`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to create late fee rule.");
        return body;
    },

    async listLateFeeRules() {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/rules`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list late fee rules.");
        return body;
    },

    async assessLateFees(payload = {}) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/assess`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to assess late fees.");
        return body;
    },

    async waiveLateFee(assessmentId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/late-fees/assessments/${assessmentId}/waive`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to waive late fee.");
        return body;
    },

    async requestFeeAdjustment(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/adjustments`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to request fee adjustment.");
        return body;
    },

    async listFeeAdjustments(params = {}) {
        const q = new URLSearchParams(params).toString();
        const res = await this.request(`${this.baseUrl}/api/v1/billing/adjustments${q ? '?' + q : ''}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to list fee adjustments.");
        return body;
    },

    async decideFeeAdjustment(adjId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/adjustments/${adjId}/decision`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to record adjustment decision.");
        return body;
    },

    async allocatePayment(payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/allocations`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to allocate payment.");
        return body;
    },

    async updateInvoiceStatus(invoiceId, payload) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/invoices/${invoiceId}/status`, {
            method: "POST",
            headers: this.getHeaders(),
            body: JSON.stringify(payload)
        });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to update invoice status.");
        return body;
    },

    async getStudentFeePortalSummary() {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/portal/summary`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to get student fee portal summary.");
        return body;
    },

    async getStudentFeeStatement(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/portal/statement/${studentId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to get student fee statement.");
        return body;
    },

    async checkStudentFinancialClearance(studentId) {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/clearance/check/${studentId}`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to check financial clearance.");
        return body;
    },

    async getFeeBillingDashboardMetrics() {
        const res = await this.request(`${this.baseUrl}/api/v1/billing/dashboard/metrics`, { headers: this.getHeaders() });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || "Failed to get fee billing dashboard metrics.");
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
        if (!res.ok) throw new Error(body.detail || "Failed to generate billing report.");
        return body;
    }
};

window.API = API;
