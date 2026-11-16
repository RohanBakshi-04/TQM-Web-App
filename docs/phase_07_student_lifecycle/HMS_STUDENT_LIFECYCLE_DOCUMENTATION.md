# HMS Enterprise Edition v2.4.0 — Student Lifecycle, Academic Progression & Withdrawal Management (Module M2.2)

## 1. Executive Summary & Module Purpose
The **Student Lifecycle, Academic Progression & Withdrawal Management Module (M2.2)** establishes an end-to-end, enterprise-grade governance engine for tracking students from enrollment to alumni standing. In compliance with Prompt 07 of the 60-phase development roadmap, this module integrates seamlessly with the existing Admission & Enrollment Engine (M2.1), Master Data Management (Phase 03), Advanced RBAC & PAM (Phase 04), and Multi-Tenant Architecture (Phase 05).

## 2. Core Architecture & Capabilities
1. **Holistic Student 360° Profile**:
   - Centralizes 7 standardized operational facets: Personal, Admission, Academic, Hostel & Residency, Guardian, Financial Ledger, and Services/Compliance.
   - Strictly enforces field-level authorization and IDOR isolation (financial masking for unauthorized roles).
2. **Deterministic Lifecycle State Machine**:
   - Manages 15 discrete student lifecycle states: `Applicant`, `Admitted`, `Enrolled`, `Active`, `On Leave`, `Academic Hold`, `Suspended`, `Transferred`, `Programme Changed`, `Graduated`, `Withdrawn`, `Expelled`, `Deceased`, `Alumni`, and `Pending`.
   - Rejects illegal state skips via transition validation matrix.
   - Logs every status mutation in `student_status_history` and `student_lifecycle_events`.
3. **Academic Progression & Bulk Promotion Engine**:
   - Supports individual student semester promotion with GPA and credit tracking.
   - Executes atomic bulk progression with eligibility criteria verification, diagnostic hold warnings, and batch roll tracking in `promotion_batches`.
4. **Multi-Tier Student Transfers**:
   - Handles multi-level transfers across Campus, Department, Programme, Hostel, and Institution tiers with multi-step review workflows in `student_transfers`.
5. **Programme & Branch Change Management**:
   - Facilitates competitive internal branch/programme mutations governed by merit quotas in `student_programme_changes`.
6. **Academic Interruption & Rejoining Lifecycle**:
   - Manages approved temporary leaves (Medical, Personal, Administrative) and formal rejoining re-admission workflows in `student_academic_interruptions`.
7. **Graduation, Exit & Departmental Clearances**:
   - Orchestrates multi-department clearance checklists (Hostel, Finance, Inventory, Library, Security) prior to final exit.
   - Automatically releases active bed inventory back to `Available` upon exit approval.
   - **Zero Destructive Mutation**: Absolute record preservation (student rows are marked `Graduated`, `Withdrawn`, or `Expelled`—never deleted).

## 3. Technology Stack & Database Integration
- **Backend Framework**: Asynchronous FastAPI 0.115+ on Python 3.14.
- **Relational Storage**: SQLite with Write-Ahead Logging (WAL) mode, foreign key enforcement, and explicit indexing.
- **Database Schema**: 8 new relational tables (expanding database to 173 tables).
- **Authentication & Security**: JWT Bearer token RBAC with IDOR isolation guards.
- **Frontend SPA**: Lightweight reactive Alpine.js components embedded in `frontend/index.html`.
