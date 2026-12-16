/**
 * Alpine.js Application Controller with RBAC Multi-Stakeholder Support
 * Unified Platform for Intelligent Hostel Administration and Management
 */

document.addEventListener("alpine:init", () => {
    Alpine.data("appRoot", () => ({
        // View & Navigation State
        activeSection: "welcome", // Clean institutional overview on first run
        activeRoleView: "student", // Clean unauthenticated default
        sidebarCollapsed: false,
        mobileMenuOpen: false,
        darkMode: localStorage.getItem("hms_theme") === "dark",

        // Layout Dropdowns
        notificationOpen: false,
        userMenuOpen: false,
        searchQuery: "",
        searchModalOpen: false,
        searchCategory: "all",
        searchResults: [],
        searchLoading: false,
        searchResultsLatency: null,
        navigationLatencyMs: 0.0,

        // Reusable Modal & Confirmation Dialog State
        modal: {
            open: false,
            title: "",
            message: "",
            confirmText: "Confirm",
            cancelText: "Cancel",
            confirmType: "primary", // "primary" | "danger"
            onConfirm: null
        },

        openConfirmModal(title, message, onConfirm, confirmText = "Confirm", confirmType = "primary") {
            this.modal = {
                open: true,
                title,
                message,
                confirmText,
                cancelText: "Cancel",
                confirmType,
                onConfirm
            };
        },

        closeConfirmModal() {
            this.modal.open = false;
            this.modal.onConfirm = null;
        },

        // Change Password Modal State
        changePasswordModalOpen: false,
        changePasswordLoading: false,
        changePasswordForm: {
            current_password: '',
            new_password: '',
            confirm_password: '',
            show_current: false,
            show_new: false,
            show_confirm: false
        },

        executeModalConfirm() {
            if (typeof this.modal.onConfirm === "function") {
                this.modal.onConfirm();
            }
            this.closeConfirmModal();
        },

        // Reusable Data Table State
        tableSearch: "",
        tableFilter: "all",
        tablePage: 1,
        tablePageSize: 5,

        get filteredUsers() {
            let list = this.usersList || [];
            if (this.tableFilter !== "all") {
                const isActive = this.tableFilter === "active" ? 1 : 0;
                list = list.filter(u => u.is_active === isActive);
            }
            if (this.tableSearch && this.tableSearch.trim() !== "") {
                const q = this.tableSearch.toLowerCase();
                list = list.filter(u =>
                    (u.first_name && u.first_name.toLowerCase().includes(q)) ||
                    (u.last_name && u.last_name.toLowerCase().includes(q)) ||
                    (u.username && u.username.toLowerCase().includes(q)) ||
                    (u.email && u.email.toLowerCase().includes(q)) ||
                    (u.roles && u.roles.some(r => r.toLowerCase().includes(q)))
                );
            }
            return list;
        },

        get paginatedUsers() {
            return window.HMSComponents.paginate(this.filteredUsers, this.tablePage, this.tablePageSize);
        },

        // Authentication State
        isAuthenticated: false,
        currentUser: null,
        userRoles: [],
        userPermissions: [],

        // Notifications List
        notifications: [
            { id: 1, title: "System Initialized", message: "Hostel Management System v0.3.0 active in WAL mode.", time: "Just now", unread: true, type: "info" },
            { id: 2, title: "High Performance Active", message: "Database query response time running under 10ms target.", time: "5m ago", unread: true, type: "success" },
            { id: 3, title: "Database Audit", message: "Initial 39 tables and 38 B-Tree indexes operational.", time: "1h ago", unread: false, type: "system" }
        ],

        // Toast Notification System
        toasts: [],

        // Form & Credential State
        selectedRole: "student",
        loginNotice: "",
        loginError: "",
        loginLoading: false,
        loginCredentials: {
            username: "",
            password: ""
        },

        // Registration State
        authTab: 'login', // 'login' or 'register'
        registerLoading: false,
        registerError: '',
        registerForm: {
            first_name: '',
            last_name: '',
            email: '',
            phone: '',
            username: '',
            password: '',
            confirmPassword: '',
            role: 'student', // student, staff, parent_guardian
            gender: 'Male', // Male, Female, Other
            enrollment_no: '',
            branch: 'CSE',
            course: 'B.Tech',
            academic_year: '2025-2026',
            semester: 1,
            date_of_birth: '',
            address: '',
            city: '',
            state: '',
            postal_code: '',
            guardian_name: '',
            guardian_relation: 'Parent',
            guardian_phone: '',
            guardian_email: '',
            emergency_contact_name: '',
            emergency_contact_phone: '',
            specialization: 'warden',
            staff_category: 'Operations',
            designation: '',
            department: '',
            employee_id: '',
            work_location: '',
            child_identifier: '',
            relationship: 'Father',
            hostel_id: ''
        },
        authorizedHostelsList: [],
        get hostels() {
            return this.authorizedHostelsList || [];
        },
        pendingRegistrations: [],
        pendingRegistrationsLoading: false,

        // Personal Student Attendance State
        myAttendanceData: null,
        myAttendanceLoading: false,
        myAttendanceTodayStatus: 'Not Marked',
        myAttendanceFilter: 'all',

        // System Health & Telemetry State
        systemHealth: {
            status: "connecting",
            database: { status: "checking", engine: "--", journal_mode: "--", ping_latency_ms: 0 },
            q05_telemetry: { meets_sla: false, sla_target_ms: 10.0 },
            serverLatencyMs: 0
        },
        healthCheckInterval: null,

        // Primary Core Stakeholders (Simplified for clear operational governance)
        rolePresets: [
            { role: "super_admin", username: "superadmin_01", label: "Super Admin", icon: "fa-shield-halved", badge: "Super Admin", desc: "Institutional administration, system settings, RBAC role management & audit logs" },
            { role: "hostel_admin", username: "hosteladmin_01", label: "Hostel Director", icon: "fa-hotel", badge: "Director", desc: "Multi-hostel institutional leadership, facility policies, cross-hostel allocations & budgets" },
            { role: "institutional_admin", username: "institutionaladmin_01", label: "Institutional Admin", icon: "fa-building-columns", badge: "Institution", desc: "University coordination, academic calendar sync, and institutional policy governance" },
            { role: "warden", username: "warden_01", label: "Chief Warden", icon: "fa-user-tie", badge: "Chief Warden", desc: "Hostel head: student welfare, room allocations, leave/outpass approvals & discipline" },
            { role: "assistant_warden", username: "assistantwarden_01", label: "Assistant Warden", icon: "fa-user-shield", badge: "Asst Warden", desc: "Block/floor roll-calls, night curfews, initial grievance review & gate verification" },
            { role: "hostel_clerk", username: "hostelclerk_01", label: "Hostel Clerk", icon: "fa-id-card-clip", badge: "Front Desk", desc: "Student document verification, physical register maintenance & certificate requests" },
            { role: "admission_officer", username: "admission_01", label: "Admission Officer", icon: "fa-user-plus", badge: "Admissions", desc: "Application processing, eligibility screening, room quota management & onboarding" },
            { role: "hostel_allotment_officer", username: "allotment_01", label: "Room Allotment Officer", icon: "fa-bed", badge: "Allotments", desc: "Room and bed capacity management, checkouts, and student transfers" },
            { role: "accountant", username: "accountant_01", label: "Accountant", icon: "fa-calculator", badge: "Finance", desc: "Fee structures, term invoicing, payment collection, refunds & financial ledgers" },
            { role: "cashier", username: "cashier_01", label: "Financial Cashier", icon: "fa-cash-register", badge: "Cash Desk", desc: "Counter fee collections, cash receipt issuance, and instant payment reconciliation" },
            { role: "auditor", username: "auditor_01", label: "Quality Auditor", icon: "fa-clipboard-check", badge: "Quality & SLA", desc: "Response time telemetry, process compliance & immutable audit logs" },
            { role: "security_supervisor", username: "securitysupervisor_01", label: "Security Supervisor", icon: "fa-tower-observation", badge: "Gate Oversight", desc: "Gate log auditing, guard shift rosters, incident escalations & campus perimeter" },
            { role: "security_guard", username: "securityguard_01", label: "Security Guard", icon: "fa-person-military-pointing", badge: "Gate Security", desc: "Real-time gate logging, visitor check-in/checkout & student outpass validation" },
            { role: "cctv_operator", username: "cctv_01", label: "Surveillance Operator", icon: "fa-video", badge: "Surveillance", desc: "Campus camera matrix monitoring, perimeter sensor alerts, and emergency response" },
            { role: "mess_manager", username: "messmanager_01", label: "Mess Manager", icon: "fa-utensils", badge: "Dining", desc: "Dietary planning, weekly menus, meal subscriptions & food inventory" },
            { role: "head_chef", username: "headchef_01", label: "Head Chef", icon: "fa-bowl-rice", badge: "Kitchen", desc: "Kitchen operations, preparation cycles, daily grocery requisitions, and food quality" },
            { role: "maintenance_manager", username: "maintenance_manager_01", label: "Maintenance Manager", icon: "fa-screwdriver-wrench", badge: "Facilities", desc: "Work order triage, technician dispatching, vendor oversight, and SLA compliance" },
            { role: "maintenance_staff", username: "maintenance_01", label: "Maintenance Staff", icon: "fa-toolbox", badge: "Facility Tech", desc: "Facility repair work orders (electrical, plumbing, carpentry) & spare parts stock" },
            { role: "electrician", username: "electrician_01", label: "Maintenance Electrician", icon: "fa-bolt", badge: "Electrical", desc: "Power supply maintenance, electrical fixtures, circuit breakers, and lighting repairs" },
            { role: "plumber", username: "plumber_01", label: "Maintenance Plumber", icon: "fa-faucet-drip", badge: "Plumbing", desc: "Water distribution lines, drainage clearing, pipeline upkeep, and sanitary fixtures" },
            { role: "carpenter", username: "carpenter_01", label: "Maintenance Carpenter", icon: "fa-hammer", badge: "Carpentry", desc: "Door frames, window locks, bed frames, wooden furniture repairs, and locks" },
            { role: "housekeeping_staff", username: "housekeeping_01", label: "Housekeeping Staff", icon: "fa-broom", badge: "Sanitation", desc: "Floor hygiene inspections, corridor cleaning rosters, and waste management" },
            { role: "laundry_staff", username: "laundry_01", label: "Laundry Staff", icon: "fa-shirt", badge: "Laundry", desc: "Linen washing cycles, resident clothing intake, token dispatch, and dryer upkeep" },
            { role: "medical_officer", username: "medical_01", label: "Medical Officer", icon: "fa-heart-pulse", badge: "Infirmary", desc: "First-aid clinics, emergency health alerts, medical records, and infirmary logs" },
            { role: "it_admin", username: "itadmin_01", label: "IT Administrator", icon: "fa-server", badge: "IT Operations", desc: "System telemetry, database backups, background worker leases & security audit logs" },
            { role: "inventory_manager", username: "inventory_01", label: "Inventory Manager", icon: "fa-boxes-stacked", badge: "Stores", desc: "Central asset storekeeping, reorder point tracking, and bin card transactions" },
            { role: "procurement_manager", username: "procurement_01", label: "Procurement Manager", icon: "fa-truck-field", badge: "Vendors", desc: "Supplier purchase orders, vendor quotations, contract renewals, and deliveries" },
            { role: "student", username: "student_01", label: "Student Resident", icon: "fa-graduation-cap", badge: "Student Portal", desc: "Personal room details, daily attendance, leave/outpass applications & grievances" },
            { role: "parent_guardian", username: "parent_guardian_01", label: "Parent / Guardian", icon: "fa-people-roof", badge: "Family Portal", desc: "Ward attendance status, fee dues, payment receipts & leave communications" },
            { role: "transport_supervisor", username: "transport_01", label: "Transport Supervisor", icon: "fa-bus", badge: "Transport", desc: "Campus shuttle bus routes, timing rosters, driver shifts, and fleet inspections" },
            { role: "sports_coordinator", username: "sports_01", label: "Sports Coordinator", icon: "fa-table-tennis-paddle-ball", badge: "Athletics", desc: "Hostel recreation rooms, gym equipment logs, tournament planning, and grounds" },
            { role: "grievance_officer", username: "grievance_01", label: "Grievance Officer", icon: "fa-handshake-angle", badge: "Protection", desc: "Confidential anti-ragging helpline, dispute mediation, and student safety audits" }
        ],
        // Role-Specific Navigation Mappings
        roleNavigationMap: {
            super_admin: [
                { id: "dashboard", label: "System Overview", icon: "fa-gauge-high" },
                { id: "facility", label: "Facility Ops & Sports", icon: "fa-screwdriver-wrench" },
                { id: "workflow", label: "Grievances & Clearances", icon: "fa-scale-balanced" },
                { id: "registrations", label: "Registration Approvals", icon: "fa-user-check" },
                { id: "allocations", label: "Room Allocations", icon: "fa-bed" },
                { id: "attendance", label: "Attendance Control", icon: "fa-clipboard-user" },
                { id: "leaves", label: "Leaves & Outpasses", icon: "fa-id-badge" },
                { id: "visitors", label: "Visitor Management", icon: "fa-user-clock" },
                { id: "finance", label: "Fee & Finance", icon: "fa-file-invoice-dollar" },
                { id: "mess", label: "Mess & Dining", icon: "fa-utensils" },
                { id: "inventory", label: "Inventory & Stock", icon: "fa-boxes-stacked" },
                { id: "medical", label: "Clinic & Healthcare", icon: "fa-notes-medical" },
                { id: "announcements", label: "Announcements", icon: "fa-bullhorn" },
                { id: "admin", label: "System Admin", icon: "fa-sliders" }
            ],
            hostel_admin: [
                { id: "dashboard", label: "Hostel Dashboard", icon: "fa-gauge-high" },
                { id: "registrations", label: "Registration Approvals", icon: "fa-user-check" },
                { id: "allocations", label: "Rooms & Allocations", icon: "fa-bed" },
                { id: "attendance", label: "Student Attendance", icon: "fa-clipboard-user" },
                { id: "leaves", label: "Leaves & Outpass", icon: "fa-id-badge" },
                { id: "visitors", label: "Hostel Visitors", icon: "fa-user-clock" },
                { id: "mess", label: "Hostel Mess", icon: "fa-utensils" },
                { id: "inventory", label: "Hostel Supplies", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Announcements", icon: "fa-bullhorn" }
            ],
            institutional_admin: [
                { id: "dashboard", label: "Institutional Overview", icon: "fa-gauge-high" },
                { id: "allocations", label: "Hostel Directories", icon: "fa-bed" },
                { id: "attendance", label: "Campus Attendance", icon: "fa-clipboard-user" },
                { id: "announcements", label: "Institutional Notices", icon: "fa-bullhorn" },
                { id: "admin", label: "Governance Telemetry", icon: "fa-sliders" }
            ],
            warden: [
                { id: "dashboard", label: "Warden Dashboard", icon: "fa-gauge-high" },
                { id: "registrations", label: "Registration Approvals", icon: "fa-user-check" },
                { id: "attendance", label: "Daily Roll-Call", icon: "fa-clipboard-user" },
                { id: "leaves", label: "Leave Approvals", icon: "fa-id-badge" },
                { id: "visitors", label: "Visitor Management", icon: "fa-user-clock" },
                { id: "allocations", label: "Resident Directory", icon: "fa-bed" },
                { id: "announcements", label: "Broadcast Notices", icon: "fa-bullhorn" }
            ],
            assistant_warden: [
                { id: "dashboard", label: "Floor Dashboard", icon: "fa-gauge-high" },
                { id: "registrations", label: "Registration Approvals", icon: "fa-user-check" },
                { id: "attendance", label: "Block Roll-Call", icon: "fa-clipboard-user" },
                { id: "leaves", label: "Leave Review Queue", icon: "fa-id-badge" },
                { id: "allocations", label: "Room Checks", icon: "fa-bed" },
                { id: "announcements", label: "Hostel Notices", icon: "fa-bullhorn" }
            ],
            hostel_clerk: [
                { id: "dashboard", label: "Front Desk Console", icon: "fa-gauge-high" },
                { id: "registrations", label: "Verification Desk", icon: "fa-user-check" },
                { id: "visitors", label: "Desk Visitor Log", icon: "fa-user-clock" },
                { id: "allocations", label: "Resident Records", icon: "fa-bed" },
                { id: "announcements", label: "Office Circulars", icon: "fa-bullhorn" }
            ],
            admission_officer: [
                { id: "dashboard", label: "Admissions Desk", icon: "fa-gauge-high" },
                { id: "registrations", label: "Applicant Scrutiny", icon: "fa-user-check" },
                { id: "allocations", label: "Room Allotment Intake", icon: "fa-bed" },
                { id: "announcements", label: "Admission Notices", icon: "fa-bullhorn" }
            ],
            hostel_allotment_officer: [
                { id: "dashboard", label: "Allotment Desk", icon: "fa-gauge-high" },
                { id: "allocations", label: "Room & Bed Allocation", icon: "fa-bed" },
                { id: "announcements", label: "Hostel Notices", icon: "fa-bullhorn" }
            ],
            student: [
                { id: "dashboard", label: "My Dashboard", icon: "fa-gauge-high" },
                { id: "allocations", label: "My Room & Bed", icon: "fa-bed" },
                { id: "attendance", label: "My Attendance", icon: "fa-clipboard-user" },
                { id: "leaves", label: "My Leaves & Outpasses", icon: "fa-id-badge" },
                { id: "finance", label: "My Fees & Receipts", icon: "fa-file-invoice-dollar" },
                { id: "mess", label: "Mess Menu", icon: "fa-utensils" },
                { id: "workflow", label: "Grievance & No-Dues", icon: "fa-scale-balanced" },
                { id: "announcements", label: "Announcements", icon: "fa-bullhorn" }
            ],
            parent_guardian: [
                { id: "dashboard", label: "Parent Portal", icon: "fa-gauge-high" },
                { id: "attendance", label: "Ward Attendance", icon: "fa-clipboard-user" },
                { id: "leaves", label: "Ward Leaves & Outpass", icon: "fa-id-badge" },
                { id: "finance", label: "Ward Fee Ledgers", icon: "fa-file-invoice-dollar" },
                { id: "announcements", label: "Hostel Circulars", icon: "fa-bullhorn" }
            ],
            accountant: [
                { id: "dashboard", label: "Finance Dashboard", icon: "fa-gauge-high" },
                { id: "finance", label: "Invoices & Billing", icon: "fa-file-invoice-dollar" },
                { id: "announcements", label: "Fee Circulars", icon: "fa-bullhorn" }
            ],
            cashier: [
                { id: "dashboard", label: "Cashier Counter", icon: "fa-gauge-high" },
                { id: "finance", label: "Counter Receipts", icon: "fa-file-invoice-dollar" },
                { id: "announcements", label: "Circulars", icon: "fa-bullhorn" }
            ],
            security_supervisor: [
                { id: "dashboard", label: "Security Command", icon: "fa-gauge-high" },
                { id: "visitors", label: "Gate Logs & Passes", icon: "fa-user-clock" },
                { id: "leaves", label: "Student Outpasses", icon: "fa-id-badge" },
                { id: "announcements", label: "Security Bulletins", icon: "fa-bullhorn" }
            ],
            security_guard: [
                { id: "dashboard", label: "Gate Entry Desk", icon: "fa-gauge-high" },
                { id: "visitors", label: "Visitor Logbook", icon: "fa-user-clock" },
                { id: "leaves", label: "Gate Outpass Scanner", icon: "fa-id-badge" },
                { id: "announcements", label: "Shift Bulletins", icon: "fa-bullhorn" }
            ],
            cctv_operator: [
                { id: "dashboard", label: "Surveillance Matrix", icon: "fa-gauge-high" },
                { id: "visitors", label: "Gate Feeds", icon: "fa-user-clock" },
                { id: "announcements", label: "Safety Bulletins", icon: "fa-bullhorn" }
            ],
            mess_manager: [
                { id: "dashboard", label: "Mess Dashboard", icon: "fa-gauge-high" },
                { id: "mess", label: "Weekly Menu & Meals", icon: "fa-utensils" },
                { id: "inventory", label: "Pantry & Stock", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Mess Notices", icon: "fa-bullhorn" }
            ],
            head_chef: [
                { id: "dashboard", label: "Kitchen Operations", icon: "fa-gauge-high" },
                { id: "mess", label: "Daily Meal Prep", icon: "fa-utensils" },
                { id: "inventory", label: "Ration Inventory", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Kitchen Bulletins", icon: "fa-bullhorn" }
            ],
            maintenance_manager: [
                { id: "dashboard", label: "Maintenance Command", icon: "fa-gauge-high" },
                { id: "inventory", label: "Tools & Equipment", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Facility Bulletins", icon: "fa-bullhorn" }
            ],
            maintenance_staff: [
                { id: "dashboard", label: "Maintenance Console", icon: "fa-gauge-high" },
                { id: "inventory", label: "Tools & Spares", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Announcements", icon: "fa-bullhorn" }
            ],
            electrician: [
                { id: "dashboard", label: "Electrical Work Orders", icon: "fa-bolt" },
                { id: "inventory", label: "Electrical Spares", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Maintenance Notices", icon: "fa-bullhorn" }
            ],
            plumber: [
                { id: "dashboard", label: "Plumbing Work Orders", icon: "fa-faucet-drip" },
                { id: "inventory", label: "Plumbing Spares", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Maintenance Notices", icon: "fa-bullhorn" }
            ],
            carpenter: [
                { id: "dashboard", label: "Carpentry Work Orders", icon: "fa-hammer" },
                { id: "inventory", label: "Hardware & Wood", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Maintenance Notices", icon: "fa-bullhorn" }
            ],
            housekeeping_staff: [
                { id: "dashboard", label: "Housekeeping Log", icon: "fa-gauge-high" },
                { id: "facility", label: "Cleaning & Sanitation", icon: "fa-broom" },
                { id: "announcements", label: "Sanitation Circulars", icon: "fa-bullhorn" }
            ],
            laundry_staff: [
                { id: "dashboard", label: "Laundry Intake", icon: "fa-gauge-high" },
                { id: "facility", label: "Laundry Batches & Linen", icon: "fa-shirt" },
                { id: "announcements", label: "Laundry Notices", icon: "fa-bullhorn" }
            ],
            medical_officer: [
                { id: "dashboard", label: "Infirmary Console", icon: "fa-gauge-high" },
                { id: "medical", label: "Clinic & Healthcare", icon: "fa-notes-medical" },
                { id: "attendance", label: "Medical Absences", icon: "fa-clipboard-user" },
                { id: "announcements", label: "Health Advisories", icon: "fa-bullhorn" }
            ],
            it_admin: [
                { id: "dashboard", label: "IT Administration Console", icon: "fa-gauge-high" },
                { id: "admin", label: "System Audit & Telemetry", icon: "fa-sliders" },
                { id: "announcements", label: "System Maintenance Broadcasts", icon: "fa-bullhorn" }
            ],
            inventory_manager: [
                { id: "dashboard", label: "Inventory Console", icon: "fa-gauge-high" },
                { id: "inventory", label: "Stores & Stock", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Store Circulars", icon: "fa-bullhorn" }
            ],
            procurement_manager: [
                { id: "dashboard", label: "Procurement Desk", icon: "fa-gauge-high" },
                { id: "inventory", label: "Vendor Supplies", icon: "fa-boxes-stacked" },
                { id: "announcements", label: "Procurement Notices", icon: "fa-bullhorn" }
            ],
            transport_supervisor: [
                { id: "dashboard", label: "Transport Desk", icon: "fa-gauge-high" },
                { id: "facility", label: "Fleet & Routes", icon: "fa-bus" },
                { id: "announcements", label: "Shuttle Schedules", icon: "fa-bullhorn" }
            ],
            sports_coordinator: [
                { id: "dashboard", label: "Sports & Gym Desk", icon: "fa-gauge-high" },
                { id: "facility", label: "Equipment & Bookings", icon: "fa-volleyball" },
                { id: "announcements", label: "Sports Bulletins", icon: "fa-bullhorn" }
            ],
            grievance_officer: [
                { id: "dashboard", label: "Grievance Helpline", icon: "fa-gauge-high" },
                { id: "workflow", label: "Cases & Anti-Ragging", icon: "fa-scale-balanced" },
                { id: "announcements", label: "Protection Advisories", icon: "fa-bullhorn" }
            ],
            auditor: [
                { id: "dashboard", label: "Quality & SLA Dashboard", icon: "fa-gauge-high" },
                { id: "admin", label: "Immutable Audit Trail", icon: "fa-sliders" },
                { id: "announcements", label: "Compliance Bulletins", icon: "fa-bullhorn" }
            ]
        },

        get authorizedNavItems() {
            if (!this.isAuthenticated) {
                return [
                    { id: "welcome", label: "Overview", icon: "fa-compass" },
                    { id: "login", label: "Sign In", icon: "fa-right-to-bracket" }
                ];
            }
            const roleKey = this.activeRoleView || (this.userRoles && this.userRoles[0]) || "student";
            return this.roleNavigationMap[roleKey] || this.roleNavigationMap["student"];
        },

        // 28 Consolidated Dashboard Groups & Department State
        departmentsList: [],
        dashboardsList: [],
        departmentsLoading: false,
        dashboardsLoading: false,

        // SA-03 & SA-04 Department Management & Operations State
        deptSubTab: 'overview', // 'overview' | 'registry' | 'hierarchy' | 'roster' | 'tasks' | 'approvals' | 'servicedesk' | 'resources' | 'comms'
        selectedDepartmentId: null,
        selectedDepartment: null,
        deptAnalyticsSummary: null,
        deptHierarchyTree: [],
        deptCockpitSummary: null,
        deptStaffList: [],
        deptLeadershipList: [],
        deptResponsibilitiesList: [],
        deptTasksList: [],
        deptApprovalsList: [],
        deptRequestsList: [],
        deptAnnouncementsList: [],
        deptResourcesList: [],
        deptDocumentsList: [],
        deptSLAPoliciesList: [],
        deptSuiteLoading: false,

        // Modals & Form States
        deptCreateModalOpen: false,
        deptNewForm: { code: '', name: '', category: 'Administrative', parent_department_id: null, contact_email: '', contact_phone: '', physical_location: '', budget_code: '', annual_budget: 0 },
        deptStatusModalOpen: false,
        deptStatusTarget: { id: null, name: '', status: 'Active' },
        deptTransferModalOpen: false,
        deptTransferForm: { user_id: null, user_name: '', source_department_id: null, target_department_id: null, new_designation: '', transfer_reason: '', keep_secondary: false },
        deptTaskModalOpen: false,
        deptTaskForm: { title: '', description: '', priority: 'Medium', category: 'General', due_date: '', assigned_user_id: null },
        deptApprovalModalOpen: false,
        deptApprovalForm: { workflow_type: 'Budget_Expenditure', entity_type: 'Asset', entity_id: '', title: '', description: '', amount: 0 },
        deptApprovalActionModalOpen: false,
        deptApprovalActionTarget: { id: null, approval_number: '', title: '', requested_by_name: '', requested_by: null },
        deptApprovalDecisionForm: { status: 'Approved', comments: '' },
        deptRequestModalOpen: false,
        deptRequestForm: { target_department_id: null, category: 'Maintenance', title: '', description: '', priority: 'Medium' },
        deptRequestResolveModalOpen: false,
        deptRequestResolveTarget: { id: null, request_number: '', title: '' },
        deptRequestResolveForm: { status: 'Resolved', resolution_notes: '', satisfaction_score: 5 },
        deptResourceModalOpen: false,
        deptResourceForm: { resource_type: 'Equipment', resource_name: '', serial_number: '', condition_status: 'Operational', location_details: '' },
        deptAnnouncementModalOpen: false,
        deptAnnouncementForm: { title: '', content: '', priority: 'Normal', is_pinned: false },
        activeDashboardGroup: "DASHBOARD_01",
        activeTradeFilter: "all", // "all" | "electrical" | "plumbing" | "carpentry" | "general"
        activeFinanceScope: "all", // "all" | "invoices" | "cashier" | "collections" | "refunds"

        resolveDashboardGroup(role) {
            const roleNorm = (role || "").toLowerCase();
            const groupMap = {
                super_admin: { id: "DASHBOARD_01", num: "01", title: "Super Admin Dashboard", dept: "Executive Administration", deptCode: "EXEC_ADMIN", icon: "fa-shield-halved" },
                hostel_admin: { id: "DASHBOARD_02", num: "02", title: "Executive Management Dashboard", dept: "Executive Administration", deptCode: "EXEC_ADMIN", icon: "fa-hotel" },
                deputy_hostel_director: { id: "DASHBOARD_02", num: "02", title: "Executive Management Dashboard", dept: "Executive Administration", deptCode: "EXEC_ADMIN", icon: "fa-hotel" },
                institutional_admin: { id: "DASHBOARD_03", num: "03", title: "Institutional Administration Dashboard", dept: "Executive Administration", deptCode: "EXEC_ADMIN", icon: "fa-building-columns" },
                registrar: { id: "DASHBOARD_03", num: "03", title: "Institutional Administration Dashboard", dept: "Executive Administration", deptCode: "EXEC_ADMIN", icon: "fa-building-columns" },
                dean_student_welfare: { id: "DASHBOARD_03", num: "03", title: "Institutional Administration Dashboard", dept: "Executive Administration", deptCode: "EXEC_ADMIN", icon: "fa-building-columns" },
                warden: { id: "DASHBOARD_04", num: "04", title: "Chief Warden Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-user-tie" },
                chief_warden: { id: "DASHBOARD_04", num: "04", title: "Chief Warden Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-user-tie" },
                deputy_chief_warden: { id: "DASHBOARD_04", num: "04", title: "Chief Warden Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-user-tie" },
                assistant_warden: { id: "DASHBOARD_05", num: "05", title: "Assistant Warden Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-user-shield" },
                resident_warden: { id: "DASHBOARD_05", num: "05", title: "Assistant Warden Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-user-shield" },
                hostel_clerk: { id: "DASHBOARD_06", num: "06", title: "Hostel Administration Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-id-card-clip" },
                hostel_administrator: { id: "DASHBOARD_06", num: "06", title: "Hostel Administration Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-id-card-clip" },
                office_assistant: { id: "DASHBOARD_06", num: "06", title: "Hostel Administration Dashboard", dept: "Hostel Administration", deptCode: "HOSTEL_ADMIN", icon: "fa-id-card-clip" },
                admission_officer: { id: "DASHBOARD_07", num: "07", title: "Admission Management Dashboard", dept: "Admission and Accommodation", deptCode: "ADMISSIONS", icon: "fa-user-plus" },
                admission_assistant: { id: "DASHBOARD_07", num: "07", title: "Admission Management Dashboard", dept: "Admission and Accommodation", deptCode: "ADMISSIONS", icon: "fa-user-plus" },
                hostel_allotment_officer: { id: "DASHBOARD_08", num: "08", title: "Hostel and Room Allocation Dashboard", dept: "Admission and Accommodation", deptCode: "ADMISSIONS", icon: "fa-bed" },
                accountant: { id: "DASHBOARD_09", num: "09", title: "Finance and Accounts Dashboard", dept: "Finance and Accounts", deptCode: "FINANCE", icon: "fa-calculator" },
                chief_accountant: { id: "DASHBOARD_09", num: "09", title: "Finance and Accounts Dashboard", dept: "Finance and Accounts", deptCode: "FINANCE", icon: "fa-calculator" },
                cashier: { id: "DASHBOARD_09", num: "09", title: "Finance and Accounts Dashboard (Cashier Counter)", dept: "Finance and Accounts", deptCode: "FINANCE", icon: "fa-cash-register" },
                auditor: { id: "DASHBOARD_10", num: "10", title: "Audit and Compliance Dashboard", dept: "Audit and Compliance", deptCode: "AUDIT_COMPLIANCE", icon: "fa-clipboard-check" },
                internal_auditor: { id: "DASHBOARD_10", num: "10", title: "Audit and Compliance Dashboard", dept: "Audit and Compliance", deptCode: "AUDIT_COMPLIANCE", icon: "fa-clipboard-check" },
                security_supervisor: { id: "DASHBOARD_11", num: "11", title: "Security Command Dashboard", dept: "Security and Safety", deptCode: "SECURITY_SAFETY", icon: "fa-tower-observation" },
                chief_security_officer: { id: "DASHBOARD_11", num: "11", title: "Security Command Dashboard", dept: "Security and Safety", deptCode: "SECURITY_SAFETY", icon: "fa-tower-observation" },
                security_guard: { id: "DASHBOARD_12", num: "12", title: "Gate and Security Operations Dashboard", dept: "Security and Safety", deptCode: "SECURITY_SAFETY", icon: "fa-person-military-pointing" },
                cctv_operator: { id: "DASHBOARD_13", num: "13", title: "Surveillance and Safety Dashboard", dept: "Security and Safety", deptCode: "SECURITY_SAFETY", icon: "fa-video" },
                mess_manager: { id: "DASHBOARD_14", num: "14", title: "Mess Management Dashboard", dept: "Mess and Food Services", deptCode: "MESS_FOOD", icon: "fa-utensils" },
                head_chef: { id: "DASHBOARD_15", num: "15", title: "Kitchen and Food Operations Dashboard", dept: "Mess and Food Services", deptCode: "MESS_FOOD", icon: "fa-bowl-rice" },
                maintenance_manager: { id: "DASHBOARD_16", num: "16", title: "Maintenance Management Dashboard", dept: "Maintenance and Facility", deptCode: "MAINTENANCE", icon: "fa-screwdriver-wrench" },
                maintenance_staff: { id: "DASHBOARD_17", num: "17", title: "Maintenance Technician Dashboard", dept: "Maintenance and Facility", deptCode: "MAINTENANCE", icon: "fa-toolbox" },
                electrician: { id: "DASHBOARD_17", num: "17", title: "Maintenance Technician Dashboard (Electrical)", dept: "Maintenance and Facility", deptCode: "MAINTENANCE", icon: "fa-bolt" },
                plumber: { id: "DASHBOARD_17", num: "17", title: "Maintenance Technician Dashboard (Plumbing)", dept: "Maintenance and Facility", deptCode: "MAINTENANCE", icon: "fa-faucet-drip" },
                carpenter: { id: "DASHBOARD_17", num: "17", title: "Maintenance Technician Dashboard (Carpentry)", dept: "Maintenance and Facility", deptCode: "MAINTENANCE", icon: "fa-hammer" },
                housekeeping_staff: { id: "DASHBOARD_18", num: "18", title: "Housekeeping and Sanitation Dashboard", dept: "Housekeeping and Sanitation", deptCode: "HOUSEKEEPING", icon: "fa-broom" },
                laundry_staff: { id: "DASHBOARD_19", num: "19", title: "Laundry Management Dashboard", dept: "Laundry Management", deptCode: "LAUNDRY", icon: "fa-shirt" },
                medical_officer: { id: "DASHBOARD_20", num: "20", title: "Medical and Welfare Dashboard", dept: "Medical and Student Welfare", deptCode: "MEDICAL_WELFARE", icon: "fa-heart-pulse" },
                it_admin: { id: "DASHBOARD_21", num: "21", title: "IT and System Administration Dashboard", dept: "IT and System Administration", deptCode: "IT_SYSTEMS", icon: "fa-server" },
                inventory_manager: { id: "DASHBOARD_22", num: "22", title: "Inventory and Asset Management Dashboard", dept: "Inventory and Asset Management", deptCode: "INVENTORY_ASSET", icon: "fa-boxes-stacked" },
                procurement_manager: { id: "DASHBOARD_23", num: "23", title: "Procurement and Vendor Management Dashboard", dept: "Procurement and Vendor Management", deptCode: "PROCUREMENT_VENDOR", icon: "fa-truck-field" },
                student: { id: "DASHBOARD_24", num: "24", title: "Student Resident Portal", dept: "Student and Resident Services", deptCode: "STUDENT_SERVICES", icon: "fa-graduation-cap" },
                parent_guardian: { id: "DASHBOARD_25", num: "25", title: "Parent / Guardian Portal", dept: "Student and Resident Services", deptCode: "STUDENT_SERVICES", icon: "fa-people-roof" },
                transport_supervisor: { id: "DASHBOARD_26", num: "26", title: "Transport Management Dashboard", dept: "Transport and Recreation", deptCode: "TRANSPORT_RECREATION", icon: "fa-bus" },
                sports_coordinator: { id: "DASHBOARD_27", num: "27", title: "Recreation and Sports Management Dashboard", dept: "Transport and Recreation", deptCode: "TRANSPORT_RECREATION", icon: "fa-table-tennis-paddle-ball" },
                grievance_officer: { id: "DASHBOARD_28", num: "28", title: "Grievance and Student Protection Dashboard", dept: "Grievance and Student Protection", deptCode: "GRIEVANCE_PROTECTION", icon: "fa-handshake-angle" }
            };
            return groupMap[roleNorm] || { id: "DASHBOARD_24", num: "24", title: "Resident Portal", dept: "Student Services", deptCode: "STUDENT_SERVICES", icon: "fa-user" };
        },


        // Role-Specific Loaded Data
        rolesList: [],
        usersList: [],
        studentProfile: null,
        studentPortalDashboard: null,
        guardianPortalDashboard: null,
        portalProfileUpdateForm: { field_name: 'phone', new_value: '', reason: '' },
        portalAttendanceDisputeForm: { attendance_date: '', recorded_status: 'Absent', claimed_status: 'Present', reason: '' },
        portalServiceRequestForm: { request_type: 'Room_Change', subject: '', description: '', priority: 'Normal' },
        portalGuardianInquiryForm: { category: 'Hostel_Inquiry', department: 'Warden', subject: '', description: '', priority: 'Normal' },
        portalActiveWardId: null,
        isolationTestResult: null,
        isolationTestLoading: false,

        // Allocation & Poka-Yoke Management State
        allocationsList: [],
        availableBedsList: [],
        transferRequestsList: [],
        allocationSuggestions: [],
        suggestionsLoading: false,
        selectedAllocationSlip: null,
        studentAllocationHistory: [],
        allocationSubTab: 'room_directory',
        roomSearchQuery: '',
        roomFilterHostel: 'all',
        studentSearchFilterActive: '',
        hostelGridFilterHostel: 'all',

        // Section B Metric Details Modal State
        institutionalMetricModalOpen: false,
        selectedInstitutionalMetric: { type: '', title: '', subtitle: '', count: '', icon: '', headers: [], rows: [] },
        institutionalMetricSearch: '',

        // Student Attendance History Timeline Modal
        studentAttendanceHistoryModalOpen: false,
        selectedStudentAttendanceHistory: null,
        studentAttendanceHistoryTimeline: [],
        studentAttendanceHistoryLoading: false,

        // Security Incident Detail Modal
        incidentDetailModalOpen: false,
        selectedSecurityIncident: null,
        leaveRejectTargetId: null,

        // M2.1 Admissions, Student Records & Handover State
        admissionsList: [],
        admissionStats: null,
        unallocatedStudentsList: [],
        studentDossier: null,
        studentDossierModalOpen: false,
        // Phase 07: Student Lifecycle, Academic Progression & Exit Management (M2.2)
        student360ModalOpen: false,
        student360Loading: false,
        student360Profile: null,
        student360Timeline: [],
        student360ActiveTab: "overview",
        handoverModalOpen: false,
        handoverForm: {
            allocation_id: null,
            handover_type: "check_in",
            handover_date: new Date().toISOString().split("T")[0],
            cleanliness_score: 5,
            damages_notes: "",
            damage_assessed_amount: 0.0,
            acknowledged_by_student: true,
            student_remarks: ""
        },
        letterModalOpen: false,
        letterForm: {
            student_id: null,
            letter_type: "bonafide",
            title: "",
            content: "",
            valid_until: ""
        },
        admissionVerifyModalOpen: false,
        admissionVerifyForm: {
            id: null,
            applicant_name: "",
            verification_status: "Verified",
            verification_notes: ""
        },
        admissionDecisionModalOpen: false,
        admissionDecisionForm: {
            id: null,
            applicant_name: "",
            merit_score: 0.0,
            decision_status: "Approved",
            remarks: ""
        },

        // ==================== M2.2: WARDENS, ATTENDANCE, DISCIPLINE & WELFARE ====================
        wardenDashboardData: null,
        shiftHandoversList: [],
        shiftHandoverModalOpen: false,
        shiftHandoverForm: {
            hostel_id: null,
            shift_type: "Evening",
            shift_date: new Date().toISOString().split("T")[0],
            key_events: "",
            pending_issues: "",
            security_observations: "",
            cleanliness_observations: "",
            keys_handed_over: true,
            cash_in_hand: 0.0
        },
        shiftHandoverAckModalOpen: false,
        shiftHandoverAckForm: {
            handover_id: null,
            acknowledged_notes: ""
        },
        roomInspectionsList: [],
        roomInspectionModalOpen: false,
        roomInspectionForm: {
            hostel_id: null,
            room_id: null,
            inspection_date: new Date().toISOString().split("T")[0],
            cleanliness_rating: 4,
            maintenance_issues_found: "",
            contraband_found: false,
            contraband_description: "",
            disciplinary_action_recommended: false,
            student_present: true,
            remarks: ""
        },
        parentAlertModalOpen: false,
        parentAlertForm: {
            hostel_id: null,
            attendance_date: new Date().toISOString().split("T")[0],
            session: "Night Roll-Call",
            message_custom: ""
        },
        disciplinaryIncidentsList: [],
        disciplinaryIncidentModalOpen: false,
        disciplinaryIncidentForm: {
            student_id: null,
            hostel_id: null,
            category: "Curfew Violation",
            severity: "Medium",
            title: "",
            description: "",
            incident_date: new Date().toISOString().split("T")[0],
            location: "",
            witnesses: "",
            evidence_summary: ""
        },
        disciplinaryActionsList: [],
        disciplinaryActionModalOpen: false,
        disciplinaryActionForm: {
            incident_id: null,
            student_id: null,
            action_type: "Official Warning",
            description: "",
            fine_amount: 0.0,
            community_service_hours: 0,
            suspension_days: 0,
            effective_until: ""
        },
        appealModalOpen: false,
        appealForm: {
            action_id: null,
            appeal_reason: "",
            grounds_for_appeal: ""
        },
        appealDecisionModalOpen: false,
        appealDecisionForm: {
            action_id: null,
            decision: "Approved",
            decision_notes: ""
        },
        welfareRecordsList: [],
        welfareRecordModalOpen: false,
        welfareRecordForm: {
            student_id: null,
            category: "Counseling",
            title: "",
            counseling_notes: "",
            mental_health_flag: false,
            medical_flag: false,
            requires_followup: true,
            followup_date: "",
            action_plan: ""
        },
        antiRaggingList: [],
        antiRaggingModalOpen: false,
        antiRaggingForm: {
            hostel_id: null,
            location: "",
            incident_date: new Date().toISOString().split("T")[0],
            accused_details: "",
            description: "",
            is_anonymous: true,
            whistleblower_contact: ""
        },
        antiRaggingInvestigateModalOpen: false,
        antiRaggingInvestigateForm: {
            complaint_id: null,
            investigation_notes: "",
            committee_findings: "",
            action_taken: "",
            status: "Under_Investigation",
            escalate_to_director: false
        },
        parentConsentModalOpen: false,
        parentConsentForm: {
            leave_id: null,
            consent_status: "Approved",
            remarks: ""
        },

        allocationModalOpen: false,
        transferModalOpen: false,
        suggestionsModalOpen: false,
        slipModalOpen: false,

        allocationForm: {
            student_id: "",
            bed_id: "",
            start_date: new Date().toISOString().split("T")[0],
            end_date: "",
            remarks: "",
            fee_status: "Pending"
        },

        transferForm: {
            allocation_id: null,
            to_bed_id: "",
            reason: ""
        },

        checkoutForm: {
            allocation_id: null,
            checkout_date: new Date().toISOString().split("T")[0],
            reason: "Academic Term Completed"
        },
        checkoutModalOpen: false,

        // Complaint & Maintenance Workflow State
        myComplaints: [],
        complaintsLoading: false,
        selectedComplaint: null,
        complaintDetailModalOpen: false,
        complaintSubmitModalOpen: false,
        complaintFilterStatus: "all",
        complaintFilterCategory: "all",
        newComplaint: {
            category: "Plumbing",
            target_authority: "Maintenance Desk - Plumbing",
            title: "",
            description: "",
            severity: "Medium",
            room_id: null,
            attachment_url: ""
        },
        complaintNewComment: "",
        complaintReopenReason: "",
        complaintRating: 5,
        complaintFeedbackComment: "",

        // Maintenance Work-Orders State
        maintenanceTasks: [],
        maintenanceLoading: false,
        selectedMaintenanceTask: null,
        maintenanceTaskDetailModalOpen: false,
        maintenanceCompleteModalOpen: false,
        maintenanceHoldModalOpen: false,
        maintenanceFilterStatus: "all",
        maintenanceFilterPriority: "all",
        staffAvailabilityList: [],
        taskCompleteForm: {
            resolution_notes: "",
            actual_cost: 0,
            completion_photo_url: ""
        },
        taskHoldForm: {
            hold_reason: "",
            notes: ""
        },
        taskProgressNote: "",

        // Warden Grievance Oversight & Workflow State
        wardenComplaints: [],
        wardenComplaintsLoading: false,
        wardenComplaintsTotal: 0,
        wardenComplaintsPage: 1,
        wardenComplaintFilterStatus: "all",
        wardenComplaintFilterCategory: "all",
        wardenComplaintSearch: "",
        complaintAnalytics: null,
        complaintAssignModalOpen: false,
        complaintRejectModalOpen: false,
        complaintEscalateModalOpen: false,
        complaintAssignForm: {
            assigned_to: "",
            priority: "Medium",
            deadline: "",
            internal_remarks: "",
            affects_occupancy: false
        },
        complaintRejectForm: {
            reason: ""
        },
        complaintEscalateForm: {
            reason: ""
        },

        registrationFilterRole: "all",

        // Attendance State
        attendanceSubTab: "dashboard", // "dashboard" | "mark" | "history" | "reports"
        attendanceDate: new Date().toISOString().split("T")[0],
        attendanceHostelId: "",
        attendanceBuildingId: "",
        attendanceFloorId: "",
        attendanceRoomId: "",
        attendanceSummary: { overall_attendance_percentage: 0, total_students: 0, present_count: 0, absent_count: 0 },
        attendanceMarkingStudents: [],
        attendanceRecords: [],
        attendanceRecordsTotal: 0,
        attendanceFilterStatus: "all",
        attendanceReportStartDate: new Date(Date.now() - 30 * 86400000).toISOString().split("T")[0],
        attendanceReportEndDate: new Date().toISOString().split("T")[0],
        attendanceReportData: { overall_attendance_percentage: 0, by_hostel: [], records: [] },
        attendanceCorrectionModal: {
            open: false,
            attendanceId: null,
            studentName: "",
            date: "",
            previousStatus: "",
            newStatus: "Present",
            reason: ""
        },

        // Leave & Outpass State
        leaveSubTab: "my_leaves", // "my_leaves" | "apply" | "approvals" | "outpasses" | "overdue"
        leaveApplications: [],
        leaveApplicationsTotal: 0,
        selectedLeave: null,
        leaveDetailModalOpen: false,
        leaveFilterStatus: "all",
        leaveFilterType: "all",
        newLeave: {
            leave_type: "Home Leave",
            start_date: new Date().toISOString().split("T")[0],
            end_date: new Date(Date.now() + 2 * 86400000).toISOString().split("T")[0],
            departure_time: "08:00",
            expected_return_time: "20:00",
            reason: "",
            destination: "",
            emergency_contact: "",
            guardian_contact: "",
            document_url: "",
            is_draft: false
        },
        leaveRejectModalOpen: false,
        leaveRejectReason: "",
        outpassesList: [],
        outpassesTotal: 0,
        outpassFilterStatus: "all",
        overdueOutpassesList: [],
        outpassVerifyRemarks: "",

        // Visitor Management State
        visitorSubTab: "active", // "active" | "register" | "history" | "approvals"
        activeVisitorsList: [],
        visitorLogs: [],
        visitorLogsTotal: 0,
        visitorSearch: "",
        visitorFilterStatus: "all",
        newVisitor: {
            name: "",
            phone: "",
            id_proof_type: "Aadhaar",
            id_proof_number: "",
            address: "",
            student_id: "",
            purpose: "Family Visit",
            expected_exit_time: "",
            immediate_checkin: true
        },
        verifiedVisitorStudent: null,
        verifyingVisitorStudent: false,
        visitorStudentError: "",
        actionBusy: {
            attendanceSubmit: false,
            visitorSubmit: false,
            emergencyBroadcast: false,
            assetAuditSave: false,
            witnessSubmit: false,
            atrSubmit: false
        },
        institutionalMetricLoading: false,
        hierarchyExplorerOpen: false,
        hierarchyExplorerLoading: false,
        hierarchyExplorerTree: null,
        hierarchyPath: [],
        hierarchyDrillLevel: 'institution',
        hierarchySelectedCampus: null,
        hierarchySelectedHostel: null,
        hierarchySelectedBuilding: null,
        hierarchySelectedFloor: null,
        hierarchySelectedRoom: null,
        selectedVisitor: null,
        visitorDetailModalOpen: false,
        visitorRejectModalOpen: false,
        visitorRejectReason: "",

        // Fee & Financial Management State
        feeSubTab: "invoices", // "structures" | "invoices" | "payments" | "refunds" | "challans" | "cashier" | "waivers" | "reports"
        feeStructures: [],
        invoicesList: [],
        invoicesTotal: 0,
        invoiceSearch: "",
        invoiceFilterStatus: "all",
        selectedInvoice: null,
        invoiceDetailModalOpen: false,
        feeStructureModalOpen: false,
        newInvoiceModalOpen: false,
        bulkInvoiceModalOpen: false,
        discountModalOpen: false,
        cancelInvoiceModalOpen: false,
        receiptModalOpen: false,
        activeReceipt: null,
        discountForm: { invoice_id: null, amount: "", reason: "" },
        cancelForm: { invoice_id: null, reason: "" },

        // M3.1: Bank Challans, Cashier Shift Registers & Fee Waivers State
        bankChallansList: [],
        challanModalOpen: false,
        challanReceiptModalOpen: false,
        activeChallanReceipt: null,
        challanForm: {
            invoice_id: null,
            bank_name: "State Bank of India",
            expiry_days: 14
        },
        challanVerifyModalOpen: false,
        challanVerifyForm: {
            challan_id: null,
            bank_scroll_number: "",
            paid_date: new Date().toISOString().split("T")[0],
            notes: ""
        },
        cashierShiftsList: [],
        activeCashierShift: null,
        cashierShiftModalOpen: false,
        cashierShiftForm: {
            opening_balance: 0.0,
            notes: ""
        },
        cashierCloseShiftModalOpen: false,
        cashierCloseShiftForm: {
            shift_id: null,
            actual_cash_counted: 0.0,
            notes: ""
        },
        cashierReconcileModalOpen: false,
        cashierReconcileForm: {
            shift_id: null,
            reconcile_status: "Reconciled",
            notes: ""
        },
        feeWaiversList: [],
        feeWaiverModalOpen: false,
        feeWaiverForm: {
            invoice_id: null,
            requested_amount: 0.0,
            waiver_category: "Financial_Hardship",
            justification: ""
        },
        feeWaiverDecisionModalOpen: false,
        feeWaiverDecisionForm: {
            waiver_id: null,
            decision: "Approved",
            decision_notes: ""
        },
        gatewayCheckoutModalOpen: false,
        gatewayOrderDetails: null,
        gatewayPaymentSimulating: false,

        // Payments & Refunds State
        paymentsList: [],
        paymentsTotal: 0,
        paymentSearch: "",
        paymentMethodFilter: "all",
        refundsList: [],
        refundsTotal: 0,
        recordPaymentModalOpen: false,
        reversePaymentModalOpen: false,
        requestRefundModalOpen: false,
        paymentReceiptModalOpen: false,
        activePaymentReceipt: null,
        newPayment: {
            invoice_id: null,
            amount: "",
            payment_method: "UPI",
            transaction_id: "",
            notes: ""
        },
        reversePaymentForm: {
            payment_id: null,
            reason: ""
        },
        newRefund: {
            payment_id: null,
            amount: "",
            reason: "",
            refund_method: "Bank_Transfer"
        },
        newFeeStructure: {
            name: "",
            fee_category: "Hostel Accommodation Fee",
            hostel_id: null,
            room_type: "All",
            academic_year: "2026-27",
            semester: "All",
            amount: 25000,
            payment_frequency: "Semester",
            is_mandatory: true,
            late_fine_amount: 500,
            description: ""
        },
        newInvoice: {
            student_id: 1,
            fee_structure_id: null,
            issue_date: new Date().toISOString().split('T')[0],
            due_date: new Date(Date.now() + 15 * 86400000).toISOString().split('T')[0],
            total_amount: 25000,
            discount_amount: 0,
            discount_reason: "",
            remarks: "Standard semester invoice"
        },
        bulkInvoiceForm: {
            hostel_id: 1,
            academic_year: "2026-27",
            room_type: "All",
            fee_structure_id: null,
            issue_date: new Date().toISOString().split('T')[0],
            due_date: new Date(Date.now() + 15 * 86400000).toISOString().split('T')[0],
            remarks: "Semester bulk billing"
        },

        // Financial Dashboard & Reports State
        financialDashboard: null,
        financialReportType: "collections",
        financialReportFilters: {
            start_date: "",
            end_date: "",
            payment_method: "",
            hostel_id: "",
            status: ""
        },
        financialReportData: null,
        financialReportLoading: false,

                // SA-01 Super Admin Executive Overview State
        executiveOverviewData: null,
        executiveOverviewLoading: false,
        executiveOverviewError: null,
        executiveOverviewStale: false,
        executiveLastSynced: null,
        integrityScanning: false,
        executiveFilters: {
            academic_session: "all",
            campus: "all",
            hostel_id: "all",
            department: "all",
            date_from: "",
            date_to: ""
        },

        dashboardStats: {
            hostels: { total: 1, rooms: 3, beds: 6, occupied_beds: 2, available_beds: 4, occupancy_rate: 33.3 },
            occupancy: { total_beds: 321, occupied_beds: 250, available_beds: 71, occupancy_rate: 77.9 },
            students: { total: 250, active: 250 },
            users: { total: 1744 },
            finance: { total_invoices: 0, total_invoiced: 0, total_collected: 0, outstanding_dues: 0 },
            operations: { pending_complaints: 0, pending_leaves: 0, active_visitors: 0, pending_admissions: 0, pending_maintenance: 0 },
            recent_activity: []
        },

        // Procurement & Requisitions Modal State
        selectedPO: null,
        selectedRequisition: null,
        receiveGoodsPayload: { delivery_challan_no: '', notes: '' },

        // Mess Management State
        messSubTab: "dashboard", // "dashboard" | "menus" | "subscriptions" | "attendance" | "rebates" | "recipes" | "production" | "requisitions" | "hygiene"
        messDashboardData: null,
        messMenusList: [],
        messSubscriptionsList: [],
        mealAttendanceList: [],
        messRebatesList: [],
        kitchenRecipesList: [],
        kitchenProductionLogsList: [],
        kitchenRationRequisitionsList: [],
        kitchenHygieneAuditsList: [],
        messLoading: false,
        messFilterHostelId: null,
        messFilterDate: new Date().toISOString().split("T")[0],
        messFilterMealType: "Breakfast",
        messMenuModalOpen: false,
        messSubscriptionModalOpen: false,
        mealAttendanceModalOpen: false,
        qrAttendanceModalOpen: false,
        messRebateModalOpen: false,
        kitchenRecipeModalOpen: false,
        kitchenBOMModalOpen: false,
        activeBOMResult: null,
        calculatedBOMResult: null,
        bomTargetHeadcount: 250,
        bomHeadcount: 100,
        activeRecipeForBOM: null,
        selectedRecipe: null,
        kitchenProductionModalOpen: false,
        kitchenRequisitionModalOpen: false,
        kitchenIssueModalOpen: false,
        activeIssueRequisition: null,
        kitchenHygieneModalOpen: false,

        newMessRebate: {
            student_id: null,
            start_date: new Date().toISOString().split("T")[0],
            end_date: new Date(Date.now() + 4 * 86400000).toISOString().split("T")[0],
            reason: "",
            leave_id: null,
            daily_rebate_rate_paise: null
        },

        newKitchenRecipe: {
            recipe_name: "",
            meal_type: "Lunch",
            category: "Main Course",
            diet_type: "Regular",
            base_yield_servings: 100,
            preparation_instructions: "",
            allergens: "",
            ingredients: []
        },

        newRecipeIngredient: {
            item_id: null,
            quantity_per_yield: 5.0,
            unit: "kg",
            notes: ""
        },

        newKitchenProductionLog: {
            production_date: new Date().toISOString().split("T")[0],
            meal_type: "Lunch",
            hostel_id: 1,
            expected_headcount: 250,
            actual_portions_prepared: 250,
            actual_portions_served: 242,
            leftover_portions: 8,
            food_waste_kg: 2.5,
            supervisor_notes: ""
        },

        newKitchenRequisition: {
            requisition_date: new Date().toISOString().split("T")[0],
            meal_type: "Lunch",
            hostel_id: 1,
            shift: "Morning Prep",
            remarks: "",
            items: []
        },

        newRequisitionItem: {
            item_id: null,
            requested_quantity: 10.0,
            unit: "kg",
            notes: ""
        },

        newKitchenHygieneAudit: {
            audit_date: new Date().toISOString().split("T")[0],
            hostel_id: 1,
            cleanliness_score: 92,
            food_storage_score: 90,
            pest_control_status: "Compliant",
            staff_hygiene_score: 90,
            temperature_logs_compliant: true,
            observations: "",
            corrective_actions_required: ""
        },

        newMessMenu: {
            hostel_id: 1,
            meal_date: new Date().toISOString().split("T")[0],
            meal_type: "Breakfast",
            title: "",
            description: "",
            items: "",
            start_time: "07:30",
            end_time: "09:30",
            is_published: true,
            audit_reason: "Standard daily meal menu"
        },

        newMessSubscription: {
            student_id: null,
            plan_type: "Monthly",
            start_date: new Date().toISOString().split("T")[0],
            end_date: new Date(Date.now() + 30 * 86400000).toISOString().split("T")[0],
            dietary_preference: "Vegetarian",
            monthly_rate: 3500.0,
            auto_generate_invoice: true
        },

        newMealAttendance: {
            student_id: null,
            hostel_id: 1,
            meal_date: new Date().toISOString().split("T")[0],
            meal_type: "Breakfast",
            verification_method: "Manual",
            remarks: "Verified by mess staff"
        },

        qrMealAttendance: {
            qr_token: "",
            hostel_id: 1,
            meal_date: new Date().toISOString().split("T")[0],
            meal_type: "Breakfast"
        },

        // Inventory & Stock Management State
        inventorySubTab: "dashboard", // "dashboard" | "items" | "inward" | "outward" | "suppliers" | "purchase_orders"
        inventoryDashboardData: null,
        inventoryCategoriesList: [],
        suppliersList: [],
        inventoryItemsList: [],
        inventoryTransactionsList: [],
        purchaseOrdersList: [],
        inventoryLoading: false,
        inventoryFilterCategory: null,
        inventoryFilterStatus: null,
        inventorySearchTerm: "",
        inventoryItemModalOpen: false,
        stockInwardModalOpen: false,
        stockOutwardModalOpen: false,
        stockAdjustmentModalOpen: false,
        supplierModalOpen: false,
        purchaseOrderModalOpen: false,
        receiveGoodsModalOpen: false,
        activeReceivePO: null,

        newPurchaseOrder: {
            supplier_id: null,
            hostel_id: 1,
            order_date: new Date().toISOString().split("T")[0],
            expected_delivery_date: new Date(Date.now() + 5 * 86400000).toISOString().split("T")[0],
            delivery_address: "Hostel Main Kitchen & Provisions Store",
            terms_and_conditions: "Payment upon 3-way matching and verification within 30 days",
            tax_amount_paise: 0,
            items: []
        },

        newPOItem: {
            item_id: null,
            ordered_quantity: 50.0,
            unit_price_paise: 12000,
            unit: "kg"
        },

        newGoodsReceipt: {
            invoice_reference: "",
            notes: "Goods received and weighed",
            received_items: []
        },

        newInventoryItem: {
            item_code: "",
            name: "",
            category_id: 1,
            unit: "kg",
            quantity_in_stock: 0.0,
            min_reorder_level: 10.0,
            max_threshold: 100.0,
            unit_price: 0.0,
            supplier_id: null,
            location: "Main Store Room",
            expiry_date: "",
            status: "Active"
        },

        newStockInward: {
            item_id: null,
            quantity: 1.0,
            unit_price: 0.0,
            supplier_id: null,
            invoice_ref: "",
            location: "Main Store Room",
            remarks: "Routine stock procurement inward"
        },

        newStockOutward: {
            item_id: null,
            quantity: 1.0,
            department: "Mess Kitchen",
            issued_to: "Head Chef",
            remarks: "Daily meal prep consumption"
        },

        newStockAdjustment: {
            item_id: null,
            adjustment_type: "Wastage",
            quantity_change: -1.0,
            reason: "Audit discrepancy adjustment",
            from_location: "Main Store Room",
            to_location: ""
        },

        newSupplier: {
            name: "",
            code: "",
            contact_person: "",
            phone: "",
            email: "",
            address: "",
            tax_id: "",
            category: "Food & Groceries",
            is_active: true
        },


        // M4.1 Security & Surveillance State
        gateEntriesList: [],
        securityIncidentsList: [],
        nightPatrolsList: [],
        visitorBlacklistList: [],
        emergencySOSList: [],
        emergencyBroadcastsList: [],
        gateEntryModalOpen: false,
        newGateEntry: {
            entry_type: "Vehicle",
            driver_or_person_name: "",
            contact_phone: "",
            vehicle_number: "",
            company_or_agency: "",
            purpose: "",
            destination_hostel_id: 1,
            gate_number: "Main Gate",
            remarks: ""
        },
        gateExitModalOpen: false,
        selectedGateEntry: null,
        gateExitRemarks: "",
        securityIncidentModalOpen: false,
        newSecurityIncident: {
            incident_category: "Theft",
            title: "",
            description: "",
            location_hostel_id: 1,
            specific_location: "",
            incident_time: new Date().toISOString().slice(0, 16),
            severity: "Medium"
        },
        securityActionModalOpen: false,
        selectedSecurityIncident: null,
        securityActionPayload: {
            action: "Investigate",
            findings: "",
            corrective_action: ""
        },
        nightPatrolModalOpen: false,
        newNightPatrol: {
            patrol_date: new Date().toISOString().split("T")[0],
            shift: "Night_1",
            route_name: "Perimeter Outer Wall",
            checkpoint_name: "Checkpoint Alpha",
            status: "Normal",
            observations: ""
        },
        blacklistModalOpen: false,
        newBlacklist: {
            visitor_name: "",
            phone: "",
            id_proof_number: "",
            reason_for_ban: ""
        },
        emergencySOSModalOpen: false,
        newEmergencySOS: {
            alarm_type: "Medical_Emergency",
            location_hostel_id: 1,
            specific_location: "",
            details: ""
        },
        emergencySOSActionModalOpen: false,
        selectedSOSAlarm: null,
        emergencySOSActionPayload: {
            action: "Dispatch",
            response_notes: ""
        },
        emergencyBroadcastModalOpen: false,
        newEmergencyBroadcast: {
            title: "",
            message: "",
            severity: "Urgent",
            target_scope: "Campus_Wide",
            target_hostel_id: null,
            broadcast_channels: "In-App,Web-Push"
        },

        // M4.1 Medical & Healthcare State
        medicalSubTab: "opd", // "opd" | "certificates" | "profiles"
        clinicOPDVisitsList: [],
        sickLeaveCertificatesList: [],
        studentMedicalProfile: null,
        clinicOPDModalOpen: false,
        newClinicOPD: {
            student_id: null,
            visit_date: new Date().toISOString().split("T")[0],
            vitals_bp: "120/80",
            vitals_pulse: 75,
            vitals_temp_f: 98.6,
            vitals_spo2: 99,
            symptoms: "",
            diagnosis: "",
            prescription: "",
            doctor_notes: "",
            requires_bed_rest: false,
            bed_rest_days: 0,
            follow_up_date: null,
            dispensations: []
        },
        sickLeaveCertModalOpen: false,
        newSickLeaveCert: {
            opd_visit_id: null,
            student_id: null,
            leave_request_id: null,
            recommended_start_date: new Date().toISOString().split("T")[0],
            recommended_end_date: "",
            diagnosis_summary: "",
            hospital_admit: false
        },
        medicalProfileModalOpen: false,
        medicalProfileForm: {
            student_id: null,
            blood_group: "B+",
            known_allergies: "",
            chronic_conditions: "",
            emergency_contact_name: "",
            emergency_contact_phone: "",
            current_medications: "",
            dietary_restrictions: "",
            insurance_policy_no: ""
        },
        // M4.2 Facility Operations & Sports State
        facilitySubTab: 'preventive', // 'preventive' | 'assets' | 'spares' | 'housekeeping' | 'laundry' | 'transport' | 'sports'
        pmSchedulesList: [],
        pmScheduleModalOpen: false,
        pmScheduleForm: { title: '', category: 'Electrical', frequency: 'Monthly', hostel_id: 1, next_due_date: new Date().toISOString().split("T")[0], assigned_specialist_id: null },
        roomAssetAuditsList: [],
        roomAssetAuditModalOpen: false,
        roomAssetAuditMode: 'create',
        editingRoomAssetAuditId: null,
        roomAssetAuditViewModalOpen: false,
        selectedRoomAssetAudit: null,
        roomAssetAuditForm: { room_id: 1, audit_date: new Date().toISOString().split("T")[0], fan_condition: 'Good', lights_condition: 'Good', switches_condition: 'Good', furniture_condition: 'Good', plumbing_condition: 'Good', overall_rating: 'Good', repair_job_created: false, notes: '' },
        sparePartsList: [],
        sparePartModalOpen: false,
        sparePartForm: { part_name: '', trade_category: 'Electrical', stock_quantity: 10, unit_cost_paise: 25000, reorder_level: 5, unit_of_measure: 'Units' },
        partConsumptionModalOpen: false,
        partConsumptionForm: { task_id: 1, part_id: null, quantity: 1 },
        housekeepingLogsList: [],
        housekeepingLogModalOpen: false,
        housekeepingLogForm: { hostel_id: 1, area_type: 'Student_Room', room_id: 1, area_name: 'Room 101 Daily Cleaning', assigned_cleaner_id: null, cleaning_date: new Date().toISOString().split("T")[0], cleaning_shift: 'Morning' },
        housekeepingInspectModalOpen: false,
        selectedHousekeepingLog: null,
        housekeepingInspectForm: { cleanliness_rating: 5, status: 'Inspected', inspection_notes: 'Thoroughly sanitized' },
        roomTurnaroundsList: [],
        roomTurnaroundModalOpen: false,
        roomTurnaroundForm: { room_id: 1, turnaround_stage: 'Ready_For_Allocation', is_sanitized: true, readiness_date: new Date().toISOString().split("T")[0] },
        laundryBatchesList: [],
        laundryBatchModalOpen: false,
        laundryBatchForm: { student_id: null, hostel_id: 1, piece_count: 5, weight_kg: 2.5, special_care_items: '' },
        linenInventoryList: [],
        linenInventoryModalOpen: false,
        linenInventoryForm: { hostel_id: 1, linen_type: 'Bedsheet', total_stock: 100, issued_to_students: 80, in_laundry: 15, condemned_damaged: 5 },
        campusVehiclesList: [],
        campusVehicleModalOpen: false,
        campusVehicleForm: { vehicle_number: '', vehicle_model: '', vehicle_type: 'Electric_Shuttle', seating_capacity: 25, fuel_type: 'Electric', assigned_driver_id: null, fitness_expiry_date: '2028-12-31', insurance_expiry_date: '2027-12-31' },
        transportRoutesList: [],
        transportRouteModalOpen: false,
        transportRouteForm: { route_name: '', origin: 'Main Gate', destination: 'Academic Block', scheduled_departure: '08:00', frequency: 'Daily', assigned_vehicle_id: null },
        transportRequisitionsList: [],
        transportRequisitionModalOpen: false,
        transportRequisitionForm: { purpose_or_event: '', destination: '', travel_date: new Date().toISOString().split("T")[0], departure_time: '08:00', estimated_return_time: '18:00', passenger_count: 10, assigned_vehicle_id: null },
        transportRequisitionActionModalOpen: false,
        selectedTransportRequisition: null,
        transportRequisitionActionForm: { status: 'Approved', assigned_vehicle_id: null, approval_remarks: 'Approved for institutional travel' },
        sportsEquipmentList: [],
        sportsEquipmentModalOpen: false,
        sportsEquipmentForm: { name: '', sport_category: 'Cricket', total_quantity: 10, available_quantity: 10, condition_status: 'Good' },
        sportsIssuancesList: [],
        sportsIssuanceModalOpen: false,
        sportsIssuanceForm: { equipment_id: null, student_id: null, quantity: 1, expected_return_at: new Date(Date.now() + 86400000).toISOString() },
        sportsReturnModalOpen: false,
        selectedSportsIssuance: null,
        sportsReturnForm: { return_condition: 'Good', penalty_fine_paise: 0 },
        sportsBookingsList: [],
        sportsBookingModalOpen: false,
        sportsBookingForm: { facility_name: 'Badminton_Court_A', student_id: null, booking_date: new Date().toISOString().split("T")[0], start_slot: '18:00', end_slot: '19:00', player_count: 2 },

        // M5.1 Unified Workflow, Grievance Redressal & No-Dues Clearance State
        workflowSubTab: 'grievances', // 'grievances' | 'hearings' | 'nodues' | 'escalations'
        grievancesList: [],
        grievanceModalOpen: false,
        grievanceForm: {
            complainant_type: 'Student',
            student_id: null,
            category: 'Ragging_Harassment',
            subject: '',
            description: '',
            priority: 'Medium',
            is_anonymous: false
        },
        hearingModalOpen: false,
        hearingForm: {
            grievance_id: null,
            hearing_date: new Date().toISOString().split("T")[0],
            hearing_time: '14:00',
            venue_or_meeting_link: 'Main Committee Room',
            committee_members_summary: '',
            hearing_notes: '',
            complainant_present: true,
            accused_present: true
        },
        witnessModalOpen: false,
        witnessForm: {
            grievance_id: null,
            witness_name: '',
            witness_role: 'Peer Resident',
            statement_text: ''
        },
        atrModalOpen: false,
        atrModalMode: 'add',
        selectedGrievanceForATR: null,
        grievanceDetailModalOpen: false,
        selectedGrievanceDetails: null,
        grievanceWitnessesList: [],
        grievanceATRsList: [],
        atrForm: {
            id: null,
            grievance_id: null,
            investigation_findings: '',
            disciplinary_verdict: 'Warning',
            fine_amount_paise: 0,
            action_summary: '',
            evidence_summary: '',
            investigation_completed: false,
            conclude_immediately: false,
            closure_remarks: ''
        },
        appealModalOpen: false,
        selectedGrievanceForAppeal: null,
        appealForm: {
            grievance_id: null,
            appeal_reason: '',
            escalated_to_tier: 'Tier_2_Dean_DSW'
        },
        appealReviewModalOpen: false,
        selectedAppeal: null,
        appealReviewForm: {
            appeal_id: null,
            status: 'Upheld',
            review_verdict: ''
        },
        noDuesList: [],
        noDuesModalOpen: false,
        noDuesForm: {
            student_id: null,
            academic_year: '2026-2027',
            reason: 'Graduation'
        },
        noDuesSignOffModalOpen: false,
        selectedNoDuesRequest: null,
        selectedDepartmentForSignOff: 'Library',
        noDuesSignOffForm: {
            status: 'Cleared',
            dues_amount_paise: 0,
            clearance_remarks: ''
        },
        slaEscalationsList: [],
        slaEscalationModalOpen: false,
        slaEscalationForm: {
            entity_type: 'Grievance',
            entity_id: null,
            escalated_to_tier: 'Tier_2_Dean_DSW',
            trigger_reason: 'SLA_Breached_Timer'
        },

        async init() {
            // Load authorized hostels for warden registrations and room allocations
            this.loadAuthorizedHostels();

            // Apply stored theme
            if (this.darkMode) {
                document.documentElement.classList.add("dark");
            } else {
                document.documentElement.classList.remove("dark");
            }

            // Keyboard shortcut for search
            window.addEventListener("keydown", (e) => {
                if ((e.ctrlKey || e.metaKey) && e.key === "k") {
                    e.preventDefault();
                    this.searchModalOpen = !this.searchModalOpen;
                }
                if (e.key === "Escape") {
                    this.searchModalOpen = false;
                    this.notificationOpen = false;
                    this.userMenuOpen = false;
                    this.mobileMenuOpen = false;
                }
            });

            // Sliding top accent indicator & smooth horizontal centering for subsection navbars
            const syncSubnavSlider = (nav) => {
                if (!nav || nav.offsetParent === null) return;
                const activeBtn = nav.querySelector(".hms-subtab-btn.hms-subtab-active");
                if (!activeBtn) return;
                let slider = nav.querySelector(".hms-subnav-slider");
                if (!slider) {
                    slider = document.createElement("span");
                    slider.className = "hms-subnav-slider";
                    slider.setAttribute("aria-hidden", "true");
                    nav.prepend(slider);
                }
                nav.classList.add("has-slider");
                const w = Math.max(36, Math.round(activeBtn.offsetWidth * 0.54));
                const x = Math.round(activeBtn.offsetLeft + (activeBtn.offsetWidth - w) / 2);
                const danger = activeBtn.classList.contains("bg-rose-600") ? "1" : "0";
                if (slider.dataset.x === String(x) && slider.dataset.w === String(w) && slider.dataset.d === danger) return;
                slider.dataset.x = String(x);
                slider.dataset.w = String(w);
                slider.dataset.d = danger;
                slider.classList.toggle("is-danger", danger === "1");
                slider.style.width = `${w}px`;
                slider.style.transform = `translate3d(${x}px, 0, 0)`;
            };
            const syncAllSubnavs = () => {
                requestAnimationFrame(() => {
                    document.querySelectorAll(".hms-footer-subnav").forEach(syncSubnavSlider);
                });
            };
            document.addEventListener("click", (e) => {
                const subBtn = e.target.closest(".hms-footer-subnav .hms-subtab-btn");
                if (subBtn) {
                    subBtn.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
                    if (e.detail > 0) subBtn.blur();
                }
                syncAllSubnavs();
            });
            window.addEventListener("resize", syncAllSubnavs);
            const subnavObserver = new MutationObserver(syncAllSubnavs);
            const mainEl = document.getElementById("main-content");
            if (mainEl) {
                subnavObserver.observe(mainEl, { attributes: true, attributeFilter: ["class", "style"], subtree: true });
            }
            syncAllSubnavs();

            await this.fetchHealth();
            this.healthCheckInterval = setInterval(() => {
                if (typeof document !== 'undefined' && document.hidden) return;
                this.fetchHealth();
            }, 25000);
            await this.loadRoles();

            // Real-Time Cross-Tab Registration Approvals Synchronization
            if (window.BroadcastChannel) {
                try {
                    this.regSyncChannel = new BroadcastChannel('hms_registrations_sync');
                    this.regSyncChannel.onmessage = (event) => {
                        if (this.isAuthenticated) {
                            this.loadPendingRegistrations(true);
                            if (this.activeRoleView === 'warden' || this.activeRoleView === 'super_admin') {
                                this.loadDashboardStats();
                            }
                        }
                    };
                } catch (_) {}
            }
            window.addEventListener('storage', (e) => {
                if (e.key === 'hms_last_reg_sync' && this.isAuthenticated) {
                    this.loadPendingRegistrations(true);
                    if (this.activeRoleView === 'warden' || this.activeRoleView === 'super_admin') {
                        this.loadDashboardStats();
                    }
                }
            });

            // Active Queue Auto-Sync: Poll safely every 30 seconds only if tab is visible
            setInterval(() => {
                if (typeof document !== 'undefined' && document.hidden) return;
                if (this.isAuthenticated && this.activeSection === 'registrations') {
                    this.loadPendingRegistrations(true);
                }
            }, 30000);
        },

        toggleDarkMode() {
            this.darkMode = !this.darkMode;
            if (this.darkMode) {
                document.documentElement.classList.add("dark");
                localStorage.setItem("hms_theme", "dark");
                this.showToast("Dark mode enabled", "info");
            } else {
                document.documentElement.classList.remove("dark");
                localStorage.setItem("hms_theme", "light");
                this.showToast("Light mode enabled", "info");
            }
        },

        toggleSidebar() {
            this.sidebarCollapsed = !this.sidebarCollapsed;
        },

        toggleMobileMenu() {
            this.mobileMenuOpen = !this.mobileMenuOpen;
        },

        formatToastMessage(message) {
            if (typeof message === "string") return message;
            if (message instanceof Error) return message.message || "Unexpected error.";
            if (window.API && typeof window.API.formatErrorDetail === "function") {
                return window.API.formatErrorDetail(message, "Action could not be completed.");
            }
            try { return JSON.stringify(message); } catch (_) { return String(message); }
        },

        validatePhone10(value, label = "Phone number", required = true) {
            const raw = String(value || "").trim();
            if (!raw) {
                if (!required) return null;
                throw new Error(`${label} is required. Please provide a 10-digit numeric number.`);
            }
            if (!/^\d+$/.test(raw)) {
                throw new Error(`${label} must contain only numeric digits (0-9).`);
            }
            if (raw.length !== 10) {
                throw new Error(`${label} must be exactly 10 digits. Provided: ${raw.length} digits.`);
            }
            return raw;
        },

        showToast(message, type = "info") {
            const safeMsg = this.formatToastMessage(message);
            const id = Date.now() + Math.random();
            this.toasts.push({ id, message: safeMsg, type });
            if (window.HMSComponents && typeof window.HMSComponents.announceToScreenReader === "function") {
                window.HMSComponents.announceToScreenReader(safeMsg, type === "error" ? "assertive" : "polite");
            }
            setTimeout(() => {
                this.toasts = this.toasts.filter(t => t.id !== id);
            }, 3500);
        },

        removeToast(id) {
            this.toasts = this.toasts.filter(t => t.id !== id);
        },

        get unreadNotificationCount() {
            return this.notifications.filter(n => n.unread).length;
        },

        markNotificationsRead() {
            this.notifications.forEach(n => n.unread = false);
            this.showToast("All notifications marked as read", "success");
        },

        get breadcrumbs() {
            const crumbs = [{ label: "Home", section: "welcome" }];
            if (this.activeSection === "welcome") {
                crumbs.push({ label: "Overview", section: "welcome" });
            } else if (this.activeSection === "login") {
                crumbs.push({ label: "Stakeholder Sign In", section: "login" });
            } else if (this.activeSection === "dashboard") {
                const currentPreset = this.rolePresets.find(p => p.role === this.activeRoleView);
                crumbs.push({ label: "Stakeholder Portal", section: "dashboard" });
                crumbs.push({ label: currentPreset ? currentPreset.label : "Dashboard", section: "dashboard" });
            } else if (this.activeSection === "allocations") {
                crumbs.push({ label: "Room Allocations", section: "allocations" });
            } else if (this.activeSection === "attendance") {
                crumbs.push({ label: "Attendance Management", section: "attendance" });
            } else if (this.activeSection === "leaves") {
                crumbs.push({ label: "Leaves & Outpass", section: "leaves" });
            } else if (this.activeSection === "visitors") {
                crumbs.push({ label: "Visitor Management", section: "visitors" });
            } else if (this.activeSection === "finance") {
                crumbs.push({ label: "Fee & Financials", section: "finance" });
            } else if (this.activeSection === "mess") {
                crumbs.push({ label: "Mess & Dining", section: "mess" });
            } else if (this.activeSection === "inventory") {
                crumbs.push({ label: "Inventory & Stock", section: "inventory" });
            } else if (this.activeSection === "medical") {
                crumbs.push({ label: "Clinic & Healthcare", section: "medical" });
            } else if (this.activeSection === "facility") {
                crumbs.push({ label: "Facility Ops & Sports", section: "facility" });
            } else if (this.activeSection === "workflow" || this.activeSection === "grievance") {
                crumbs.push({ label: "Grievances & Clearances", section: "workflow" });
            } else if (this.activeSection === "announcements") {
                crumbs.push({ label: "Announcements", section: "announcements" });
            } else if (this.activeSection === "registrations") {
                crumbs.push({ label: "Registration Approvals", section: "registrations" });
            } else if (this.activeSection === "admin") {
                crumbs.push({ label: "System Administration", section: "admin" });
            }
            return crumbs;
        },

        async fetchHealth() {
            const result = await window.API.checkHealth();
            if (result && result.status) {
                this.systemHealth = result;
            }
        },

        async checkCurrentSession() {
            try {
                const user = await window.API.getMe();
                if (user) {
                    this.onAuthenticated(user);
                }
            } catch (e) {
                this.currentUser = null;
                this.isAuthenticated = false;
            }
        },

        async loadRoles() {
            try {
                this.rolesList = await window.API.getRoles();
            } catch (e) {
                this.rolesList = [];
            }
        },

        
        async quickDemoLogin(roleKey) {
            const preset = this.rolePresets.find(p => p.role === roleKey);
            if (!preset) return;
            this.loginCredentials.username = preset.username;
            this.loginCredentials.password = "Password123!";
            this.loginError = "";
            try {
                this.loginLoading = true;
                const authData = await window.API.login(this.loginCredentials.username, this.loginCredentials.password);
                this.onAuthenticated(authData.user);
                this.activeRoleView = roleKey;
                this.navigateTo("dashboard");
                this.showToast(`Logged in as ${preset.label}`, "success");
            } catch (err) {
                this.loginError = err.message || "Login failed";
                this.showToast(this.loginError, "error");
            } finally {
                this.loginLoading = false;
            }
        },
selectPreset(preset) {
            this.loginCredentials.username = preset.username;
            this.loginCredentials.password = "Password123!";
            this.loginError = "";
            this.loginNotice = `Loaded credentials for ${preset.label} (${preset.username})`;
        },

        async loadAuthorizedHostels() {
            try {
                this.authorizedHostelsList = await window.API.getAuthorizedHostels();
            } catch (err) {
                console.warn("Could not load authorized hostels:", err);
            }
        },

        openChangePasswordModal() {
            this.changePasswordForm = {
                current_password: '',
                new_password: '',
                confirm_password: '',
                show_current: false,
                show_new: false,
                show_confirm: false
            };
            this.changePasswordModalOpen = true;
        },

        async submitChangePassword() {
            const cur = (this.changePasswordForm.current_password || '').trim();
            const np = (this.changePasswordForm.new_password || '').trim();
            const cp = (this.changePasswordForm.confirm_password || '').trim();

            if (!cur) {
                this.showToast("Please enter your current password.", "warning");
                return;
            }
            if (np.length < 8) {
                this.showToast("New password must be at least 8 characters long.", "warning");
                return;
            }
            if (np !== cp) {
                this.showToast("New password and confirmation do not match.", "warning");
                return;
            }

            this.changePasswordLoading = true;
            try {
                const res = await window.API.changePassword(cur, np);
                this.showToast(res.message || "Password updated successfully! Your credentials have been saved.", "success");
                this.changePasswordModalOpen = false;
                this.changePasswordForm = {
                    current_password: '',
                    new_password: '',
                    confirm_password: '',
                    show_current: false,
                    show_new: false,
                    show_confirm: false
                };
            } catch (err) {
                this.showToast(err.message || "Failed to change password. Please verify your current password.", "error");
            } finally {
                this.changePasswordLoading = false;
            }
        },
        async handleLogin() {
            this.loginLoading = true;
            this.loginError = "";
            this.loginNotice = "";

            try {
                const authData = await window.API.login(
                    this.loginCredentials.username,
                    this.loginCredentials.password
                );
                this.onAuthenticated(authData.user);
                this.navigateTo("dashboard");
                this.showToast(`Welcome back, ${authData.user.first_name}!`, "success");
            } catch (err) {
                this.loginError = err.message || "Invalid credentials or account locked.";
                this.showToast(this.loginError, "error");
            } finally {
                this.loginLoading = false;
            }
        },

        onAuthenticated(user) {
            this.currentUser = user;
            this.isAuthenticated = true;
            this.userRoles = user.roles || [];
            this.userPermissions = user.permissions || [];
            this.isolationTestResult = null;

            // Automatically set the active role dashboard to user's primary role before loading stats
            if (this.userRoles.length > 0) {
                this.activeRoleView = this.userRoles[0];
            } else {
                this.activeRoleView = "student";
            }

            this.loadDashboardStats();
            this.loadPendingRegistrations();
            this.loadAnnouncements();
            if (this.activeRoleView === "student") {
                this.loadMyStudentProfile();
                this.loadMyComplaints();
                this.loadMyAttendance();
            } else if (this.activeRoleView === "parent_guardian") {
                this.loadGuardianPortalDashboard();
            } else if (this.activeRoleView === "super_admin") {
                this.loadExecutiveOverview();
                this.loadUsers();
            } else if (this.activeRoleView === "hostel_admin") {
                this.loadUsers();
            }
        },

                async loadExecutiveOverview(bypassCache = false) {
            this.executiveOverviewLoading = true;
            this.executiveOverviewError = null;
            try {
                const data = await window.API.getExecutiveOverview(this.executiveFilters, bypassCache);
                if (data) {
                    this.executiveOverviewData = data;
                    this.executiveLastSynced = new Date().toLocaleTimeString();
                    this.executiveOverviewStale = false;
                    if (data.institution_overview) {
                        this.dashboardStats.hostels.total = data.institution_overview.hostels;
                        this.dashboardStats.hostels.rooms = data.institution_overview.rooms;
                        this.dashboardStats.hostels.beds = data.institution_overview.beds;
                        this.dashboardStats.hostels.occupied_beds = data.kpi_grid ? data.kpi_grid.hostels.occupied_beds : 0;
                        this.dashboardStats.hostels.available_beds = data.kpi_grid ? data.kpi_grid.hostels.available_beds : 0;
                        this.dashboardStats.hostels.occupancy_rate = data.kpi_grid ? data.kpi_grid.hostels.occupancy_rate_pct : 0;
                        this.dashboardStats.students.total = data.institution_overview.students;
                        this.dashboardStats.students.active = data.institution_overview.students_active;
                        this.dashboardStats.users.total = data.institution_overview.users;
                    }
                }
            } catch (err) {
                console.error("Error loading executive overview:", err);
                this.executiveOverviewError = err.message || "Failed to load executive overview.";
                this.executiveOverviewStale = true;
            } finally {
                this.executiveOverviewLoading = false;
            }
        },

        applyExecutiveFilter(key, value) {
            this.executiveFilters[key] = value;
            this.loadExecutiveOverview(true);
        },

        resetExecutiveFilters() {
            this.executiveFilters = {
                academic_session: "2026-27",
                campus: "all",
                hostel_id: "all",
                department: "all",
                date_from: "",
                date_to: ""
            };
            this.loadExecutiveOverview(true);
        },

        async openInstitutionalMetricDetail(type, extraParams = {}) {
            this.institutionalMetricSearch = '';
            const metaMap = {
                campuses: { subtitle: 'Live Registered Institutional Campuses', icon: 'fa-city text-blue-600' },
                hostels: { subtitle: 'Live Residential Hostel Facilities & Occupancy', icon: 'fa-hotel text-indigo-600' },
                buildings: { subtitle: 'Live Residential Buildings & Blocks', icon: 'fa-building text-emerald-600' },
                departments: { subtitle: 'Live Functional Divisions & Staffing', icon: 'fa-sitemap text-purple-600' },
                floors: { subtitle: 'Live Hostel Living Floors', icon: 'fa-layer-group text-cyan-600' },
                rooms: { subtitle: 'Live Residential Rooms Inventory', icon: 'fa-door-open text-amber-600' },
                beds: { subtitle: 'Live Bed Inventory & Occupants', icon: 'fa-bed text-violet-600' },
                students: { subtitle: 'Live Registered Resident Students', icon: 'fa-user-graduate text-emerald-600' },
                staff: { subtitle: 'Live Institutional Staff Accounts', icon: 'fa-user-tie text-indigo-600' },
                users: { subtitle: 'Live System User Accounts', icon: 'fa-id-badge text-rose-600' },
                dashboards: { subtitle: 'Live Stakeholder Roles & Active Dashboards', icon: 'fa-gauge text-amber-600' }
            };
            const m = metaMap[type] || { subtitle: 'Live Institutional Database Records', icon: 'fa-database text-brand-600' };
            this.selectedInstitutionalMetric = {
                type,
                title: 'Loading...',
                subtitle: m.subtitle,
                icon: m.icon,
                count: '...',
                headers: [],
                rows: []
            };
            this.institutionalMetricModalOpen = true;
            this.institutionalMetricLoading = true;
            try {
                const res = await window.API.getInstitutionDetail(type, extraParams);
                this.selectedInstitutionalMetric = {
                    type: res.type || type,
                    title: res.title || 'Institutional Details',
                    subtitle: m.subtitle,
                    icon: m.icon,
                    count: res.count || `${(res.rows || []).length} Records`,
                    headers: res.headers || [],
                    rows: res.rows || []
                };
            } catch (err) {
                this.showToast(`Failed to load ${type}: ${err.message}`, "error");
            } finally {
                this.institutionalMetricLoading = false;
            }
        },

        async openHierarchyExplorer() {
            this.hierarchyExplorerOpen = true;
            this.hierarchyDrillLevel = 'institution';
            this.hierarchyPath = [];
            this.hierarchySelectedCampus = null;
            this.hierarchySelectedHostel = null;
            this.hierarchySelectedBuilding = null;
            this.hierarchySelectedFloor = null;
            this.hierarchySelectedRoom = null;
            this.hierarchyExplorerLoading = true;
            try {
                const res = await window.API.getInfrastructureHierarchy();
                this.hierarchyExplorerTree = res.hierarchy || res;
                if (this.hierarchyExplorerTree) {
                    this.hierarchyPath = [this.hierarchyExplorerTree];
                }
            } catch (err) {
                this.showToast(`Failed to load hierarchy: ${err.message}`, "error");
            } finally {
                this.hierarchyExplorerLoading = false;
            }
        },
        get hierarchyActiveNode() {
            if (this.hierarchyPath && this.hierarchyPath.length > 0) {
                return this.hierarchyPath[this.hierarchyPath.length - 1];
            }
            return this.hierarchyExplorerTree || null;
        },
        enterHierarchyNode(node) {
            if (!node) return;
            this.hierarchyPath = [...(this.hierarchyPath || []), node];
        },
        drillHierarchyTo(index) {
            if (!this.hierarchyPath) return;
            this.hierarchyPath = this.hierarchyPath.slice(0, index + 1);
        },

        async runLiveDatabaseIntegrityScan() {
            this.integrityScanning = true;
            try {
                const res = await window.API.request("/api/v1/metrics/integrity/verify", { method: "POST" });
                if (res && res.status === "success") {
                    this.showToast(res.message || "Database integrity scan completed.", "success");
                } else {
                    this.showToast("Integrity scan reported diagnostic alert.", "warning");
                }
                await this.loadExecutiveOverview(true);
            } catch (err) {
                console.error("Integrity scan failed:", err);
                this.showToast("Integrity scan failed: " + (err.message || "Network error"), "error");
            } finally {
                this.integrityScanning = false;
            }
        },

        async loadDashboardStats() {
            // Update active dashboard group
            const dashInfo = this.resolveDashboardGroup(this.activeRoleView);
            this.activeDashboardGroup = dashInfo.id;

            if (this.activeRoleView === 'super_admin') {
                this.loadExecutiveOverview();
            }

            // Auto-configure trade filter for maintenance technicians
            if (this.activeRoleView === "electrician") {
                this.activeTradeFilter = "electrical";
            } else if (this.activeRoleView === "plumber") {
                this.activeTradeFilter = "plumbing";
            } else if (this.activeRoleView === "carpenter") {
                this.activeTradeFilter = "carpentry";
            } else if (!["maintenance_staff", "electrician", "plumber", "carpenter"].includes(this.activeRoleView)) {
                this.activeTradeFilter = "all";
            }

            try {
                const stats = await window.API.getDashboardStats();
                if (stats) {
                    this.dashboardStats = {
                        ...this.dashboardStats,
                        ...stats,
                        hostels: { ...(this.dashboardStats.hostels || {}), ...(stats.hostels || {}) },
                        occupancy: { ...(this.dashboardStats.occupancy || {}), ...(stats.occupancy || {}) },
                        students: { ...(this.dashboardStats.students || {}), ...(stats.students || {}) },
                        finance: { ...(this.dashboardStats.finance || {}), ...(stats.finance || {}) },
                        operations: { ...(this.dashboardStats.operations || {}), ...(stats.operations || {}) }
                    };
                }
            } catch (e) {
                // Keep default seeded metrics
            }
        },

        async loadAdminDepartments() {
            this.departmentsLoading = true;
            try {
                const [depts, analytics] = await Promise.all([
                    window.API.getDepartmentsRegistry().catch(() => []),
                    window.API.getDepartmentAnalyticsSummary().catch(() => null)
                ]);
                this.departmentsList = Array.isArray(depts) ? depts : (depts?.items || []);
                this.deptAnalyticsSummary = analytics;
                if (!this.selectedDepartmentId && this.departmentsList.length > 0) {
                    this.selectedDepartmentId = this.departmentsList[0].id;
                }
                await this.loadDepartmentSuite();
            } catch (err) {
                console.warn("Departments load error:", err.message);
                this.departmentsList = [];
            } finally {
                this.departmentsLoading = false;
            }
        },

        async selectDepartment(deptId) {
            this.selectedDepartmentId = deptId;
            await this.loadDepartmentSuite();
        },

        async loadDepartmentSuite() {
            if (!this.selectedDepartmentId) return;
            this.deptSuiteLoading = true;
            try {
                this.selectedDepartment = this.departmentsList.find(d => d.id === this.selectedDepartmentId) || null;
                const deptId = this.selectedDepartmentId;
                const [summary, tasks, approvals, requests, staff, leadership, resp, resources, announcements, docs] = await Promise.all([
                    window.API.getDepartmentOperationsSummary(deptId).catch(() => null),
                    window.API.getDepartmentTasks(deptId).catch(() => ({ tasks: [] })),
                    window.API.getDepartmentApprovals(deptId).catch(() => ({ approvals: [] })),
                    window.API.getDepartmentRequests(deptId).catch(() => ({ requests: [] })),
                    window.API.getDepartmentStaff(deptId).catch(() => []),
                    window.API.getDepartmentLeadership(deptId).catch(() => []),
                    window.API.getDepartmentResponsibilities(deptId).catch(() => []),
                    window.API.getDepartmentResources(deptId).catch(() => []),
                    window.API.getDepartmentAnnouncements(deptId).catch(() => []),
                    window.API.getDepartmentDocuments(deptId).catch(() => [])
                ]);
                this.deptCockpitSummary = summary;
                this.deptTasksList = Array.isArray(tasks) ? tasks : (tasks?.items || tasks?.tasks || []);
                this.deptApprovalsList = Array.isArray(approvals) ? approvals : (approvals?.items || approvals?.approvals || []);
                this.deptRequestsList = Array.isArray(requests) ? requests : (requests?.items || requests?.requests || []);
                this.deptStaffList = Array.isArray(staff) ? staff : (staff?.items || []);
                this.deptLeadershipList = Array.isArray(leadership) ? leadership : (leadership?.items || []);
                this.deptResponsibilitiesList = Array.isArray(resp) ? resp : (resp?.items || []);
                this.deptResourcesList = Array.isArray(resources) ? resources : (resources?.items || []);
                this.deptAnnouncementsList = Array.isArray(announcements) ? announcements : (announcements?.items || []);
                this.deptDocumentsList = Array.isArray(docs) ? docs : (docs?.items || []);

                if (this.deptSubTab === 'hierarchy') {
                    this.deptHierarchyTree = await window.API.getDepartmentHierarchyTree().catch(() => []);
                }
            } catch (err) {
                console.warn("Dept suite load error:", err.message);
            } finally {
                this.deptSuiteLoading = false;
            }
        },

        async handleCreateDepartmentAction() {
            try {
                await window.API.createDepartment(this.deptNewForm);
                this.showToast("Department created successfully!", "success");
                this.deptCreateModalOpen = false;
                this.deptNewForm = { code: '', name: '', category: 'Administrative', parent_department_id: null, contact_email: '', contact_phone: '', physical_location: '', budget_code: '', annual_budget: 0 };
                await this.loadAdminDepartments();
            } catch (err) {
                this.showToast(`Creation error: ${err.message}`, "error");
            }
        },

        async handleUpdateDepartmentStatusAction() {
            try {
                await window.API.updateDepartmentStatus(this.deptStatusTarget.id, this.deptStatusTarget.status);
                this.showToast(`Department status updated to ${this.deptStatusTarget.status}!`, "success");
                this.deptStatusModalOpen = false;
                await this.loadAdminDepartments();
            } catch (err) {
                this.showToast(`Status update blocked: ${err.message}`, "error");
            }
        },

        async handleTransferStaffAction() {
            try {
                const { user_id, source_department_id, target_department_id, new_designation, transfer_reason, keep_secondary } = this.deptTransferForm;
                await window.API.transferDepartmentStaff(source_department_id, user_id, {
                    target_department_id: parseInt(target_department_id),
                    new_designation,
                    transfer_reason,
                    keep_secondary_in_origin: keep_secondary
                });
                this.showToast("Staff transferred successfully!", "success");
                this.deptTransferModalOpen = false;
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Transfer error: ${err.message}`, "error");
            }
        },

        async handleCreateTaskAction() {
            try {
                const payload = { ...this.deptTaskForm };
                if (payload.assigned_user_id) payload.assigned_user_id = parseInt(payload.assigned_user_id);
                else delete payload.assigned_user_id;
                if (!payload.due_date) delete payload.due_date;
                await window.API.createDepartmentTask(this.selectedDepartmentId, payload);
                this.showToast("Operational task registered!", "success");
                this.deptTaskModalOpen = false;
                this.deptTaskForm = { title: '', description: '', priority: 'Medium', category: 'General', due_date: '', assigned_user_id: null };
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Task error: ${err.message}`, "error");
            }
        },

        async handleUpdateTaskStatusAction(taskId, status) {
            try {
                await window.API.updateDepartmentTask(taskId, { status });
                this.showToast(`Task transitioned to ${status}!`, "success");
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Task update error: ${err.message}`, "error");
            }
        },

        async handleCreateApprovalAction() {
            try {
                const payload = { ...this.deptApprovalForm, amount: parseFloat(this.deptApprovalForm.amount || 0) };
                await window.API.createDepartmentApproval(this.selectedDepartmentId, payload);
                this.showToast("Workflow approval submitted!", "success");
                this.deptApprovalModalOpen = false;
                this.deptApprovalForm = { workflow_type: 'Budget_Expenditure', entity_type: 'Asset', entity_id: '', title: '', description: '', amount: 0 };
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Approval error: ${err.message}`, "error");
            }
        },

        openApprovalDecisionModal(app) {
            this.deptApprovalActionTarget = { ...app };
            this.deptApprovalDecisionForm = { status: 'Approved', comments: '' };
            this.deptApprovalActionModalOpen = true;
        },

        async handleActionApprovalDecision() {
            try {
                await window.API.actionDepartmentApproval(
                    this.deptApprovalActionTarget.id,
                    this.deptApprovalDecisionForm.status,
                    this.deptApprovalDecisionForm.comments
                );
                this.showToast(`Approval request ${this.deptApprovalDecisionForm.status}!`, "success");
                this.deptApprovalActionModalOpen = false;
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Approval action rejected: ${err.message}`, "error");
            }
        },

        async handleCreateRequestAction() {
            try {
                const payload = {
                    ...this.deptRequestForm,
                    target_department_id: parseInt(this.deptRequestForm.target_department_id)
                };
                await window.API.createDepartmentRequest(this.selectedDepartmentId, payload);
                this.showToast("Service desk request submitted!", "success");
                this.deptRequestModalOpen = false;
                this.deptRequestForm = { target_department_id: null, category: 'Maintenance', title: '', description: '', priority: 'Medium' };
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Request error: ${err.message}`, "error");
            }
        },

        openResolveRequestModal(req) {
            this.deptRequestResolveTarget = { ...req };
            this.deptRequestResolveForm = { status: 'Resolved', resolution_notes: '', satisfaction_score: 5 };
            this.deptRequestResolveModalOpen = true;
        },

        async handleResolveRequestAction() {
            try {
                await window.API.updateDepartmentRequest(this.deptRequestResolveTarget.id, {
                    status: this.deptRequestResolveForm.status,
                    resolution_summary: this.deptRequestResolveForm.resolution_notes,
                    satisfaction_score: parseInt(this.deptRequestResolveForm.satisfaction_score)
                });
                this.showToast("Service request resolved!", "success");
                this.deptRequestResolveModalOpen = false;
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Resolution error: ${err.message}`, "error");
            }
        },

        async handleCreateResourceAction() {
            try {
                await window.API.createDepartmentResource(this.selectedDepartmentId, this.deptResourceForm);
                this.showToast("Physical asset registered!", "success");
                this.deptResourceModalOpen = false;
                this.deptResourceForm = { resource_type: 'Equipment', resource_name: '', serial_number: '', condition_status: 'Operational', location_details: '' };
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Resource error: ${err.message}`, "error");
            }
        },

        async handleCreateAnnouncementAction() {
            try {
                await window.API.createDepartmentAnnouncement(this.selectedDepartmentId, this.deptAnnouncementForm);
                this.showToast("Announcement broadcasted!", "success");
                this.deptAnnouncementModalOpen = false;
                this.deptAnnouncementForm = { title: '', content: '', priority: 'Normal', is_pinned: false };
                await this.loadDepartmentSuite();
            } catch (err) {
                this.showToast(`Announcement error: ${err.message}`, "error");
            }
        },

        async loadAdminDashboards() {
            this.dashboardsLoading = true;
            try {
                this.dashboardsList = await window.API.getDashboards();
            } catch (err) {
                this.dashboardsList = [];
            } finally {
                this.dashboardsLoading = false;
            }
        },

        async handleLogout() {
            await window.API.logout();
            this.currentUser = null;
            this.isAuthenticated = false;
            this.userRoles = [];
            this.userPermissions = [];
            this.studentProfile = null;
            this.usersList = [];
            this.isolationTestResult = null;
            this.emergencyAnnouncement = null;
            this.dismissedEmergencyIds = [];
            this.userMenuOpen = false;
            this.activeSection = "login";
            this.authTab = "login";
            this.loginCredentials = { username: "", password: "" };
            this.showToast("Signed out successfully", "info");
        },

        async handleRegister() {
            this.registerError = '';

            // 1. Password validation
            if (this.registerForm.password !== this.registerForm.confirmPassword) {
                this.registerError = 'Passwords do not match. Please re-enter.';
                this.showToast(this.registerError, 'error');
                return;
            }
            if (this.registerForm.password.length < 6) {
                this.registerError = 'Password must be at least 6 characters.';
                this.showToast(this.registerError, 'error');
                return;
            }

            // 2. Name validation (alphabetic only)
            const nameRegex = /^[a-zA-Z\s'-]{1,50}$/;
            const firstName = (this.registerForm.first_name || '').trim();
            const lastName = (this.registerForm.last_name || '').trim();
            if (!firstName || !nameRegex.test(firstName)) {
                this.registerError = 'First name must contain only alphabetic letters (no numbers or symbols).';
                this.showToast(this.registerError, 'error');
                return;
            }
            if (!lastName || !nameRegex.test(lastName)) {
                this.registerError = 'Last name must contain only alphabetic letters (no numbers or symbols).';
                this.showToast(this.registerError, 'error');
                return;
            }

            // 3. Email validation (must contain @ and valid domain)
            const emailVal = (this.registerForm.email || '').trim();
            const emailRegex = /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$/;
            if (!emailVal || !emailVal.includes('@') || !emailRegex.test(emailVal)) {
                this.registerError = "Invalid email: must contain '@' and a valid domain (e.g. name@univ.edu).";
                this.showToast(this.registerError, 'error');
                return;
            }

            // 4. Phone number validation (strictly digits 0-9, up to 10 digits)
            const rawPhone = (this.registerForm.phone || '').trim();
            if (!rawPhone) {
                this.registerError = 'Phone number is required. Please provide a 10-digit mobile number.';
                this.showToast(this.registerError, 'error');
                return;
            }
            if (!/^\d+$/.test(rawPhone)) {
                this.registerError = "Invalid phone number: only digits (0-9) are allowed. Characters like letters or '@' are not allowed.";
                this.showToast(this.registerError, 'error');
                return;
            }
            if (rawPhone.length !== 10) {
                this.registerError = `Phone number must be exactly 10 digits. Provided: ${rawPhone.length} digits.`;
                this.showToast(this.registerError, 'error');
                return;
            }
            try {
                this.validatePhone10(this.registerForm.guardian_phone, "Guardian phone number", false);
            } catch (phoneErr) {
                this.registerError = phoneErr.message;
                this.showToast(this.registerError, 'error');
                return;
            }

            // 5. Username validation
            const usernameVal = (this.registerForm.username || '').trim();
            if (!/^[a-zA-Z0-9_.-]{3,30}$/.test(usernameVal)) {
                this.registerError = 'Username must be 3-30 characters containing only letters, numbers, hyphens, or underscores.';
                this.showToast(this.registerError, 'error');
                return;
            }

            // 6. Role-specific validation
            if (this.registerForm.role === 'student' && this.registerForm.enrollment_no) {
                const enrollVal = this.registerForm.enrollment_no.trim();
                if (enrollVal && !/^[a-zA-Z0-9_-]{2,30}$/.test(enrollVal)) {
                    this.registerError = 'Enrollment / Roll number must be alphanumeric.';
                    this.showToast(this.registerError, 'error');
                    return;
                }
            }

            if (this.registerForm.role === 'staff' && (this.registerForm.specialization === 'warden' || this.registerForm.specialization === 'hostel_warden')) {
                if (!this.registerForm.hostel_id) {
                    this.registerError = "Please select an authorized campus hostel for the Hostel Warden assignment.";
                    this.showToast(this.registerError, 'error');
                    return;
                }
                const chosenHostel = (this.authorizedHostelsList || []).find(h => String(h.id) === String(this.registerForm.hostel_id));
                if (chosenHostel && chosenHostel.is_full) {
                    this.registerError = `Not Required: ${chosenHostel.name} has already reached maximum warden capacity (${chosenHostel.warden_count}/${chosenHostel.max_wardens || 2}). Warden capacity is full. Please select another authorized hostel.`;
                    this.showToast(this.registerError, 'error');
                    return;
                }
            }

            if (this.registerForm.role === 'parent_guardian' && !this.registerForm.child_identifier) {
                this.registerError = "Please specify your child's Student Roll Number or University Email.";
                this.showToast(this.registerError, 'error');
                return;
            }
            this.registerLoading = true;
            try {
                const payload = {
                    username: this.registerForm.username,
                    email: this.registerForm.email,
                    password: this.registerForm.password,
                    first_name: this.registerForm.first_name,
                    last_name: this.registerForm.last_name,
                    phone: this.registerForm.phone || null,
                    gender: this.registerForm.gender || 'Male',
                    role: this.registerForm.role,
                    enrollment_no: this.registerForm.role === 'student' ? (this.registerForm.enrollment_no || null) : null,
                    branch: this.registerForm.role === 'student' ? this.registerForm.branch : null,
                    course: this.registerForm.role === 'student' ? (this.registerForm.course || 'B.Tech') : null,
                    academic_year: this.registerForm.role === 'student' ? (this.registerForm.academic_year || null) : null,
                    semester: this.registerForm.role === 'student' ? (parseInt(this.registerForm.semester) || 1) : null,
                    address: this.registerForm.address || null,
                    city: this.registerForm.city || null,
                    state: this.registerForm.state || null,
                    postal_code: this.registerForm.postal_code || null,
                    guardian_name: this.registerForm.guardian_name || null,
                    guardian_relation: this.registerForm.guardian_relation || null,
                    guardian_phone: this.registerForm.guardian_phone || null,
                    guardian_email: this.registerForm.guardian_email || null,
                    emergency_contact_name: this.registerForm.emergency_contact_name || null,
                    emergency_contact_phone: this.registerForm.emergency_contact_phone || null,
                    specialization: this.registerForm.role === 'staff' ? this.registerForm.specialization : null,
                    staff_category: this.registerForm.role === 'staff' ? (this.registerForm.staff_category || 'Operations') : null,
                    designation: this.registerForm.role === 'staff' ? (this.registerForm.designation || null) : null,
                    department: this.registerForm.role === 'staff' ? (this.registerForm.department || null) : null,
                    employee_id: this.registerForm.role === 'staff' ? (this.registerForm.employee_id || null) : null,
                    work_location: this.registerForm.role === 'staff' ? (this.registerForm.work_location || null) : null,
                    hostel_id: (this.registerForm.role === 'staff' && this.registerForm.hostel_id) ? parseInt(this.registerForm.hostel_id) : null,
                    child_identifier: this.registerForm.role === 'parent_guardian' ? this.registerForm.child_identifier : null,
                    ward_identifiers: (this.registerForm.role === 'parent_guardian' && this.registerForm.child_identifier) ?
                        this.registerForm.child_identifier.split(/[,;\s]+/).map(s => s.trim()).filter(Boolean) : null,
                    relationship: this.registerForm.role === 'parent_guardian' ? this.registerForm.relationship : null
                };
                const authData = await window.API.register(payload);
                if (authData.access_token && authData.status !== 'Pending_Approval') {
                    this.onAuthenticated(authData.user);
                    this.activeSection = 'dashboard';
                    this.showToast(`Account created successfully! Welcome, ${authData.user.first_name}!`, 'success');
                } else {
                    this.authTab = 'login';
                    this.loginNotice = authData.message || 'Registration submitted! Awaiting required authorization.';
                    this.showToast(authData.message || 'Registration submitted for authorization!', 'info');
                }
                // Notify open Admin and Warden tabs instantly
                if (window.BroadcastChannel) {
                    try {
                        const channel = new BroadcastChannel('hms_registrations_sync');
                        channel.postMessage({ type: 'NEW_REGISTRATION_SUBMITTED', timestamp: Date.now() });
                        channel.close();
                    } catch (_) {}
                }
                localStorage.setItem('hms_last_reg_sync', Date.now().toString());
                // Reset passwords
                this.registerForm.password = '';
                this.registerForm.confirmPassword = '';
            } catch (err) {
                this.registerError = err.message || 'Registration failed.';
                this.showToast(this.registerError, 'error');
            } finally {
                this.registerLoading = false;
            }
        },

        async loadPendingRegistrations(silent = false, userTriggered = false) {
            if (!this.isAuthenticated) return;
            if (!silent) this.pendingRegistrationsLoading = true;
            try {
                const data = await window.API.getPendingRegistrations();
                this.pendingRegistrations = data || [];
                if (userTriggered) {
                    this.showToast(`Registration queue updated: ${this.pendingRegistrations.length} pending`, 'info');
                }
            } catch (e) {
                console.warn('Failed to load pending registrations:', e);
                if (!silent) this.pendingRegistrations = [];
            } finally {
                if (!silent) this.pendingRegistrationsLoading = false;
            }
        },

        async handleRegistrationAction(reqId, action, reason = '') {
            // Instant optimistic update: remove immediately from local view
            const removedItem = (this.pendingRegistrations || []).find(r => r.id === reqId);
            this.pendingRegistrations = (this.pendingRegistrations || []).filter(r => r.id !== reqId);

            try {
                const res = await window.API.processRegistrationAction(reqId, action, reason);
                this.showToast(res.message || `Registration request ${action}ed successfully.`, 'success');

                // Broadcast instantly to all other browser tabs (e.g. Warden & Admin simultaneously sync!)
                if (window.BroadcastChannel) {
                    try {
                        const channel = new BroadcastChannel('hms_registrations_sync');
                        channel.postMessage({ type: 'REGISTRATION_ACTION_COMPLETED', reqId, action, timestamp: Date.now() });
                        channel.close();
                    } catch (_) {}
                }
                localStorage.setItem('hms_last_reg_sync', Date.now().toString());

                await this.loadPendingRegistrations(true);
                if (this.userRoles.includes('super_admin') || this.userRoles.includes('hostel_admin') || this.userRoles.includes('warden')) {
                    this.loadDashboardStats();
                    if (typeof this.loadAdminUsers === 'function') this.loadAdminUsers();
                    if (typeof this.loadUsers === 'function') this.loadUsers();
                }
            } catch (err) {
                // Rollback optimistic update on error
                if (removedItem) {
                    this.pendingRegistrations.unshift(removedItem);
                }
                this.showToast(err.message || `Failed to ${action} registration.`, 'error');
            }
        },

        async loadMyAttendance() {
            this.myAttendanceLoading = true;
            try {
                const data = await window.API.getMyAttendance();
                this.myAttendanceData = data;
                if (data.today_status) {
                    this.myAttendanceTodayStatus = data.today_status;
                } else if (data.history && data.history.length > 0) {
                    const todayStr = new Date().toISOString().split('T')[0];
                    const todayRec = data.history.find(h => h.date === todayStr);
                    this.myAttendanceTodayStatus = todayRec ? todayRec.status : 'Not Marked';
                } else {
                    this.myAttendanceTodayStatus = 'Not Marked';
                }
            } catch (err) {
                console.warn('Could not load student personal attendance:', err.message);
            } finally {
                this.myAttendanceLoading = false;
            }
        },

        hasRole(roleName) {
            return this.userRoles.includes(roleName) || this.userRoles.includes("super_admin");
        },

        hasPermission(permName) {
            return this.userPermissions.includes(permName) || this.userRoles.includes("super_admin");
        },

        async handleSwitchRole(roleKey) {
            // For super_admin or hostel_admin: permit sovereign administrative switching to ANY of the 32 stakeholder consoles
            if (this.userRoles && (this.userRoles.includes("super_admin") || this.userRoles.includes("hostel_admin"))) {
                this.activeRoleView = roleKey;
                this.activeSection = "dashboard";
                const preset = this.rolePresets.find(p => p.role === roleKey);
                this.showToast(`Active console switched to ${preset ? preset.label : roleKey}`, "success");
                this.loadDashboardStats();
                if (roleKey === "student") this.loadMyStudentProfile();
                if (roleKey === "super_admin") this.loadExecutiveOverview();
                return;
            }

            // Role-switching is disabled for single-role users
            if (!this.userRoles || this.userRoles.length <= 1) {
                this.showToast("Role switching is disabled for single-role accounts.", "error");
                return;
            }
            // Strictly reject if target role is not assigned to current authenticated user
            if (!this.userRoles.includes(roleKey)) {
                this.showToast(`Access Denied: Role '${roleKey}' is not assigned to your account.`, "error");
                return;
            }
            try {
                // Backend verification and session rotation
                const res = await window.API.switchRole(roleKey);
                if (res && res.success) {
                    this.activeRoleView = res.active_role;
                    if (res.permissions) {
                        this.userPermissions = res.permissions;
                    }
                    if (this.currentUser) {
                        this.currentUser.active_role = res.active_role;
                    }
                    this.activeSection = "dashboard";
                    this.loadDashboardStats();
                    this.loadPendingRegistrations();
                    if (roleKey === "student") {
                        this.loadMyStudentProfile();
                        this.loadMyComplaints();
                        this.loadStudentPortalDashboard();
                    } else if (roleKey === "parent_guardian") {
                        this.loadGuardianPortalDashboard();
                    } else if (roleKey === "maintenance_staff") {
                        this.loadMaintenanceTasks();
                    } else if (roleKey === "warden" || roleKey === "assistant_warden") {
                        this.loadStaffAvailability();
                        this.loadMaintenanceTasks();
                        this.loadWardenComplaints();
                        this.loadComplaintAnalytics();
                    } else if (roleKey === "super_admin" || roleKey === "hostel_admin") {
                        this.loadUsers();
                        this.loadStaffAvailability();
                        this.loadMaintenanceTasks();
                        this.loadWardenComplaints();
                        this.loadComplaintAnalytics();
                    }
                    const preset = this.rolePresets.find(p => p.role === roleKey);
                    this.showToast(`Active role switched to ${preset?.label || roleKey}`, "success");
                }
            } catch (err) {
                this.showToast(err.message || "Failed to switch active role", "error");
            }
        },

        switchRoleDashboard(roleKey) {
            return this.handleSwitchRole(roleKey);
        },

        async loadUsers() {
            try {
                this.usersList = await window.API.getUsers();
            } catch (err) {
                this.usersList = [];
            }
        },

        async loadMyStudentProfile() {
            const sid = (this.currentUser && this.currentUser.linked_student_id) ? this.currentUser.linked_student_id : 1;
            try {
                this.studentProfile = await window.API.getStudentProfile(sid);
            } catch (err) {
                this.studentProfile = null;
            }
        },

        async loadStudentPortalDashboard() {
            try {
                const sid = (this.currentUser && this.currentUser.linked_student_id) ? this.currentUser.linked_student_id : null;
                this.studentPortalDashboard = await window.API.getStudentPortalDashboard(sid);
            } catch (err) {
                console.warn("Could not load student portal dashboard:", err);
            }
        },

        async loadGuardianPortalDashboard(targetWardId = null) {
            try {
                this.guardianPortalDashboard = await window.API.getGuardianPortalDashboard(targetWardId);
                if (this.guardianPortalDashboard && this.guardianPortalDashboard.selected_student_id) {
                    this.portalActiveWardId = this.guardianPortalDashboard.selected_student_id;
                }
            } catch (err) {
                console.warn("Could not load guardian portal dashboard:", err);
            }
        },

        async switchGuardianWard(wardId) {
            this.portalActiveWardId = wardId;
            await this.loadGuardianPortalDashboard(wardId);
        },

        async submitStudentProfileUpdateRequest() {
            try {
                await window.API.createProfileUpdateRequest(this.portalProfileUpdateForm);
                this.showToast("Profile update request submitted for administrative review.", "success");
                this.portalProfileUpdateForm = { field_name: 'phone', new_value: '', reason: '' };
                await this.loadStudentPortalDashboard();
            } catch (err) {
                this.showToast(err.message || "Failed to submit profile update request.", "error");
            }
        },

        async submitAttendanceDispute() {
            try {
                await window.API.createAttendanceDispute(this.portalAttendanceDisputeForm);
                this.showToast("Attendance dispute submitted for review.", "success");
                this.portalAttendanceDisputeForm = { attendance_date: '', recorded_status: 'Absent', claimed_status: 'Present', reason: '' };
                await this.loadStudentPortalDashboard();
            } catch (err) {
                this.showToast(err.message || "Failed to submit attendance dispute.", "error");
            }
        },

        async submitStudentServiceRequest() {
            try {
                await window.API.createStudentServiceRequest(this.portalServiceRequestForm);
                this.showToast("Service request submitted successfully.", "success");
                this.portalServiceRequestForm = { request_type: 'Room_Change', subject: '', description: '', priority: 'Normal' };
                await this.loadStudentPortalDashboard();
            } catch (err) {
                this.showToast(err.message || "Failed to submit service request.", "error");
            }
        },

        async submitGuardianInquiry() {
            try {
                const payload = {
                    ...this.portalGuardianInquiryForm,
                    student_id: this.portalActiveWardId || (this.guardianPortalDashboard?.selected_student_id)
                };
                if (!payload.student_id) {
                    this.showToast("Please select a linked ward first.", "error");
                    return;
                }
                await window.API.createGuardianRequest(payload);
                this.showToast("Inquiry submitted to department.", "success");
                this.portalGuardianInquiryForm = { category: 'Hostel_Inquiry', department: 'Warden', subject: '', description: '', priority: 'Normal' };
                await this.loadGuardianPortalDashboard(payload.student_id);
            } catch (err) {
                this.showToast(err.message || "Failed to submit inquiry.", "error");
            }
        },

        async testStudentIsolation(targetStudentId) {
            this.isolationTestLoading = true;
            this.isolationTestResult = null;
            try {
                const data = await window.API.getStudentProfile(targetStudentId);
                this.isolationTestResult = {
                    success: true,
                    status: 200,
                    targetId: targetStudentId,
                    message: `Authorized Access: Retrieved profile for Student ID ${targetStudentId} (${data.first_name} ${data.last_name}).`
                };
                this.showToast(`Authorized: Loaded Student #${targetStudentId}`, "success");
            } catch (err) {
                this.isolationTestResult = {
                    success: false,
                    status: 403,
                    targetId: targetStudentId,
                    message: `Security Barrier Enforced: ${err.message}`
                };
                this.showToast(`HTTP 403: Student isolation barrier enforced`, "error");
            } finally {
                this.isolationTestLoading = false;
            }
        },

        // ==================== ALLOCATION CONTROLLER METHODS ====================

        get roomOccupancyDirectory() {
            if (!this.allocationsList || !this.allocationsList.length) return [];
            const roomsMap = {};
            this.allocationsList.forEach(a => {
                const roomKey = `${a.hostel_name || 'Hostel'}-${a.room_number || a.room_id}`;
                if (!roomsMap[roomKey]) {
                    roomsMap[roomKey] = {
                        room_id: a.room_id,
                        room_number: a.room_number,
                        hostel_id: a.hostel_id,
                        hostel_name: a.hostel_name,
                        building_name: a.building_name,
                        floor_name: a.floor_name,
                        room_type: a.room_type,
                        capacity: a.room_capacity || 2,
                        occupants: []
                    };
                }
                if (a.allocation_status === 'Active') {
                    roomsMap[roomKey].occupants.push({
                        allocation_id: a.id,
                        student_name: a.student_name,
                        student_enrollment: a.student_enrollment,
                        student_gender: a.student_gender,
                        student_branch: a.student_branch,
                        student_academic_year: a.student_academic_year,
                        bed_number: a.bed_number,
                        start_date: a.start_date,
                        fee_status: a.fee_status,
                        status: a.allocation_status
                    });
                }
            });
            let list = Object.values(roomsMap);
            if (this.roomFilterHostel && this.roomFilterHostel !== 'all') {
                list = list.filter(r => String(r.hostel_id) === String(this.roomFilterHostel) || (r.hostel_name && r.hostel_name.toLowerCase().includes(this.roomFilterHostel.toLowerCase())));
            }
            if (this.roomSearchQuery && this.roomSearchQuery.trim()) {
                const q = this.roomSearchQuery.toLowerCase().trim();
                list = list.filter(r => 
                    (r.room_number && String(r.room_number).toLowerCase().includes(q)) ||
                    (r.hostel_name && r.hostel_name.toLowerCase().includes(q)) ||
                    (r.building_name && r.building_name.toLowerCase().includes(q)) ||
                    r.occupants.some(o => 
                        (o.student_name && o.student_name.toLowerCase().includes(q)) ||
                        (o.student_enrollment && o.student_enrollment.toLowerCase().includes(q)) ||
                        (o.student_branch && o.student_branch.toLowerCase().includes(q))
                    )
                );
            }
            return list.sort((a, b) => (String(a.room_number) || '').localeCompare(String(b.room_number) || '', undefined, { numeric: true }));
        },

        getHostelBedGrid() {
            const hostelMap = {
                'Rabindranath Tagore Hostel': { name: 'Rabindranath Tagore Hostel', floors: {} },
                'Sarojini Naidu Girls Hostel': { name: 'Sarojini Naidu Girls Hostel', floors: {} },
                'Mother Teresa Girls Hostel': { name: 'Mother Teresa Girls Hostel', floors: {} }
            };

            const getRoom = (hName, flName, rNum, rType) => {
                if (!hostelMap[hName]) {
                    hostelMap[hName] = { name: hName, floors: {} };
                }
                const h = hostelMap[hName];
                const fl = flName || 'First Floor';
                if (!h.floors[fl]) {
                    h.floors[fl] = { name: fl, rooms: {} };
                }
                const f = h.floors[fl];
                if (!f.rooms[rNum]) {
                    f.rooms[rNum] = {
                        number: rNum,
                        type: rType || 'Standard Room',
                        beds: []
                    };
                }
                return f.rooms[rNum];
            };

            (this.allocationsList || []).filter(a => a.allocation_status === 'Active').forEach(a => {
                const hName = a.hostel_name || 'Rabindranath Tagore Hostel';
                const flName = a.floor_name || 'First Floor';
                const rNum = a.room_number || '101';
                const room = getRoom(hName, flName, rNum, a.room_type);
                room.beds.push({
                    id: a.id,
                    student_id: a.student_id,
                    bed_number: a.bed_number || 'A',
                    is_allocated: true,
                    student_name: a.student_name,
                    student_enrollment: a.student_enrollment,
                    allocation_status: a.allocation_status,
                    full_allocation: a
                });
            });

            (this.availableBedsList || []).forEach(b => {
                const hName = b.hostel_name || 'Rabindranath Tagore Hostel';
                const flName = b.floor_name || 'First Floor';
                const rNum = b.room_number || '101';
                const room = getRoom(hName, flName, rNum, b.room_type);
                if (!room.beds.some(existing => existing.bed_number === b.bed_number)) {
                    room.beds.push({
                        id: b.id,
                        student_id: null,
                        bed_number: b.bed_number || 'B',
                        is_allocated: false,
                        student_name: null,
                        student_enrollment: null,
                        allocation_status: 'Available',
                        full_allocation: null
                    });
                }
            });

            let hostels = Object.values(hostelMap).map(h => ({
                name: h.name,
                floors: Object.values(h.floors).map(f => ({
                    name: f.name,
                    rooms: Object.values(f.rooms).sort((a, b) => String(a.number).localeCompare(String(b.number), undefined, {numeric: true})).map(r => {
                        const totalBeds = r.beds.length;
                        const occupiedBeds = r.beds.filter(b => b.is_allocated).length;
                        return {
                            ...r,
                            totalBeds,
                            occupiedBeds,
                            isFullyOccupied: occupiedBeds === totalBeds && totalBeds > 0,
                            beds: r.beds.sort((a, b) => String(a.bed_number).localeCompare(String(b.bed_number)))
                        };
                    })
                }))
            }));

            if (this.hostelGridFilterHostel && this.hostelGridFilterHostel !== 'all') {
                hostels = hostels.filter(h => h.name.toLowerCase().includes(this.hostelGridFilterHostel.toLowerCase()));
            }

            return hostels;
        },

        async loadAllocations(filterHostel = null) {
            try {
                const params = { limit: 500 };
                if (filterHostel) params.hostel_id = filterHostel;
                this.allocationsList = await window.API.getAllocations(params);
            } catch (err) {
                console.warn(`Failed to load allocations: ${err.message}`);
            }
        },

        async loadAvailableBeds(gender = null) {
            try {
                const params = {};
                if (gender) params.gender = gender;
                this.availableBedsList = await window.API.getAvailableBeds(params);
            } catch (err) {
                console.warn(`Failed to load available beds: ${err.message}`);
            }
        },

        async loadTransfers() {
            try {
                this.transferRequestsList = await window.API.getTransfers();
            } catch (err) {
                console.warn(`Failed to load transfer requests: ${err.message}`);
            }
        },

        async submitAllocation() {
            const sidInput = (this.allocationForm.student_id || "").toString().trim();
            if (!sidInput || !this.allocationForm.bed_id || !this.allocationForm.start_date) {
                this.showToast("Please provide Student ID, Bed ID, and Start Date.", "warning");
                return;
            }
            try {
                const payload = {
                    student_id: sidInput,
                    bed_id: parseInt(this.allocationForm.bed_id),
                    start_date: this.allocationForm.start_date,
                    end_date: this.allocationForm.end_date ? this.allocationForm.end_date : null,
                    remarks: this.allocationForm.remarks,
                    fee_status: this.allocationForm.fee_status
                };
                const res = await window.API.createAllocation(payload);
                this.showToast(`Bed successfully allocated (Allocation #${res.id})`, "success");
                this.allocationModalOpen = false;
                this.loadAllocations();
                this.loadAvailableBeds();
                this.loadDashboardStats();
                this.viewSlip(res.id);
            } catch (err) {
                this.showToast(`Validation Error: ${err.message}`, "error");
            }
        },

        // ==================== M2.1 ADMISSIONS & STUDENT DOSSIER METHODS ====================

        async loadAdmissions(statusFilter = null) {
            try {
                const params = {};
                if (statusFilter) params.status = statusFilter;
                this.admissionsList = await window.API.getAdmissions(params);
            } catch (err) {
                console.warn(`Failed to load admissions: ${err.message}`);
            }
        },

        async loadAdmissionStats() {
            try {
                this.admissionStats = await window.API.getAdmissionStats();
            } catch (err) {
                console.warn(`Failed to load admission stats: ${err.message}`);
            }
        },

        async loadUnallocatedStudents() {
            try {
                this.unallocatedStudentsList = await window.API.getUnallocatedStudents();
            } catch (err) {
                console.warn(`Failed to load unallocated queue: ${err.message}`);
            }
        },

        openVerifyAdmissionModal(app) {
            this.admissionVerifyForm = {
                id: app.id,
                applicant_name: app.applicant_name,
                verification_status: "Verified",
                verification_notes: ""
            };
            this.admissionVerifyModalOpen = true;
        },

        async submitVerifyAdmission() {
            try {
                await window.API.verifyAdmission(this.admissionVerifyForm.id, {
                    verification_status: this.admissionVerifyForm.verification_status,
                    verification_notes: this.admissionVerifyForm.verification_notes
                });
                this.showToast("Application verification submitted successfully.", "success");
                this.admissionVerifyModalOpen = false;
                this.loadAdmissions();
                this.loadAdmissionStats();
            } catch (err) {
                this.showToast(`Verification Failed: ${err.message}`, "error");
            }
        },

        openDecisionAdmissionModal(app) {
            this.admissionDecisionForm = {
                id: app.id,
                applicant_name: app.applicant_name,
                merit_score: app.merit_score,
                decision_status: "Approved",
                remarks: ""
            };
            this.admissionDecisionModalOpen = true;
        },

        async submitDecisionAdmission() {
            try {
                await window.API.decideAdmission(this.admissionDecisionForm.id, {
                    decision_status: this.admissionDecisionForm.decision_status,
                    remarks: this.admissionDecisionForm.remarks
                });
                this.showToast(`Decision recorded: ${this.admissionDecisionForm.decision_status}`, "success");
                this.admissionDecisionModalOpen = false;
                this.loadAdmissions();
                this.loadAdmissionStats();
            } catch (err) {
                this.showToast(`Decision Error: ${err.message}`, "error");
            }
        },

        async generateAdmissionOffer(appId) {
            try {
                const res = await window.API.generateOffer(appId, { valid_days: 10 });
                this.showToast(`Offer letter generated: ${res.offer_letter_code}`, "success");
                this.loadAdmissions();
            } catch (err) {
                this.showToast(`Offer Generation Failed: ${err.message}`, "error");
            }
        },

        async registerStudentFromApp(appId) {
            try {
                const res = await window.API.registerStudent(appId, { semester: 1 });
                this.showToast(`Resident registered: ${res.student_code}`, "success");
                this.loadAdmissions();
                this.loadUnallocatedStudents();
            } catch (err) {
                this.showToast(`Registration Failed: ${err.message}`, "error");
            }
        },

        async openStudentDossier(studentId) {
            try {
                this.studentDossier = await window.API.getStudentDossier(studentId);
                this.studentDossierModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load student dossier: ${err.message}`, "error");
            }
        },

        async openStudent360(studentId) {
            if (!studentId) return;
            try {
                this.student360Loading = true;
                this.student360ModalOpen = true;
                this.student360ActiveTab = "overview";
                this.student360Profile = await window.API.getStudent360(studentId);
                this.student360Timeline = await window.API.getStudentLifecycleTimeline(studentId).catch(() => []);
            } catch (err) {
                this.showToast(`Failed to load Student 360° Profile: ${err.message}`, "error");
            } finally {
                this.student360Loading = false;
            }
        },

        openIssueLetterModal(studentId) {
            this.letterForm = {
                student_id: studentId,
                letter_type: "bonafide",
                title: "Bonafide Residence Certificate",
                content: "This is to certify that the student is a resident in good standing for the current academic session.",
                valid_until: ""
            };
            this.letterModalOpen = true;
        },

        async submitIssueLetter() {
            try {
                const res = await window.API.issueStudentLetter(this.letterForm.student_id, this.letterForm);
                this.showToast(`Certificate issued: ${res.reference_number}`, "success");
                this.letterModalOpen = false;
                if (this.studentDossierModalOpen && this.studentDossier) {
                    this.openStudentDossier(this.letterForm.student_id);
                }
            } catch (err) {
                this.showToast(`Letter Issuance Failed: ${err.message}`, "error");
            }
        },

        openHandoverModal(allocationId, handoverType = "check_in") {
            this.handoverForm = {
                allocation_id: allocationId,
                handover_type: handoverType,
                handover_date: new Date().toISOString().split("T")[0],
                cleanliness_score: 5,
                damages_notes: "",
                damage_assessed_amount: 0.0,
                acknowledged_by_student: true,
                student_remarks: ""
            };
            this.handoverModalOpen = true;
        },

        async submitHandover() {
            try {
                await window.API.recordHandover(this.handoverForm.allocation_id, this.handoverForm);
                this.showToast(`Room inspection checklist (${this.handoverForm.handover_type}) recorded.`, "success");
                this.handoverModalOpen = false;
                this.loadAllocations();
            } catch (err) {
                this.showToast(`Handover Error: ${err.message}`, "error");
            }
        },

        async getSuggestionsForStudent(studentId) {
            const sid = (studentId || "").toString().trim();
            if (!sid) {
                this.showToast("Please enter a valid Student ID first (e.g. STU-202611-0089)", "warning");
                return;
            }
            this.suggestionsLoading = true;
            try {
                this.allocationSuggestions = await window.API.getAllocationSuggestions(studentId);
                this.suggestionsModalOpen = true;
                if (this.allocationSuggestions.length === 0) {
                    this.showToast("No compatible rooms found for this student.", "info");
                }
            } catch (err) {
                this.showToast(`Suggestion Error: ${err.message}`, "error");
            } finally {
                this.suggestionsLoading = false;
            }
        },

        selectSuggestedBed(bedId) {
            this.allocationForm.bed_id = bedId;
            this.suggestionsModalOpen = false;
            this.showToast(`Selected Bed #${bedId} from intelligent suggestion engine.`, "success");
        },

        openTransferModal(allocation) {
            this.transferForm = {
                allocation_id: allocation.id,
                to_bed_id: "",
                reason: ""
            };
            this.loadAvailableBeds(allocation.student_gender);
            this.transferModalOpen = true;
        },

        async submitTransfer() {
            if (!this.transferForm.to_bed_id || !this.transferForm.reason) {
                this.showToast("Please select a target bed and state a reason.", "warning");
                return;
            }
            try {
                const res = await window.API.requestTransfer(
                    this.transferForm.allocation_id,
                    parseInt(this.transferForm.to_bed_id),
                    this.transferForm.reason
                );
                this.showToast(res.message || "Room transfer processed successfully.", "success");
                this.transferModalOpen = false;
                this.loadAllocations();
                this.loadAvailableBeds();
                this.loadTransfers();
            } catch (err) {
                this.showToast(`Transfer Failed: ${err.message}`, "error");
            }
        },

        openCheckoutModal(allocation) {
            this.checkoutForm = {
                allocation_id: allocation.id,
                checkout_date: new Date().toISOString().split("T")[0],
                reason: "Academic Term Completed"
            };
            this.checkoutModalOpen = true;
        },

        async submitCheckout() {
            try {
                const res = await window.API.checkoutAllocation(
                    this.checkoutForm.allocation_id,
                    this.checkoutForm.checkout_date,
                    this.checkoutForm.reason
                );
                this.showToast(`Check-out completed. Bed released to available.`, "success");
                this.checkoutModalOpen = false;
                this.loadAllocations();
                this.loadAvailableBeds();
                this.loadDashboardStats();
            } catch (err) {
                this.showToast(`Check-out Failed: ${err.message}`, "error");
            }
        },

        async performCheckin(allocationId) {
            try {
                await window.API.checkinAllocation(allocationId);
                this.showToast("Student check-in recorded successfully.", "success");
                this.loadAllocations();
            } catch (err) {
                this.showToast(`Check-in Error: ${err.message}`, "error");
            }
        },

        printAllocationSlip() {
            document.body.classList.add('hms-printing-slip');
            const cleanup = () => {
                document.body.classList.remove('hms-printing-slip');
                window.removeEventListener('afterprint', cleanup);
            };
            window.addEventListener('afterprint', cleanup);
            setTimeout(() => {
                window.print();
                setTimeout(cleanup, 1000);
            }, 50);
        },

        async viewSlip(allocationId) {
            try {
                this.selectedAllocationSlip = await window.API.getAllocation(allocationId);
                this.slipModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load allocation slip: ${err.message}`, "error");
            }
        },

        async loadMyAllocationHistory() {
            const sid = (this.currentUser && this.currentUser.linked_student_id) ? this.currentUser.linked_student_id : 1;
            try {
                this.studentAllocationHistory = await window.API.getStudentAllocationHistory(sid);
            } catch (err) {
                this.studentAllocationHistory = [];
            }
        },

        // ==================== M2.2: WARDEN OPERATIONS METHODS ====================
        async loadWardenDashboard(hostelId = null) {
            try {
                this.wardenDashboardData = await window.API.getWardenDashboard(hostelId);
            } catch (err) {
                console.warn(`Failed to load warden dashboard: ${err.message}`);
            }
        },

        async loadShiftHandovers(params = {}) {
            try {
                this.shiftHandoversList = await window.API.listShiftHandovers(params);
            } catch (err) {
                console.warn(`Failed to list shift handovers: ${err.message}`);
            }
        },

        openShiftHandoverModal() {
            this.shiftHandoverForm = {
                hostel_id: this.attendanceHostelId || 1,
                shift_type: "Evening",
                shift_date: new Date().toISOString().split("T")[0],
                key_events: "",
                pending_issues: "",
                security_observations: "",
                cleanliness_observations: "",
                keys_handed_over: true,
                cash_in_hand: 0.0
            };
            this.shiftHandoverModalOpen = true;
        },

        async submitShiftHandover() {
            try {
                const res = await window.API.createShiftHandover(this.shiftHandoverForm);
                this.showToast(`Shift handover #${res.id} recorded. Awaiting oncoming warden acknowledgement.`, "success");
                this.shiftHandoverModalOpen = false;
                this.loadShiftHandovers();
                this.loadWardenDashboard();
            } catch (err) {
                this.showToast(`Handover Failed: ${err.message}`, "error");
            }
        },

        openShiftHandoverAckModal(handover) {
            this.shiftHandoverAckForm = {
                handover_id: handover.id,
                acknowledged_notes: ""
            };
            this.shiftHandoverAckModalOpen = true;
        },

        async submitShiftHandoverAck() {
            try {
                await window.API.ackShiftHandover(this.shiftHandoverAckForm.handover_id, {
                    acknowledged_notes: this.shiftHandoverAckForm.acknowledged_notes
                });
                this.showToast("Shift responsibility successfully assumed.", "success");
                this.shiftHandoverAckModalOpen = false;
                this.loadShiftHandovers();
                this.loadWardenDashboard();
            } catch (err) {
                this.showToast(`Acknowledgement Failed: ${err.message}`, "error");
            }
        },

        async loadRoomInspections(params = {}) {
            try {
                this.roomInspectionsList = await window.API.listRoomInspections(params);
            } catch (err) {
                console.warn(`Failed to list room inspections: ${err.message}`);
            }
        },

        openRoomInspectionModal() {
            this.roomInspectionForm = {
                hostel_id: this.attendanceHostelId || 1,
                room_id: null,
                inspection_date: new Date().toISOString().split("T")[0],
                cleanliness_rating: 4,
                maintenance_issues_found: "",
                contraband_found: false,
                contraband_description: "",
                disciplinary_action_recommended: false,
                student_present: true,
                remarks: ""
            };
            this.roomInspectionModalOpen = true;
        },

        async submitRoomInspection() {
            try {
                const res = await window.API.recordRoomInspection(this.roomInspectionForm);
                this.showToast(`Room inspection report recorded (Rating: ${res.cleanliness_rating}/5).`, "success");
                this.roomInspectionModalOpen = false;
                this.loadRoomInspections();
                this.loadWardenDashboard();
            } catch (err) {
                this.showToast(`Inspection Logging Failed: ${err.message}`, "error");
            }
        },

        openParentAlertModal() {
            this.parentAlertForm = {
                hostel_id: this.attendanceHostelId || 1,
                attendance_date: this.attendanceDate || new Date().toISOString().split("T")[0],
                session: "Night Roll-Call",
                message_custom: ""
            };
            this.parentAlertModalOpen = true;
        },

        async submitParentAlerts() {
            try {
                const res = await window.API.triggerParentAlerts(this.parentAlertForm);
                this.showToast(`Automated alerts dispatched to ${res.alerts_sent} parents (${res.absentees_flagged} unexcused absentees).`, "success");
                this.parentAlertModalOpen = false;
                this.loadAttendanceSummary();
            } catch (err) {
                this.showToast(`Parent Alert Failed: ${err.message}`, "error");
            }
        },

        // ==================== M2.2: DISCIPLINE & STUDENT CONDUCT METHODS ====================
        async loadDisciplinaryIncidents(params = {}) {
            try {
                this.disciplinaryIncidentsList = await window.API.listDisciplinaryIncidents(params);
            } catch (err) {
                console.warn(`Failed to list disciplinary incidents: ${err.message}`);
            }
        },

        openDisciplinaryIncidentModal(studentId = null) {
            this.disciplinaryIncidentForm = {
                student_id: studentId,
                hostel_id: this.attendanceHostelId || 1,
                category: "Curfew Violation",
                severity: "Medium",
                title: "",
                description: "",
                incident_date: new Date().toISOString().split("T")[0],
                location: "Hostel Main Gate",
                witnesses: "",
                evidence_summary: ""
            };
            this.disciplinaryIncidentModalOpen = true;
        },

        async submitDisciplinaryIncident() {
            try {
                const res = await window.API.reportDisciplinaryIncident(this.disciplinaryIncidentForm);
                this.showToast(`Incident #${res.incident_code} lodged. Show-cause issued.`, "success");
                this.disciplinaryIncidentModalOpen = false;
                this.loadDisciplinaryIncidents();
                this.loadWardenDashboard();
            } catch (err) {
                this.showToast(`Incident Report Failed: ${err.message}`, "error");
            }
        },

        async loadDisciplinaryActions(params = {}) {
            try {
                this.disciplinaryActionsList = await window.API.listDisciplinaryActions(params);
            } catch (err) {
                console.warn(`Failed to list disciplinary actions: ${err.message}`);
            }
        },

        openDisciplinaryActionModal(incident = null) {
            this.disciplinaryActionForm = {
                incident_id: incident ? incident.id : null,
                student_id: incident ? incident.student_id : null,
                action_type: "Official Warning",
                description: "",
                fine_amount: 0.0,
                community_service_hours: 0,
                suspension_days: 0,
                effective_until: ""
            };
            this.disciplinaryActionModalOpen = true;
        },

        async submitDisciplinaryAction() {
            try {
                const res = await window.API.issueDisciplinaryAction(this.disciplinaryActionForm);
                this.showToast(`Sanction #${res.action_code} imposed successfully.`, "success");
                this.disciplinaryActionModalOpen = false;
                this.loadDisciplinaryActions();
                this.loadDisciplinaryIncidents();
            } catch (err) {
                this.showToast(`Sanction Error: ${err.message}`, "error");
            }
        },

        openAppealModal(action) {
            this.appealForm = {
                action_id: action.id,
                appeal_reason: "",
                grounds_for_appeal: ""
            };
            this.appealModalOpen = true;
        },

        async submitAppeal() {
            try {
                await window.API.submitDisciplinaryAppeal(this.appealForm.action_id, {
                    appeal_reason: this.appealForm.appeal_reason,
                    grounds_for_appeal: this.appealForm.grounds_for_appeal
                });
                this.showToast("Disciplinary appeal submitted for independent review.", "success");
                this.appealModalOpen = false;
                this.loadDisciplinaryActions();
            } catch (err) {
                this.showToast(`Appeal Submission Failed: ${err.message}`, "error");
            }
        },

        openAppealDecisionModal(action) {
            this.appealDecisionForm = {
                action_id: action.id,
                decision: "Approved",
                decision_notes: ""
            };
            this.appealDecisionModalOpen = true;
        },

        async submitAppealDecision() {
            try {
                await window.API.decideDisciplinaryAppeal(this.appealDecisionForm.action_id, {
                    decision: this.appealDecisionForm.decision,
                    decision_notes: this.appealDecisionForm.decision_notes
                });
                this.showToast(`Appeal ruling completed (${this.appealDecisionForm.decision}).`, "success");
                this.appealDecisionModalOpen = false;
                this.loadDisciplinaryActions();
            } catch (err) {
                this.showToast(`Appeal Decision Error: ${err.message}`, "error");
            }
        },

        // ==================== M2.2: STUDENT WELFARE & ANTI-RAGGING METHODS ====================
        async loadWelfareRecords(params = {}) {
            try {
                this.welfareRecordsList = await window.API.listWelfareRecords(params);
            } catch (err) {
                console.warn(`Failed to list welfare records: ${err.message}`);
            }
        },

        openWelfareRecordModal(studentId = null) {
            this.welfareRecordForm = {
                student_id: studentId,
                category: "Counseling",
                title: "",
                counseling_notes: "",
                mental_health_flag: false,
                medical_flag: false,
                requires_followup: true,
                followup_date: "",
                action_plan: ""
            };
            this.welfareRecordModalOpen = true;
        },

        async submitWelfareRecord() {
            try {
                await window.API.createWelfareRecord(this.welfareRecordForm);
                this.showToast("Confidential student welfare entry logged.", "success");
                this.welfareRecordModalOpen = false;
                this.loadWelfareRecords();
                this.loadWardenDashboard();
            } catch (err) {
                this.showToast(`Welfare Logging Failed: ${err.message}`, "error");
            }
        },

        async loadAntiRaggingComplaints(params = {}) {
            try {
                this.antiRaggingList = await window.API.listAntiRaggingComplaints(params);
            } catch (err) {
                console.warn(`Failed to list anti-ragging complaints: ${err.message}`);
            }
        },

        openAntiRaggingModal() {
            this.antiRaggingForm = {
                hostel_id: this.attendanceHostelId || 1,
                location: "",
                incident_date: new Date().toISOString().split("T")[0],
                accused_details: "",
                description: "",
                is_anonymous: true,
                whistleblower_contact: ""
            };
            this.antiRaggingModalOpen = true;
        },

        async submitAntiRaggingComplaint() {
            try {
                const res = await window.API.submitAntiRaggingComplaint(this.antiRaggingForm);
                this.showToast(`Anti-ragging incident lodged securely! Tracking Token: ${res.tracking_token}`, "success");
                this.antiRaggingModalOpen = false;
                if (this.isAuthenticated) {
                    this.loadAntiRaggingComplaints();
                }
            } catch (err) {
                this.showToast(`Complaint Error: ${err.message}`, "error");
            }
        },

        openAntiRaggingInvestigateModal(complaint) {
            this.antiRaggingInvestigateForm = {
                complaint_id: complaint.id,
                investigation_notes: complaint.investigation_notes || "",
                committee_findings: "",
                action_taken: "",
                status: "Under_Investigation",
                escalate_to_director: false
            };
            this.antiRaggingInvestigateModalOpen = true;
        },

        async submitAntiRaggingInvestigation() {
            try {
                await window.API.updateAntiRaggingInvestigation(
                    this.antiRaggingInvestigateForm.complaint_id,
                    this.antiRaggingInvestigateForm
                );
                this.showToast("Anti-ragging investigation file updated.", "success");
                this.antiRaggingInvestigateModalOpen = false;
                this.loadAntiRaggingComplaints();
            } catch (err) {
                this.showToast(`Investigation Update Failed: ${err.message}`, "error");
            }
        },

        openParentConsentModal(leave) {
            this.parentConsentForm = {
                leave_id: leave.id,
                consent_status: "Approved",
                remarks: ""
            };
            this.parentConsentModalOpen = true;
        },

        async submitParentConsent() {
            try {
                await window.API.submitLeaveParentConsent(this.parentConsentForm.leave_id, {
                    consent_status: this.parentConsentForm.consent_status,
                    remarks: this.parentConsentForm.remarks
                });
                this.showToast(`Parent/Guardian consent recorded (${this.parentConsentForm.consent_status}).`, "success");
                this.parentConsentModalOpen = false;
                this.loadLeaveApplications();
            } catch (err) {
                this.showToast(`Parent Consent Error: ${err.message}`, "error");
            }
        },

        async performFastSearch() {
            if (!this.searchQuery || !this.searchQuery.trim()) {
                this.searchResults = [];
                this.searchResultsLatency = null;
                return;
            }
            this.searchLoading = true;
            try {
                const res = await window.API.search(this.searchQuery.trim(), this.searchCategory);
                this.searchResults = res.results || [];
                this.searchResultsLatency = res.execution_time_ms;
            } catch (err) {
                console.error("Fast search error:", err);
                this.searchResults = [];
                this.searchResultsLatency = null;
            } finally {
                this.searchLoading = false;
            }
        },

        setSearchCategory(cat) {
            this.searchCategory = cat;
            if (this.searchQuery && this.searchQuery.trim()) {
                this.performFastSearch();
            }
        },

        escapeHtml(str) {
            if (!str) return "";
            const div = document.createElement("div");
            div.textContent = String(str);
            return div.innerHTML;
        },

        highlightMatch(text, query) {
            if (!text) return "";
            const safeText = this.escapeHtml(text);
            if (!query || !query.trim()) return safeText;
            const terms = query.trim().split(/\s+/).filter(Boolean);
            if (!terms.length) return safeText;
            const escapedTerms = terms.map(t => this.escapeHtml(t).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
            const pattern = new RegExp(`(${escapedTerms.join('|')})`, 'gi');
            return safeText.replace(pattern, '<mark class="bg-amber-200 dark:bg-amber-900/60 text-amber-900 dark:text-amber-200 font-bold px-0.5 rounded">$1</mark>');
        },

        navigateTo(section) {
            if (section === "complaints") {
                section = "workflow";
            }
            // Route guard: unauthenticated users cannot access operational sections
            if (!this.isAuthenticated) {
                if (section !== "welcome" && section !== "login") {
                    this.showToast("Please sign in to access operational modules.", "info");
                    this.activeSection = "login";
                    this.authTab = "login";
                    this.mobileMenuOpen = false;
                    return;
                }
            } else {
                // Route guard for authenticated users: verify permission for section
                if (section !== "welcome" && section !== "dashboard") {
                    const allowed = this.authorizedNavItems.some(item => item.id === section);
                    if (!allowed && !this.hasRole("super_admin")) {
                        this.showToast("Access Restricted: This section is not authorized for your role.", "error");
                        this.activeSection = "dashboard";
                        this.mobileMenuOpen = false;
                        return;
                    }
                }
            }

            const t0 = performance.now();
            this.activeSection = section;
            this.mobileMenuOpen = false;

            // Instant scroll reset to top without sluggish animation stalls
            const wrapper = document.getElementById("main-content-wrapper");
            if (wrapper) wrapper.scrollTop = 0;
            const mainEl = document.getElementById("main-content") || document.querySelector("main");
            if (mainEl) mainEl.scrollTop = 0;
            window.scrollTo(0, 0);

            // Load active section and active sub-tab only (prevents 10+ parallel request bursts on navigation)
            if (section === 'dashboard') {
                this.loadDashboardStats();
                if (this.activeRoleView === 'super_admin') {
                    this.loadExecutiveOverview();
                } else if (this.activeRoleView === 'student') {
                    Promise.allSettled([this.loadMyStudentProfile(), this.loadMyComplaints(), this.loadMyAttendance()]);
                } else if (this.activeRoleView === 'parent_guardian') {
                    this.loadGuardianPortalDashboard();
                } else if (['warden', 'assistant_warden', 'chief_warden', 'hostel_admin'].includes(this.activeRoleView)) {
                    Promise.allSettled([this.loadWardenDashboard(), this.loadDisciplinaryIncidents()]);
                }
            } else if (section === 'allocations') {
                Promise.allSettled([this.loadAllocations(), this.loadAvailableBeds()]);
            } else if (section === 'attendance') {
                if (this.activeRoleView === 'student' || this.activeRoleView === 'parent_guardian') {
                    this.loadMyAttendance();
                } else {
                    Promise.allSettled([this.loadAttendanceSummary(), this.loadStudentsForMarking()]);
                }
            } else if (section === 'leaves') {
                if (this.leaveSubTab === 'outpasses') this.loadOutpasses();
                else if (this.leaveSubTab === 'overdue') this.loadOverdueOutpasses();
                else this.loadLeaveApplications();
            } else if (section === 'visitors') {
                if (this.visitorSubTab === 'history') this.loadVisitorLogs();
                else if (this.visitorSubTab === 'gate') this.loadGateEntries();
                else if (this.visitorSubTab === 'incidents') this.loadSecurityIncidents();
                else if (this.visitorSubTab === 'patrols') this.loadNightPatrols();
                else if (this.visitorSubTab === 'blacklist') this.loadBlacklist();
                else if (this.visitorSubTab === 'emergency') Promise.allSettled([this.loadEmergencySOS(), this.loadEmergencyBroadcasts()]);
                else this.loadActiveVisitors();
            } else if (section === 'medical') {
                if (this.medicalSubTab === 'certificates') this.loadSickLeaveCertificates();
                else this.loadClinicOPDVisits();
            } else if (section === 'facility') {
                if (this.facilitySubTab === 'assets') this.loadRoomAssetAudits();
                else if (this.facilitySubTab === 'spares') this.loadSpareParts();
                else if (this.facilitySubTab === 'housekeeping') Promise.allSettled([this.loadHousekeepingLogs(), this.loadRoomTurnarounds()]);
                else if (this.facilitySubTab === 'laundry') Promise.allSettled([this.loadLaundryBatches(), this.loadLinenInventory()]);
                else if (this.facilitySubTab === 'transport') Promise.allSettled([this.loadCampusVehicles(), this.loadTransportRoutes(), this.loadTransportRequisitions()]);
                else if (this.facilitySubTab === 'sports') Promise.allSettled([this.loadSportsEquipment(), this.loadSportsIssuances(), this.loadSportsBookings()]);
                else this.loadPMSchedules();
            } else if (section === 'workflow' || section === 'grievance') {
                if (this.workflowSubTab === 'nodues') this.loadNoDuesRequests();
                else if (this.workflowSubTab === 'escalations') this.loadSLAEscalations();
                else this.loadGrievances();
            } else if (section === 'finance') {
                if (this.feeSubTab === 'challans') this.loadBankChallans();
                else if (this.feeSubTab === 'cashier') this.loadCashierShifts();
                else if (this.feeSubTab === 'waivers') this.loadFeeWaivers();
                else if (this.feeSubTab === 'payments') this.loadPaymentsList();
                else if (this.feeSubTab === 'refunds') this.loadRefundsList();
                else if (this.feeSubTab === 'structures') this.loadFeeStructures();
                else if (this.feeSubTab === 'reports') Promise.allSettled([this.loadFinancialDashboard(), this.loadFinancialReport()]);
                else this.loadInvoicesList();
            } else if (section === 'mess') {
                if (this.activeRoleView === 'student' || this.activeRoleView === 'parent_guardian') {
                    Promise.allSettled([this.loadMessMenus(), this.loadMessRebates()]);
                } else if (this.messSubTab === 'menus') this.loadMessMenus();
                else if (this.messSubTab === 'subscriptions') this.loadMessSubscriptions();
                else if (this.messSubTab === 'rebates') this.loadMessRebates();
                else if (this.messSubTab === 'recipes') this.loadKitchenRecipes();
                else if (this.messSubTab === 'production') this.loadKitchenProductionLogs();
                else if (this.messSubTab === 'requisitions') this.loadKitchenRationRequisitions();
                else if (this.messSubTab === 'hygiene') this.loadKitchenHygieneAudits();
                else this.loadMessDashboard();
            } else if (section === 'inventory') {
                if (this.inventorySubTab === 'suppliers') this.loadSuppliers();
                else if (this.inventorySubTab === 'purchase_orders') this.loadPurchaseOrders();
                else if (this.inventorySubTab === 'items') this.loadInventoryItems();
                else this.loadInventoryDashboard();
            } else if (section === 'registrations') {
                Promise.allSettled([this.loadPendingRegistrations(), this.loadAdmissions(), this.loadAdmissionStats()]);
            } else if (section === 'announcements') {
                this.loadAnnouncements();
            } else if (section === 'admin') {
                if (this.activeRoleView === 'auditor') {
                    this.adminTab = 'audit';
                    this.loadAdminAuditLogs();
                } else if (this.activeRoleView === 'it_admin') {
                    if (['settings', 'users', 'registrations'].includes(this.adminTab)) {
                        this.adminTab = 'audit';
                    }
                    if (this.adminTab === 'backups') this.loadAdminBackups();
                    else if (this.adminTab === 'roles') this.loadAdminRolesAndPermissions();
                    else this.loadAdminAuditLogs();
                } else {
                    if (this.adminTab === 'users') this.loadAdminUsers();
                    else if (this.adminTab === 'registrations') this.loadPendingRegistrations();
                    else if (this.adminTab === 'roles') this.loadAdminRolesAndPermissions();
                    else if (this.adminTab === 'departments') this.loadAdminDepartments();
                    else if (this.adminTab === 'dashboards') this.loadAdminDashboards();
                    else if (this.adminTab === 'audit') this.loadAdminAuditLogs();
                    else if (this.adminTab === 'backups') this.loadAdminBackups();
                    else if (this.adminTab === 'infrastructure') this.loadInfrastructureData();
                    else if (this.adminTab === 'governance') this.loadAdminGovernance();
                    else this.loadAdminSettings();
                }
            }
            this.navigationLatencyMs = parseFloat((performance.now() - t0).toFixed(2));
        },

        selectSearchResult(item) {
            this.searchModalOpen = false;
            if (item.category === 'students' || item.category === 'allocations') {
                this.navigateTo('allocations');
                this.allocationSubTab = 'room_directory';
                // Extract clean search term (e.g. "Shreya Paul" from "Allocation #1554: Shreya Paul")
                let studentName = item.title || "";
                if (studentName.includes(":")) {
                    studentName = studentName.split(":")[1].trim();
                }
                this.roomSearchQuery = studentName;
                this.studentSearchFilterActive = studentName;
                this.showToast(`Filtered allocations for: ${studentName}`, "info");
            } else if (item.category === 'hostels' || item.category === 'rooms') {
                this.navigateTo('allocations');
                this.allocationSubTab = 'room_directory';
                this.roomSearchQuery = item.title || "";
            } else if (item.category === 'complaints') {
                this.openComplaintDetails(item.entity_id);
            } else {
                this.showToast(`Selected ${item.category}: ${item.title}`, "info");
            }
        },

        clearStudentSearchFilter() {
            this.studentSearchFilterActive = '';
            this.roomSearchQuery = '';
            this.showToast('Reset filter: showing all rooms & residents.', 'info');
        },

        // ==================== STUDENT COMPLAINT METHODS ====================
        async loadMyComplaints() {
            this.complaintsLoading = true;
            try {
                const status = this.complaintFilterStatus !== "all" ? this.complaintFilterStatus : null;
                const cat = this.complaintFilterCategory !== "all" ? this.complaintFilterCategory : null;
                this.myComplaints = await window.API.getMyComplaints(status, cat);
            } catch (err) {
                console.error("Failed to load student complaints:", err);
                this.myComplaints = [];
            } finally {
                this.complaintsLoading = false;
            }
        },

        openComplaintSubmitModal() {
            this.newComplaint = {
                category: "Plumbing",
                target_authority: "Maintenance Desk - Plumbing",
                title: "",
                description: "",
                severity: "Medium",
                room_id: (this.studentProfile && this.studentProfile.allocation) ? this.studentProfile.allocation.room_id : null,
                attachment_url: ""
            };
            this.complaintSubmitModalOpen = true;
        },

        async submitNewComplaint() {
            if (!this.newComplaint.title || !this.newComplaint.title.trim()) {
                this.showToast("Please enter a complaint title", "error");
                return;
            }
            if (!this.newComplaint.description || !this.newComplaint.description.trim()) {
                this.showToast("Please describe the issue", "error");
                return;
            }

            try {
                const res = await window.API.submitComplaint({
                    category: this.newComplaint.category,
                    target_authority: this.newComplaint.target_authority || "Maintenance Desk - Plumbing",
                    title: this.newComplaint.title.trim(),
                    description: this.newComplaint.description.trim(),
                    severity: this.newComplaint.severity,
                    room_id: this.newComplaint.room_id || undefined,
                    attachment_url: this.newComplaint.attachment_url ? this.newComplaint.attachment_url.trim() : null
                });
                this.showToast(`Grievance submitted successfully: ${res.complaint_id}`, "success");
                this.complaintSubmitModalOpen = false;
                await this.loadMyComplaints();
                this.loadDashboardStats();
            } catch (err) {
                this.showToast(`Submission failed: ${err.message}`, "error");
            }
        },

        async openComplaintDetails(complaintId) {
            try {
                this.selectedComplaint = await window.API.getComplaintDetails(complaintId);
                this.complaintNewComment = "";
                this.complaintReopenReason = "";
                this.complaintRating = this.selectedComplaint.feedback_rating || 5;
                this.complaintFeedbackComment = this.selectedComplaint.feedback_comment || "";
                this.complaintDetailModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load grievance details: ${err.message}`, "error");
            }
        },

        async postComplaintComment() {
            if (!this.complaintNewComment || !this.complaintNewComment.trim()) return;
            try {
                const res = await window.API.addComplaintComment(this.selectedComplaint.id, this.complaintNewComment.trim());
                this.showToast("Comment added to record", "success");
                this.selectedComplaint.updates = res.updates || [];
                this.complaintNewComment = "";
                await this.loadMyComplaints();
            } catch (err) {
                this.showToast(`Comment failed: ${err.message}`, "error");
            }
        },

        async triggerReopenComplaint() {
            if (!this.complaintReopenReason || !this.complaintReopenReason.trim()) {
                this.showToast("Please provide an explanation for reopening", "error");
                return;
            }
            try {
                const res = await window.API.reopenComplaint(this.selectedComplaint.id, this.complaintReopenReason.trim());
                this.showToast(`Grievance reopened (Ticket #${res.complaint_id})`, "info");
                this.selectedComplaint = res;
                this.complaintReopenReason = "";
                await this.loadMyComplaints();
                this.loadDashboardStats();
            } catch (err) {
                this.showToast(`Reopening failed: ${err.message}`, "error");
            }
        },

        async submitComplaintFeedback() {
            try {
                const res = await window.API.submitComplaintFeedback(
                    this.selectedComplaint.id,
                    this.complaintRating,
                    this.complaintFeedbackComment
                );
                this.showToast("Feedback submitted. Thank you!", "success");
                this.selectedComplaint = res;
                await this.loadMyComplaints();
            } catch (err) {
                this.showToast(`Feedback failed: ${err.message}`, "error");
            }
        },

        // ==================== MAINTENANCE WORK-ORDER METHODS ====================
        get filteredMaintenanceTasks() {
            if (!this.maintenanceTasks) return [];
            if (this.maintenanceFilterCategory === 'all') return this.maintenanceTasks;
            const filter = (this.maintenanceFilterCategory || '').toLowerCase();
            return this.maintenanceTasks.filter(t => {
                const cat = (t.category || '').toLowerCase();
                const title = (t.title || '').toLowerCase();
                const desc = (t.description || '').toLowerCase();
                const combined = `${cat} ${title} ${desc}`;
                if (filter === 'electrician' || filter === 'electrical') return combined.includes('elect') || combined.includes('power') || combined.includes('light');
                if (filter === 'plumber' || filter === 'plumbing') return combined.includes('plumb') || combined.includes('water') || combined.includes('pipe') || combined.includes('tap') || combined.includes('drain');
                if (filter === 'chef' || filter === 'kitchen' || filter === 'mess') return combined.includes('mess') || combined.includes('kitchen') || combined.includes('cook') || combined.includes('food') || combined.includes('dining');
                if (filter === 'carpenter' || filter === 'carpentry') return combined.includes('carpent') || combined.includes('wood') || combined.includes('door') || combined.includes('lock') || combined.includes('bed') || combined.includes('chair');
                return combined.includes(filter);
            });
        },

        async loadMaintenanceTasks() {
            this.maintenanceLoading = true;
            try {
                const status = this.maintenanceFilterStatus !== "all" ? this.maintenanceFilterStatus : null;
                const prio = this.maintenanceFilterPriority !== "all" ? this.maintenanceFilterPriority : null;
                this.maintenanceTasks = await window.API.getMaintenanceTasks(status, prio);
            } catch (err) {
                console.error("Failed to load maintenance tasks:", err);
                this.maintenanceTasks = [];
            } finally {
                this.maintenanceLoading = false;
            }
        },

        async loadStaffAvailability() {
            try {
                this.staffAvailabilityList = await window.API.getStaffAvailability();
            } catch (err) {
                this.staffAvailabilityList = [];
            }
        },

        async openMaintenanceTaskDetails(taskId) {
            try {
                this.selectedMaintenanceTask = await window.API.getMaintenanceTask(taskId);
                this.taskProgressNote = "";
                this.maintenanceTaskDetailModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load task details: ${err.message}`, "error");
            }
        },

        async handleAcceptTask(taskId) {
            try {
                const res = await window.API.acceptMaintenanceTask(taskId);
                this.showToast(`Task ${res.task_code} accepted`, "success");
                await this.loadMaintenanceTasks();
                if (this.selectedMaintenanceTask && this.selectedMaintenanceTask.id === taskId) {
                    this.selectedMaintenanceTask = res;
                }
            } catch (err) {
                this.showToast(`Failed to accept: ${err.message}`, "error");
            }
        },

        async handleStartTask(taskId) {
            try {
                const res = await window.API.startMaintenanceTask(taskId);
                this.showToast(`Task ${res.task_code} started`, "info");
                await this.loadMaintenanceTasks();
                if (this.selectedMaintenanceTask && this.selectedMaintenanceTask.id === taskId) {
                    this.selectedMaintenanceTask = res;
                }
            } catch (err) {
                this.showToast(`Failed to start: ${err.message}`, "error");
            }
        },

        openHoldTaskModal(task) {
            this.selectedMaintenanceTask = task;
            this.taskHoldForm = { hold_reason: "", notes: "" };
            this.maintenanceHoldModalOpen = true;
        },

        async submitHoldTask() {
            if (!this.taskHoldForm.hold_reason || !this.taskHoldForm.hold_reason.trim()) {
                this.showToast("Please provide reason for holding work", "error");
                return;
            }
            try {
                const res = await window.API.holdMaintenanceTask(
                    this.selectedMaintenanceTask.id,
                    this.taskHoldForm.hold_reason.trim(),
                    this.taskHoldForm.notes.trim()
                );
                this.showToast(`Task ${res.task_code} set to On Hold`, "warning");
                this.maintenanceHoldModalOpen = false;
                await this.loadMaintenanceTasks();
                if (this.selectedMaintenanceTask && this.selectedMaintenanceTask.id === res.id) {
                    this.selectedMaintenanceTask = res;
                }
            } catch (err) {
                this.showToast(`Failed to hold: ${err.message}`, "error");
            }
        },

        openCompleteTaskModal(task) {
            this.selectedMaintenanceTask = task;
            this.taskCompleteForm = {
                resolution_notes: "",
                actual_cost: task.estimated_cost || 0,
                completion_photo_url: ""
            };
            this.maintenanceCompleteModalOpen = true;
        },

        async submitCompleteTask() {
            if (!this.taskCompleteForm.resolution_notes || !this.taskCompleteForm.resolution_notes.trim()) {
                this.showToast("Please enter repair resolution notes", "error");
                return;
            }
            try {
                const res = await window.API.completeMaintenanceTask(
                    this.selectedMaintenanceTask.id,
                    this.taskCompleteForm.resolution_notes.trim(),
                    this.taskCompleteForm.actual_cost,
                    this.taskCompleteForm.completion_photo_url ? this.taskCompleteForm.completion_photo_url.trim() : null
                );
                this.showToast(`Task ${res.task_code} marked Completed`, "success");
                this.maintenanceCompleteModalOpen = false;
                await this.loadMaintenanceTasks();
                if (this.selectedMaintenanceTask && this.selectedMaintenanceTask.id === res.id) {
                    this.selectedMaintenanceTask = res;
                }
            } catch (err) {
                this.showToast(`Failed to complete: ${err.message}`, "error");
            }
        },

        async submitTaskProgress() {
            if (!this.taskProgressNote || !this.taskProgressNote.trim()) return;
            try {
                const res = await window.API.updateMaintenanceTaskProgress(this.selectedMaintenanceTask.id, this.taskProgressNote.trim());
                this.showToast("Progress log added", "success");
                this.selectedMaintenanceTask = res;
                this.taskProgressNote = "";
                await this.loadMaintenanceTasks();
            } catch (err) {
                this.showToast(`Failed to add note: ${err.message}`, "error");
            }
        },

        // ==================== WARDEN WORKFLOW METHODS ====================
        async loadWardenComplaints() {
            this.wardenComplaintsLoading = true;
            try {
                const res = await window.API.getComplaints(
                    null,
                    this.wardenComplaintFilterStatus,
                    this.wardenComplaintFilterCategory,
                    null,
                    this.wardenComplaintSearch ? this.wardenComplaintSearch.trim() : null,
                    this.wardenComplaintsPage,
                    15
                );
                this.wardenComplaints = res.items || [];
                this.wardenComplaintsTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load warden complaints:", err);
                this.wardenComplaints = [];
            } finally {
                this.wardenComplaintsLoading = false;
            }
        },

        async loadComplaintAnalytics() {
            try {
                this.complaintAnalytics = await window.API.getComplaintAnalytics();
            } catch (err) {
                console.error("Failed to load complaint analytics:", err);
            }
        },

        openAssignModal(complaint) {
            this.selectedComplaint = complaint;
            this.complaintAssignForm = {
                assigned_to: (this.staffAvailabilityList && this.staffAvailabilityList.length > 0) ? this.staffAvailabilityList[0].user_id : "",
                priority: complaint.severity || "Medium",
                deadline: "",
                internal_remarks: "",
                affects_occupancy: complaint.severity === "Critical"
            };
            this.complaintAssignModalOpen = true;
        },

        async submitAssignComplaint() {
            if (!this.complaintAssignForm.assigned_to) {
                this.showToast("Please select a maintenance technician", "error");
                return;
            }
            try {
                const res = await window.API.assignComplaint(
                    this.selectedComplaint.id,
                    parseInt(this.complaintAssignForm.assigned_to),
                    this.complaintAssignForm.priority,
                    this.complaintAssignForm.deadline || null,
                    this.complaintAssignForm.internal_remarks.trim(),
                    this.complaintAssignForm.affects_occupancy
                );
                this.showToast(`Complaint ${res.complaint_id} assigned to technician`, "success");
                this.complaintAssignModalOpen = false;
                await this.loadWardenComplaints();
                await this.loadComplaintAnalytics();
                this.loadMaintenanceTasks();
                this.loadDashboardStats();
            } catch (err) {
                this.showToast(`Assignment failed: ${err.message}`, "error");
            }
        },

        openRejectModal(complaint) {
            this.selectedComplaint = complaint;
            this.complaintRejectForm = { reason: "" };
            this.complaintRejectModalOpen = true;
        },

        async submitRejectComplaint() {
            if (!this.complaintRejectForm.reason || !this.complaintRejectForm.reason.trim()) {
                this.showToast("Please provide justification for rejection", "error");
                return;
            }
            try {
                const res = await window.API.rejectComplaint(this.selectedComplaint.id, this.complaintRejectForm.reason.trim());
                this.showToast(`Complaint ${res.complaint_id} rejected`, "info");
                this.complaintRejectModalOpen = false;
                await this.loadWardenComplaints();
                await this.loadComplaintAnalytics();
                this.loadDashboardStats();
            } catch (err) {
                this.showToast(`Rejection failed: ${err.message}`, "error");
            }
        },

        openEscalateModal(complaint) {
            this.selectedComplaint = complaint;
            this.complaintEscalateForm = { reason: "" };
            this.complaintEscalateModalOpen = true;
        },

        async submitEscalateComplaint() {
            if (!this.complaintEscalateForm.reason || !this.complaintEscalateForm.reason.trim()) {
                this.showToast("Please explain reasons for escalation", "error");
                return;
            }
            try {
                const res = await window.API.escalateComplaint(this.selectedComplaint.id, this.complaintEscalateForm.reason.trim());
                this.showToast(`Complaint ${res.complaint_id} escalated to Senior Administration`, "warning");
                this.complaintEscalateModalOpen = false;
                await this.loadWardenComplaints();
                await this.loadComplaintAnalytics();
            } catch (err) {
                this.showToast(`Escalation failed: ${err.message}`, "error");
            }
        },

        async handleWardenCloseComplaint(complaintId) {
            this.openConfirmModal(
                "Approve Grievance Closure",
                "Have you inspected and verified that the repair meets institutional standards and that the room/bed is restored?",
                async () => {
                    try {
                        const res = await window.API.closeComplaint(complaintId, "Resolution inspected and verified by Warden.");
                        this.showToast(`Grievance ${res.complaint_id} verified and closed`, "success");
                        await this.loadWardenComplaints();
                        await this.loadComplaintAnalytics();
                        this.loadMaintenanceTasks();
                        this.loadDashboardStats();
                    } catch (err) {
                        this.showToast(`Closure failed: ${err.message}`, "error");
                    }
                },
                "Approve Closure",
                "primary"
            );
        },

        // ==================== ATTENDANCE MODULE ====================
        async loadAttendanceSummary() {
            if (this.activeRoleView === 'student' || this.activeRoleView === 'parent_guardian') {
                return;
            }
            try {
                this.attendanceSummary = await window.API.getDailyAttendanceSummary(
                    this.attendanceDate,
                    this.attendanceHostelId || null
                );
            } catch (err) {
                console.error("Attendance summary error:", err);
            }
        },

        async loadStudentsForMarking() {
            if (this.activeRoleView === 'student' || this.activeRoleView === 'parent_guardian') {
                return;
            }
            try {
                let d = (this.attendanceDate || "").trim();
                if (!d) {
                    d = new Date().toISOString().split("T")[0];
                    this.attendanceDate = d;
                }
                const rawStudents = await window.API.getStudentsForMarking(
                    d,
                    this.attendanceHostelId || null,
                    this.attendanceBuildingId || null,
                    this.attendanceFloorId || null,
                    this.attendanceRoomId || null
                );
                
                // Deduplicate strictly by student_id to prevent any Alpine DOM key collisions
                const seenStudentIds = new Set();
                const uniqueStudents = [];
                for (const s of (rawStudents || [])) {
                    if (!seenStudentIds.has(s.student_id)) {
                        seenStudentIds.add(s.student_id);
                        uniqueStudents.push(s);
                    }
                }

                this.attendanceMarkingStudents = uniqueStudents.map(s => {
                    let isOnLeave = !!s.is_on_leave || s.marked_status === "On_Leave" || s.marked_status === "On Leave" || s.suggested_status === "On Leave";
                    let initialStatus = "Not Marked";
                    if (isOnLeave) {
                        initialStatus = "On Leave";
                    } else if (s.marked_status && s.marked_status !== "Not Marked") {
                        initialStatus = s.marked_status;
                    }
                    return {
                        student_id: s.student_id,
                        student_name: s.student_name,
                        roll_no: s.roll_no,
                        room_number: s.room_number,
                        bed_code: s.bed_code,
                        hostel_name: s.hostel_name || 'Main Hostel',
                        status: initialStatus,
                        remarks: s.marked_remarks || "",
                        is_already_marked: !!s.marked_status && s.marked_status !== "Not Marked",
                        is_on_leave: isOnLeave
                    };
                });
                
                if (this.attendanceMarkingStudents.length === 0) {
                    this.showToast("No active resident students found for the selected scope.", "info");
                } else {
                    this.showToast(`Loaded ${this.attendanceMarkingStudents.length} resident students for roll call.`, "success");
                }
            } catch (err) {
                this.showToast(`Failed to load students for roll call: ${err.message}`, "error");
            }
        },

        getHostelMarkingGroups() {
            const groups = {};
            for (const st of (this.attendanceMarkingStudents || [])) {
                const hName = st.hostel_name || 'Rabindranath Tagore Hostel';
                if (!groups[hName]) {
                    groups[hName] = {
                        name: hName,
                        students: []
                    };
                }
                groups[hName].students.push(st);
            }
            return Object.values(groups);
        },

        async loadAttendanceRecords() {
            try {
                const filters = {
                    date: this.attendanceDate || null,
                    hostel_id: this.attendanceHostelId || null,
                    status: this.attendanceFilterStatus !== "all" ? this.attendanceFilterStatus : null,
                    limit: 100,
                    offset: 0
                };
                const res = await window.API.getAttendanceRecords(filters);
                this.attendanceRecords = res.records || [];
                this.attendanceRecordsTotal = res.total || 0;
                this.showToast(`Fetched ${this.attendanceRecords.length} attendance audit log records.`, "info");
            } catch (err) {
                this.showToast(`Failed to load attendance records: ${err.message}`, "error");
            }
        },

        async loadAttendanceReports() {
            try {
                this.attendanceReportData = await window.API.getAttendanceReports(
                    this.attendanceReportStartDate,
                    this.attendanceReportEndDate,
                    this.attendanceHostelId || null
                );
                const count = this.attendanceReportData?.student_reports?.length || 0;
                this.showToast(`Generated attendance analytics for ${count} students.`, "success");
            } catch (err) {
                this.showToast(`Failed to generate attendance report: ${err.message}`, "error");
            }
        },

        async openStudentAttendanceHistoryModal(item) {
            this.selectedStudentAttendanceHistory = item;
            this.studentAttendanceHistoryTimeline = [];
            this.studentAttendanceHistoryLoading = true;
            this.studentAttendanceHistoryModalOpen = true;
            try {
                const res = await window.API.getStudentAttendanceHistory(item.student_id);
                this.studentAttendanceHistoryTimeline = res.history || [];
            } catch (err) {
                this.showToast(`Failed to load student history: ${err.message}`, "error");
            } finally {
                this.studentAttendanceHistoryLoading = false;
            }
        },

        async submitAttendanceSheet() {
            if (!this.attendanceMarkingStudents.length) {
                this.showToast("No resident students loaded for attendance marking.", "warning");
                return;
            }
            if (this.actionBusy.attendanceSubmit) return;
            this.actionBusy.attendanceSubmit = true;
            try {
                // Enforce approved leave lock strictly
                this.attendanceMarkingStudents.forEach(s => {
                    if (s.is_on_leave) s.status = "On Leave";
                });
                const activeToMark = this.attendanceMarkingStudents.filter(s => s.status && s.status !== "Not Marked");
                if (activeToMark.length === 0) {
                    this.showToast("All students are set to 'Not Marked'. Please mark at least one student before saving.", "warning");
                    return;
                }
                const records = activeToMark.map(s => ({
                    student_id: s.student_id,
                    status: s.is_on_leave ? "On_Leave" : (s.status === "On Leave" ? "On_Leave" : s.status),
                    remarks: s.remarks || ""
                }));
                const res = await window.API.bulkMarkAttendance({
                    date: this.attendanceDate,
                    records,
                    hostel_id: this.attendanceHostelId ? parseInt(this.attendanceHostelId) : null
                });
                this.showToast(`Attendance saved: ${res.marked_count} marked, ${res.skipped_count} skipped.`, "success");
                await this.loadAttendanceSummary();
                await this.loadStudentsForMarking();
            } catch (err) {
                this.showToast(`Failed to submit attendance: ${err.message}`, "error");
            } finally {
                this.actionBusy.attendanceSubmit = false;
            }
        },

        openAttendanceCorrectionModal(rec) {
            this.attendanceCorrectionModal = {
                open: true,
                attendanceId: rec.id,
                studentName: rec.student_name,
                date: rec.date,
                previousStatus: rec.status,
                newStatus: rec.status === "Present" ? "Absent" : "Present",
                reason: ""
            };
        },

        async submitAttendanceCorrection() {
            const m = this.attendanceCorrectionModal;
            if (!m.reason || m.reason.trim().length < 5) {
                this.showToast("Mandatory audit reason required (minimum 5 characters).", "error");
                return;
            }
            try {
                await window.API.correctAttendance(m.attendanceId, {
                    new_status: m.newStatus,
                    reason: m.reason.trim()
                });
                this.showToast(`Attendance status corrected to ${m.newStatus}`, "success");
                this.attendanceCorrectionModal.open = false;
                await this.loadAttendanceRecords();
                await this.loadAttendanceSummary();
            } catch (err) {
                this.showToast(`Correction failed: ${err.message}`, "error");
            }
        },

        // ==================== LEAVE & OUTPASS MODULE ====================
        async loadLeaveApplications() {
            try {
                const filters = {
                    status: this.leaveFilterStatus !== "all" ? this.leaveFilterStatus : null,
                    leave_type: this.leaveFilterType !== "all" ? this.leaveFilterType : null,
                    limit: 50,
                    offset: 0
                };
                const res = await window.API.getLeaveApplications(filters);
                this.leaveApplications = res.records || [];
                this.leaveApplicationsTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load leave applications:", err);
            }
        },

        async submitNewLeave(isDraft = false) {
            const form = this.newLeave;
            if (!form.reason || form.reason.trim().length < 5) {
                this.showToast("Please provide a valid leave reason (min 5 characters).", "error");
                return;
            }
            if (!form.destination || !form.destination.trim()) {
                this.showToast("Please enter travel destination address.", "error");
                return;
            }
            try {
                form.emergency_contact = this.validatePhone10(form.emergency_contact, "Emergency contact phone", true);
                if (form.guardian_contact && String(form.guardian_contact).trim()) {
                    form.guardian_contact = this.validatePhone10(form.guardian_contact, "Guardian phone number", false);
                }
            } catch (phoneErr) {
                this.showToast(phoneErr.message, "error");
                return;
            }
            try {
                form.is_draft = isDraft;
                const res = await window.API.submitLeaveApplication(form);
                this.showToast(isDraft ? "Leave saved as Draft" : "Leave application submitted to Warden", "success");
                this.leaveSubTab = "my_leaves";
                await this.loadLeaveApplications();
            } catch (err) {
                this.showToast(`Submission failed: ${err.message}`, "error");
            }
        },

        async openLeaveDetails(leaveId) {
            try {
                this.selectedLeave = await window.API.getLeaveApplication(leaveId);
                this.leaveDetailModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load details: ${err.message}`, "error");
            }
        },

        async handleApproveLeave(leaveId) {
            this.openConfirmModal(
                "Approve Student Leave Request",
                "Approving this request will automatically generate a verified digital gate outpass for campus departure. Proceed?",
                async () => {
                    try {
                        const res = await window.API.approveLeaveApplication(leaveId, "Approved by Warden");
                        this.showToast(`Leave approved! Outpass #${res.outpass ? res.outpass.outpass_number : ''} issued.`, "success");
                        await this.loadLeaveApplications();
                        await this.loadOutpasses();
                        if (this.selectedLeave && this.selectedLeave.id === leaveId) {
                            this.selectedLeave = res;
                        }
                    } catch (err) {
                        this.showToast(`Approval failed: ${err.message}`, "error");
                    }
                },
                "Approve & Issue Outpass",
                "primary"
            );
        },

        openLeaveRejectModal(leaveId) {
            this.leaveRejectModalOpen = true;
            this.leaveRejectReason = "";
            if (this.selectedLeave && this.selectedLeave.id === leaveId) {
                // Already selected
            } else {
                this.openLeaveDetails(leaveId);
            }
        },

        async submitLeaveReject() {
            if (!this.leaveRejectReason || this.leaveRejectReason.trim().length < 5) {
                this.showToast("Mandatory justification reason required for rejection (min 5 characters).", "error");
                return;
            }
            try {
                const res = await window.API.rejectLeaveApplication(this.selectedLeave.id, this.leaveRejectReason.trim());
                this.showToast(`Leave request #${res.id} has been rejected.`, "warning");
                this.leaveRejectModalOpen = false;
                await this.loadLeaveApplications();
                if (this.selectedLeave) {
                    this.selectedLeave = res;
                }
            } catch (err) {
                this.showToast(`Rejection failed: ${err.message}`, "error");
            }
        },

        async loadOutpasses() {
            try {
                const filters = {
                    status: this.outpassFilterStatus !== "all" ? this.outpassFilterStatus : null,
                    limit: 50,
                    offset: 0
                };
                const res = await window.API.getOutpasses(filters);
                this.outpassesList = res.records || [];
                this.outpassesTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load outpasses:", err);
            }
        },

        async loadOverdueOutpasses() {
            try {
                this.overdueOutpassesList = await window.API.getOverdueOutpasses();
            } catch (err) {
                console.error("Failed to load overdue outpasses:", err);
            }
        },

        async handleVerifyGateExit(outpassRef) {
            try {
                const res = await window.API.verifyOutpassExit(outpassRef, this.outpassVerifyRemarks || "Verified gate exit");
                this.showToast(`Gate departure verified for student: Outpass #${res.outpass ? res.outpass.outpass_number : outpassRef}`, "success");
                await this.loadOutpasses();
                await this.loadOverdueOutpasses();
                this.outpassVerifyRemarks = "";
                if (this.selectedLeave) this.selectedLeave = res;
            } catch (err) {
                this.showToast(`Exit verification failed: ${err.message}`, "error");
            }
        },

        async handleVerifyGateReturn(outpassRef) {
            try {
                const res = await window.API.verifyOutpassReturn(outpassRef, this.outpassVerifyRemarks || "Verified gate return");
                this.showToast(`Gate return verified! Welcome back.`, "success");
                await this.loadOutpasses();
                await this.loadOverdueOutpasses();
                this.outpassVerifyRemarks = "";
                if (this.selectedLeave) this.selectedLeave = res;
            } catch (err) {
                this.showToast(`Return verification failed: ${err.message}`, "error");
            }
        },

        // ==================== VISITOR MANAGEMENT MODULE ====================
        async loadVisitors() {
            await Promise.allSettled([this.loadActiveVisitors(), this.loadVisitorLogs()]);
        },

        async loadActiveVisitors() {
            try {
                this.activeVisitorsList = await window.API.getActiveVisitors();
            } catch (err) {
                console.error("Failed to load active visitors:", err);
            }
        },

        async loadVisitorLogs() {
            try {
                const filters = {
                    status: this.visitorFilterStatus !== "all" ? this.visitorFilterStatus : null,
                    search: this.visitorSearch || null,
                    limit: 50,
                    offset: 0
                };
                const res = await window.API.getVisitorLogs(filters);
                this.visitorLogs = res.records || [];
                this.visitorLogsTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load visitor logs:", err);
            }
        },

        async verifyVisitorStudentId() {
            const ref = String(this.newVisitor.student_id || "").trim();
            this.verifiedVisitorStudent = null;
            this.visitorStudentError = "";
            if (!ref) {
                this.visitorStudentError = "Enter a valid Resident Student ID (e.g. STU-2026-0001).";
                return null;
            }
            this.verifyingVisitorStudent = true;
            try {
                const st = await window.API.verifyVisitorStudent(ref);
                this.verifiedVisitorStudent = st;
                return st;
            } catch (err) {
                this.visitorStudentError = err.message || "Resident Student ID not found or ineligible.";
                return null;
            } finally {
                this.verifyingVisitorStudent = false;
            }
        },

        async submitVisitorRegistration() {
            const form = this.newVisitor;
            if (!form.name || form.name.trim().length < 2) {
                this.showToast("Please enter visitor's legal name.", "error");
                return;
            }
            const phoneDigits = (form.phone || '').replace(/\D/g, '');
            if (phoneDigits.length !== 10) {
                this.showToast("Contact phone number must be exactly 10 digits (0-9).", "error");
                return;
            }
            if (!form.id_proof_number || form.id_proof_number.trim().length < 4) {
                this.showToast("Please enter ID proof document number.", "error");
                return;
            }
            if (!String(form.student_id || '').trim()) {
                this.visitorStudentError = "Resident Student ID is required.";
                this.showToast("Please enter and verify the Resident Student ID.", "error");
                return;
            }
            if (!form.purpose || form.purpose.trim().length < 3) {
                this.showToast("Please state visit purpose.", "error");
                return;
            }
            if (this.actionBusy.visitorSubmit) return;
            this.actionBusy.visitorSubmit = true;
            try {
                const verified = await this.verifyVisitorStudentId();
                if (!verified) {
                    this.showToast(this.visitorStudentError || "Resident student verification failed.", "error");
                    return;
                }
                const payload = { ...form, student_id: String(verified.student_roll_no || form.student_id).trim() };
                const res = await window.API.registerVisitor(payload);
                this.showToast(`Visitor pass #${res.pass_number} created for ${verified.student_name}!`, "success");
                this.visitorSubTab = "active";
                this.verifiedVisitorStudent = null;
                this.visitorStudentError = "";
                this.newVisitor = {
                    name: "",
                    phone: "",
                    id_proof_type: "Aadhaar",
                    id_proof_number: "",
                    address: "",
                    student_id: "",
                    purpose: "Family Visit",
                    expected_exit_time: "",
                    immediate_checkin: true
                };
                await this.loadActiveVisitors();
                await this.loadVisitorLogs();
            } catch (err) {
                this.showToast(`Registration failed: ${err.message}`, "error");
            } finally {
                this.actionBusy.visitorSubmit = false;
            }
        },

        async openVisitorDetails(id) {
            try {
                this.selectedVisitor = await window.API.getVisitorLog(id);
                this.visitorDetailModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load details: ${err.message}`, "error");
            }
        },

        async handleApproveVisitor(id) {
            this.openConfirmModal(
                "Approve Visitor Pass",
                "Do you authorize this visitor entry onto the hostel campus?",
                async () => {
                    try {
                        const res = await window.API.approveVisitor(id, "Approved by Warden");
                        this.showToast(`Pass #${res.pass_number} approved!`, "success");
                        await this.loadVisitorLogs();
                        await this.loadActiveVisitors();
                        if (this.selectedVisitor && this.selectedVisitor.id === id) {
                            this.selectedVisitor = res;
                        }
                    } catch (err) {
                        this.showToast(`Approval failed: ${err.message}`, "error");
                    }
                },
                "Approve Entry",
                "primary"
            );
        },

        openVisitorRejectModal(id) {
            this.visitorRejectModalOpen = true;
            this.visitorRejectReason = "";
            if (this.selectedVisitor && this.selectedVisitor.id === id) {
                // already selected
            } else {
                this.openVisitorDetails(id);
            }
        },

        async submitVisitorReject() {
            if (!this.visitorRejectReason || this.visitorRejectReason.trim().length < 5) {
                this.showToast("Mandatory reason required to reject visitor (min 5 characters).", "error");
                return;
            }
            try {
                const res = await window.API.rejectVisitor(this.selectedVisitor.id, this.visitorRejectReason.trim());
                this.showToast(`Visitor pass #${res.pass_number} denied.`, "warning");
                this.visitorRejectModalOpen = false;
                await this.loadVisitorLogs();
                if (this.selectedVisitor) this.selectedVisitor = res;
            } catch (err) {
                this.showToast(`Rejection failed: ${err.message}`, "error");
            }
        },

        async handleVisitorCheckIn(id) {
            try {
                const res = await window.API.checkInVisitor(id, "Gate check-in recorded");
                this.showToast(`Visitor checked in: Pass #${res.pass_number}`, "success");
                await this.loadActiveVisitors();
                await this.loadVisitorLogs();
                if (this.selectedVisitor) this.selectedVisitor = res;
            } catch (err) {
                this.showToast(`Check-in failed: ${err.message}`, "error");
            }
        },

        async handleVisitorCheckOut(id) {
            try {
                const res = await window.API.checkOutVisitor(id, "Gate check-out recorded");
                this.showToast(`Visitor checked out successfully.`, "success");
                await this.loadActiveVisitors();
                await this.loadVisitorLogs();
                if (this.selectedVisitor) this.selectedVisitor = res;
            } catch (err) {
                this.showToast(`Check-out failed: ${err.message}`, "error");
            }
        },

        // ==================== FEE & FINANCIAL MANAGEMENT METHODS ====================
        async loadFeeStructures() {
            try {
                this.feeStructures = await window.API.getFeeStructures();
            } catch (err) {
                console.error("Failed to load fee structures:", err);
            }
        },

        async loadInvoicesList() {
            try {
                const params = {};
                if (this.invoiceFilterStatus && this.invoiceFilterStatus !== 'all') {
                    params.status = this.invoiceFilterStatus;
                }
                if (this.invoiceSearch && this.invoiceSearch.trim()) {
                    params.invoice_number = this.invoiceSearch.trim();
                }
                const res = await window.API.getInvoices(params);
                this.invoicesList = res.records || [];
                this.invoicesTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load invoices:", err);
            }
        },

        async handleCreateFeeStructure() {
            try {
                const payload = {
                    ...this.newFeeStructure,
                    amount: parseFloat(this.newFeeStructure.amount),
                    late_fine_amount: parseFloat(this.newFeeStructure.late_fine_amount || 0),
                    hostel_id: this.newFeeStructure.hostel_id ? parseInt(this.newFeeStructure.hostel_id) : null
                };
                const res = await window.API.createFeeStructure(payload);
                this.showToast(`Fee structure '${res.name}' created successfully!`, "success");
                this.feeStructureModalOpen = false;
                await this.loadFeeStructures();
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        async handleDeleteFeeStructure(id) {
            if (!confirm("Are you sure you want to deactivate this fee structure?")) return;
            try {
                const res = await window.API.deleteFeeStructure(id);
                this.showToast(res.message, "success");
                await this.loadFeeStructures();
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        async handleCreateInvoice() {
            try {
                const payload = {
                    ...this.newInvoice,
                    student_id: parseInt(this.newInvoice.student_id),
                    fee_structure_id: this.newInvoice.fee_structure_id ? parseInt(this.newInvoice.fee_structure_id) : null,
                    total_amount: parseFloat(this.newInvoice.total_amount),
                    discount_amount: parseFloat(this.newInvoice.discount_amount || 0)
                };
                const res = await window.API.createInvoice(payload);
                this.showToast(`Invoice ${res.invoice_number} generated for student #${res.student_id}!`, "success");
                this.newInvoiceModalOpen = false;
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        async handleCreateBulkInvoices() {
            try {
                if (!this.bulkInvoiceForm.fee_structure_id) {
                    this.showToast("Please select a fee structure.", "warning");
                    return;
                }
                const payload = {
                    ...this.bulkInvoiceForm,
                    fee_structure_id: parseInt(this.bulkInvoiceForm.fee_structure_id),
                    hostel_id: this.bulkInvoiceForm.hostel_id ? parseInt(this.bulkInvoiceForm.hostel_id) : null
                };
                const res = await window.API.createBulkInvoices(payload);
                this.showToast(`Bulk invoicing complete: ${res.invoices_created} invoices generated (${res.skipped_duplicates} skipped).`, "success");
                this.bulkInvoiceModalOpen = false;
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        openDiscountModal(inv) {
            this.discountForm = {
                invoice_id: inv.id,
                amount: "",
                reason: ""
            };
            this.discountModalOpen = true;
        },

        async handleApplyDiscount() {
            try {
                const res = await window.API.applyInvoiceDiscount(
                    this.discountForm.invoice_id,
                    parseFloat(this.discountForm.amount),
                    this.discountForm.reason
                );
                this.showToast(`Discount of ₹${this.discountForm.amount} applied to ${res.invoice_number}`, "success");
                this.discountModalOpen = false;
                await this.loadInvoicesList();
                if (this.selectedInvoice && this.selectedInvoice.id === res.id) {
                    this.selectedInvoice = res;
                }
            } catch (err) {
                this.showToast(`Discount error: ${err.message}`, "error");
            }
        },

        openCancelModal(inv) {
            this.cancelForm = {
                invoice_id: inv.id,
                reason: ""
            };
            this.cancelInvoiceModalOpen = true;
        },

        async handleCancelInvoice() {
            try {
                const res = await window.API.cancelInvoice(this.cancelForm.invoice_id, this.cancelForm.reason);
                this.showToast(res.message, "success");
                this.cancelInvoiceModalOpen = false;
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Cancel error: ${err.message}`, "error");
            }
        },

        async viewInvoiceDetails(id) {
            try {
                this.selectedInvoice = await window.API.getInvoice(id);
                this.invoiceDetailModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load invoice: ${err.message}`, "error");
            }
        },

        async viewInvoiceReceipt(id) {
            try {
                this.activeReceipt = await window.API.getInvoiceReceipt(id);
                this.receiptModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load receipt: ${err.message}`, "error");
            }
        },

        async loadPaymentsList() {
            try {
                const params = {};
                if (this.paymentMethodFilter && this.paymentMethodFilter !== 'all') {
                    params.payment_method = this.paymentMethodFilter;
                }
                if (this.paymentSearch && this.paymentSearch.trim()) {
                    params.payment_reference = this.paymentSearch.trim();
                }
                const res = await window.API.getPayments(params);
                this.paymentsList = res.records || [];
                this.paymentsTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load payments:", err);
            }
        },

        async loadRefundsList() {
            try {
                const res = await window.API.getRefunds();
                this.refundsList = res.records || [];
                this.refundsTotal = res.total || 0;
            } catch (err) {
                console.error("Failed to load refunds:", err);
            }
        },

        openRecordPaymentModal(inv) {
            const balance = inv ? inv.outstanding_balance : 0;
            this.newPayment = {
                invoice_id: inv ? inv.id : null,
                amount: balance > 0 ? balance : "",
                payment_method: "UPI",
                transaction_id: "",
                notes: `Payment for ${inv ? inv.invoice_number : ''}`
            };
            this.recordPaymentModalOpen = true;
        },

        async handleRecordPayment() {
            try {
                const payload = {
                    invoice_id: parseInt(this.newPayment.invoice_id),
                    amount: parseFloat(this.newPayment.amount),
                    payment_method: this.newPayment.payment_method,
                    transaction_id: this.newPayment.transaction_id,
                    notes: this.newPayment.notes
                };
                const res = await window.API.recordPayment(payload);
                this.showToast(`Payment ${res.payment_reference} of ₹${res.amount} recorded successfully!`, "success");
                this.recordPaymentModalOpen = false;
                await this.loadInvoicesList();
                await this.loadPaymentsList();
            } catch (err) {
                this.showToast(`Payment error: ${err.message}`, "error");
            }
        },

        openReversePaymentModal(pay) {
            this.reversePaymentForm = {
                payment_id: pay.id,
                reason: ""
            };
            this.reversePaymentModalOpen = true;
        },

        async handleReversePayment() {
            try {
                const res = await window.API.reversePayment(
                    this.reversePaymentForm.payment_id,
                    this.reversePaymentForm.reason
                );
                this.showToast(res.message, "success");
                this.reversePaymentModalOpen = false;
                await this.loadPaymentsList();
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Reversal error: ${err.message}`, "error");
            }
        },

        async viewPaymentReceipt(id) {
            try {
                this.activePaymentReceipt = await window.API.getPayment(id);
                this.paymentReceiptModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load payment receipt: ${err.message}`, "error");
            }
        },

        openRequestRefundModal(pay) {
            this.newRefund = {
                payment_id: pay.id,
                amount: pay.amount,
                reason: "",
                refund_method: "Bank_Transfer"
            };
            this.requestRefundModalOpen = true;
        },

        async handleRequestRefund() {
            try {
                const payload = {
                    payment_id: parseInt(this.newRefund.payment_id),
                    amount: parseFloat(this.newRefund.amount),
                    reason: this.newRefund.reason,
                    refund_method: this.newRefund.refund_method
                };
                const res = await window.API.requestRefund(payload);
                this.showToast(`Refund request #${res.refund_reference} submitted successfully!`, "success");
                this.requestRefundModalOpen = false;
                await this.loadRefundsList();
            } catch (err) {
                this.showToast(`Refund error: ${err.message}`, "error");
            }
        },

        async handleReviewRefund(id, action) {
            try {
                let reason = "";
                if (action === "Reject") {
                    reason = prompt("Please enter mandatory rejection reason:");
                    if (!reason || !reason.strip()) return;
                }
                const res = await window.API.reviewRefund(id, action, reason);
                this.showToast(`Refund #${id} ${action.toLowerCase()}ed successfully.`, "success");
                await this.loadRefundsList();
                await this.loadPaymentsList();
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Action error: ${err.message}`, "error");
            }
        },

        // ==================== FINANCIAL DASHBOARD & REPORTS ====================
        async loadFinancialDashboard(hostelId = null) {
            try {
                this.financialDashboard = await window.API.getFinancialDashboard(hostelId);
            } catch (err) {
                console.error("Failed to load financial dashboard:", err);
            }
        },

        async loadFinancialReport(type = null) {
            if (type) this.financialReportType = type;
            this.financialReportLoading = true;
            try {
                const params = {};
                if (this.financialReportFilters.start_date) params.start_date = this.financialReportFilters.start_date;
                if (this.financialReportFilters.end_date) params.end_date = this.financialReportFilters.end_date;
                if (this.financialReportFilters.payment_method && this.financialReportFilters.payment_method !== 'all') {
                    params.payment_method = this.financialReportFilters.payment_method;
                }
                if (this.financialReportFilters.hostel_id && this.financialReportFilters.hostel_id !== 'all') {
                    params.hostel_id = parseInt(this.financialReportFilters.hostel_id);
                }
                if (this.financialReportFilters.status && this.financialReportFilters.status !== 'all') {
                    params.status = this.financialReportFilters.status;
                }
                this.financialReportData = await window.API.getFinancialReports(this.financialReportType, params);
            } catch (err) {
                this.showToast(`Report error: ${err.message}`, "error");
            } finally {
                this.financialReportLoading = false;
            }
        },

        async handleExportFinancialCsv() {
            try {
                const params = {};
                if (this.financialReportFilters.start_date) params.start_date = this.financialReportFilters.start_date;
                if (this.financialReportFilters.end_date) params.end_date = this.financialReportFilters.end_date;
                if (this.financialReportFilters.payment_method && this.financialReportFilters.payment_method !== 'all') {
                    params.payment_method = this.financialReportFilters.payment_method;
                }
                if (this.financialReportFilters.hostel_id && this.financialReportFilters.hostel_id !== 'all') {
                    params.hostel_id = parseInt(this.financialReportFilters.hostel_id);
                }
                if (this.financialReportFilters.status && this.financialReportFilters.status !== 'all') {
                    params.status = this.financialReportFilters.status;
                }
                await window.API.exportFinancialCsv(this.financialReportType, params);
                this.showToast("Financial CSV report downloaded successfully!", "success");
            } catch (err) {
                this.showToast(`CSV export failed: ${err.message}`, "error");
            }
        },

        // ==================== M3.1: BANK CHALLANS, CASHIER REGISTER & FEE WAIVERS METHODS ====================
        async loadBankChallans() {
            try {
                this.bankChallansList = await window.API.listBankChallans();
            } catch (err) {
                console.error("Failed to load bank challans:", err);
            }
        },

        openGenerateChallanModal(inv) {
            this.challanForm = {
                invoice_id: inv ? inv.id : null,
                bank_name: "State Bank of India",
                expiry_days: 14
            };
            this.challanModalOpen = true;
        },

        async submitGenerateChallan() {
            try {
                const res = await window.API.generateBankChallan(this.challanForm);
                this.showToast(`Challan ${res.challan_number} generated successfully!`, "success");
                this.challanModalOpen = false;
                await this.loadBankChallans();
                await this.viewChallanReceipt(res.id);
            } catch (err) {
                this.showToast(`Challan error: ${err.message}`, "error");
            }
        },

        async viewChallanReceipt(id) {
            try {
                this.activeChallanReceipt = await window.API.getBankChallan(id);
                this.challanReceiptModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load challan: ${err.message}`, "error");
            }
        },

        openVerifyChallanModal(challan) {
            this.challanVerifyForm = {
                challan_id: challan.id,
                bank_scroll_number: "",
                paid_date: new Date().toISOString().split("T")[0],
                notes: ""
            };
            this.challanVerifyModalOpen = true;
        },

        async submitVerifyChallan() {
            try {
                const payload = {
                    bank_scroll_number: this.challanVerifyForm.bank_scroll_number,
                    paid_date: this.challanVerifyForm.paid_date,
                    notes: this.challanVerifyForm.notes
                };
                const res = await window.API.verifyBankChallan(this.challanVerifyForm.challan_id, payload);
                this.showToast(`Challan ${res.challan_number} verified and settled!`, "success");
                this.challanVerifyModalOpen = false;
                await this.loadBankChallans();
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Verification error: ${err.message}`, "error");
            }
        },

        async loadCashierShifts() {
            try {
                this.cashierShiftsList = await window.API.listCashierShifts();
                this.activeCashierShift = this.cashierShiftsList.find(s => s.status === 'Open') || null;
            } catch (err) {
                console.error("Failed to load cashier shifts:", err);
            }
        },

        openOpenShiftModal() {
            this.cashierShiftForm = {
                opening_balance: 0.0,
                notes: ""
            };
            this.cashierShiftModalOpen = true;
        },

        async submitOpenCashierShift() {
            try {
                const res = await window.API.openCashierShift({
                    opening_balance: parseFloat(this.cashierShiftForm.opening_balance || 0),
                    notes: this.cashierShiftForm.notes
                });
                this.showToast(`Cashier shift opened with float ₹${res.opening_balance}!`, "success");
                this.cashierShiftModalOpen = false;
                await this.loadCashierShifts();
            } catch (err) {
                this.showToast(`Shift error: ${err.message}`, "error");
            }
        },

        openCloseShiftModal(shift) {
            this.cashierCloseShiftForm = {
                shift_id: shift.id,
                actual_cash_counted: "",
                notes: ""
            };
            this.cashierCloseShiftModalOpen = true;
        },

        async submitCloseCashierShift() {
            try {
                const res = await window.API.closeCashierShift(this.cashierCloseShiftForm.shift_id, {
                    actual_cash_counted: parseFloat(this.cashierCloseShiftForm.actual_cash_counted || 0),
                    notes: this.cashierCloseShiftForm.notes
                });
                this.showToast(`Shift closed with status '${res.status}' (variance: ₹${res.variance})!`, "success");
                this.cashierCloseShiftModalOpen = false;
                await this.loadCashierShifts();
            } catch (err) {
                this.showToast(`Shift error: ${err.message}`, "error");
            }
        },

        openReconcileShiftModal(shift) {
            this.cashierReconcileForm = {
                shift_id: shift.id,
                reconcile_status: "Reconciled",
                notes: ""
            };
            this.cashierReconcileModalOpen = true;
        },

        async submitReconcileCashierShift() {
            try {
                const res = await window.API.reconcileCashierShift(this.cashierReconcileForm.shift_id, {
                    reconcile_status: this.cashierReconcileForm.reconcile_status,
                    notes: this.cashierReconcileForm.notes
                });
                this.showToast(`Shift #${res.id} successfully reconciled!`, "success");
                this.cashierReconcileModalOpen = false;
                await this.loadCashierShifts();
            } catch (err) {
                this.showToast(`Reconciliation error: ${err.message}`, "error");
            }
        },

        async loadFeeWaivers() {
            try {
                this.feeWaiversList = await window.API.listFeeWaivers();
            } catch (err) {
                console.error("Failed to load fee waivers:", err);
            }
        },

        openRequestWaiverModal(inv) {
            this.feeWaiverForm = {
                invoice_id: inv ? inv.id : null,
                requested_amount: inv ? inv.outstanding_balance : 0,
                waiver_category: "Financial_Hardship",
                justification: ""
            };
            this.feeWaiverModalOpen = true;
        },

        async submitRequestFeeWaiver() {
            try {
                const res = await window.API.requestFeeWaiver({
                    invoice_id: parseInt(this.feeWaiverForm.invoice_id),
                    requested_amount: parseFloat(this.feeWaiverForm.requested_amount),
                    waiver_category: this.feeWaiverForm.waiver_category,
                    justification: this.feeWaiverForm.justification
                });
                this.showToast(`Waiver request #${res.id} submitted for ₹${res.requested_amount}!`, "success");
                this.feeWaiverModalOpen = false;
                await this.loadFeeWaivers();
            } catch (err) {
                this.showToast(`Waiver error: ${err.message}`, "error");
            }
        },

        openWaiverDecisionModal(waiver) {
            this.feeWaiverDecisionForm = {
                waiver_id: waiver.id,
                decision: "Approved",
                decision_notes: ""
            };
            this.feeWaiverDecisionModalOpen = true;
        },

        async submitFeeWaiverDecision() {
            try {
                const res = await window.API.decideFeeWaiver(this.feeWaiverDecisionForm.waiver_id, {
                    decision: this.feeWaiverDecisionForm.decision,
                    decision_notes: this.feeWaiverDecisionForm.decision_notes
                });
                this.showToast(`Waiver decision '${res.status}' recorded!`, "success");
                this.feeWaiverDecisionModalOpen = false;
                await this.loadFeeWaivers();
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Decision error: ${err.message}`, "error");
            }
        },

        async openGatewayCheckoutModal(inv) {
            try {
                const order = await window.API.createGatewayOrder({ invoice_id: inv.id });
                this.gatewayOrderDetails = order;
                this.gatewayCheckoutModalOpen = true;
            } catch (err) {
                this.showToast(`Checkout error: ${err.message}`, "error");
            }
        },

        async simulateGatewaySuccessPayment() {
            if (!this.gatewayOrderDetails) return;
            this.gatewayPaymentSimulating = true;
            try {
                const paymentId = "pay_sim_" + Date.now();
                const mockSignature = "simulated_browser_checkout_sig";
                await window.API.captureGatewayPayment({
                    order_id: this.gatewayOrderDetails.order_id,
                    gateway_payment_id: paymentId,
                    gateway_signature: mockSignature
                }).catch(async () => {
                    return await window.API.recordPayment({
                        invoice_id: this.gatewayOrderDetails.invoice_id,
                        amount: this.gatewayOrderDetails.amount,
                        payment_method: "Payment_Gateway",
                        transaction_id: paymentId,
                        notes: `Gateway checkout payment for order ${this.gatewayOrderDetails.order_id}`
                    });
                });
                this.showToast(`Payment successful! Invoice settled.`, "success");
                this.gatewayCheckoutModalOpen = false;
                await this.loadInvoicesList();
            } catch (err) {
                this.showToast(`Payment processing error: ${err.message}`, "error");
            } finally {
                this.gatewayPaymentSimulating = false;
            }
        },

        // ==================== MESS & DINING MANAGEMENT ====================
        async loadMessDashboard(hostelId = null) {
            if (this.activeRoleView === 'student' || this.activeRoleView === 'parent_guardian') {
                return;
            }
            this.messLoading = true;
            try {
                this.messDashboardData = await window.API.getMessDashboard(hostelId);
            } catch (err) {
                this.showToast(`Mess dashboard error: ${err.message}`, "error");
            } finally {
                this.messLoading = false;
            }
        },

        async loadMessMenus() {
            this.messLoading = true;
            try {
                const params = {};
                if (this.messFilterHostelId) params.hostel_id = this.messFilterHostelId;
                if (this.messFilterDate) params.start_date = this.messFilterDate;
                this.messMenusList = await window.API.getMessMenus(params);
            } catch (err) {
                this.showToast(`Failed to load menus: ${err.message}`, "error");
            } finally {
                this.messLoading = false;
            }
        },

        async handleCreateMessMenu() {
            try {
                const payload = {
                    hostel_id: parseInt(this.newMessMenu.hostel_id),
                    meal_date: this.newMessMenu.meal_date,
                    meal_type: this.newMessMenu.meal_type,
                    title: this.newMessMenu.title,
                    description: this.newMessMenu.description,
                    items: this.newMessMenu.items ? this.newMessMenu.items.split(",").map(i => i.trim()).filter(Boolean) : [],
                    start_time: this.newMessMenu.start_time,
                    end_time: this.newMessMenu.end_time,
                    is_published: this.newMessMenu.is_published,
                    audit_reason: this.newMessMenu.audit_reason || "Scheduled daily menu creation"
                };
                await window.API.createMessMenu(payload);
                this.showToast("Mess menu created successfully!", "success");
                this.messMenuModalOpen = false;
                await this.loadMessMenus();
                await this.loadMessDashboard();
            } catch (err) {
                this.showToast(`Menu creation failed: ${err.message}`, "error");
            }
        },

        async handlePublishMessMenu(menuId) {
            try {
                await window.API.updateMessMenu(menuId, { is_published: true, audit_reason: "Manual publish action" });
                this.showToast("Menu published successfully!", "success");
                await this.loadMessMenus();
            } catch (err) {
                this.showToast(`Publish failed: ${err.message}`, "error");
            }
        },

        async handleCancelMessMenu(menuId) {
            const reason = prompt("Enter audit cancellation reason:", "Administrative adjustment");
            if (!reason) return;
            try {
                await window.API.updateMessMenu(menuId, { status: "Cancelled", audit_reason: reason });
                this.showToast("Menu cancelled.", "info");
                await this.loadMessMenus();
            } catch (err) {
                this.showToast(`Cancel failed: ${err.message}`, "error");
            }
        },

        async loadMessSubscriptions() {
            if (this.activeRoleView === 'student' || this.activeRoleView === 'parent_guardian') {
                return;
            }
            this.messLoading = true;
            try {
                const params = {};
                const res = await window.API.getMessSubscriptions(params);
                this.messSubscriptionsList = Array.isArray(res) ? res : (res?.records || res?.items || []);
            } catch (err) {
                this.showToast(`Failed to load subscriptions: ${err.message}`, "error");
            } finally {
                this.messLoading = false;
            }
        },

        async handleCreateMessSubscription() {
            try {
                const payload = {
                    student_id: parseInt(this.newMessSubscription.student_id),
                    plan_type: this.newMessSubscription.plan_type,
                    start_date: this.newMessSubscription.start_date,
                    end_date: this.newMessSubscription.end_date,
                    dietary_preference: this.newMessSubscription.dietary_preference,
                    monthly_rate: parseFloat(this.newMessSubscription.monthly_rate),
                    auto_generate_invoice: !!this.newMessSubscription.auto_generate_invoice
                };
                await window.API.createMessSubscription(payload);
                this.showToast("Mess subscription created successfully!", "success");
                this.messSubscriptionModalOpen = false;
                await this.loadMessSubscriptions();
                await this.loadMessDashboard();
            } catch (err) {
                this.showToast(`Subscription creation failed: ${err.message}`, "error");
            }
        },

        async handleUpdateMessSubscriptionStatus(id, action) {
            const reason = prompt(`Enter audit reason to ${action} subscription:`, `Routine ${action} request`);
            if (!reason) return;
            try {
                await window.API.updateMessSubscriptionStatus(id, action, reason);
                this.showToast(`Subscription status updated: ${action}`, "success");
                await this.loadMessSubscriptions();
                await this.loadMessDashboard();
            } catch (err) {
                this.showToast(`Action failed: ${err.message}`, "error");
            }
        },

        async loadMealAttendance() {
            this.messLoading = true;
            try {
                const params = {
                    meal_date: this.messFilterDate,
                    meal_type: this.messFilterMealType
                };
                if (this.messFilterHostelId) params.hostel_id = this.messFilterHostelId;
                this.mealAttendanceList = await window.API.getMealAttendance(params);
            } catch (err) {
                this.showToast(`Failed to load attendance: ${err.message}`, "error");
            } finally {
                this.messLoading = false;
            }
        },

        async handleRecordMealAttendance() {
            try {
                const payload = {
                    student_id: parseInt(this.newMealAttendance.student_id),
                    hostel_id: parseInt(this.newMealAttendance.hostel_id),
                    meal_date: this.newMealAttendance.meal_date,
                    meal_type: this.newMealAttendance.meal_type,
                    verification_method: this.newMealAttendance.verification_method,
                    remarks: this.newMealAttendance.remarks
                };
                await window.API.recordMealAttendance(payload);
                this.showToast("Meal attendance recorded successfully!", "success");
                this.mealAttendanceModalOpen = false;
                await this.loadMealAttendance();
                await this.loadMessDashboard();
            } catch (err) {
                this.showToast(`Attendance recording failed: ${err.message}`, "error");
            }
        },

        async handleVerifyQRMealAttendance() {
            try {
                const payload = {
                    qr_token: this.qrMealAttendance.qr_token,
                    hostel_id: parseInt(this.qrMealAttendance.hostel_id),
                    meal_type: this.qrMealAttendance.meal_type,
                    meal_date: this.qrMealAttendance.meal_date
                };
                const res = await window.API.verifyMealAttendanceQR(payload);
                this.showToast(`Meal verified: ${res.student_name} (${res.student_uid})!`, "success");
                this.qrAttendanceModalOpen = false;
                this.qrMealAttendance.qr_token = "";
                await this.loadMealAttendance();
                await this.loadMessDashboard();
            } catch (err) {
                this.showToast(`QR verification failed: ${err.message}`, "error");
            }
        },

        async handleCorrectMealAttendance(id, newStatus) {
            const reason = prompt("Enter audit correction reason:", "Accidental scan correction");
            if (!reason) return;
            try {
                await window.API.correctMealAttendance(id, { status: newStatus, reason: reason });
                this.showToast("Attendance record corrected.", "info");
                await this.loadMealAttendance();
            } catch (err) {
                this.showToast(`Correction failed: ${err.message}`, "error");
            }
        },

        // ==================== INVENTORY & STOCK MANAGEMENT ====================
        async loadInventoryDashboard() {
            this.inventoryLoading = true;
            try {
                this.inventoryDashboardData = await window.API.getInventoryDashboard();
            } catch (err) {
                this.showToast(`Inventory dashboard error: ${err.message}`, "error");
            } finally {
                this.inventoryLoading = false;
            }
        },

        async loadInventoryCategories() {
            try {
                this.inventoryCategoriesList = await window.API.getInventoryCategories();
            } catch (err) {
                this.showToast(`Failed to load categories: ${err.message}`, "error");
            }
        },

        async loadSuppliers() {
            try {
                this.suppliersList = await window.API.getSuppliers();
            } catch (err) {
                this.showToast(`Failed to load suppliers: ${err.message}`, "error");
            }
        },

        async handleCreateSupplier() {
            try {
                const validatedPhone = this.validatePhone10(this.newSupplier.phone, "Supplier phone", false);
                const payload = {
                    name: this.newSupplier.name,
                    code: this.newSupplier.code || null,
                    contact_person: this.newSupplier.contact_person || null,
                    phone: validatedPhone,
                    email: this.newSupplier.email || null,
                    address: this.newSupplier.address || null,
                    tax_id: this.newSupplier.tax_id || null,
                    category: this.newSupplier.category || null,
                    is_active: !!this.newSupplier.is_active
                };
                await window.API.createSupplier(payload);
                this.showToast("Supplier registered successfully!", "success");
                this.supplierModalOpen = false;
                await this.loadSuppliers();
                await this.loadInventoryDashboard();
            } catch (err) {
                this.showToast(`Supplier creation failed: ${err.message}`, "error");
            }
        },

        async loadInventoryItems(overrideParams = {}) {
            this.inventoryLoading = true;
            try {
                const params = { ...overrideParams };
                if (this.inventoryFilterCategory && !('category_id' in params)) params.category_id = this.inventoryFilterCategory;
                if (this.inventoryFilterStatus && !('status' in params)) params.status = this.inventoryFilterStatus;
                if (this.inventorySearchTerm && !('search' in params)) params.search = this.inventorySearchTerm;
                this.inventoryItemsList = await window.API.getInventoryItems(params);
            } catch (err) {
                this.showToast(`Failed to load items: ${err.message}`, "error");
            } finally {
                this.inventoryLoading = false;
            }
        },

        filterInventoryAll() {
            this.inventorySubTab = 'items';
            this.inventoryFilterStatus = '';
            this.inventorySearchTerm = '';
            this.loadInventoryItems();
            this.showToast("Displaying all catalog items in ledger", "info");
        },

        filterInventoryLowStock() {
            this.inventorySubTab = 'items';
            this.inventoryFilterStatus = '';
            this.inventorySearchTerm = '';
            this.loadInventoryItems({ low_stock: true });
            this.showToast("Filtered by: Items below reorder threshold", "warning");
        },

        filterInventoryOutOfStock() {
            this.inventorySubTab = 'items';
            this.inventoryFilterStatus = 'Out_of_Stock';
            this.inventorySearchTerm = '';
            this.loadInventoryItems({ status: 'Out_of_Stock' });
            this.showToast("Filtered by: Zero quantity stock items", "error");
        },

        filterInventoryExpiringSoon() {
            this.inventorySubTab = 'items';
            this.inventoryFilterStatus = '';
            this.inventorySearchTerm = '';
            this.loadInventoryItems({ expiring_soon: true });
            this.showToast("Filtered by: Perishables expiring within 30 days", "info");
        },

        async handleCreateInventoryItem() {
            try {
                const payload = {
                    item_code: this.newInventoryItem.item_code,
                    name: this.newInventoryItem.name,
                    category_id: parseInt(this.newInventoryItem.category_id),
                    unit: this.newInventoryItem.unit,
                    quantity_in_stock: parseFloat(this.newInventoryItem.quantity_in_stock || 0),
                    min_reorder_level: parseFloat(this.newInventoryItem.min_reorder_level || 10),
                    max_threshold: this.newInventoryItem.max_threshold ? parseFloat(this.newInventoryItem.max_threshold) : null,
                    unit_price: parseFloat(this.newInventoryItem.unit_price || 0),
                    supplier_id: this.newInventoryItem.supplier_id ? parseInt(this.newInventoryItem.supplier_id) : null,
                    location: this.newInventoryItem.location || null,
                    expiry_date: this.newInventoryItem.expiry_date || null,
                    status: this.newInventoryItem.status || "Active"
                };
                await window.API.createInventoryItem(payload);
                this.showToast("Inventory item created successfully!", "success");
                this.inventoryItemModalOpen = false;
                await this.loadInventoryItems();
                await this.loadInventoryDashboard();
            } catch (err) {
                this.showToast(`Item creation failed: ${err.message}`, "error");
            }
        },

        async loadInventoryTransactions() {
            this.inventoryLoading = true;
            try {
                this.inventoryTransactionsList = await window.API.getInventoryTransactions();
            } catch (err) {
                this.showToast(`Failed to load transactions: ${err.message}`, "error");
            } finally {
                this.inventoryLoading = false;
            }
        },

        async handleRecordStockInward() {
            try {
                const payload = {
                    item_id: parseInt(this.newStockInward.item_id),
                    quantity: parseFloat(this.newStockInward.quantity),
                    unit_price: this.newStockInward.unit_price ? parseFloat(this.newStockInward.unit_price) : null,
                    supplier_id: this.newStockInward.supplier_id ? parseInt(this.newStockInward.supplier_id) : null,
                    invoice_ref: this.newStockInward.invoice_ref || null,
                    location: this.newStockInward.location || null,
                    remarks: this.newStockInward.remarks || "Procurement inward"
                };
                await window.API.recordStockInward(payload);
                this.showToast("Stock inward recorded and inventory updated!", "success");
                this.stockInwardModalOpen = false;
                await this.loadInventoryItems();
                await this.loadInventoryDashboard();
                if (this.inventorySubTab === 'inward') await this.loadInventoryTransactions();
            } catch (err) {
                this.showToast(`Stock inward failed: ${err.message}`, "error");
            }
        },

        async handleRecordStockOutward() {
            try {
                const payload = {
                    item_id: parseInt(this.newStockOutward.item_id),
                    quantity: parseFloat(this.newStockOutward.quantity),
                    department: this.newStockOutward.department,
                    issued_to: this.newStockOutward.issued_to || null,
                    remarks: this.newStockOutward.remarks || "Department consumption"
                };
                await window.API.recordStockOutward(payload);
                this.showToast("Stock outward recorded successfully!", "success");
                this.stockOutwardModalOpen = false;
                await this.loadInventoryItems();
                await this.loadInventoryDashboard();
                if (this.inventorySubTab === 'outward') await this.loadInventoryTransactions();
            } catch (err) {
                this.showToast(`Stock outward failed: ${err.message}`, "error");
            }
        },

        async handleRecordStockAdjustment() {
            try {
                const payload = {
                    item_id: parseInt(this.newStockAdjustment.item_id),
                    adjustment_type: this.newStockAdjustment.adjustment_type,
                    quantity_change: parseFloat(this.newStockAdjustment.quantity_change),
                    reason: this.newStockAdjustment.reason,
                    from_location: this.newStockAdjustment.from_location || null,
                    to_location: this.newStockAdjustment.to_location || null
                };
                await window.API.recordStockAdjustment(payload);
                this.showToast("Stock adjustment logged and inventory balance updated!", "success");
                this.stockAdjustmentModalOpen = false;
                await this.loadInventoryItems();
                await this.loadInventoryDashboard();
            } catch (err) {
                this.showToast(`Adjustment failed: ${err.message}`, "error");
            }
        },

        // ==========================================
        // M3.2: MESS REBATES, KITCHEN OPS & PROCUREMENT METHODS
        // ==========================================

        async loadMessRebates() {
            try {
                this.messRebatesList = await window.API.getMessRebates();
            } catch (err) {
                this.showToast(`Failed to load mess rebates: ${err.message}`, "error");
            }
        },

        async handleCreateMessRebate() {
            try {
                const payload = {
                    student_id: parseInt(this.newMessRebate.student_id) || (this.userStudent ? this.userStudent.id : 1),
                    start_date: this.newMessRebate.start_date,
                    end_date: this.newMessRebate.end_date,
                    reason: this.newMessRebate.reason,
                    leave_id: this.newMessRebate.leave_id ? parseInt(this.newMessRebate.leave_id) : null,
                    daily_rebate_rate_paise: this.newMessRebate.daily_rebate_rate_paise ? parseInt(this.newMessRebate.daily_rebate_rate_paise) : null
                };
                await window.API.createMessRebate(payload);
                this.showToast("Mess rebate request submitted successfully!", "success");
                this.messRebateModalOpen = false;
                await this.loadMessRebates();
            } catch (err) {
                this.showToast(`Rebate request failed: ${err.message}`, "error");
            }
        },

        async handleDecideMessRebate(id, decisionStatus) {
            const notes = prompt(`Enter notes for ${decisionStatus.toLowerCase()}ing this rebate:`, `Rebate ${decisionStatus}`);
            if (notes === null) return;
            try {
                await window.API.decideMessRebate(id, { status: decisionStatus, decision_notes: notes });
                this.showToast(`Mess rebate ${decisionStatus.toLowerCase()}d successfully!`, "success");
                await this.loadMessRebates();
            } catch (err) {
                this.showToast(`Rebate decision failed: ${err.message}`, "error");
            }
        },

        async handleCreditMessRebate(id) {
            if (!confirm("Are you sure you want to credit this approved mess rebate to the student?")) return;
            try {
                await window.API.creditMessRebate(id);
                this.showToast("Mess rebate marked as credited!", "success");
                await this.loadMessRebates();
            } catch (err) {
                this.showToast(`Credit failed: ${err.message}`, "error");
            }
        },

        // --- Kitchen Recipes & BOM ---
        async loadKitchenRecipes() {
            try {
                this.kitchenRecipesList = await window.API.getKitchenRecipes();
            } catch (err) {
                this.showToast(`Failed to load kitchen recipes: ${err.message}`, "error");
            }
        },

        addKitchenRecipeIngredient() {
            this.newKitchenRecipe.ingredients.push({
                item_id: "",
                quantity: 1,
                quantity_per_yield: 1,
                unit: "kg",
                notes: ""
            });
        },

        removeKitchenRecipeIngredient(index) {
            this.newKitchenRecipe.ingredients.splice(index, 1);
        },

        addIngredientToNewRecipe() {
            if (!this.newRecipeIngredient.item_id) {
                this.showToast("Please select an inventory item ingredient", "warning");
                return;
            }
            const item = (this.inventoryItemsList || []).find(i => i.id == this.newRecipeIngredient.item_id);
            this.newKitchenRecipe.ingredients.push({
                item_id: parseInt(this.newRecipeIngredient.item_id),
                item_name: item ? item.name : `Item #${this.newRecipeIngredient.item_id}`,
                quantity_per_yield: parseFloat(this.newRecipeIngredient.quantity_per_yield),
                unit: this.newRecipeIngredient.unit || (item ? item.unit : "kg"),
                notes: this.newRecipeIngredient.notes || ""
            });
            this.newRecipeIngredient = { item_id: null, quantity_per_yield: 5.0, unit: "kg", notes: "" };
        },

        removeIngredientFromNewRecipe(index) {
            this.newKitchenRecipe.ingredients.splice(index, 1);
        },

        async handleCreateKitchenRecipe() {
            try {
                if (this.newKitchenRecipe.ingredients.length === 0) {
                    this.showToast("Please add at least one ingredient to the recipe BOM", "warning");
                    return;
                }
                const normalizedIngredients = this.newKitchenRecipe.ingredients.map(ing => {
                    const item = (this.inventoryItemsList || []).find(i => i.id == ing.item_id);
                    return {
                        item_id: parseInt(ing.item_id),
                        item_name: ing.item_name || (item ? item.name : `Item #${ing.item_id}`),
                        quantity_per_yield: parseFloat(ing.quantity_per_yield || ing.quantity) || 1.0,
                        unit: ing.unit || (item ? item.unit : "kg"),
                        notes: ing.notes || ""
                    };
                });
                const payload = {
                    recipe_name: this.newKitchenRecipe.recipe_name,
                    meal_type: this.newKitchenRecipe.meal_type,
                    category: this.newKitchenRecipe.category,
                    diet_type: this.newKitchenRecipe.diet_type,
                    base_yield_servings: parseInt(this.newKitchenRecipe.base_yield_servings) || 100,
                    preparation_instructions: this.newKitchenRecipe.preparation_instructions || "",
                    allergens: this.newKitchenRecipe.allergens || "",
                    is_active: true,
                    ingredients: normalizedIngredients
                };
                await window.API.createKitchenRecipe(payload);
                this.showToast("Kitchen recipe created successfully!", "success");
                this.kitchenRecipeModalOpen = false;
                this.newKitchenRecipe = { recipe_name: "", meal_type: "Lunch", category: "Main Course", diet_type: "Regular", base_yield_servings: 100, preparation_instructions: "", allergens: "", ingredients: [] };
                await this.loadKitchenRecipes();
            } catch (err) {
                this.showToast(`Recipe creation failed: ${err.message}`, "error");
            }
        },

        openBOMModal(recipe) {
            this.activeRecipeForBOM = recipe;
            this.bomTargetHeadcount = recipe.base_yield_servings || 250;
            this.activeBOMResult = null;
            this.kitchenBOMModalOpen = true;
            this.handleCalculateBOM();
        },

        async handleCalculateBOM() {
            if (!this.activeRecipeForBOM) return;
            try {
                this.activeBOMResult = await window.API.calculateKitchenBOM(this.activeRecipeForBOM.id, parseInt(this.bomTargetHeadcount) || 100);
            } catch (err) {
                this.showToast(`BOM calculation error: ${err.message}`, "error");
            }
        },

        // --- Kitchen Production Logs ---
        async loadKitchenProductionLogs() {
            try {
                this.kitchenProductionLogsList = await window.API.getKitchenProductionLogs();
            } catch (err) {
                this.showToast(`Failed to load production logs: ${err.message}`, "error");
            }
        },

        async handleCreateKitchenProductionLog() {
            try {
                const payload = {
                    production_date: this.newKitchenProductionLog.production_date,
                    meal_type: this.newKitchenProductionLog.meal_type,
                    hostel_id: parseInt(this.newKitchenProductionLog.hostel_id) || 1,
                    expected_headcount: parseInt(this.newKitchenProductionLog.expected_headcount) || 0,
                    actual_portions_prepared: parseInt(this.newKitchenProductionLog.actual_portions_prepared) || parseInt(this.newKitchenProductionLog.expected_headcount) || 0,
                    actual_portions_served: parseInt(this.newKitchenProductionLog.actual_portions_served) || 0,
                    actual_headcount: parseInt(this.newKitchenProductionLog.actual_portions_served) || 0,
                    leftover_portions: parseInt(this.newKitchenProductionLog.leftover_portions) || 0,
                    food_waste_kg: parseFloat(this.newKitchenProductionLog.food_waste_kg) || 0.0,
                    supervisor_notes: this.newKitchenProductionLog.supervisor_notes || "",
                    status: "Completed"
                };
                await window.API.createKitchenProductionLog(payload);
                this.showToast("Kitchen production log recorded successfully!", "success");
                this.kitchenProductionModalOpen = false;
                await this.loadKitchenProductionLogs();
            } catch (err) {
                this.showToast(`Production log failed: ${err.message}`, "error");
            }
        },

        // --- Kitchen Ration Requisitions ---
        async loadKitchenRationRequisitions() {
            try {
                this.kitchenRationRequisitionsList = await window.API.getKitchenRationRequisitions();
            } catch (err) {
                this.showToast(`Failed to load ration requisitions: ${err.message}`, "error");
            }
        },

        addKitchenRequisitionItem() {
            this.newKitchenRequisition.items.push({
                item_id: "",
                requested_quantity: 1,
                unit: "kg",
                notes: ""
            });
        },

        removeKitchenRequisitionItem(index) {
            this.newKitchenRequisition.items.splice(index, 1);
        },

        addItemToNewRequisition() {
            if (!this.newRequisitionItem.item_id) {
                this.showToast("Please select an item to requisition", "warning");
                return;
            }
            const item = (this.inventoryItemsList || []).find(i => i.id == this.newRequisitionItem.item_id);
            this.newKitchenRequisition.items.push({
                item_id: parseInt(this.newRequisitionItem.item_id),
                item_name: item ? item.name : `Item #${this.newRequisitionItem.item_id}`,
                requested_quantity: parseFloat(this.newRequisitionItem.requested_quantity),
                unit: this.newRequisitionItem.unit || (item ? item.unit : "kg"),
                notes: this.newRequisitionItem.notes || ""
            });
            this.newRequisitionItem = { item_id: null, requested_quantity: 10.0, unit: "kg", notes: "" };
        },

        removeItemFromNewRequisition(index) {
            this.newKitchenRequisition.items.splice(index, 1);
        },

        async handleCreateKitchenRationRequisition() {
            try {
                if (this.newKitchenRequisition.items.length === 0) {
                    this.showToast("Please add at least one item to requisition", "warning");
                    return;
                }
                const normalizedItems = this.newKitchenRequisition.items.map(itm => {
                    const item = (this.inventoryItemsList || []).find(i => i.id == itm.item_id);
                    return {
                        item_id: parseInt(itm.item_id),
                        item_name: itm.item_name || (item ? item.name : `Item #${itm.item_id}`),
                        requested_quantity: parseFloat(itm.requested_quantity) || 1.0,
                        unit: itm.unit || (item ? item.unit : "kg"),
                        notes: itm.notes || ""
                    };
                });
                const payload = {
                    requisition_date: this.newKitchenRequisition.requisition_date,
                    meal_type: this.newKitchenRequisition.meal_type,
                    hostel_id: parseInt(this.newKitchenRequisition.hostel_id) || 1,
                    shift: this.newKitchenRequisition.shift || "Morning",
                    remarks: this.newKitchenRequisition.remarks || "",
                    items: normalizedItems
                };
                await window.API.createKitchenRationRequisition(payload);
                this.showToast("Kitchen ration requisition submitted!", "success");
                this.kitchenRequisitionModalOpen = false;
                this.newKitchenRequisition = { requisition_date: new Date().toISOString().split("T")[0], meal_type: "Lunch", hostel_id: 1, shift: "Morning Prep", remarks: "", items: [] };
                await this.loadKitchenRationRequisitions();
            } catch (err) {
                this.showToast(`Requisition submission failed: ${err.message}`, "error");
            }
        },

        openIssueRequisitionModal(req) {
            this.activeIssueRequisition = JSON.parse(JSON.stringify(req));
            for (let it of this.activeIssueRequisition.items) {
                if (!it.issued_quantity) it.issued_quantity = it.requested_quantity;
            }
            this.kitchenIssueModalOpen = true;
        },

        async handleIssueKitchenRationRequisition() {
            if (!this.activeIssueRequisition) return;
            try {
                const payload = {
                    issued_items: this.activeIssueRequisition.items.map(it => ({
                        item_id: it.item_id,
                        requested_quantity: it.requested_quantity,
                        issued_quantity: parseFloat(it.issued_quantity),
                        unit: it.unit
                    })),
                    notes: "Storekeeper FIFO stock dispatch"
                };
                await window.API.issueKitchenRationRequisition(this.activeIssueRequisition.id, payload);
                this.showToast("Kitchen rations issued and stock deducted!", "success");
                this.kitchenIssueModalOpen = false;
                await this.loadKitchenRationRequisitions();
                await this.loadInventoryItems();
            } catch (err) {
                this.showToast(`Ration issuance failed: ${err.message}`, "error");
            }
        },

        // --- Kitchen Food Safety & Hygiene Audits ---
        async loadKitchenHygieneAudits() {
            try {
                this.kitchenHygieneAuditsList = await window.API.getKitchenHygieneAudits();
            } catch (err) {
                this.showToast(`Failed to load hygiene audits: ${err.message}`, "error");
            }
        },

        async handleCreateKitchenHygieneAudit() {
            try {
                const payload = {
                    audit_date: this.newKitchenHygieneAudit.audit_date,
                    hostel_id: parseInt(this.newKitchenHygieneAudit.hostel_id) || 1,
                    cleanliness_score: parseInt(this.newKitchenHygieneAudit.cleanliness_score),
                    food_storage_score: parseInt(this.newKitchenHygieneAudit.food_storage_score),
                    pest_control_status: this.newKitchenHygieneAudit.pest_control_status,
                    staff_hygiene_score: parseInt(this.newKitchenHygieneAudit.staff_hygiene_score),
                    temperature_logs_compliant: !!this.newKitchenHygieneAudit.temperature_logs_compliant,
                    observations: this.newKitchenHygieneAudit.observations || "",
                    corrective_actions_required: this.newKitchenHygieneAudit.corrective_actions_required || ""
                };
                await window.API.createKitchenHygieneAudit(payload);
                this.showToast("Food safety and hygiene audit submitted successfully!", "success");
                this.kitchenHygieneModalOpen = false;
                await this.loadKitchenHygieneAudits();
            } catch (err) {
                this.showToast(`Hygiene audit submission failed: ${err.message}`, "error");
            }
        },

        // --- Purchase Orders (Procurement) ---
        async loadPurchaseOrders() {
            try {
                this.purchaseOrdersList = await window.API.getPurchaseOrders();
            } catch (err) {
                this.showToast(`Failed to load purchase orders: ${err.message}`, "error");
            }
        },

        addPurchaseOrderItem() {
            this.newPurchaseOrder.items.push({
                item_id: "",
                ordered_quantity: 10,
                unit_price_paise: 10000,
                unit: "kg"
            });
        },

        removePurchaseOrderItem(index) {
            this.newPurchaseOrder.items.splice(index, 1);
        },

        addItemToNewPO() {
            if (!this.newPOItem.item_id) {
                this.showToast("Please select an item for the purchase order", "warning");
                return;
            }
            const item = (this.inventoryItemsList || []).find(i => i.id == this.newPOItem.item_id);
            this.newPurchaseOrder.items.push({
                item_id: parseInt(this.newPOItem.item_id),
                item_name: item ? item.name : `Item #${this.newPOItem.item_id}`,
                ordered_quantity: parseFloat(this.newPOItem.ordered_quantity),
                unit_price_paise: parseInt(this.newPOItem.unit_price_paise),
                unit: this.newPOItem.unit || (item ? item.unit : "kg")
            });
            this.newPOItem = { item_id: null, ordered_quantity: 50.0, unit_price_paise: 12000, unit: "kg" };
        },

        removeItemFromNewPO(index) {
            this.newPurchaseOrder.items.splice(index, 1);
        },

        async handleCreatePurchaseOrder() {
            try {
                if (!this.newPurchaseOrder.supplier_id) {
                    this.showToast("Please select a vendor/supplier for this purchase order", "warning");
                    return;
                }
                if (this.newPurchaseOrder.items.length === 0) {
                    this.showToast("Please add at least one line item to the purchase order", "warning");
                    return;
                }
                const normalizedPOItems = this.newPurchaseOrder.items.map(itm => {
                    const item = (this.inventoryItemsList || []).find(i => i.id == itm.item_id);
                    return {
                        item_id: parseInt(itm.item_id),
                        item_name: itm.item_name || (item ? item.name : `Item #${itm.item_id}`),
                        ordered_quantity: parseFloat(itm.ordered_quantity) || 1.0,
                        unit_price_paise: parseInt(itm.unit_price_paise) || 0,
                        unit: itm.unit || (item ? item.unit : "kg")
                    };
                });
                const payload = {
                    supplier_id: parseInt(this.newPurchaseOrder.supplier_id),
                    hostel_id: parseInt(this.newPurchaseOrder.hostel_id) || 1,
                    order_date: this.newPurchaseOrder.order_date,
                    expected_delivery_date: this.newPurchaseOrder.expected_delivery_date || null,
                    delivery_address: this.newPurchaseOrder.delivery_address || "",
                    terms_and_conditions: this.newPurchaseOrder.terms_and_conditions || "",
                    tax_amount_paise: parseInt(this.newPurchaseOrder.tax_amount_paise) || 0,
                    items: normalizedPOItems
                };
                await window.API.createPurchaseOrder(payload);
                this.showToast("Purchase order created and submitted successfully!", "success");
                this.purchaseOrderModalOpen = false;
                this.newPurchaseOrder = { supplier_id: null, hostel_id: 1, order_date: new Date().toISOString().split("T")[0], expected_delivery_date: "", delivery_address: "", terms_and_conditions: "", tax_amount_paise: 0, items: [] };
                await this.loadPurchaseOrders();
            } catch (err) {
                this.showToast(`Purchase order creation failed: ${err.message}`, "error");
            }
        },

        async handleDecidePurchaseOrder(id, action) {
            const notes = prompt(`Enter notes for ${action.toLowerCase()}ing this PO:`, `PO ${action} decision`);
            if (notes === null) return;
            try {
                await window.API.decidePurchaseOrder(id, { action: action, notes: notes });
                this.showToast(`Purchase order ${action.toLowerCase()}d successfully!`, "success");
                await this.loadPurchaseOrders();
            } catch (err) {
                this.showToast(`PO decision failed: ${err.message}`, "error");
            }
        },

        openReceiveGoodsModal(po) {
            this.activeReceivePO = JSON.parse(JSON.stringify(po));
            this.newGoodsReceipt = {
                invoice_reference: `INV-${po.po_number || po.po_reference}`,
                notes: "Verified against supplier delivery challan",
                received_items: (po.items || []).map(it => ({
                    item_id: it.item_id,
                    item_name: it.item_name,
                    ordered_quantity: it.ordered_quantity,
                    received_quantity: Math.max(0, it.ordered_quantity - (it.received_quantity || 0)),
                    unit_price_paise: it.unit_price_paise,
                    unit: it.unit
                }))
            };
            this.receiveGoodsModalOpen = true;
        },

        async handleReceiveGoods() {
            if (!this.activeReceivePO) return;
            try {
                const payload = {
                    invoice_reference: this.newGoodsReceipt.invoice_reference || null,
                    notes: this.newGoodsReceipt.notes || "",
                    received_items: this.newGoodsReceipt.received_items.map(it => ({
                        item_id: it.item_id,
                        ordered_quantity: it.ordered_quantity,
                        received_quantity: parseFloat(it.received_quantity),
                        unit_price_paise: it.unit_price_paise,
                        unit: it.unit
                    }))
                };
                await window.API.receivePurchaseOrderGoods(this.activeReceivePO.id, payload);
                this.showToast("Goods received into store and inventory replenished!", "success");
                this.receiveGoodsModalOpen = false;
                await this.loadPurchaseOrders();
                await this.loadInventoryItems();
            } catch (err) {
                this.showToast(`Goods receipt failed: ${err.message}`, "error");
            }
        },

        // ==========================================
        // PROMPT 14 & 15: NOTIFICATIONS, ANNOUNCEMENTS, ADMIN & BACKUP
        // ==========================================

        // --- NOTIFICATIONS STATE ---
        notificationsList: [],
        notificationUnreadCount: 0,
        notificationPreferencesModalOpen: false,
        notificationPreferences: { in_app_enabled: true, email_enabled: false, browser_enabled: false, disabled_categories: [] },

        async loadNotifications() {
            try {
                const res = await window.API.getNotifications({ page: 1, page_size: 50 });
                this.notificationsList = res.items || [];
                this.notificationUnreadCount = res.unread_count || 0;
            } catch (err) {
                console.error("Failed to load notifications:", err);
            }
        },

        async loadUnreadNotificationCount() {
            try {
                const res = await window.API.getUnreadNotificationCount();
                this.notificationUnreadCount = res.unread_count || 0;
            } catch (err) {
                console.error("Failed to load unread count:", err);
            }
        },

        async markNotificationAsRead(id) {
            try {
                await window.API.markNotificationRead(id);
                const n = this.notificationsList.find(item => item.id === id);
                if (n) n.is_read = true;
                if (this.notificationUnreadCount > 0) this.notificationUnreadCount--;
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        async markAllNotificationsAsRead() {
            try {
                const res = await window.API.markAllNotificationsRead();
                this.notificationsList.forEach(n => n.is_read = true);
                this.notificationUnreadCount = 0;
                this.showToast(res.message || "All notifications marked as read.", "success");
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        async openNotificationPreferencesModal() {
            try {
                const prefs = await window.API.getNotificationPreferences();
                this.notificationPreferences = prefs;
                this.notificationPreferencesModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load preferences: ${err.message}`, "error");
            }
        },

        async saveNotificationPreferences() {
            try {
                await window.API.updateNotificationPreferences(this.notificationPreferences);
                this.showToast("Notification preferences updated successfully!", "success");
                this.notificationPreferencesModalOpen = false;
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        // --- ANNOUNCEMENTS STATE ---
        announcementsList: [],
        emergencyAnnouncement: null,
        dismissedEmergencyIds: [],
        announcementModalOpen: false,
        editingAnnouncementId: null,
        maintenanceFilterCategory: 'all',
        announcementDetailModalOpen: false,
        announcementViewsModalOpen: false,
        selectedAnnouncement: null,
        announcementViewsList: [],
        announcementTab: 'active',
        newAnnouncement: {
            title: '',
            content: '',
            category: 'General Notice',
            priority: 'Normal',
            target_audience: 'All Users',
            target_hostel_id: null,
            expires_at: ''
        },

        async loadAnnouncements() {
            try {
                const list = await window.API.getAnnouncements({ limit: 100 });
                this.announcementsList = list || [];
                if (!this.dismissedEmergencyIds) this.dismissedEmergencyIds = [];
                let localDismissed = [];
                try {
                    localDismissed = JSON.parse(localStorage.getItem('hms_dismissed_announcements') || '[]');
                } catch (_) {}
                // Check for high-priority emergency announcements not yet acknowledged or dismissed
                this.emergencyAnnouncement = this.announcementsList.find(a => 
                    (a.priority === 'Critical' || a.priority === 'Emergency') && 
                    a.status === 'Published' && 
                    !a.is_acknowledged_by_me && 
                    !this.dismissedEmergencyIds.includes(a.id) &&
                    !localDismissed.includes(a.id)
                ) || null;
            } catch (err) {
                console.error("Failed to load announcements:", err);
            }
        },

        async openAnnouncementDetail(a) {
            try {
                const detailed = await window.API.getAnnouncement(a.id);
                this.selectedAnnouncement = detailed;
                this.announcementDetailModalOpen = true;
                // Update in local list
                const idx = this.announcementsList.findIndex(item => item.id === a.id);
                if (idx !== -1) this.announcementsList[idx].is_viewed_by_me = true;
            } catch (err) {
                this.showToast(`Failed to load notice: ${err.message}`, "error");
            }
        },

        openCreateAnnouncement() {
            this.editingAnnouncementId = null;
            this.newAnnouncement = {
                title: '',
                content: '',
                category: 'General Notice',
                priority: 'Normal',
                target_audience: 'All Users',
                target_hostel_id: null,
                expires_at: ''
            };
            this.announcementModalOpen = true;
        },

        openEditAnnouncement(a) {
            this.editingAnnouncementId = a.id;
            this.newAnnouncement = {
                title: a.title || '',
                content: a.content || '',
                category: a.category || 'General Notice',
                priority: a.priority || 'Normal',
                target_audience: a.target_audience || 'All Users',
                target_hostel_id: a.target_hostel_id || null,
                expires_at: a.expires_at ? a.expires_at.substring(0, 10) : ''
            };
            this.announcementDetailModalOpen = false;
            this.announcementModalOpen = true;
        },

        async saveAnnouncement() {
            if (!this.newAnnouncement.title || !this.newAnnouncement.content) {
                this.showToast("Title and content are required.", "warning");
                return;
            }
            try {
                const payload = {
                    title: this.newAnnouncement.title,
                    content: this.newAnnouncement.content,
                    category: this.newAnnouncement.category,
                    priority: this.newAnnouncement.priority,
                    target_audience: this.newAnnouncement.target_audience,
                    target_hostel_id: this.newAnnouncement.target_hostel_id ? parseInt(this.newAnnouncement.target_hostel_id) : null,
                    expires_at: this.newAnnouncement.expires_at || null,
                    status: 'Published'
                };
                if (this.editingAnnouncementId) {
                    await window.API.updateAnnouncement(this.editingAnnouncementId, payload);
                    this.showToast("Announcement updated successfully!", "success");
                } else {
                    await window.API.createAnnouncement(payload);
                    this.showToast("Announcement published successfully!", "success");
                }
                this.announcementModalOpen = false;
                this.editingAnnouncementId = null;
                this.newAnnouncement = { title: '', content: '', category: 'General Notice', priority: 'Normal', target_audience: 'All Users', target_hostel_id: null, expires_at: '' };
                await this.loadAnnouncements();
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        async saveNewAnnouncement() {
            return await this.saveAnnouncement();
        },

        async publishAnnouncementAction(id) {
            try {
                await window.API.publishAnnouncement(id);
                this.showToast("Announcement published!", "success");
                await this.loadAnnouncements();
            } catch (err) {
                this.showToast(`Publish error: ${err.message}`, "error");
            }
        },

        async archiveAnnouncementAction(id) {
            try {
                await window.API.archiveAnnouncement(id);
                this.showToast("Announcement archived.", "info");
                await this.loadAnnouncements();
            } catch (err) {
                this.showToast(`Archive error: ${err.message}`, "error");
            }
        },

        async acknowledgeAnnouncementAction(id) {
            try {
                // Instantly remove banner from UI
                this.emergencyAnnouncement = null;
                if (!this.dismissedEmergencyIds) this.dismissedEmergencyIds = [];
                if (id && !this.dismissedEmergencyIds.includes(id)) {
                    this.dismissedEmergencyIds.push(id);
                }
                try {
                    const localDismissed = JSON.parse(localStorage.getItem('hms_dismissed_announcements') || '[]');
                    if (id && !localDismissed.includes(id)) {
                        localDismissed.push(id);
                        localStorage.setItem('hms_dismissed_announcements', JSON.stringify(localDismissed));
                    }
                } catch (_) {}

                await window.API.acknowledgeAnnouncement(id);
                this.showToast("Notice acknowledged and dismissed.", "success");

                if (this.selectedAnnouncement && this.selectedAnnouncement.id === id) {
                    this.selectedAnnouncement.is_acknowledged_by_me = true;
                }
                const target = this.announcementsList.find(a => a.id === id);
                if (target) {
                    target.is_acknowledged_by_me = true;
                }
            } catch (err) {
                this.emergencyAnnouncement = null;
                this.showToast("Notice dismissed.", "info");
            }
        },

        dismissEmergencyAnnouncement(id) {
            if (!this.dismissedEmergencyIds) this.dismissedEmergencyIds = [];
            if (id && !this.dismissedEmergencyIds.includes(id)) {
                this.dismissedEmergencyIds.push(id);
            }
            try {
                const localDismissed = JSON.parse(localStorage.getItem('hms_dismissed_announcements') || '[]');
                if (id && !localDismissed.includes(id)) {
                    localDismissed.push(id);
                    localStorage.setItem('hms_dismissed_announcements', JSON.stringify(localDismissed));
                }
            } catch (_) {}
            this.emergencyAnnouncement = null;
            this.showToast("Notice dismissed.", "info");
        },

        async viewAnnouncementAudience(id) {
            try {
                const views = await window.API.getAnnouncementViews(id);
                this.announcementViewsList = views || [];
                this.announcementViewsModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load reader logs: ${err.message}`, "error");
            }
        },

        // --- SYSTEM ADMINISTRATION STATE ---
        adminTab: 'settings',
        adminSettings: [],
        adminSettingsCategories: ['all', 'general', 'localization', 'finance', 'academic', 'admission', 'allocation', 'attendance', 'leave', 'visitor', 'notification', 'security'],
        selectedSettingsCategory: 'all',
        adminSettingsHistory: [],
        adminSettingsHistoryModalOpen: false,
        adminUsersList: [],
        adminUsersTotal: 0,
        adminUsersPage: 1,
        adminUsersSearch: '',
        adminUsersRoleFilter: '',
        // --- PHASE 03: MASTER DATA MANAGEMENT (MDM) STATE ---
        masterDataTab: 'overview',
        masterDataOverview: null,
        masterDataLoading: false,
        academicYearsList: [],
        academicSemestersList: [],
        academicProgrammesList: [],
        designationsList: [],
        serviceCatalogList: [],
        hierarchyTreeData: null,
        duplicateEntityType: 'students',
        duplicateThreshold: 0.85,
        duplicateDetectionResults: [],
        duplicateChecking: false,
        mdmSearchQuery: '',
        mdmSearchResults: [],
        // --- PHASE 04: ADVANCED RBAC, PAM & DELEGATION STATE ---
        rbacTab: 'matrix',
        rbac32Matrix: [],
        rbacMatrixLoading: false,
        rbacPermissionsCatalog: [],
        rbacDelegationsList: [],
        rbacTempGrantsList: [],
        rbacPamLogsList: [],
        rbacAuditLogsList: [],
        rbacSodRulesList: [],
        newDelegationModalOpen: false,
        newDelegationForm: {
            delegatee_user_id: '',
            role_id: '',
            scope_type: 'hostel',
            scope_id: '1',
            start_date: '',
            end_date: '',
            reason: ''
        },
        breakGlassModalOpen: false,
        breakGlassForm: {
            action: 'EMERGENCY_DATA_RECOVERY',
            resource_type: 'HOSTEL_OPERATIONS',
            resource_id: 'ALL',
            justification: '',
            step_up_secret: ''
        },
        roleCompareSelection: ['warden', 'assistant_warden'],
        roleCompareResult: null,
        // --- PHASE 05: MULTI-INSTITUTION, MULTI-CAMPUS & MULTI-HOSTEL STATE ---
        tenancyTab: 'institutions',
        tenancyLoading: false,
        activeTenantContext: {
            institutionName: 'University Campus of Excellence',
            campusName: 'All Campuses',
            hostelName: 'All Hostels',
            institutionId: 1,
            campusId: null,
            hostelId: null
        },
        tenancyInstitutionsList: [],
        tenancyCampusesList: [],
        tenancyHostelsList: [],
        tenancyHierarchyTree: [],
        tenancyTransfersList: [],
        tenancyDocumentsList: [],
        tenancyAnalyticsData: null,
        tenancyAnalyticsType: 'institution',
        newInstitutionModalOpen: false,
        newInstitutionForm: {
            name: '',
            code: '',
            legal_name: '',
            established_year: 2026,
            affiliation: '',
            website: '',
            contact_email: '',
            contact_phone: '',
            address: '',
            city: '',
            state: '',
            country: 'India',
            postal_code: '',
            institution_type: 'University',
            status: 'Active'
        },
        newCampusModalOpen: false,
        newCampusForm: {
            institution_id: 1,
            name: '',
            code: '',
            address: '',
            city: '',
            state: '',
            country: 'India',
            contact_person: '',
            contact_email: '',
            contact_phone: '',
            operating_status: 'Active',
            capacity: 0
        },
        newHostelModalOpen: false,
        newHostelForm: {
            institution_id: 1,
            campus_id: 1,
            name: '',
            code: '',
            hostel_type: 'Boys',
            address: '',
            contact_phone: '',
            contact_email: '',
            category: 'General',
            curfew_time: '22:00',
            visitor_hours: '16:00 - 19:00',
            mess_type: 'Veg and Non-Veg'
        },
        newTransferModalOpen: false,
        newTransferForm: {
            transfer_type: 'student_hostel',
            student_id: '',
            to_institution_id: 1,
            to_campus_id: 1,
            to_hostel_id: 1,
            to_bed_id: '',
            reason: '',
            effective_date: ''
        },
        newDocumentModalOpen: false,
        newDocumentForm: {
            institution_id: 1,
            campus_id: '',
            hostel_id: '',
            document_type: 'Fire_Safety',
            title: '',
            file_path: '',
            version: '1.0',
            expiry_date: '',
            notes: ''
        },
        institutionReadinessModalOpen: false,
        institutionReadinessData: null,
        selectedAdminUser: null,
        adminUserDetailModalOpen: false,
        adminUserRolesModalOpen: false,
        editingUserRoles: [],
        adminPasswordResetModalOpen: false,
        adminResetPasswordData: { temporary_password: '', reason: '' },
        adminRolesList: [],
        adminPermissionsList: [],
        selectedRoleForPermissions: null,
        editingRolePermissions: [],
        adminRolePermissionsModalOpen: false,
        adminCreateRoleModalOpen: false,
        newRoleForm: {
            name: "",
            code: "",
            description: "",
            stakeholder_category: "Operational / Student Life",
            permissions: []
        },
        adminAuditLogsList: [],
        adminAuditLogsTotal: 0,
        adminAuditLogsPage: 1,
        adminAuditLogsSearch: '',
        adminAuditLogsActionFilter: '',
        adminAuditLogsModuleFilter: '',
        adminAuditLogsStartDate: '',
        adminAuditLogsEndDate: '',
        selectedAuditLog: null,
        adminAuditLogDetailModalOpen: false,
        adminBackupsList: [],

        backupNote: '',



        // --- SA-02: ENTERPRISE INFRASTRUCTURE & CAMPUS GOVERNANCE STATE ---
        infraSubTab: 'hierarchy', // hierarchy | campuses | hostels | buildings_blocks | rooms_beds | capacity | import_export | profile
        infraLoading: false,
        infraInstitution: null,
        infraCampusesList: [],
        infraHostelsList: [],
        infraBuildingsList: [],
        infraBlocksList: [],
        infraFloorsList: [],
        infraRoomsList: [],
        infraRoomsTotal: 0,
        infraRoomsPage: 1,
        infraBedsList: [],
        infraBedsTotal: 0,
        infraBedsPage: 1,
        infraHierarchy: null,
        infraHierarchyLatency: 0,
        infraCapacityMetrics: null,
        infraCapacityLatency: 0,
        infraSelectedCampusId: '',
        infraSelectedHostelId: '',
        infraSearchQuery: '',

        // Phase 08 Advanced Facility Management State
        infraCategoriesList: [],
        infraFacilityBlocksList: [],
        infraInspectionsList: [],
        infraAmenitiesList: [],
        infraSelectedRoomForAmenities: null,
        infraAnalyticsOverview: null,
        infraBlockModalOpen: false,
        infraBlockForm: {
            entity_type: 'room',
            entity_id: null,
            reason: '',
            block_type: 'Maintenance',
            effective_date: new Date().toISOString().split('T')[0],
            expected_restoration_date: ''
        },
        infraInspectionModalOpen: false,
        infraInspectionForm: {
            entity_type: 'room',
            entity_id: null,
            inspection_date: new Date().toISOString().split('T')[0],
            condition_rating: 'Good',
            risk_level: 'Low',
            cleanliness_score: 5,
            safety_compliance_score: 5,
            findings: '',
            defects_identified: '',
            recommended_action: ''
        },
        infraAmenityModalOpen: false,
        infraAmenityForm: {
            room_id: null,
            item_code: '',
            item_name: '',
            category: 'Furniture',
            quantity: 1,
            condition_rating: 'Good',
            responsible_department: 'Maintenance',
            asset_tag: '',
            maintenance_status: 'Operational',
            notes: ''
        },

        // --- Phase 09: Accommodation & Reservation Management State ---
        accommodationReservationsList: [],
        accommodationTransfersList: [],
        accommodationWaitlist: [],
        accommodationOccupancyOverview: null,
        accommodationVacancies: null,
        accommodationSelectedRoomForRoommates: 1,
        accommodationRoommatesData: null,
        accommodationActiveSubTab: 'reservations',
        accommodationResModalOpen: false,
        accommodationResForm: {
            student_id: '',
            hostel_id: 1,
            room_id: 1,
            bed_id: 1,
            reservation_category: 'General',
            start_date: new Date().toISOString().split('T')[0],
            end_date: '',
            expiration_date: '',
            priority: 3,
            notes: ''
        },
        accommodationTrfModalOpen: false,
        accommodationTrfForm: {
            student_id: '',
            to_bed_id: 1,
            transfer_type: 'Room Change',
            category: 'Student Preference',
            reason: '',
            priority: 3,
            requested_effective_date: new Date().toISOString().split('T')[0]
        },
        accommodationWtlModalOpen: false,
        accommodationWtlForm: {
            student_id: '',
            hostel_id: 1,
            preferred_room_type: 'Double',
            priority: 3,
            notes: ''
        },

        // Modals state
        infraCampusModalOpen: false,
        infraCampusForm: {
            name: '',
            code: '',
            address: '',
            city: '',
            state: '',
            contact_person: '',
            contact_email: '',
            contact_phone: '',
            operating_status: 'Active',
            is_active: 1
        },
        infraCampusAdminModalOpen: false,
        infraCampusAdminForm: {
            campus_id: null,
            admin_id: null,
            contact_person: '',
            contact_email: '',
            contact_phone: ''
        },
        infraHostelModalOpen: false,
        infraHostelForm: {
            name: '',
            code: '',
            campus_id: '',
            hostel_type: 'Co-Ed',
            category: 'General',
            curfew_time: '22:00',
            visitor_hours: '16:00 - 19:00',
            mess_type: 'Veg and Non-Veg',
            address: '',
            is_active: 1
        },
        infraHostelLeadershipModalOpen: false,
        infraHostelLeadershipForm: {
            hostel_id: null,
            warden_id: '',
            assistant_warden_id: '',
            supervisor_id: ''
        },
        infraBuildingModalOpen: false,
        infraBuildingForm: {
            name: '',
            code: '',
            hostel_id: '',
            total_floors: 3,
            construction_year: 2022,
            condition_rating: 'Good',
            elevators_count: 0,
            emergency_exits_count: 2,
            is_active: 1
        },
        infraBlockModalOpen: false,
        infraBlockForm: {
            name: '',
            code: '',
            building_id: '',
            description: '',
            is_active: 1
        },
        infraFloorModalOpen: false,
        infraFloorForm: {
            floor_name: '',
            floor_number: 1,
            building_id: '',
            block_id: '',
            is_active: 1
        },
        infraRoomModalOpen: false,
        infraRoomForm: {
            room_number: '',
            floor_id: '',
            room_type: 'Double',
            capacity: 2,
            base_fee: 5000.0,
            status: 'Available',
            maintenance_status: 'Operational',
            is_ac: 0,
            attached_washroom: 0,
            auto_create_beds: true,
            is_active: 1
        },
        infraRoomCapacityModalOpen: false,
        infraRoomCapacityForm: {
            room_id: null,
            room_number: '',
            current_capacity: 0,
            new_capacity: 0,
            occupied_count: 0
        },
        infraBedMaintenanceModalOpen: false,
        infraBedMaintenanceForm: {
            bed_id: null,
            bed_number: '',
            maintenance_status: 'Under_Repair',
            notes: ''
        },
        infraImportModalOpen: false,
        infraImportForm: {
            entity_type: 'campuses',
            records_raw: '',
            dry_run: true
        },
        infraImportResult: null,

        async loadInfrastructureData() {
            this.infraLoading = true;
            try {
                const [inst, campuses, hierarchy, capacity] = await Promise.all([
                    window.API.getInstitution().catch(() => null),
                    window.API.getCampuses().catch(() => []),
                    window.API.getInfrastructureHierarchy().catch(() => null),
                    window.API.getCapacityMetrics().catch(() => null)
                ]);
                this.infraInstitution = inst;
                this.infraCampusesList = campuses || [];
                if (hierarchy) {
                    this.infraHierarchy = hierarchy.hierarchy;
                    this.infraHierarchyLatency = hierarchy.latency_ms;
                }
                if (capacity) {
                    this.infraCapacityMetrics = capacity;
                    this.infraCapacityLatency = capacity.latency_ms;
                }
                if (this.infraSubTab === 'hostels') await this.loadInfraHostels();
                if (this.infraSubTab === 'buildings_blocks') await this.loadInfraBuildingsAndBlocks();
                if (this.infraSubTab === 'rooms_beds') await this.loadInfraRooms();
                if (!this.executiveOverviewData && (this.hasRole("super_admin") || this.activeRoleView === "super_admin")) {
                    this.loadExecutiveOverview();
                }
            } catch (err) {
                console.error("Infrastructure loading error:", err);
            } finally {
                this.infraLoading = false;
            }
        },

        async loadInfraHostels() {
            try {
                const params = {};
                if (this.infraSelectedCampusId) params.campus_id = this.infraSelectedCampusId;
                if (this.infraSearchQuery) params.search = this.infraSearchQuery;
                this.infraHostelsList = await window.API.getHostelsExtended(params);
            } catch (err) {
                this.showToast(`Failed to load hostels: ${err.message}`, "error");
            }
        },

        async loadInfraBuildingsAndBlocks() {
            try {
                const bParams = {};
                if (this.infraSelectedHostelId) bParams.hostel_id = this.infraSelectedHostelId;
                const [blds, blks, flrs] = await Promise.all([
                    window.API.getBuildingsExtended(bParams),
                    window.API.getBlocks(bParams),
                    window.API.getFloors()
                ]);
                this.infraBuildingsList = blds || [];
                this.infraBlocksList = blks || [];
                this.infraFloorsList = flrs || [];
            } catch (err) {
                this.showToast(`Failed to load buildings & blocks: ${err.message}`, "error");
            }
        },

        async loadInfraRooms() {
            try {
                const params = { page: this.infraRoomsPage, limit: 50 };
                if (this.infraSelectedHostelId) params.hostel_id = this.infraSelectedHostelId;
                if (this.infraSearchQuery) params.search = this.infraSearchQuery;
                const res = await window.API.getRooms(params);
                this.infraRoomsList = res.rooms || [];
                this.infraRoomsTotal = res.total || 0;
            } catch (err) {
                this.showToast(`Failed to load rooms: ${err.message}`, "error");
            }
        },

        async loadInfraBeds(roomId = null) {
            try {
                const params = { page: this.infraBedsPage, limit: 50 };
                if (roomId) params.room_id = roomId;
                const res = await window.API.getBeds(params);
                this.infraBedsList = res.beds || [];
                this.infraBedsTotal = res.total || 0;
            } catch (err) {
                this.showToast(`Failed to load beds: ${err.message}`, "error");
            }
        },

        async handleCreateCampus() {
            try {
                const validatedPhone = this.validatePhone10(this.infraCampusForm.contact_phone, "Campus contact phone", false);
                await window.API.createCampus({ ...this.infraCampusForm, contact_phone: validatedPhone || "" });
                this.showToast("Campus created successfully!", "success");
                this.infraCampusModalOpen = false;
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleCreateHostel() {
            try {
                await window.API.createHostelExtended(this.infraHostelForm);
                this.showToast("Hostel registered successfully!", "success");
                this.infraHostelModalOpen = false;
                await this.loadInfraHostels();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleAssignHostelLeadership() {
            try {
                const hid = this.infraHostelLeadershipForm.hostel_id;
                await window.API.assignHostelLeadership(hid, {
                    warden_id: this.infraHostelLeadershipForm.warden_id ? parseInt(this.infraHostelLeadershipForm.warden_id) : null,
                    assistant_warden_id: this.infraHostelLeadershipForm.assistant_warden_id ? parseInt(this.infraHostelLeadershipForm.assistant_warden_id) : null,
                    supervisor_id: this.infraHostelLeadershipForm.supervisor_id ? parseInt(this.infraHostelLeadershipForm.supervisor_id) : null,
                });
                this.showToast("Hostel leadership assigned successfully!", "success");
                this.infraHostelLeadershipModalOpen = false;
                await this.loadInfraHostels();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleCreateBuilding() {
            try {
                await window.API.createBuildingExtended(this.infraBuildingForm);
                this.showToast("Building registered successfully!", "success");
                this.infraBuildingModalOpen = false;
                await this.loadInfraBuildingsAndBlocks();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleCreateBlock() {
            try {
                await window.API.createBlock(this.infraBlockForm);
                this.showToast("Block registered successfully!", "success");
                this.infraBlockModalOpen = false;
                await this.loadInfraBuildingsAndBlocks();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleCreateFloor() {
            try {
                await window.API.createFloor(this.infraFloorForm);
                this.showToast("Floor registered successfully!", "success");
                this.infraFloorModalOpen = false;
                await this.loadInfraBuildingsAndBlocks();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleCreateRoom() {
            try {
                await window.API.createRoom(this.infraRoomForm, this.infraRoomForm.auto_create_beds);
                this.showToast("Room registered successfully with auto beds!", "success");
                this.infraRoomModalOpen = false;
                await this.loadInfraRooms();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleUpdateRoomCapacity() {
            try {
                const rid = this.infraRoomCapacityForm.room_id;
                await window.API.updateRoomCapacity(rid, parseInt(this.infraRoomCapacityForm.new_capacity));
                this.showToast("Room capacity updated successfully!", "success");
                this.infraRoomCapacityModalOpen = false;
                await this.loadInfraRooms();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleToggleBedMaintenance() {
            try {
                const bid = this.infraBedMaintenanceForm.bed_id;
                await window.API.updateBedMaintenance(
                    bid,
                    this.infraBedMaintenanceForm.maintenance_status,
                    null,
                    this.infraBedMaintenanceForm.notes
                );
                this.showToast("Bed maintenance status updated!", "success");
                this.infraBedMaintenanceModalOpen = false;
                await this.loadInfraRooms();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleExecuteBulkImport(dryRun = true) {
            try {
                let records;
                const raw = this.infraImportForm.records_raw.trim();
                if (raw.startsWith('[') || raw.startsWith('{')) {
                    records = JSON.parse(raw);
                    if (!Array.isArray(records)) records = [records];
                } else {
                    const lines = raw.split('\n').map(l => l.trim()).filter(l => l);
                    const headers = lines[0].split(',').map(h => h.trim());
                    records = lines.slice(1).map(line => {
                        const vals = line.split(',').map(v => v.trim());
                        const obj = {};
                        headers.forEach((h, idx) => { obj[h] = vals[idx]; });
                        return obj;
                    });
                }
                const res = await window.API.bulkImportInfrastructure(this.infraImportForm.entity_type, records, dryRun);
                this.infraImportResult = res;
                if (!dryRun && res.success) {
                    this.showToast(`Imported ${res.created_count} records successfully!`, "success");
                    await this.loadInfrastructureData();
                } else if (dryRun && res.success) {
                    this.showToast(`Dry run successful! ${res.valid_rows} rows valid.`, "info");
                }
            } catch (err) {
                this.showToast(`Import error: ${err.message}`, "error");
            }
        },

        async handleExportInfrastructure(entityType, format = "csv") {
            try {
                const data = await window.API.bulkExportInfrastructure(entityType, null, null, format);
                if (format === "csv") {
                    const blob = new Blob([data], { type: "text/csv;charset=utf-8;" });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.setAttribute("href", url);
                    link.setAttribute("download", `${entityType}_export.csv`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.setAttribute("href", url);
                    link.setAttribute("download", `${entityType}_export.json`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }
                this.showToast(`Exported ${entityType} successfully!`, "success");
            } catch (err) {
                this.showToast(`Export failed: ${err.message}`, "error");
            }
        },

        async loadInfraPhase08Data() {
            try {
                const [cats, blocks, insp, analytics] = await Promise.all([
                    window.API.getInfrastructureCategories().catch(() => []),
                    window.API.getFacilityBlocks().catch(() => []),
                    window.API.getInfrastructureInspections().catch(() => []),
                    window.API.getInfrastructureAnalyticsOverview().catch(() => null)
                ]);
                this.infraCategoriesList = cats || [];
                this.infraFacilityBlocksList = blocks || [];
                this.infraInspectionsList = insp || [];
                this.infraAnalyticsOverview = analytics || null;
            } catch (err) {
                console.error("Error loading Phase 08 infrastructure data:", err);
            }
        },

        async handleCreateFacilityBlock() {
            try {
                await window.API.createFacilityBlock(this.infraBlockForm);
                this.showToast("Facility blocked successfully.", "success");
                this.infraBlockModalOpen = false;
                await this.loadInfraPhase08Data();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(`Block error: ${err.message}`, "error");
            }
        },

        async handleResolveFacilityBlock(blockId) {
            try {
                await window.API.resolveFacilityBlock(blockId, { unblock_remarks: "Resolved by administrator." });
                this.showToast("Facility block resolved and status restored.", "success");
                await this.loadInfraPhase08Data();
                await this.loadInfrastructureData();
            } catch (err) {
                this.showToast(`Resolve error: ${err.message}`, "error");
            }
        },

        async handleRecordInspection() {
            try {
                await window.API.recordInfrastructureInspection(this.infraInspectionForm);
                this.showToast("Inspection recorded successfully.", "success");
                this.infraInspectionModalOpen = false;
                await this.loadInfraPhase08Data();
            } catch (err) {
                this.showToast(`Inspection error: ${err.message}`, "error");
            }
        },

        async handleLoadRoomAmenities(roomId) {
            try {
                this.infraSelectedRoomForAmenities = roomId;
                this.infraAmenitiesList = await window.API.getRoomAmenities(roomId);
            } catch (err) {
                this.showToast(`Amenities error: ${err.message}`, "error");
            }
        },

        async handleAddRoomAmenity() {
            try {
                await window.API.addRoomAmenity(this.infraAmenityForm.room_id, this.infraAmenityForm);
                this.showToast("Room amenity item added.", "success");
                this.infraAmenityModalOpen = false;
                if (this.infraSelectedRoomForAmenities) {
                    await this.handleLoadRoomAmenities(this.infraSelectedRoomForAmenities);
                }
            } catch (err) {
                this.showToast(`Add amenity error: ${err.message}`, "error");
            }
        },

        async handleDeleteRoomAmenity(amenityId) {
            try {
                await window.API.deleteRoomAmenity(amenityId);
                this.showToast("Amenity item removed.", "success");
                if (this.infraSelectedRoomForAmenities) {
                    await this.handleLoadRoomAmenities(this.infraSelectedRoomForAmenities);
                }
            } catch (err) {
                this.showToast(`Delete amenity error: ${err.message}`, "error");
            }
        },

        async handleDownloadInfraReport(reportType, format = "csv") {
            try {
                if (format === "csv") {
                    const csv = await window.API.getInfrastructureReport(reportType, "csv");
                    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.setAttribute("href", url);
                    link.setAttribute("download", `${reportType}_report.csv`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    const data = await window.API.getInfrastructureReport(reportType, "json");
                    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.setAttribute("href", url);
                    link.setAttribute("download", `${reportType}_report.json`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }
                this.showToast(`Report ${reportType} downloaded.`, "success");
            } catch (err) {
                this.showToast(`Report error: ${err.message}`, "error");
            }
        },

        // --- Phase 09: Accommodation & Reservation Handlers ---
        async loadAccommodationData() {
            try {
                const [res, trf, wtl, occ, vac] = await Promise.all([
                    window.API.getAccommodationReservations().catch(() => []),
                    window.API.getAccommodationTransfers().catch(() => []),
                    window.API.getAccommodationWaitlist().catch(() => []),
                    window.API.getAccommodationOccupancyOverview().catch(() => null),
                    window.API.discoverAccommodationVacancies().catch(() => null)
                ]);
                this.accommodationReservationsList = res || [];
                this.accommodationTransfersList = trf || [];
                this.accommodationWaitlist = wtl || [];
                this.accommodationOccupancyOverview = occ || null;
                this.accommodationVacancies = vac || null;
            } catch (err) {
                console.error("Error loading accommodation data:", err);
            }
        },

        async handleCreateAccommodationReservation() {
            try {
                await window.API.createAccommodationReservation(this.accommodationResForm);
                this.showToast("Accommodation reservation created successfully.", "success");
                this.accommodationResModalOpen = false;
                await this.loadAccommodationData();
            } catch (err) {
                this.showToast(`Reservation error: ${err.message}`, "error");
            }
        },

        async handleReviewAccommodationReservation(resId, decision) {
            try {
                const remarks = prompt(`Enter remarks for ${decision}:`) || `${decision} by administrator`;
                const payload = { decision, remarks };
                if (decision === "Reject") payload.rejection_reason = remarks;
                await window.API.reviewAccommodationReservation(resId, payload);
                this.showToast(`Reservation marked as ${decision}.`, "success");
                await this.loadAccommodationData();
            } catch (err) {
                this.showToast(`Review error: ${err.message}`, "error");
            }
        },

        async handleCancelAccommodationReservation(resId) {
            try {
                const reason = prompt("Enter formal reason for reservation cancellation:") || "Cancelled by user request";
                await window.API.cancelAccommodationReservation(resId, { cancellation_reason: reason });
                this.showToast("Reservation cancelled.", "success");
                await this.loadAccommodationData();
            } catch (err) {
                this.showToast(`Cancel error: ${err.message}`, "error");
            }
        },

        async handleConvertAccommodationReservation(resId) {
            try {
                const result = await window.API.convertAccommodationReservation(resId);
                this.showToast(`Converted to Allocation! Ref: ${result.confirmation_number}`, "success");
                await this.loadAccommodationData();
                if (this.loadAllocations) await this.loadAllocations();
            } catch (err) {
                this.showToast(`Conversion error: ${err.message}`, "error");
            }
        },

        async handleCreateAccommodationTransfer() {
            try {
                await window.API.createAccommodationTransfer(this.accommodationTrfForm);
                this.showToast("Accommodation transfer request submitted.", "success");
                this.accommodationTrfModalOpen = false;
                await this.loadAccommodationData();
            } catch (err) {
                this.showToast(`Transfer error: ${err.message}`, "error");
            }
        },

        async handleReviewAccommodationTransfer(trfId, action) {
            try {
                const remarks = prompt(`Enter remarks for transfer ${action}:`) || `${action} by administration`;
                await window.API.reviewAccommodationTransfer(trfId, { action, remarks });
                this.showToast(`Transfer request marked as ${action}.`, "success");
                await this.loadAccommodationData();
            } catch (err) {
                this.showToast(`Review error: ${err.message}`, "error");
            }
        },

        async handleExecuteAccommodationTransfer(trfId) {
            try {
                const result = await window.API.executeAccommodationTransfer(trfId);
                this.showToast("Transfer executed atomically with zero dual allocations!", "success");
                await this.loadAccommodationData();
                if (this.loadAllocations) await this.loadAllocations();
            } catch (err) {
                this.showToast(`Execute error: ${err.message}`, "error");
            }
        },

        async handleLoadRoommatesSafe(roomId) {
            try {
                this.accommodationSelectedRoomForRoommates = roomId;
                this.accommodationRoommatesData = await window.API.getAccommodationRoommates(roomId);
            } catch (err) {
                this.showToast(`Roommates error: ${err.message}`, "error");
            }
        },

        async handleAddAccommodationWaitlist() {
            try {
                await window.API.addAccommodationWaitlist(this.accommodationWtlForm);
                this.showToast("Student added to waitlist.", "success");
                this.accommodationWtlModalOpen = false;
                await this.loadAccommodationData();
            } catch (err) {
                this.showToast(`Waitlist error: ${err.message}`, "error");
            }
        },

        async handleDownloadAccommodationReport(reportType, format = "csv") {
            try {
                if (format === "csv") {
                    const csv = await window.API.getAccommodationReport(reportType, "csv");
                    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.setAttribute("href", url);
                    link.setAttribute("download", `${reportType}_report.csv`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                } else {
                    const data = await window.API.getAccommodationReport(reportType, "json");
                    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
                    const url = URL.createObjectURL(blob);
                    const link = document.createElement("a");
                    link.setAttribute("href", url);
                    link.setAttribute("download", `${reportType}_report.json`);
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                }
            } catch (err) {
                this.showToast(`Report export error: ${err.message}`, "error");
            }
        },

        async loadAdminSettings() {
            try {
                const cat = this.selectedSettingsCategory === 'all' ? null : this.selectedSettingsCategory;
                this.adminSettings = await window.API.getAdminSettings(cat);
            } catch (err) {
                console.warn(`Settings load: ${err.message}`);
            }
        },

        async saveAdminSettings() {
            try {
                const map = {};
                this.adminSettings.forEach(s => map[s.setting_key] = s.setting_value);
                await window.API.updateAdminSettings({ settings: map, reason: "Administrative console update" });
                this.showToast("System settings saved and applied successfully!", "success");
                await this.loadAdminSettings();
            } catch (err) {
                this.showToast(`Save settings error: ${err.message}`, "error");
            }
        },

        async openSettingsHistory() {
            try {
                this.adminSettingsHistory = await window.API.getAdminSettingsHistory(50);
                this.adminSettingsHistoryModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load history: ${err.message}`, "error");
            }
        },

        async loadAdminUsers(page = 1) {
            try {
                this.adminUsersPage = page;
                const params = {
                    page: this.adminUsersPage,
                    page_size: 20
                };
                if (this.adminUsersSearch) params.search = this.adminUsersSearch;
                if (this.adminUsersRoleFilter) params.role = this.adminUsersRoleFilter;
                const res = await window.API.getAdminUsers(params);
                this.adminUsersList = res.items || [];
                this.adminUsersTotal = res.total || 0;
            } catch (err) {
                console.warn(`Users load: ${err.message}`);
            }
        },

        async openAdminUserDetail(u) {
            try {
                this.selectedAdminUser = await window.API.getAdminUserDetail(u.id);
                this.adminUserDetailModalOpen = true;
            } catch (err) {
                this.showToast(`Failed to load user: ${err.message}`, "error");
            }
        },

        async toggleAdminUserStatus(u) {
            const nextStatus = !u.is_active;
            const actionText = nextStatus ? "activate" : "deactivate";
            if (!confirm(`Are you sure you want to ${actionText} user account '${u.username}'?`)) return;
            try {
                await window.API.updateAdminUserStatus(u.id, { is_active: nextStatus, reason: `Admin ${actionText}` });
                this.showToast(`User '${u.username}' ${actionText}d successfully.`, "success");
                await this.loadAdminUsers(this.adminUsersPage);
            } catch (err) {
                this.showToast(`Status update failed: ${err.message}`, "error");
            }
        },

        openAdminUserRoles(u) {
            this.selectedAdminUser = u;
            this.editingUserRoles = [...(u.roles || [])];
            this.adminUserRolesModalOpen = true;
        },

        async saveAdminUserRoles() {
            if (!this.selectedAdminUser) return;
            if (this.editingUserRoles.length === 0) {
                this.showToast("User must have at least one assigned role.", "warning");
                return;
            }
            try {
                await window.API.updateAdminUserRoles(this.selectedAdminUser.id, {
                    roles: this.editingUserRoles,
                    reason: "Admin role adjustment"
                });
                this.showToast("Roles updated successfully!", "success");
                this.adminUserRolesModalOpen = false;
                await this.loadAdminUsers(this.adminUsersPage);
            } catch (err) {
                this.showToast(`Role assignment error: ${err.message}`, "error");
            }
        },

        openAdminPasswordReset(u) {
            this.selectedAdminUser = u;
            this.adminResetPasswordData = { temporary_password: '', reason: 'Administrative password reset' };
            this.adminPasswordResetModalOpen = true;
        },

        async executeAdminPasswordReset() {
            if (!this.selectedAdminUser) return;
            try {
                const res = await window.API.adminResetPassword(this.selectedAdminUser.id, this.adminResetPasswordData);
                this.showToast(`Password reset! New password: ${res.temporary_password}`, "success");
                this.adminPasswordResetModalOpen = false;
            } catch (err) {
                this.showToast(`Password reset error: ${err.message}`, "error");
            }
        },

        async loadAdminRolesAndPermissions() {
            try {
                this.adminRolesList = await window.API.getAdminRoles();
                this.adminPermissionsList = await window.API.getAdminPermissions();
            } catch (err) {
                console.error("Failed to load roles and permissions:", err);
            }
        },

        openRolePermissionsModal(r) {
            this.selectedRoleForPermissions = r;
            this.editingRolePermissions = [...(r.permissions || [])];
            this.adminRolePermissionsModalOpen = true;
        },

        async saveRolePermissions() {
            if (!this.selectedRoleForPermissions) return;
            try {
                await window.API.updateRolePermissions(this.selectedRoleForPermissions.id, {
                    permission_names: this.editingRolePermissions,
                    reason: "Permissions reconfigured via Admin Portal"
                });
                this.showToast("Role permissions updated successfully!", "success");
                this.adminRolePermissionsModalOpen = false;
                await this.loadAdminRolesAndPermissions();
            } catch (err) {
                this.showToast(`Error: ${err.message}`, "error");
            }
        },

        openCreateRoleModal() {
            this.newRoleForm = {
                name: "",
                code: "",
                description: "",
                stakeholder_category: "Operational / Student Life",
                permissions: []
            };
            this.adminCreateRoleModalOpen = true;
        },

        async submitCreateRole() {
            if (!this.newRoleForm.name || !this.newRoleForm.code) {
                this.showToast("Please provide both role name and canonical code.", "error");
                return;
            }
            try {
                const res = await window.API.createAdminRole(this.newRoleForm);
                this.showToast(`Custom role '${res.name}' (${res.code}) created successfully!`, "success");
                this.adminCreateRoleModalOpen = false;
                await this.loadAdminRolesAndPermissions();
            } catch (err) {
                this.showToast(`Creation failed: ${err.message}`, "error");
            }
        },

        async deleteCustomRole(r) {
            if (!confirm(`Are you sure you want to delete role '${r.name}' (${r.code})?`)) return;
            try {
                await window.API.deleteAdminRole(r.id);
                this.showToast(`Role '${r.name}' deleted successfully.`, "success");
                await this.loadAdminRolesAndPermissions();
            } catch (err) {
                this.showToast(`Deletion failed: ${err.message}`, "error");
            }
        },

        async loadAdminAuditLogs(page = 1) {
            try {
                this.adminAuditLogsPage = page;
                const params = {
                    page: this.adminAuditLogsPage,
                    page_size: 25
                };
                if (this.adminAuditLogsSearch) params.search = this.adminAuditLogsSearch;
                if (this.adminAuditLogsActionFilter) params.action = this.adminAuditLogsActionFilter;
                if (this.adminAuditLogsModuleFilter) params.module = this.adminAuditLogsModuleFilter;
                if (this.adminAuditLogsStartDate) params.start_date = this.adminAuditLogsStartDate;
                if (this.adminAuditLogsEndDate) params.end_date = this.adminAuditLogsEndDate;
                const res = await window.API.getAdminAuditLogs(params);
                this.adminAuditLogsList = res.items || [];
                this.adminAuditLogsTotal = res.total || 0;
            } catch (err) {
                console.warn(`Audit log load: ${err.message}`);
            }
        },

        openAuditLogDetail(l) {
            this.selectedAuditLog = l;
            this.adminAuditLogDetailModalOpen = true;
        },

        exportAuditLogsCsv() {
            const params = {};
            if (this.adminAuditLogsSearch) params.search = this.adminAuditLogsSearch;
            if (this.adminAuditLogsActionFilter) params.action = this.adminAuditLogsActionFilter;
            if (this.adminAuditLogsModuleFilter) params.module = this.adminAuditLogsModuleFilter;
            if (this.adminAuditLogsStartDate) params.start_date = this.adminAuditLogsStartDate;
            if (this.adminAuditLogsEndDate) params.end_date = this.adminAuditLogsEndDate;
            const url = window.API.getAdminAuditLogsExportUrl(params);
            window.open(url, "_blank");
            this.showToast("Audit logs RFC 4180 CSV export initiated.", "info");
        },

        async loadAdminBackups() {
            try {
                this.adminBackupsList = await window.API.listBackups();
            } catch (err) {
                console.error("Failed to load backups:", err);
            }
        },

        async createBackupAction() {
            try {
                const res = await window.API.createBackup(this.backupNote);
                this.showToast(`Database backup created: ${res.filename} (${(res.size_bytes / 1024).toFixed(1)} KB)`, "success");
                this.backupNote = '';
                await this.loadAdminBackups();
            } catch (err) {
                this.showToast(`Backup error: ${err.message}`, "error");
            }
        },

        async restoreBackupAction(filename) {
            if (!confirm(`CAUTION: Are you sure you want to restore database from snapshot '${filename}'? Current data will be replaced (a pre-restore snapshot will be saved automatically).`)) {
                return;
            }
            try {
                const res = await window.API.restoreBackup(filename);
                this.showToast(res.message || "Database restored successfully!", "success");
                await this.loadAdminBackups();
            } catch (err) {
                this.showToast(`Restore error: ${err.message}`, "error");
            }
        },

        // =========================================================================
        // M1.2: INSTITUTIONAL GOVERNANCE & ADMINISTRATIVE MANAGEMENT STATE & METHODS
        // =========================================================================
        govSubTab: "hierarchy",
        governanceSummary: null,
        governanceHierarchy: null,
        governanceLeadership: [],
        governanceStaff: [],
        governancePolicies: [],
        governanceCalendar: [],
        governanceInspections: [],

        async loadAdminGovernance() {
            try {
                const [summary, hierarchy, leadership, staff, policies, calendar, inspections] = await Promise.all([
                    window.API.getGovernanceSummary().catch(() => null),
                    window.API.getGovernanceHierarchy().catch(() => null),
                    window.API.listGovernanceLeadership().catch(() => []),
                    window.API.listGovernanceStaff().catch(() => []),
                    window.API.listGovernancePolicies().catch(() => []),
                    window.API.listGovernanceCalendar().catch(() => []),
                    window.API.listGovernanceInspections().catch(() => [])
                ]);
                this.governanceSummary = summary;
                this.governanceHierarchy = hierarchy;
                this.governanceLeadership = leadership;
                this.governanceStaff = staff;
                this.governancePolicies = policies;
                this.governanceCalendar = calendar;
                this.governanceInspections = inspections;
            } catch (err) {
                console.error("Failed to load governance data:", err);
                this.showToast(`Governance error: ${err.message}`, "error");
            }
        },

        // =====================================================================
        // PHASE 03: MASTER DATA MANAGEMENT (MDM) METHODS
        // =====================================================================
        async loadMasterDataOverview() {
            this.masterDataLoading = true;
            try {
                this.masterDataOverview = await window.API.getMdmOverview();
                await Promise.all([
                    this.loadMdmAcademicYears(),
                    this.loadMdmDesignations(),
                    this.loadMdmServiceCatalog(),
                    this.loadMdmHierarchyTree()
                ]);
            } catch (err) {
                console.error("Failed to load MDM overview:", err);
                this.showToast(`MDM Overview Error: ${err.message}`, "error");
            } finally {
                this.masterDataLoading = false;
            }
        },

        async loadMdmAcademicYears() {
            try {
                this.academicYearsList = await window.API.getMdmAcademicYears();
                this.academicSemestersList = await window.API.getMdmAcademicSemesters();
                this.academicProgrammesList = await window.API.getMdmAcademicProgrammes();
            } catch (err) {
                console.error("Failed to load academic data:", err);
            }
        },

        async activateAcademicYear(id, name) {
            if (!confirm(`Are you sure you want to activate Academic Year "${name}"? Only one academic year can be active at a time.`)) return;
            try {
                await window.API.activateMdmAcademicYear(id);
                this.showToast(`Academic Year "${name}" activated successfully!`, "success");
                await this.loadMasterDataOverview();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadMdmDesignations() {
            try {
                this.designationsList = await window.API.getMdmDesignations();
            } catch (err) {
                console.error("Failed to load designations:", err);
            }
        },

        async loadMdmServiceCatalog() {
            try {
                this.serviceCatalogList = await window.API.getMdmServiceCatalog();
            } catch (err) {
                console.error("Failed to load service catalog:", err);
            }
        },

        async loadMdmHierarchyTree() {
            try {
                this.hierarchyTreeData = await window.API.getMdmHierarchyTree();
            } catch (err) {
                console.error("Failed to load hierarchy tree:", err);
            }
        },

        async runDuplicateDetection() {
            this.duplicateChecking = true;
            try {
                const res = await window.API.detectMdmDuplicates({
                    entity_type: this.duplicateEntityType,
                    similarity_threshold: parseFloat(this.duplicateThreshold) || 0.85
                });
                this.duplicateDetectionResults = res.suspected_duplicates || [];
                this.showToast(`Scanned ${res.total_records_scanned} records. Found ${res.suspected_duplicates.length} duplicate candidate(s).`, "info");
            } catch (err) {
                this.showToast(err.message, "error");
            } finally {
                this.duplicateChecking = false;
            }
        },

        async executeMdmSearch() {
            if (!this.mdmSearchQuery || this.mdmSearchQuery.trim().length < 2) {
                this.mdmSearchResults = [];
                return;
            }
            try {
                const res = await window.API.searchMdm(this.mdmSearchQuery.trim());
                this.mdmSearchResults = res.results || [];
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        // =====================================================================
        // PHASE 04: ADVANCED RBAC, PAM & DELEGATION METHODS
        // =====================================================================
        async loadRbacOverview() {
            this.rbacMatrixLoading = true;
            try {
                await Promise.all([
                    this.loadRbacMatrix(),
                    this.loadRbacDelegations(),
                    this.loadRbacTempGrants(),
                    this.loadRbacPamLogs(),
                    this.loadRbacAuditLogs(),
                    this.loadRbacSodRules()
                ]);
            } catch (err) {
                console.error("Failed to load RBAC data:", err);
                this.showToast(`RBAC Error: ${err.message}`, "error");
            } finally {
                this.rbacMatrixLoading = false;
            }
        },

        async loadRbacMatrix() {
            try {
                this.rbac32Matrix = await window.API.getRbacMatrix();
            } catch (err) {
                console.warn(`RBAC Matrix load: ${err.message}`);
            }
        },

        async loadRbacPermissionsCatalog() {
            try {
                this.rbacPermissionsCatalog = await window.API.getRbacPermissionsCatalog();
            } catch (err) {
                console.warn(`Catalog load: ${err.message}`);
            }
        },

        async loadRbacDelegations() {
            try {
                const res = await window.API.listRbacDelegations();
                this.rbacDelegationsList = res.delegations || [];
            } catch (err) {
                console.warn(`Delegations load: ${err.message}`);
            }
        },

        async handleCreateDelegation() {
            if (!this.newDelegationForm.delegatee_user_id || !this.newDelegationForm.start_date || !this.newDelegationForm.end_date || !this.newDelegationForm.reason) {
                this.showToast("Please fill in all required delegation fields.", "warning");
                return;
            }
            try {
                await window.API.createRbacDelegation({
                    delegatee_user_id: parseInt(this.newDelegationForm.delegatee_user_id),
                    role_id: this.newDelegationForm.role_id ? parseInt(this.newDelegationForm.role_id) : null,
                    scope_type: this.newDelegationForm.scope_type,
                    scope_id: this.newDelegationForm.scope_id,
                    start_date: this.newDelegationForm.start_date,
                    end_date: this.newDelegationForm.end_date,
                    reason: this.newDelegationForm.reason
                });
                this.showToast("Authority delegation created and active successfully!", "success");
                this.newDelegationModalOpen = false;
                await this.loadRbacDelegations();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleRevokeDelegation(delegationId) {
            if (!confirm("Revoke this delegation immediately? The delegatee will lose all delegated privileges.")) return;
            try {
                await window.API.revokeRbacDelegation(delegationId);
                this.showToast("Delegation revoked successfully.", "success");
                await this.loadRbacDelegations();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadRbacTempGrants() {
            try {
                const res = await window.API.listRbacTemporaryAccess();
                this.rbacTempGrantsList = res.grants || [];
            } catch (err) {
                console.warn(`Temp grants load: ${err.message}`);
            }
        },

        async handleRevokeTempGrant(grantId) {
            if (!confirm("Revoke this temporary grant immediately?")) return;
            try {
                await window.API.revokeRbacTemporaryAccess(grantId);
                this.showToast("Temporary access grant revoked.", "success");
                await this.loadRbacTempGrants();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadRbacPamLogs() {
            try {
                const res = await window.API.listPrivilegedAccessLogs();
                this.rbacPamLogsList = res.logs || [];
            } catch (err) {
                console.warn(`PAM logs load: ${err.message}`);
            }
        },

        async handleBreakGlassSubmit() {
            if (!this.breakGlassForm.justification || this.breakGlassForm.justification.length < 15) {
                this.showToast("Emergency justification must be at least 15 characters.", "warning");
                return;
            }
            if (!confirm("CONFIRMATION REQUIRED: Break-Glass access is logged in immutable security audit records. Proceed?")) return;
            try {
                const res = await window.API.requestBreakGlassAccess({
                    action: this.breakGlassForm.action,
                    resource_type: this.breakGlassForm.resource_type,
                    resource_id: this.breakGlassForm.resource_id,
                    justification: this.breakGlassForm.justification,
                    step_up_secret: this.breakGlassForm.step_up_secret
                });
                this.showToast(`EMERGENCY ACCESS LOGGED (Session ${res.session_id})`, "success");
                this.breakGlassModalOpen = false;
                await this.loadRbacPamLogs();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadRbacAuditLogs() {
            try {
                const res = await window.API.listAuthorizationAuditLogs({ limit: 50 });
                this.rbacAuditLogsList = res.logs || [];
            } catch (err) {
                console.warn(`Audit logs load: ${err.message}`);
            }
        },

        async loadRbacSodRules() {
            try {
                this.rbacSodRulesList = await window.API.getRbacSodRules();
            } catch (err) {
                console.warn(`SoD rules load: ${err.message}`);
            }
        },

        async executeRoleComparison() {
            if (!this.roleCompareSelection || this.roleCompareSelection.length < 2) {
                this.showToast("Select at least 2 roles to compare.", "warning");
                return;
            }
            try {
                this.roleCompareResult = await window.API.compareRbacRoles(this.roleCompareSelection);
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        // =====================================================================
        // PHASE 05: MULTI-INSTITUTION, MULTI-CAMPUS & MULTI-HOSTEL METHODS
        // =====================================================================
        async loadTenancyOverview() {
            this.tenancyLoading = true;
            try {
                await Promise.all([
                    this.loadTenancyInstitutions(),
                    this.loadTenancyCampuses(),
                    this.loadTenancyHostels(),
                    this.loadTenancyHierarchy(),
                    this.loadTenancyTransfers(),
                    this.loadTenancyDocuments(),
                    this.loadTenancyComparativeAnalytics(this.tenancyAnalyticsType)
                ]);
            } catch (err) {
                console.error("Failed to load tenancy data:", err);
                this.showToast(`Tenancy Error: ${err.message}`, "error");
            } finally {
                this.tenancyLoading = false;
            }
        },

        async loadTenancyInstitutions() {
            try {
                this.tenancyInstitutionsList = await window.API.listTenancyInstitutions();
            } catch (err) {
                console.warn(`Institutions load: ${err.message}`);
            }
        },

        async handleCreateInstitution() {
            if (!this.newInstitutionForm.name || !this.newInstitutionForm.code) {
                this.showToast("Institution name and unique code are required.", "warning");
                return;
            }
            try {
                await window.API.createTenancyInstitution(this.newInstitutionForm);
                this.showToast(`Institution ${this.newInstitutionForm.name} onboarded successfully.`, "success");
                this.newInstitutionModalOpen = false;
                await this.loadTenancyInstitutions();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleUpdateInstitutionStatus(id, newStatus) {
            try {
                await window.API.updateTenancyInstitutionStatus(id, { status: newStatus, reason: "Administrative lifecycle transition" });
                this.showToast(`Institution status updated to ${newStatus}.`, "success");
                await this.loadTenancyInstitutions();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleCheckInstitutionReadiness(id) {
            try {
                this.institutionReadinessData = await window.API.checkTenancyInstitutionReadiness(id);
                this.institutionReadinessModalOpen = true;
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadTenancyCampuses() {
            try {
                this.tenancyCampusesList = await window.API.listTenancyCampuses();
            } catch (err) {
                console.warn(`Campuses load: ${err.message}`);
            }
        },

        async handleCreateCampus() {
            if (!this.newCampusForm.name || !this.newCampusForm.code || !this.newCampusForm.institution_id) {
                this.showToast("Campus name, code, and parent institution are required.", "warning");
                return;
            }
            try {
                await window.API.createTenancyCampus(this.newCampusForm);
                this.showToast(`Campus ${this.newCampusForm.name} created.`, "success");
                this.newCampusModalOpen = false;
                await this.loadTenancyCampuses();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadTenancyHostels() {
            try {
                this.tenancyHostelsList = await window.API.listTenancyHostels();
            } catch (err) {
                console.warn(`Hostels load: ${err.message}`);
            }
        },

        async handleCreateHostel() {
            if (!this.newHostelForm.name || !this.newHostelForm.code || !this.newHostelForm.campus_id) {
                this.showToast("Hostel name, code, and campus are required.", "warning");
                return;
            }
            try {
                await window.API.createTenancyHostel(this.newHostelForm);
                this.showToast(`Hostel ${this.newHostelForm.name} created.`, "success");
                this.newHostelModalOpen = false;
                await this.loadTenancyHostels();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadTenancyHierarchy(instId = null) {
            try {
                this.tenancyHierarchyTree = await window.API.getTenancyHierarchy(instId);
            } catch (err) {
                console.warn(`Hierarchy load: ${err.message}`);
            }
        },

        async loadTenancyTransfers() {
            try {
                this.tenancyTransfersList = await window.API.listTenancyTransfers();
            } catch (err) {
                console.warn(`Transfers load: ${err.message}`);
            }
        },

        async handleCreateTransfer() {
            if (!this.newTransferForm.reason || (!this.newTransferForm.student_id && this.newTransferForm.transfer_type.startsWith('student'))) {
                this.showToast("Please provide valid student ID and transfer reason.", "warning");
                return;
            }
            try {
                await window.API.createTenancyTransfer({
                    ...this.newTransferForm,
                    student_id: parseInt(this.newTransferForm.student_id) || null,
                    to_institution_id: parseInt(this.newTransferForm.to_institution_id) || null,
                    to_campus_id: parseInt(this.newTransferForm.to_campus_id) || null,
                    to_hostel_id: parseInt(this.newTransferForm.to_hostel_id) || null,
                    to_bed_id: this.newTransferForm.to_bed_id ? parseInt(this.newTransferForm.to_bed_id) : null
                });
                this.showToast("Transfer request submitted for approval.", "success");
                this.newTransferModalOpen = false;
                await this.loadTenancyTransfers();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleReviewTransfer(transferId, reviewStatus, remarks = "") {
            try {
                await window.API.reviewTenancyTransfer(transferId, { status: reviewStatus, remarks });
                this.showToast(`Transfer #${transferId} marked as ${reviewStatus}.`, "success");
                await this.loadTenancyTransfers();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadTenancyDocuments() {
            try {
                this.tenancyDocumentsList = await window.API.listTenancyDocuments();
            } catch (err) {
                console.warn(`Documents load: ${err.message}`);
            }
        },

        async handleCreateDocument() {
            if (!this.newDocumentForm.title || !this.newDocumentForm.file_path) {
                this.showToast("Document title and file path are required.", "warning");
                return;
            }
            try {
                await window.API.createTenancyDocument({
                    ...this.newDocumentForm,
                    institution_id: parseInt(this.newDocumentForm.institution_id) || 1,
                    campus_id: this.newDocumentForm.campus_id ? parseInt(this.newDocumentForm.campus_id) : null,
                    hostel_id: this.newDocumentForm.hostel_id ? parseInt(this.newDocumentForm.hostel_id) : null
                });
                this.showToast("Compliance document registered.", "success");
                this.newDocumentModalOpen = false;
                await this.loadTenancyDocuments();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadTenancyComparativeAnalytics(entityType = "institution") {
            this.tenancyAnalyticsType = entityType;
            try {
                this.tenancyAnalyticsData = await window.API.getTenancyComparativeAnalytics(entityType);
            } catch (err) {
                console.warn(`Analytics load: ${err.message}`);
            }
        },
        // =====================================================================
        // M4.1 SECURITY & SURVEILLANCE METHODS
        // =====================================================================
        async loadGateEntries() {
            try {
                this.gateEntriesList = await window.API.getGateEntries({ limit: 100 });
            } catch (err) {
                console.error("Failed to load gate entries:", err);
            }
        },

        async handleCreateGateEntry() {
            try {
                const validatedPhone = this.validatePhone10(this.newGateEntry.contact_phone, "Contact phone", true);
                await window.API.createGateEntry({
                    entry_type: this.newGateEntry.entry_type,
                    driver_or_person_name: this.newGateEntry.driver_or_person_name,
                    contact_phone: validatedPhone,
                    vehicle_number: this.newGateEntry.vehicle_number || null,
                    company_or_agency: this.newGateEntry.company_or_agency || null,
                    purpose: this.newGateEntry.purpose,
                    destination_hostel_id: parseInt(this.newGateEntry.destination_hostel_id) || null,
                    gate_number: this.newGateEntry.gate_number || "Main Gate",
                    remarks: this.newGateEntry.remarks || ""
                });
                this.showToast("Gate entry recorded successfully.", "success");
                this.gateEntryModalOpen = false;
                this.newGateEntry = { entry_type: "Vehicle", driver_or_person_name: "", contact_phone: "", vehicle_number: "", company_or_agency: "", purpose: "", destination_hostel_id: 1, gate_number: "Main Gate", remarks: "" };
                await this.loadGateEntries();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        openGateExitModal(entry) {
            this.selectedGateEntry = entry;
            this.gateExitRemarks = "";
            this.gateExitModalOpen = true;
        },

        async handleExitGateEntry() {
            if (!this.selectedGateEntry) return;
            try {
                await window.API.exitGateEntry(this.selectedGateEntry.id, { remarks: this.gateExitRemarks });
                this.showToast("Gate exit verified and session closed.", "success");
                this.gateExitModalOpen = false;
                await this.loadGateEntries();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadSecurityIncidents() {
            try {
                this.securityIncidentsList = await window.API.getSecurityIncidents({ limit: 100 });
            } catch (err) {
                console.error("Failed to load security incidents:", err);
            }
        },

        async handleCreateSecurityIncident() {
            try {
                await window.API.createSecurityIncident({
                    incident_category: this.newSecurityIncident.incident_category,
                    title: this.newSecurityIncident.title,
                    description: this.newSecurityIncident.description,
                    location_hostel_id: parseInt(this.newSecurityIncident.location_hostel_id) || null,
                    specific_location: this.newSecurityIncident.specific_location,
                    incident_time: this.newSecurityIncident.incident_time,
                    severity: this.newSecurityIncident.severity
                });
                this.showToast("Security incident logged and broadcasted.", "success");
                this.securityIncidentModalOpen = false;
                this.newSecurityIncident = { incident_category: "Theft", title: "", description: "", location_hostel_id: 1, specific_location: "", incident_time: new Date().toISOString().slice(0, 16), severity: "Medium" };
                await this.loadSecurityIncidents();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        openSecurityIncidentDetail(inc) {
            this.selectedSecurityIncident = inc;
            this.incidentDetailModalOpen = true;
        },

        openSecurityActionModal(inc) {
            this.selectedSecurityIncident = inc;
            this.securityActionPayload = { action: "Investigate", findings: "", corrective_action: "" };
            this.securityActionModalOpen = true;
        },

        async handleActionSecurityIncident() {
            if (!this.selectedSecurityIncident) return;
            try {
                await window.API.actionSecurityIncident(this.selectedSecurityIncident.id, this.securityActionPayload);
                this.showToast("Incident status updated successfully.", "success");
                this.securityActionModalOpen = false;
                await this.loadSecurityIncidents();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadNightPatrols() {
            try {
                this.nightPatrolsList = await window.API.getNightPatrols({ limit: 100 });
            } catch (err) {
                console.error("Failed to load night patrols:", err);
            }
        },

        async handleCreateNightPatrol() {
            try {
                await window.API.createNightPatrol({
                    patrol_date: this.newNightPatrol.patrol_date,
                    shift: this.newNightPatrol.shift,
                    route_name: this.newNightPatrol.route_name,
                    checkpoint_name: this.newNightPatrol.checkpoint_name,
                    status: this.newNightPatrol.status,
                    observations: this.newNightPatrol.observations || ""
                });
                this.showToast("Night patrol checkpoint scan verified.", "success");
                this.nightPatrolModalOpen = false;
                await this.loadNightPatrols();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadBlacklist() {
            try {
                this.visitorBlacklistList = await window.API.getBlacklist();
            } catch (err) {
                console.error("Failed to load visitor blacklist:", err);
            }
        },

        async handleCreateBlacklist() {
            try {
                const validatedPhone = this.validatePhone10(this.newBlacklist.phone, "Mobile number", true);
                await window.API.createBlacklist({
                    visitor_name: this.newBlacklist.visitor_name,
                    phone: validatedPhone,
                    id_proof_number: this.newBlacklist.id_proof_number || null,
                    reason_for_ban: this.newBlacklist.reason_for_ban
                });
                this.showToast("Visitor added to ban list.", "success");
                this.blacklistModalOpen = false;
                this.newBlacklist = { visitor_name: "", phone: "", id_proof_number: "", reason_for_ban: "" };
                await this.loadBlacklist();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadEmergencySOS() {
            try {
                this.emergencySOSList = await window.API.getEmergencySOS();
            } catch (err) {
                console.error("Failed to load emergency SOS alarms:", err);
            }
        },

        async handleTriggerEmergencySOS() {
            try {
                await window.API.triggerEmergencySOS({
                    alarm_type: this.newEmergencySOS.alarm_type,
                    location_hostel_id: parseInt(this.newEmergencySOS.location_hostel_id) || null,
                    specific_location: this.newEmergencySOS.specific_location,
                    details: this.newEmergencySOS.details || ""
                });
                this.showToast("CRITICAL: Emergency SOS alarm broadcasted!", "warning");
                this.emergencySOSModalOpen = false;
                this.newEmergencySOS = { alarm_type: "Medical_Emergency", location_hostel_id: 1, specific_location: "", details: "" };
                await this.loadEmergencySOS();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        openEmergencySOSActionModal(alarm) {
            this.selectedSOSAlarm = alarm;
            this.emergencySOSActionPayload = { action: "Dispatch", response_notes: "" };
            this.emergencySOSActionModalOpen = true;
        },

        async handleActionEmergencySOS() {
            if (!this.selectedSOSAlarm) return;
            try {
                await window.API.actionEmergencySOS(this.selectedSOSAlarm.id, this.emergencySOSActionPayload);
                this.showToast("Emergency SOS response logged.", "success");
                this.emergencySOSActionModalOpen = false;
                await this.loadEmergencySOS();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadEmergencyBroadcasts() {
            try {
                this.emergencyBroadcastsList = await window.API.getEmergencyBroadcasts();
            } catch (err) {
                console.error("Failed to load emergency broadcasts:", err);
            }
        },

        async handleCreateEmergencyBroadcast() {
            if (this.actionBusy.emergencyBroadcast) return;
            const b = this.newEmergencyBroadcast;
            if (!b.title || b.title.trim().length < 3 || !b.message || b.message.trim().length < 5) {
                this.showToast("Please provide broadcast title and message.", "error");
                return;
            }
            if (b.target_scope === "Hostel_Specific" && !b.target_hostel_id) {
                this.showToast("Please select a target hostel for hostel-specific broadcast.", "error");
                return;
            }
            this.actionBusy.emergencyBroadcast = true;
            try {
                const res = await window.API.createEmergencyBroadcast({
                    title: b.title.trim(),
                    message: b.message.trim(),
                    severity: b.severity,
                    target_scope: b.target_scope,
                    target_hostel_id: b.target_scope === "Hostel_Specific" ? (parseInt(b.target_hostel_id) || null) : null,
                    broadcast_channels: b.broadcast_channels || "In-App,Web-Push"
                });
                const statusInfo = res.delivery_status ? ` (${res.delivery_status}: ${res.delivered_count || 0} In-App, ${res.queued_count || 0} External Queued)` : "";
                this.showToast(`Emergency broadcast ${res.broadcast_code || ""} published${statusInfo}.`, "success");
                this.emergencyBroadcastModalOpen = false;
                this.newEmergencyBroadcast = { title: "", message: "", severity: "Urgent", target_scope: "Campus_Wide", target_hostel_id: null, broadcast_channels: "In-App,Web-Push" };
                await this.loadEmergencyBroadcasts();
            } catch (err) {
                this.showToast(err.message, "error");
            } finally {
                this.actionBusy.emergencyBroadcast = false;
            }
        },

        // =====================================================================
        // M4.1 MEDICAL & HEALTHCARE METHODS
        // =====================================================================
        async loadClinicOPDVisits() {
            try {
                this.clinicOPDVisitsList = await window.API.getClinicOPDVisits({ limit: 100 });
            } catch (err) {
                console.error("Failed to load clinic OPD visits:", err);
            }
        },

        addClinicDispensationItem() {
            this.newClinicOPD.dispensations.push({
                medicine_name: "",
                dosage: "1 tablet BD",
                quantity_dispensed: 5,
                batch_number: "",
                expiry_date: ""
            });
        },

        removeClinicDispensationItem(index) {
            this.newClinicOPD.dispensations.splice(index, 1);
        },

        async handleCreateClinicOPDVisit() {
            try {
                await window.API.createClinicOPDVisit({
                    student_id: parseInt(this.newClinicOPD.student_id),
                    visit_date: this.newClinicOPD.visit_date,
                    vitals_bp: this.newClinicOPD.vitals_bp || "",
                    vitals_pulse: parseInt(this.newClinicOPD.vitals_pulse) || 0,
                    vitals_temp_f: parseFloat(this.newClinicOPD.vitals_temp_f) || 98.6,
                    vitals_spo2: parseInt(this.newClinicOPD.vitals_spo2) || 99,
                    symptoms: this.newClinicOPD.symptoms,
                    diagnosis: this.newClinicOPD.diagnosis,
                    prescription: this.newClinicOPD.prescription || "",
                    doctor_notes: this.newClinicOPD.doctor_notes || "",
                    requires_bed_rest: !!this.newClinicOPD.requires_bed_rest,
                    bed_rest_days: parseInt(this.newClinicOPD.bed_rest_days) || 0,
                    follow_up_date: this.newClinicOPD.follow_up_date || null,
                    dispensations: this.newClinicOPD.dispensations
                });
                this.showToast("Clinic OPD consultation recorded.", "success");
                this.clinicOPDModalOpen = false;
                this.newClinicOPD = { student_id: null, visit_date: new Date().toISOString().split("T")[0], vitals_bp: "120/80", vitals_pulse: 75, vitals_temp_f: 98.6, vitals_spo2: 99, symptoms: "", diagnosis: "", prescription: "", doctor_notes: "", requires_bed_rest: false, bed_rest_days: 0, follow_up_date: null, dispensations: [] };
                await this.loadClinicOPDVisits();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadSickLeaveCertificates() {
            try {
                this.sickLeaveCertificatesList = await window.API.getSickLeaveCertificates();
            } catch (err) {
                console.error("Failed to load sick leave certificates:", err);
            }
        },

        async handleCreateSickLeaveCertificate() {
            try {
                await window.API.createSickLeaveCertificate({
                    opd_visit_id: parseInt(this.newSickLeaveCert.opd_visit_id),
                    student_id: parseInt(this.newSickLeaveCert.student_id),
                    leave_request_id: parseInt(this.newSickLeaveCert.leave_request_id) || null,
                    recommended_start_date: this.newSickLeaveCert.recommended_start_date,
                    recommended_end_date: this.newSickLeaveCert.recommended_end_date,
                    diagnosis_summary: this.newSickLeaveCert.diagnosis_summary,
                    hospital_admit: !!this.newSickLeaveCert.hospital_admit
                });
                this.showToast("Medical sick leave certificate issued.", "success");
                this.sickLeaveCertModalOpen = false;
                this.newSickLeaveCert = { opd_visit_id: null, student_id: null, leave_request_id: null, recommended_start_date: new Date().toISOString().split("T")[0], recommended_end_date: "", diagnosis_summary: "", hospital_admit: false };
                await this.loadSickLeaveCertificates();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadStudentMedicalProfile(studentId) {
            try {
                this.studentMedicalProfile = await window.API.getStudentMedicalProfile(studentId);
            } catch (err) {
                this.studentMedicalProfile = null;
            }
        },

        async handleSaveStudentMedicalProfile() {
            try {
                const validatedPhone = this.validatePhone10(this.medicalProfileForm.emergency_contact_phone, "Emergency contact phone", true);
                await window.API.upsertStudentMedicalProfile({
                    student_id: parseInt(this.medicalProfileForm.student_id),
                    blood_group: this.medicalProfileForm.blood_group,
                    known_allergies: this.medicalProfileForm.known_allergies || "",
                    chronic_conditions: this.medicalProfileForm.chronic_conditions || "",
                    emergency_contact_name: this.medicalProfileForm.emergency_contact_name,
                    emergency_contact_phone: validatedPhone,
                    current_medications: this.medicalProfileForm.current_medications || "",
                    dietary_restrictions: this.medicalProfileForm.dietary_restrictions || "",
                    insurance_policy_no: this.medicalProfileForm.insurance_policy_no || ""
                });
                this.showToast("Student medical profile updated.", "success");
                this.medicalProfileModalOpen = false;
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        // =====================================================================
        // M4.2 FACILITY OPERATIONS & SPORTS METHODS
        // =====================================================================
        async loadPMSchedules() {
            try {
                this.pmSchedulesList = await window.API.getPMSchedules();
            } catch (err) {
                console.error("Failed to load PM schedules:", err);
            }
        },
        async handleCreatePMSchedule() {
            try {
                await window.API.createPMSchedule({
                    title: this.pmScheduleForm.title,
                    category: this.pmScheduleForm.category,
                    frequency: this.pmScheduleForm.frequency,
                    hostel_id: parseInt(this.pmScheduleForm.hostel_id) || 1,
                    next_due_date: this.pmScheduleForm.next_due_date,
                    assigned_specialist_id: this.pmScheduleForm.assigned_specialist_id ? parseInt(this.pmScheduleForm.assigned_specialist_id) : null
                });
                this.showToast("Preventive maintenance schedule created.", "success");
                this.pmScheduleModalOpen = false;
                await this.loadPMSchedules();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadRoomAssetAudits() {
            try {
                this.roomAssetAuditsList = await window.API.getRoomAssetAudits();
            } catch (err) {
                console.error("Failed to load room asset audits:", err);
            }
        },
        openCreateRoomAssetAudit() {
            this.actionBusy.assetAuditSave = false;
            this.roomAssetAuditMode = 'create';
            this.editingRoomAssetAuditId = null;
            this.roomAssetAuditForm = {
                room_id: 1,
                audit_date: new Date().toISOString().split("T")[0],
                fan_condition: 'Good',
                lights_condition: 'Good',
                switches_condition: 'Good',
                furniture_condition: 'Good',
                plumbing_condition: 'Good',
                overall_rating: 'Good',
                repair_job_created: false,
                notes: ''
            };
            this.roomAssetAuditModalOpen = true;
        },
        openEditRoomAssetAudit(raa) {
            this.actionBusy.assetAuditSave = false;
            this.roomAssetAuditMode = 'edit';
            this.editingRoomAssetAuditId = raa.id;
            this.roomAssetAuditForm = {
                room_id: raa.room_id,
                audit_date: raa.audit_date,
                fan_condition: raa.fan_condition,
                lights_condition: raa.lights_condition,
                switches_condition: raa.switches_condition,
                furniture_condition: raa.furniture_condition,
                plumbing_condition: raa.plumbing_condition,
                overall_rating: raa.overall_rating,
                repair_job_created: !!raa.repair_job_created,
                notes: raa.notes || ''
            };
            this.roomAssetAuditModalOpen = true;
        },
        async viewRoomAssetAudit(raa) {
            try {
                this.selectedRoomAssetAudit = await window.API.getRoomAssetAudit(raa.id);
                this.roomAssetAuditViewModalOpen = true;
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async handleRecordRoomAssetAudit() {
            return await this.handleCreateRoomAssetAudit();
        },
        async handleCreateRoomAssetAudit() {
            if (this.actionBusy.assetAuditSave) return;
            this.actionBusy.assetAuditSave = true;
            try {
                const payload = {
                    room_id: parseInt(this.roomAssetAuditForm.room_id) || 1,
                    audit_date: this.roomAssetAuditForm.audit_date,
                    fan_condition: this.roomAssetAuditForm.fan_condition,
                    lights_condition: this.roomAssetAuditForm.lights_condition,
                    switches_condition: this.roomAssetAuditForm.switches_condition,
                    furniture_condition: this.roomAssetAuditForm.furniture_condition,
                    plumbing_condition: this.roomAssetAuditForm.plumbing_condition,
                    overall_rating: this.roomAssetAuditForm.overall_rating,
                    repair_job_created: !!this.roomAssetAuditForm.repair_job_created,
                    notes: this.roomAssetAuditForm.notes || ""
                };
                if (this.roomAssetAuditMode === 'edit' && this.editingRoomAssetAuditId) {
                    await window.API.updateRoomAssetAudit(this.editingRoomAssetAuditId, payload);
                    this.showToast("Room asset audit updated.", "success");
                } else {
                    await window.API.recordRoomAssetAudit(payload);
                    this.showToast("Room asset audit recorded.", "success");
                }
                this.roomAssetAuditModalOpen = false;
                this.roomAssetAuditMode = 'create';
                this.editingRoomAssetAuditId = null;
                await this.loadRoomAssetAudits();
            } catch (err) {
                this.showToast(err.message, "error");
            } finally {
                this.actionBusy.assetAuditSave = false;
            }
        },
        handleDeleteRoomAssetAudit(raa) {
            this.openConfirmModal(
                "Archive Asset Audit",
                `Archive asset audit ${raa.audit_code} for Room ${raa.room_number || raa.room_id}? Audit history will be preserved cleanly.`,
                async () => {
                    try {
                        await window.API.deleteRoomAssetAudit(raa.id);
                        this.showToast(`Asset audit ${raa.audit_code} archived.`, "success");
                        await this.loadRoomAssetAudits();
                    } catch (err) {
                        this.showToast(err.message, "error");
                    }
                },
                "Archive Audit",
                "danger"
            );
        },
        async loadSpareParts() {
            try {
                this.sparePartsList = await window.API.getSpareParts();
            } catch (err) {
                console.error("Failed to load spare parts:", err);
            }
        },
        async handleAddSparePart() {
            return await this.handleCreateSparePart();
        },
        async handleCreateSparePart() {
            try {
                await window.API.addSparePart({
                    part_name: this.sparePartForm.part_name,
                    trade_category: this.sparePartForm.trade_category,
                    stock_quantity: parseInt(this.sparePartForm.stock_quantity) || 0,
                    unit_cost_paise: parseInt(this.sparePartForm.unit_cost_paise) || 0,
                    reorder_level: parseInt(this.sparePartForm.reorder_level) || 5,
                    unit_of_measure: this.sparePartForm.unit_of_measure
                });
                this.showToast("Spare part inventory cataloged.", "success");
                this.sparePartModalOpen = false;
                await this.loadSpareParts();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        openPartConsumptionModal(sp) {
            this.partConsumptionForm = {
                task_id: 1,
                part_id: sp ? sp.id : null,
                quantity: 1
            };
            this.partConsumptionModalOpen = true;
        },
        async handleConsumeSparePart() {
            return await this.handleConsumePart();
        },
        async handleConsumePart() {
            try {
                await window.API.consumeSparePart({
                    task_id: parseInt(this.partConsumptionForm.task_id) || 1,
                    part_id: parseInt(this.partConsumptionForm.part_id),
                    quantity: parseInt(this.partConsumptionForm.quantity) || 1
                });
                this.showToast("Spare part consumed and stock updated.", "success");
                this.partConsumptionModalOpen = false;
                await this.loadSpareParts();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadHousekeepingLogs() {
            try {
                this.housekeepingLogsList = await window.API.getHousekeepingLogs();
            } catch (err) {
                console.error("Failed to load housekeeping logs:", err);
            }
        },
        openHousekeepingInspectModal(hk) {
            this.selectedHousekeepingLog = hk;
            this.housekeepingInspectForm = {
                cleanliness_rating: hk?.cleanliness_rating || 5,
                status: 'Inspected',
                inspection_notes: hk?.inspection_notes || 'Thoroughly sanitized'
            };
            this.housekeepingInspectModalOpen = true;
        },
        async handleCreateHousekeepingLog() {
            try {
                await window.API.createHousekeepingLog({
                    hostel_id: parseInt(this.housekeepingLogForm.hostel_id) || 1,
                    area_type: this.housekeepingLogForm.area_type,
                    room_id: this.housekeepingLogForm.room_id ? parseInt(this.housekeepingLogForm.room_id) : null,
                    area_name: this.housekeepingLogForm.area_name,
                    assigned_cleaner_id: this.housekeepingLogForm.assigned_cleaner_id ? parseInt(this.housekeepingLogForm.assigned_cleaner_id) : null,
                    cleaning_date: this.housekeepingLogForm.cleaning_date,
                    cleaning_shift: this.housekeepingLogForm.cleaning_shift
                });
                this.showToast("Housekeeping cleaning log created.", "success");
                this.housekeepingLogModalOpen = false;
                await this.loadHousekeepingLogs();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async handleInspectHousekeepingLog() {
            try {
                await window.API.inspectHousekeepingLog(this.selectedHousekeepingLog.id, {
                    cleanliness_rating: parseInt(this.housekeepingInspectForm.cleanliness_rating) || 5,
                    status: this.housekeepingInspectForm.status,
                    inspection_notes: this.housekeepingInspectForm.inspection_notes
                });
                this.showToast("Housekeeping log inspected and scored.", "success");
                this.housekeepingInspectModalOpen = false;
                await this.loadHousekeepingLogs();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadRoomTurnarounds() {
            try {
                this.roomTurnaroundsList = await window.API.getRoomTurnarounds();
            } catch (err) {
                console.error("Failed to load room turnarounds:", err);
            }
        },
        async handleUpdateRoomTurnaround() {
            return await this.handleCreateRoomTurnaround();
        },
        async handleCreateRoomTurnaround() {
            try {
                await window.API.updateRoomTurnaround({
                    room_id: parseInt(this.roomTurnaroundForm.room_id),
                    turnaround_stage: this.roomTurnaroundForm.turnaround_stage,
                    is_sanitized: !!this.roomTurnaroundForm.is_sanitized,
                    readiness_date: this.roomTurnaroundForm.readiness_date
                });
                this.showToast("Room turnaround status updated.", "success");
                this.roomTurnaroundModalOpen = false;
                await this.loadRoomTurnarounds();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadLaundryBatches() {
            try {
                this.laundryBatchesList = await window.API.getLaundryBatches();
            } catch (err) {
                console.error("Failed to load laundry batches:", err);
            }
        },
        async handleCreateLaundryBatch() {
            try {
                await window.API.createLaundryBatch({
                    student_id: this.laundryBatchForm.student_id ? parseInt(this.laundryBatchForm.student_id) : null,
                    hostel_id: parseInt(this.laundryBatchForm.hostel_id) || 1,
                    piece_count: parseInt(this.laundryBatchForm.piece_count) || 1,
                    weight_kg: parseFloat(this.laundryBatchForm.weight_kg) || 1.0,
                    special_care_items: this.laundryBatchForm.special_care_items || ""
                });
                this.showToast("Laundry batch logged.", "success");
                this.laundryBatchModalOpen = false;
                await this.loadLaundryBatches();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async handleUpdateLaundryStatus(batchId, newStatus) {
            try {
                await window.API.updateLaundryBatchStatus(batchId, { status: newStatus });
                this.showToast(`Laundry batch status updated to ${newStatus.replace(/_/g, ' ')}.`, "success");
                await this.loadLaundryBatches();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadLinenInventory() {
            try {
                this.linenInventoryList = await window.API.getLinenInventory();
            } catch (err) {
                console.error("Failed to load linen inventory:", err);
            }
        },
        async handleUpsertLinenInventory() {
            return await this.handleCreateLinenInventory();
        },
        async handleCreateLinenInventory() {
            try {
                await window.API.upsertLinenInventory({
                    hostel_id: parseInt(this.linenInventoryForm.hostel_id) || 1,
                    linen_type: this.linenInventoryForm.linen_type,
                    total_stock: parseInt(this.linenInventoryForm.total_stock) || 0,
                    issued_to_students: parseInt(this.linenInventoryForm.issued_to_students) || 0,
                    in_laundry: parseInt(this.linenInventoryForm.in_laundry) || 0,
                    condemned_damaged: parseInt(this.linenInventoryForm.condemned_damaged) || 0
                });
                this.showToast("Linen stock entry recorded.", "success");
                this.linenInventoryModalOpen = false;
                await this.loadLinenInventory();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadCampusVehicles() {
            try {
                this.campusVehiclesList = await window.API.getCampusVehicles();
            } catch (err) {
                console.error("Failed to load campus vehicles:", err);
            }
        },
        async handleCreateCampusVehicle() {
            try {
                await window.API.createCampusVehicle({
                    vehicle_number: this.campusVehicleForm.vehicle_number,
                    vehicle_model: this.campusVehicleForm.vehicle_model,
                    vehicle_type: this.campusVehicleForm.vehicle_type,
                    seating_capacity: parseInt(this.campusVehicleForm.seating_capacity) || 10,
                    fuel_type: this.campusVehicleForm.fuel_type,
                    assigned_driver_id: this.campusVehicleForm.assigned_driver_id ? parseInt(this.campusVehicleForm.assigned_driver_id) : null,
                    fitness_expiry_date: this.campusVehicleForm.fitness_expiry_date,
                    insurance_expiry_date: this.campusVehicleForm.insurance_expiry_date
                });
                this.showToast("Campus vehicle added to fleet.", "success");
                this.campusVehicleModalOpen = false;
                await this.loadCampusVehicles();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadTransportRoutes() {
            try {
                this.transportRoutesList = await window.API.getTransportRoutes();
            } catch (err) {
                console.error("Failed to load transport routes:", err);
            }
        },
        async handleCreateTransportRoute() {
            try {
                await window.API.createTransportRoute({
                    route_name: this.transportRouteForm.route_name,
                    origin: this.transportRouteForm.origin,
                    destination: this.transportRouteForm.destination,
                    scheduled_departure: this.transportRouteForm.scheduled_departure,
                    frequency: this.transportRouteForm.frequency,
                    assigned_vehicle_id: this.transportRouteForm.assigned_vehicle_id ? parseInt(this.transportRouteForm.assigned_vehicle_id) : null
                });
                this.showToast("Transport shuttle route configured.", "success");
                this.transportRouteModalOpen = false;
                await this.loadTransportRoutes();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadTransportRequisitions() {
            try {
                this.transportRequisitionsList = await window.API.getTransportRequisitions();
            } catch (err) {
                console.error("Failed to load transport requisitions:", err);
            }
        },
        async handleSubmitTransportRequisition() {
            return await this.handleCreateTransportRequisition();
        },
        async handleCreateTransportRequisition() {
            try {
                await window.API.submitTransportRequisition({
                    purpose_or_event: this.transportRequisitionForm.purpose_or_event,
                    destination: this.transportRequisitionForm.destination,
                    travel_date: this.transportRequisitionForm.travel_date,
                    departure_time: this.transportRequisitionForm.departure_time,
                    estimated_return_time: this.transportRequisitionForm.estimated_return_time,
                    passenger_count: parseInt(this.transportRequisitionForm.passenger_count) || 1,
                    assigned_vehicle_id: this.transportRequisitionForm.assigned_vehicle_id ? parseInt(this.transportRequisitionForm.assigned_vehicle_id) : null
                });
                this.showToast("Transport requisition submitted.", "success");
                this.transportRequisitionModalOpen = false;
                await this.loadTransportRequisitions();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        openTransportActionModal(tr) {
            this.selectedTransportRequisition = tr;
            this.transportRequisitionActionForm = {
                status: 'Approved',
                assigned_vehicle_id: tr?.assigned_vehicle_id || null,
                approval_remarks: 'Approved for institutional travel'
            };
            this.transportRequisitionActionModalOpen = true;
        },
        async handleActionTransportRequisition() {
            try {
                await window.API.actionTransportRequisition(this.selectedTransportRequisition.id, {
                    status: this.transportRequisitionActionForm.status,
                    assigned_vehicle_id: this.transportRequisitionActionForm.assigned_vehicle_id ? parseInt(this.transportRequisitionActionForm.assigned_vehicle_id) : null,
                    approval_remarks: this.transportRequisitionActionForm.approval_remarks
                });
                this.showToast("Transport requisition action saved.", "success");
                this.transportRequisitionActionModalOpen = false;
                await this.loadTransportRequisitions();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadSportsEquipment() {
            try {
                this.sportsEquipmentList = await window.API.getSportsEquipment();
            } catch (err) {
                console.error("Failed to load sports equipment:", err);
            }
        },
        async handleCreateSportsEquipment() {
            try {
                await window.API.createSportsEquipment({
                    name: this.sportsEquipmentForm.name,
                    sport_category: this.sportsEquipmentForm.sport_category,
                    total_quantity: parseInt(this.sportsEquipmentForm.total_quantity) || 1,
                    available_quantity: parseInt(this.sportsEquipmentForm.available_quantity) || 1,
                    condition_status: this.sportsEquipmentForm.condition_status
                });
                this.showToast("Sports equipment cataloged.", "success");
                this.sportsEquipmentModalOpen = false;
                await this.loadSportsEquipment();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadSportsIssuances() {
            try {
                this.sportsIssuancesList = await window.API.getSportsIssuances();
            } catch (err) {
                console.error("Failed to load sports issuances:", err);
            }
        },
        async handleIssueSportsEquipment() {
            try {
                await window.API.issueSportsEquipment({
                    equipment_id: parseInt(this.sportsIssuanceForm.equipment_id),
                    student_id: parseInt(this.sportsIssuanceForm.student_id),
                    quantity: parseInt(this.sportsIssuanceForm.quantity) || 1,
                    expected_return_at: this.sportsIssuanceForm.expected_return_at
                });
                this.showToast("Sports equipment checked out to student.", "success");
                this.sportsIssuanceModalOpen = false;
                await this.loadSportsIssuances();
                await this.loadSportsEquipment();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        openSportsReturnModal(si) {
            this.selectedSportsIssuance = si;
            this.sportsReturnForm = { return_condition: 'Good', penalty_fine_paise: 0 };
            this.sportsReturnModalOpen = true;
        },
        async handleReturnSportsEquipment() {
            try {
                await window.API.returnSportsEquipment(this.selectedSportsIssuance.id, {
                    return_condition: this.sportsReturnForm.return_condition,
                    penalty_fine_paise: parseInt(this.sportsReturnForm.penalty_fine_paise) || 0
                });
                this.showToast("Sports equipment returned to inventory.", "success");
                this.sportsReturnModalOpen = false;
                await this.loadSportsIssuances();
                await this.loadSportsEquipment();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
        async loadSportsBookings() {
            try {
                this.sportsBookingsList = await window.API.getSportsBookings();
            } catch (err) {
                console.error("Failed to load sports bookings:", err);
            }
        },
        async handleBookSportsFacility() {
            try {
                await window.API.bookSportsFacility({
                    facility_name: this.sportsBookingForm.facility_name,
                    student_id: parseInt(this.sportsBookingForm.student_id),
                    booking_date: this.sportsBookingForm.booking_date,
                    start_slot: this.sportsBookingForm.start_slot,
                    end_slot: this.sportsBookingForm.end_slot,
                    player_count: parseInt(this.sportsBookingForm.player_count) || 1
                });
                this.showToast("Sports facility booked.", "success");
                this.sportsBookingModalOpen = false;
                await this.loadSportsBookings();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        // =====================================================================
        // M5.1 UNIFIED WORKFLOW, GRIEVANCE & NO-DUES CLEARANCE METHODS
        // =====================================================================
        async loadGrievances() {
            try {
                this.grievancesList = await window.API.getGrievances();
            } catch (err) {
                console.error("Failed to load grievances:", err);
            }
        },

        async handleCreateGrievance() {
            try {
                const res = await window.API.createGrievance({
                    complainant_type: this.grievanceForm.complainant_type,
                    student_id: this.grievanceForm.student_id ? parseInt(this.grievanceForm.student_id) : null,
                    category: this.grievanceForm.category,
                    subject: this.grievanceForm.subject,
                    description: this.grievanceForm.description,
                    priority: this.grievanceForm.priority,
                    is_anonymous: !!this.grievanceForm.is_anonymous
                });
                this.showToast(`Grievance ${res.grievance_code} registered.`, "success");
                this.grievanceModalOpen = false;
                this.grievanceForm = {
                    complainant_type: 'Student',
                    student_id: null,
                    category: 'Ragging_Harassment',
                    subject: '',
                    description: '',
                    priority: 'Medium',
                    is_anonymous: false
                };
                await this.loadGrievances();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleScheduleHearing() {
            try {
                await window.API.scheduleGrievanceHearing({
                    grievance_id: parseInt(this.hearingForm.grievance_id),
                    hearing_date: this.hearingForm.hearing_date,
                    hearing_time: this.hearingForm.hearing_time,
                    venue_or_meeting_link: this.hearingForm.venue_or_meeting_link,
                    committee_members_summary: this.hearingForm.committee_members_summary,
                    hearing_notes: this.hearingForm.hearing_notes || "",
                    complainant_present: !!this.hearingForm.complainant_present,
                    accused_present: !!this.hearingForm.accused_present
                });
                this.showToast("Formal hearing scheduled.", "success");
                this.hearingModalOpen = false;
                await this.loadGrievances();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async openWitnessModal(grievance) {
            this.actionBusy.witnessSubmit = false;
            this.witnessForm = {
                grievance_id: grievance ? grievance.id : null,
                witness_name: '',
                witness_role: 'Peer Resident',
                statement_text: ''
            };
            this.witnessModalOpen = true;
            if (grievance && grievance.id) {
                try {
                    this.grievanceWitnessesList = await window.API.listWitnessStatements(grievance.id);
                } catch (_) {
                    this.grievanceWitnessesList = [];
                }
            }
        },

        async handleRecordWitnessStatement() {
            if (this.actionBusy.witnessSubmit) return;
            const w = this.witnessForm;
            const stmt = String(w.statement_text || w.statement_transcript || '').trim();
            if (!w.grievance_id) {
                this.showToast("Missing target grievance case ID.", "error");
                return;
            }
            if (!w.witness_name || w.witness_name.trim().length < 2 || !w.witness_role || w.witness_role.trim().length < 2 || stmt.length < 10) {
                this.showToast("Please enter witness name, role, and testimony (minimum 10 characters).", "error");
                return;
            }
            this.actionBusy.witnessSubmit = true;
            try {
                await window.API.recordGrievanceWitnessStatement({
                    grievance_id: parseInt(w.grievance_id),
                    witness_name: w.witness_name.trim(),
                    witness_role: w.witness_role.trim(),
                    statement_text: stmt
                });
                this.showToast("Confidential witness deposition recorded.", "success");
                this.grievanceWitnessesList = await window.API.listWitnessStatements(parseInt(w.grievance_id)).catch(() => []);
                this.witnessModalOpen = false;
                this.witnessForm = { grievance_id: null, witness_name: '', witness_role: 'Peer Resident', statement_text: '' };
                await this.loadGrievances();
            } catch (err) {
                this.showToast(err.message, "error");
            } finally {
                this.actionBusy.witnessSubmit = false;
            }
        },

        async openATRModal(grievance, mode = 'add') {
            this.actionBusy.atrSubmit = false;
            this.selectedGrievanceForATR = grievance;
            this.atrModalMode = mode;
            this.atrForm = {
                id: null,
                grievance_id: grievance.id,
                investigation_findings: '',
                disciplinary_verdict: 'Warning',
                fine_amount_paise: 0,
                action_summary: '',
                evidence_summary: '',
                investigation_completed: mode === 'conclude',
                conclude_immediately: mode === 'conclude',
                closure_remarks: ''
            };
            this.atrModalOpen = true;
            try {
                const [atrs, witnesses] = await Promise.all([
                    window.API.listGrievanceATRs(grievance.id).catch(() => []),
                    window.API.listWitnessStatements(grievance.id).catch(() => [])
                ]);
                this.grievanceATRsList = atrs || [];
                this.grievanceWitnessesList = witnesses || [];
                const latestOpenAtr = (atrs || []).find(a => a.status !== 'Concluded') || (atrs || [])[0];
                if (latestOpenAtr) {
                    this.atrForm.id = latestOpenAtr.id;
                    this.atrForm.investigation_findings = latestOpenAtr.investigation_findings || '';
                    this.atrForm.disciplinary_verdict = latestOpenAtr.disciplinary_verdict || 'Warning';
                    this.atrForm.fine_amount_paise = latestOpenAtr.fine_amount_paise || 0;
                    this.atrForm.action_summary = latestOpenAtr.action_summary || '';
                    this.atrForm.evidence_summary = latestOpenAtr.evidence_summary || '';
                    this.atrForm.investigation_completed = !!latestOpenAtr.investigation_completed || mode === 'conclude';
                }
            } catch (_) {}
        },

        async handleSubmitATR(concludeFlag = null) {
            if (this.actionBusy.atrSubmit) return;
            const shouldConclude = concludeFlag !== null ? !!concludeFlag : (this.atrModalMode === 'conclude' || !!this.atrForm.conclude_immediately);
            const f = this.atrForm;
            if (!f.grievance_id) {
                this.showToast("Missing grievance case selection.", "error");
                return;
            }
            if (!f.investigation_findings || f.investigation_findings.trim().length < 10) {
                this.showToast("Investigation findings must be at least 10 characters.", "error");
                return;
            }
            if (!f.action_summary || f.action_summary.trim().length < 5) {
                this.showToast("Action summary must be at least 5 characters.", "error");
                return;
            }
            if (shouldConclude) {
                const hasEvidence = (f.evidence_summary && f.evidence_summary.trim().length >= 3) || (this.grievanceWitnessesList && this.grievanceWitnessesList.length > 0);
                if (!hasEvidence) {
                    this.showToast("Provide an evidence summary or record witness testimony before concluding ATR.", "error");
                    return;
                }
                if (!f.investigation_completed) {
                    this.showToast("Confirm investigation completion before concluding ATR.", "error");
                    return;
                }
            }
            this.actionBusy.atrSubmit = true;
            try {
                let res;
                if (f.id && shouldConclude) {
                    await window.API.updateGrievanceATR(f.id, {
                        investigation_findings: f.investigation_findings.trim(),
                        disciplinary_verdict: f.disciplinary_verdict,
                        fine_amount_paise: parseInt(f.fine_amount_paise) || 0,
                        action_summary: f.action_summary.trim(),
                        evidence_summary: (f.evidence_summary || '').trim(),
                        investigation_completed: true
                    }).catch(() => null);
                    res = await window.API.concludeGrievanceATR(parseInt(f.grievance_id), {
                        atr_id: f.id,
                        evidence_verified: true,
                        investigation_completed: true,
                        closure_remarks: (f.closure_remarks || '').trim()
                    });
                    this.showToast(`ATR ${res.report_code} concluded. Case resolved cleanly.`, "success");
                } else if (f.id && !shouldConclude) {
                    res = await window.API.updateGrievanceATR(f.id, {
                        investigation_findings: f.investigation_findings.trim(),
                        disciplinary_verdict: f.disciplinary_verdict,
                        fine_amount_paise: parseInt(f.fine_amount_paise) || 0,
                        action_summary: f.action_summary.trim(),
                        evidence_summary: (f.evidence_summary || '').trim(),
                        investigation_completed: !!f.investigation_completed
                    });
                    this.showToast(`ATR ${res.report_code} updated.`, "success");
                } else {
                    res = await window.API.submitGrievanceATR({
                        grievance_id: parseInt(f.grievance_id),
                        investigation_findings: f.investigation_findings.trim(),
                        disciplinary_verdict: f.disciplinary_verdict,
                        fine_amount_paise: parseInt(f.fine_amount_paise) || 0,
                        action_summary: f.action_summary.trim(),
                        evidence_summary: (f.evidence_summary || '').trim(),
                        investigation_completed: !!f.investigation_completed || shouldConclude,
                        conclude_immediately: shouldConclude
                    });
                    this.showToast(shouldConclude ? `ATR ${res.report_code} concluded. Case resolved.` : `ATR ${res.report_code} saved for review.`, "success");
                }
                this.atrModalOpen = false;
                await this.loadGrievances();
            } catch (err) {
                this.showToast(err.message, "error");
            } finally {
                this.actionBusy.atrSubmit = false;
            }
        },

        async handleAppealGrievance() {
            try {
                await window.API.appealGrievanceVerdict({
                    grievance_id: parseInt(this.appealForm.grievance_id),
                    appeal_reason: this.appealForm.appeal_reason,
                    escalated_to_tier: this.appealForm.escalated_to_tier
                });
                this.showToast("Appeal escalated to higher authority.", "success");
                this.appealModalOpen = false;
                await this.loadGrievances();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleReviewAppeal() {
            try {
                await window.API.reviewGrievanceAppeal(this.appealReviewForm.appeal_id, {
                    status: this.appealReviewForm.status,
                    review_verdict: this.appealReviewForm.review_verdict
                });
                this.showToast("Appeal adjudicated.", "success");
                this.appealReviewModalOpen = false;
                await this.loadGrievances();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadNoDuesRequests() {
            try {
                this.noDuesList = await window.API.getNoDuesRequests();
            } catch (err) {
                console.error("Failed to load No-Dues requests:", err);
            }
        },

        async handleCreateNoDuesRequest() {
            try {
                const res = await window.API.createNoDuesRequest({
                    student_id: parseInt(this.noDuesForm.student_id),
                    academic_year: this.noDuesForm.academic_year,
                    reason: this.noDuesForm.reason
                });
                this.showToast(`No-Dues request ${res.request_code} initialized.`, "success");
                this.noDuesModalOpen = false;
                await this.loadNoDuesRequests();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async handleSignOffClearance() {
            try {
                await window.API.signOffNoDuesClearance(
                    this.selectedNoDuesRequest.id,
                    this.selectedDepartmentForSignOff,
                    {
                        status: this.noDuesSignOffForm.status,
                        dues_amount_paise: parseInt(this.noDuesSignOffForm.dues_amount_paise) || 0,
                        clearance_remarks: this.noDuesSignOffForm.clearance_remarks
                    }
                );
                this.showToast(`Clearance for ${this.selectedDepartmentForSignOff} updated.`, "success");
                this.noDuesSignOffModalOpen = false;
                await this.loadNoDuesRequests();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },

        async loadSLAEscalations() {
            try {
                this.slaEscalationsList = await window.API.getSLAEscalations();
            } catch (err) {
                console.error("Failed to load SLA escalations:", err);
            }
        },

        async handleTriggerSLAEscalation() {
            try {
                await window.API.triggerSLAEscalation({
                    entity_type: this.slaEscalationForm.entity_type,
                    entity_id: parseInt(this.slaEscalationForm.entity_id),
                    escalated_to_tier: this.slaEscalationForm.escalated_to_tier,
                    trigger_reason: this.slaEscalationForm.trigger_reason
                });
                this.showToast("SLA escalation logged and tier escalated.", "success");
                this.slaEscalationModalOpen = false;
                await this.loadSLAEscalations();
            } catch (err) {
                this.showToast(err.message, "error");
            }
        },
    }));
});

