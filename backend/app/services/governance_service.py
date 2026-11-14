"""Institutional Governance & Administrative Management Service Layer.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Objective: Q05 - Zero-Defect Institutional Governance & Administrative Efficiency
Milestone: M1.2 - Institutional Governance & Administrative Management
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import sqlite3

from backend.app.services.data_scope_service import DataScopeService
from backend.app.services.sod_service import SeparationOfDutiesService
from backend.app.utils.logger import logger


class GovernanceService:
    """Enterprise service layer orchestrating institutional hierarchy, leadership,

    staff assignments, governance policies, configurations, calendar, and inspections."""

    # =========================================================================
    # 1. INSTITUTIONAL HIERARCHY & SUMMARY
    # =========================================================================

    @staticmethod
    def get_governance_summary(conn: sqlite3.Connection, user_ctx: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Compute aggregated institutional governance telemetry metrics."""
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM institutions WHERE is_active = 1;")
        total_institutions = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM campuses WHERE is_active = 1;")
        total_campuses = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM hostels WHERE is_active = 1;")
        total_hostels = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM departments WHERE is_active = 1;")
        total_departments = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM governance_policies WHERE status IN ('Active', 'Published');")
        active_policies = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM governance_policies WHERE status IN ('Submitted', 'Under_Review');")
        pending_policy_approvals = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM institutional_leadership_assignments WHERE appointment_status = 'Active';")
        active_leadership = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM institutional_staff_assignments WHERE status = 'Active';")
        active_staff = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM institutional_calendar_events WHERE status = 'Scheduled';")
        upcoming_events = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM governance_inspections WHERE status NOT IN ('Verified_Closed', 'Cancelled');")
        active_inspections = cur.fetchone()[0]

        cur.execute("SELECT COUNT(*) FROM inspection_corrective_actions WHERE status IN ('Pending', 'In_Progress');")
        pending_corrective_actions = cur.fetchone()[0]

        return {
            "institutions_count": total_institutions,
            "campuses_count": total_campuses,
            "hostels_count": total_hostels,
            "departments_count": total_departments,
            "active_policies": active_policies,
            "pending_policy_approvals": pending_policy_approvals,
            "active_leadership_assignments": active_leadership,
            "active_staff_assignments": active_staff,
            "upcoming_calendar_events": upcoming_events,
            "active_inspections": active_inspections,
            "pending_corrective_actions": pending_corrective_actions
        }

    @staticmethod
    def get_institutional_hierarchy(conn: sqlite3.Connection, institution_id: int = 1) -> Dict[str, Any]:
        """Build the full institutional hierarchy tree with campuses, hostels, and leadership."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM institutions WHERE id = ?;", (institution_id,))
        inst_row = cur.fetchone()
        if not inst_row:
            raise ValueError(f"Institution with id {institution_id} not found.")

        inst_dict = dict(inst_row)

        # Retrieve active institution-level leadership
        cur.execute("""
            SELECT l.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as leader_name, u.email as leader_email, u.username as leader_username
            FROM institutional_leadership_assignments l
            JOIN users u ON l.user_id = u.id
            WHERE l.entity_type = 'institution' AND l.entity_id = ? AND l.appointment_status = 'Active';
        """, (institution_id,))
        inst_dict["leadership"] = [dict(r) for r in cur.fetchall()]

        # Campuses
        cur.execute("SELECT * FROM campuses WHERE institution_id = ? ORDER BY name ASC;", (institution_id,))
        campus_rows = cur.fetchall()
        campuses = []

        for c in campus_rows:
            c_dict = dict(c)
            # Campus leadership
            cur.execute("""
                SELECT l.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as leader_name, u.email as leader_email, u.username as leader_username
                FROM institutional_leadership_assignments l
                JOIN users u ON l.user_id = u.id
                WHERE l.entity_type = 'campus' AND l.entity_id = ? AND l.appointment_status = 'Active';
            """, (c["id"],))
            c_dict["leadership"] = [dict(r) for r in cur.fetchall()]

            # Hostels in campus
            cur.execute("SELECT * FROM hostels WHERE campus_id = ? ORDER BY name ASC;", (c["id"],))
            hostels = []
            for h in cur.fetchall():
                h_dict = dict(h)
                # Hostel leadership
                cur.execute("""
                    SELECT l.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as leader_name, u.email as leader_email, u.username as leader_username
                    FROM institutional_leadership_assignments l
                    JOIN users u ON l.user_id = u.id
                    WHERE l.entity_type = 'hostel' AND l.entity_id = ? AND l.appointment_status = 'Active';
                """, (h["id"],))
                h_dict["leadership"] = [dict(r) for r in cur.fetchall()]
                hostels.append(h_dict)

            c_dict["hostels"] = hostels
            campuses.append(c_dict)

        inst_dict["campuses"] = campuses
        return inst_dict

    @staticmethod
    def update_institution_status(
        conn: sqlite3.Connection,
        institution_id: int,
        is_active: int,
        user_id: int,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:
        """Transition institution active/inactive status and audit the change."""
        cur = conn.cursor()
        cur.execute("SELECT is_active FROM institutions WHERE id = ?;", (institution_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Institution with id {institution_id} not found.")

        old_val = row["is_active"]
        cur.execute("""
            UPDATE institutions
            SET is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (is_active, institution_id))

        # Record audit log
        GovernanceService._log_audit(
            conn,
            user_id=user_id,
            action="institution.status.update",
            target_entity="institutions",
            target_id=str(institution_id),
            details={"old_status": old_val, "new_status": is_active, "reason": reason or ""}
        )
        conn.commit()

        cur.execute("SELECT * FROM institutions WHERE id = ?;", (institution_id,))
        return dict(cur.fetchone())

    @staticmethod
    def get_institutional_activity(conn: sqlite3.Connection, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve recent institutional and governance administrative audit events."""
        cur = conn.cursor()
        cur.execute("""
            SELECT a.*, COALESCE(a.username, u.username) as username,
                   COALESCE(u.first_name || ' ' || u.last_name, u.username, a.username) as full_name,
                   (SELECT r.name FROM user_roles ur JOIN roles r ON ur.role_id = r.id WHERE ur.user_id = a.user_id AND (ur.status IS NULL OR ur.status = 'Active') LIMIT 1) as active_role
            FROM audit_logs a
            LEFT JOIN users u ON a.user_id = u.id
            WHERE a.action LIKE 'governance%' OR a.action LIKE 'institution%' OR a.action LIKE 'campus%' OR a.action LIKE 'leadership%'
            ORDER BY a.id DESC LIMIT ?;
        """, (limit,))
        return [dict(r) for r in cur.fetchall()]

    # =========================================================================
    # 2. LEADERSHIP MANAGEMENT
    # =========================================================================

    @staticmethod
    def appoint_leadership(
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: int,
        user_id: int,
        position_title: str,
        role_code: str,
        start_date: str,
        end_date: Optional[str] = None,
        appointed_by_user_id: Optional[int] = None,
        is_exclusive: int = 1,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Appoint an administrative leader with exclusivity validation and succession tracking."""
        cur = conn.cursor()

        # Validate user existence
        cur.execute("SELECT id, username, COALESCE(first_name || ' ' || last_name, username) as full_name FROM users WHERE id = ?;", (user_id,))
        user_row = cur.fetchone()
        if not user_row:
            raise ValueError(f"Target user with id {user_id} does not exist.")

        # If exclusive, retire any existing active leader for this position on this entity
        if is_exclusive:
            cur.execute("""
                UPDATE institutional_leadership_assignments
                SET appointment_status = 'Replaced',
                    termination_reason = 'Replaced by incoming appointment',
                    end_date = COALESCE(end_date, ?),
                    updated_at = CURRENT_TIMESTAMP
                WHERE entity_type = ? AND entity_id = ? AND position_title = ? AND appointment_status = 'Active';
            """, (start_date, entity_type, entity_id, position_title))

        cur.execute("""
            INSERT INTO institutional_leadership_assignments (
                entity_type, entity_id, user_id, position_title, role_code,
                appointment_status, is_exclusive, start_date, end_date,
                appointed_by_user_id, notes
            ) VALUES (?, ?, ?, ?, ?, 'Active', ?, ?, ?, ?, ?);
        """, (entity_type, entity_id, user_id, position_title, role_code, is_exclusive, start_date, end_date, appointed_by_user_id, notes))

        assignment_id = cur.lastrowid

        GovernanceService._log_audit(
            conn,
            user_id=appointed_by_user_id or user_id,
            action="governance.leadership.appoint",
            target_entity="institutional_leadership_assignments",
            target_id=str(assignment_id),
            details={
                "entity_type": entity_type,
                "entity_id": entity_id,
                "user_id": user_id,
                "position_title": position_title,
                "role_code": role_code,
                "start_date": start_date
            }
        )
        conn.commit()

        return GovernanceService.get_leadership_by_id(conn, assignment_id)

    @staticmethod
    def replace_leadership(
        conn: sqlite3.Connection,
        assignment_id: int,
        new_user_id: int,
        start_date: str,
        replacement_reason: str,
        appointed_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Atomically replace an existing leader with a new appointee."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM institutional_leadership_assignments WHERE id = ?;", (assignment_id,))
        old_row = cur.fetchone()
        if not old_row:
            raise ValueError(f"Leadership assignment {assignment_id} not found.")

        # Terminate old
        cur.execute("""
            UPDATE institutional_leadership_assignments
            SET appointment_status = 'Replaced',
                termination_reason = ?,
                end_date = COALESCE(end_date, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (replacement_reason, start_date, assignment_id))

        # Create new
        return GovernanceService.appoint_leadership(
            conn=conn,
            entity_type=old_row["entity_type"],
            entity_id=old_row["entity_id"],
            user_id=new_user_id,
            position_title=old_row["position_title"],
            role_code=old_row["role_code"],
            start_date=start_date,
            appointed_by_user_id=appointed_by_user_id,
            is_exclusive=old_row["is_exclusive"],
            notes=f"Successor to assignment #{assignment_id}"
        )

    @staticmethod
    def terminate_leadership(
        conn: sqlite3.Connection,
        assignment_id: int,
        reason: str,
        terminated_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Terminate or suspend a leadership assignment."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM institutional_leadership_assignments WHERE id = ?;", (assignment_id,))
        if not cur.fetchone():
            raise ValueError(f"Leadership assignment {assignment_id} not found.")

        now_str = datetime.now().strftime("%Y-%m-%d")
        cur.execute("""
            UPDATE institutional_leadership_assignments
            SET appointment_status = 'Terminated',
                termination_reason = ?,
                end_date = COALESCE(end_date, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reason, now_str, assignment_id))

        GovernanceService._log_audit(
            conn,
            user_id=terminated_by_user_id or 1,
            action="governance.leadership.terminate",
            target_entity="institutional_leadership_assignments",
            target_id=str(assignment_id),
            details={"reason": reason, "end_date": now_str}
        )
        conn.commit()
        return GovernanceService.get_leadership_by_id(conn, assignment_id)

    @staticmethod
    def get_leadership_by_id(conn: sqlite3.Connection, assignment_id: int) -> Dict[str, Any]:
        """Get leadership record by id with joined user details."""
        cur = conn.cursor()
        cur.execute("""
            SELECT l.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as leader_name, u.email as leader_email, u.username as leader_username,
                   a.username as appointed_by_username
            FROM institutional_leadership_assignments l
            JOIN users u ON l.user_id = u.id
            LEFT JOIN users a ON l.appointed_by_user_id = a.id
            WHERE l.id = ?;
        """, (assignment_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Leadership assignment {assignment_id} not found.")
        return dict(row)

    @staticmethod
    def list_leadership(
        conn: sqlite3.Connection,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List leadership assignments with optional entity and status filters."""
        cur = conn.cursor()
        query = """
            SELECT l.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as leader_name, u.email as leader_email, u.username as leader_username,
                   a.username as appointed_by_username
            FROM institutional_leadership_assignments l
            JOIN users u ON l.user_id = u.id
            LEFT JOIN users a ON l.appointed_by_user_id = a.id
            WHERE 1=1
        """
        params: List[Any] = []
        if entity_type:
            query += " AND l.entity_type = ?"
            params.append(entity_type)
        if entity_id is not None:
            query += " AND l.entity_id = ?"
            params.append(entity_id)
        if status:
            query += " AND l.appointment_status = ?"
            params.append(status)

        query += " ORDER BY l.id DESC;"
        cur.execute(query, params)
        return [dict(r) for r in cur.fetchall()]

    # =========================================================================
    # 3. ADMINISTRATIVE STAFF ASSIGNMENT
    # =========================================================================

    @staticmethod
    def assign_staff(
        conn: sqlite3.Connection,
        user_id: int,
        entity_type: str,
        entity_id: int,
        designation: str = "Administrative Staff",
        assignment_type: str = "Primary",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        assigned_by_user_id: Optional[int] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Assign an administrative staff member to an institutional entity."""
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE id = ?;", (user_id,))
        if not cur.fetchone():
            raise ValueError(f"User {user_id} does not exist.")

        st_date = start_date or datetime.now().strftime("%Y-%m-%d")
        cur.execute("""
            INSERT INTO institutional_staff_assignments (
                user_id, entity_type, entity_id, designation,
                assignment_type, status, start_date, end_date,
                assigned_by_user_id, notes
            ) VALUES (?, ?, ?, ?, ?, 'Active', ?, ?, ?, ?);
        """, (user_id, entity_type, entity_id, designation, assignment_type, st_date, end_date, assigned_by_user_id, notes))

        assignment_id = cur.lastrowid
        GovernanceService._log_audit(
            conn,
            user_id=assigned_by_user_id or user_id,
            action="governance.staff.assign",
            target_entity="institutional_staff_assignments",
            target_id=str(assignment_id),
            details={"user_id": user_id, "entity_type": entity_type, "entity_id": entity_id, "designation": designation}
        )
        conn.commit()
        return GovernanceService.get_staff_by_id(conn, assignment_id)

    @staticmethod
    def transfer_staff(
        conn: sqlite3.Connection,
        assignment_id: int,
        target_entity_type: str,
        target_entity_id: int,
        new_designation: Optional[str] = None,
        transfer_reason: Optional[str] = None,
        transferred_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Transfer a staff member to another organizational unit."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM institutional_staff_assignments WHERE id = ?;", (assignment_id,))
        old_row = cur.fetchone()
        if not old_row:
            raise ValueError(f"Staff assignment {assignment_id} not found.")

        now_str = datetime.now().strftime("%Y-%m-%d")
        cur.execute("""
            UPDATE institutional_staff_assignments
            SET status = 'Transferred',
                transfer_reason = ?,
                end_date = COALESCE(end_date, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (transfer_reason or "Inter-unit transfer", now_str, assignment_id))

        return GovernanceService.assign_staff(
            conn=conn,
            user_id=old_row["user_id"],
            entity_type=target_entity_type,
            entity_id=target_entity_id,
            designation=new_designation or old_row["designation"],
            assignment_type=old_row["assignment_type"],
            start_date=now_str,
            assigned_by_user_id=transferred_by_user_id,
            notes=f"Transferred from {old_row['entity_type']} #{old_row['entity_id']}"
        )

    @staticmethod
    def terminate_staff_assignment(
        conn: sqlite3.Connection,
        assignment_id: int,
        reason: str,
        terminated_by_user_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """Terminate or conclude a staff assignment."""
        cur = conn.cursor()
        now_str = datetime.now().strftime("%Y-%m-%d")
        cur.execute("""
            UPDATE institutional_staff_assignments
            SET status = 'Terminated',
                notes = COALESCE(notes || ' | Terminated: ' || ?, ?),
                end_date = COALESCE(end_date, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reason, reason, now_str, assignment_id))
        conn.commit()
        return GovernanceService.get_staff_by_id(conn, assignment_id)

    @staticmethod
    def get_staff_by_id(conn: sqlite3.Connection, assignment_id: int) -> Dict[str, Any]:
        """Get staff assignment record with joined user metadata."""
        cur = conn.cursor()
        cur.execute("""
            SELECT s.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as full_name, u.email, u.username,
                   (SELECT r.name FROM user_roles ur JOIN roles r ON ur.role_id = r.id WHERE ur.user_id = u.id AND (ur.status IS NULL OR ur.status = 'Active') LIMIT 1) as active_role,
                   a.username as assigned_by_username
            FROM institutional_staff_assignments s
            JOIN users u ON s.user_id = u.id
            LEFT JOIN users a ON s.assigned_by_user_id = a.id
            WHERE s.id = ?;
        """, (assignment_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Staff assignment {assignment_id} not found.")
        return dict(row)

    @staticmethod
    def list_staff(
        conn: sqlite3.Connection,
        entity_type: Optional[str] = None,
        entity_id: Optional[int] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List staff assignments filtered by entity or status."""
        cur = conn.cursor()
        query = """
            SELECT s.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as full_name, u.email, u.username,
                   (SELECT r.name FROM user_roles ur JOIN roles r ON ur.role_id = r.id WHERE ur.user_id = u.id AND (ur.status IS NULL OR ur.status = 'Active') LIMIT 1) as active_role,
                   a.username as assigned_by_username
            FROM institutional_staff_assignments s
            JOIN users u ON s.user_id = u.id
            LEFT JOIN users a ON s.assigned_by_user_id = a.id
            WHERE 1=1
        """
        params: List[Any] = []
        if entity_type:
            query += " AND s.entity_type = ?"
            params.append(entity_type)
        if entity_id is not None:
            query += " AND s.entity_id = ?"
            params.append(entity_id)
        if status:
            query += " AND s.status = ?"
            params.append(status)

        query += " ORDER BY s.id DESC;"
        cur.execute(query, params)
        return [dict(r) for r in cur.fetchall()]

    # =========================================================================
    # 4. GOVERNANCE POLICY MANAGEMENT (MAKER-CHECKER ENFORCED)
    # =========================================================================

    @staticmethod
    def create_policy(
        conn: sqlite3.Connection,
        title: str,
        category: str,
        content: str,
        author_user_id: int,
        description: Optional[str] = None,
        scope_type: str = "institution",
        scope_id: str = "1",
        effective_date: Optional[str] = None,
        review_date: Optional[str] = None,
        policy_code: Optional[str] = None,
        attachment_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new draft governance policy."""
        cur = conn.cursor()

        # Generate unique code if not provided
        if not policy_code:
            cat_prefix = category[:4].upper()
            cur.execute("SELECT COUNT(*) FROM governance_policies;")
            seq = cur.fetchone()[0] + 1
            policy_code = f"POL-{cat_prefix}-{seq:04d}"

        cur.execute("""
            INSERT INTO governance_policies (
                policy_code, title, category, description, content,
                scope_type, scope_id, version_number, status,
                effective_date, review_date, author_user_id, attachment_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, 'Draft', ?, ?, ?, ?);
        """, (policy_code, title, category, description, content, scope_type, scope_id, effective_date, review_date, author_user_id, attachment_url))

        policy_id = cur.lastrowid
        GovernanceService._log_audit(
            conn,
            user_id=author_user_id,
            action="governance.policy.create",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"policy_code": policy_code, "title": title, "category": category}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def update_policy(
        conn: sqlite3.Connection,
        policy_id: int,
        user_id: int,
        title: Optional[str] = None,
        content: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        effective_date: Optional[str] = None,
        review_date: Optional[str] = None,
        change_summary: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update draft or under-review policy."""
        cur = conn.cursor()
        cur.execute("SELECT status, author_user_id FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")
        if row["status"] not in ("Draft", "Under_Review"):
            raise ValueError(f"Cannot edit policy with status '{row['status']}'. Must be Draft or Under_Review.")

        cur.execute("""
            UPDATE governance_policies
            SET title = COALESCE(?, title),
                content = COALESCE(?, content),
                description = COALESCE(?, description),
                category = COALESCE(?, category),
                effective_date = COALESCE(?, effective_date),
                review_date = COALESCE(?, review_date),
                change_summary = COALESCE(?, change_summary),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (title, content, description, category, effective_date, review_date, change_summary, policy_id))

        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def submit_policy(conn: sqlite3.Connection, policy_id: int, user_id: int) -> Dict[str, Any]:
        """Submit a draft policy for independent review."""
        cur = conn.cursor()
        cur.execute("SELECT status FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")
        if row["status"] != "Draft":
            raise ValueError(f"Only Draft policies can be submitted. Current status: '{row['status']}'.")

        cur.execute("""
            UPDATE governance_policies
            SET status = 'Submitted', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (policy_id,))
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def start_review(conn: sqlite3.Connection, policy_id: int, reviewer_user_id: int) -> Dict[str, Any]:
        """Claim a submitted policy for formal review, transitioning it to Under_Review."""
        cur = conn.cursor()
        cur.execute("SELECT status, author_user_id FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")
        if row["status"] != "Submitted":
            raise ValueError(f"Only 'Submitted' policies can be put Under_Review. Current status: '{row['status']}'.")
        if row["author_user_id"] == reviewer_user_id:
            raise ValueError("Maker-Checker Violation: Policy author cannot be assigned as the reviewer (SOD_POLICY_MAKER_CHECKER).")

        cur.execute("""
            UPDATE governance_policies
            SET status = 'Under_Review',
                reviewer_user_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reviewer_user_id, policy_id))

        GovernanceService._log_audit(
            conn,
            user_id=reviewer_user_id,
            action="governance.policy.review",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"status": "Under_Review"}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def approve_policy(conn: sqlite3.Connection, policy_id: int, approver_user_id: int, notes: Optional[str] = None) -> Dict[str, Any]:
        """Approve policy with strict Maker-Checker Separation of Duties validation."""
        cur = conn.cursor()
        cur.execute("SELECT author_user_id, status, title FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")

        # STRICT MAKER-CHECKER RULE ENFORCEMENT
        if row["author_user_id"] == approver_user_id:
            raise ValueError(
                "Maker-Checker Violation: Policy author cannot independently approve their own policy (SOD_POLICY_MAKER_CHECKER)."
            )

        if row["status"] not in ("Submitted", "Under_Review"):
            raise ValueError(f"Policy must be in 'Submitted' or 'Under_Review' status to be approved. Current: '{row['status']}'.")

        cur.execute("""
            UPDATE governance_policies
            SET status = 'Approved',
                approver_user_id = ?,
                approved_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (approver_user_id, policy_id))

        GovernanceService._log_audit(
            conn,
            user_id=approver_user_id,
            action="governance.policy.approve",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"notes": notes or "Approved under SOD maker-checker policy"}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def publish_policy(conn: sqlite3.Connection, policy_id: int, publisher_user_id: int) -> Dict[str, Any]:
        """Publish an approved policy into Active status and record an immutable version snapshot."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")

        if row["status"] != "Approved":
            raise ValueError(f"Only 'Approved' policies can be published. Current status: '{row['status']}'.")

        # Record immutable version snapshot
        cur.execute("""
            INSERT INTO governance_policy_versions (
                policy_id, version_number, title, content, change_summary,
                effective_date, approved_by_user_id, approved_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            policy_id, row["version_number"], row["title"], row["content"],
            row["change_summary"], row["effective_date"], row["approver_user_id"], row["approved_at"]
        ))

        # Transition to Active
        cur.execute("""
            UPDATE governance_policies
            SET status = 'Active',
                published_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (policy_id,))

        GovernanceService._log_audit(
            conn,
            user_id=publisher_user_id,
            action="governance.policy.publish",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"version": row["version_number"]}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def revise_policy(
        conn: sqlite3.Connection,
        policy_id: int,
        new_content: str,
        change_summary: str,
        author_user_id: int
    ) -> Dict[str, Any]:
        """Revise an active policy, incrementing version and transitioning to Draft."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")

        new_version = row["version_number"] + 1

        cur.execute("""
            UPDATE governance_policies
            SET version_number = ?,
                content = ?,
                change_summary = ?,
                status = 'Draft',
                approver_user_id = NULL,
                approved_at = NULL,
                published_at = NULL,
                author_user_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (new_version, new_content, change_summary, author_user_id, policy_id))

        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def reject_policy(conn: sqlite3.Connection, policy_id: int, reviewer_user_id: int, reason: str) -> Dict[str, Any]:
        """Reject a submitted policy with mandatory reviewer rationale."""
        cur = conn.cursor()
        cur.execute("SELECT status, author_user_id FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")

        if row["status"] not in ("Submitted", "Under_Review"):
            raise ValueError(f"Only 'Submitted' or 'Under_Review' policies can be rejected. Current status: '{row['status']}'.")

        cur.execute("""
            UPDATE governance_policies
            SET status = 'Draft',
                change_summary = COALESCE('Rejected: ' || ?, change_summary),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (reason, policy_id))

        GovernanceService._log_audit(
            conn,
            user_id=reviewer_user_id,
            action="governance.policy.reject",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"rejection_reason": reason}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def supersede_policy(conn: sqlite3.Connection, policy_id: int, superseding_policy_id: int, user_id: int) -> Dict[str, Any]:
        """Mark an active policy as superseded by another active/approved policy."""
        cur = conn.cursor()
        cur.execute("SELECT status FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")
        if row["status"] not in ("Active", "Published"):
            raise ValueError(f"Only Active or Published policies can be superseded. Current status: '{row['status']}'.")

        cur.execute("""
            UPDATE governance_policies
            SET status = 'Superseded',
                superseded_by_policy_id = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (superseding_policy_id, policy_id))

        GovernanceService._log_audit(
            conn,
            user_id=user_id,
            action="governance.policy.supersede",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"superseded_by_policy_id": superseding_policy_id}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def archive_policy(conn: sqlite3.Connection, policy_id: int, user_id: int, reason: Optional[str] = None) -> Dict[str, Any]:
        """Archive a governance policy."""
        cur = conn.cursor()
        cur.execute("SELECT status FROM governance_policies WHERE id = ?;", (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")

        cur.execute("""
            UPDATE governance_policies
            SET status = 'Archived', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (policy_id,))

        GovernanceService._log_audit(
            conn,
            user_id=user_id,
            action="governance.policy.archive",
            target_entity="governance_policies",
            target_id=str(policy_id),
            details={"archive_reason": reason or "Formal policy archival"}
        )
        conn.commit()
        return GovernanceService.get_policy_detail(conn, policy_id)

    @staticmethod
    def get_policy_detail(conn: sqlite3.Connection, policy_id: int) -> Dict[str, Any]:
        """Get full policy details, author/approver metadata, and version history."""
        cur = conn.cursor()
        cur.execute("""
            SELECT p.*, COALESCE(a.first_name || ' ' || a.last_name, a.username) as author_name, a.username as author_username,
                   COALESCE(ap.first_name || ' ' || ap.last_name, ap.username) as approver_name, ap.username as approver_username
            FROM governance_policies p
            JOIN users a ON p.author_user_id = a.id
            LEFT JOIN users ap ON p.approver_user_id = ap.id
            WHERE p.id = ?;
        """, (policy_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Policy {policy_id} not found.")

        policy_dict = dict(row)

        # Versions
        cur.execute("""
            SELECT v.*, u.username as approved_by_username
            FROM governance_policy_versions v
            LEFT JOIN users u ON v.approved_by_user_id = u.id
            WHERE v.policy_id = ?
            ORDER BY v.version_number DESC;
        """, (policy_id,))
        policy_dict["versions"] = [dict(v) for v in cur.fetchall()]

        return policy_dict

    @staticmethod
    def list_policies(
        conn: sqlite3.Connection,
        category: Optional[str] = None,
        scope_type: Optional[str] = None,
        scope_id: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List policies with optional category, scope, and status filters."""
        cur = conn.cursor()
        query = """
            SELECT p.*, COALESCE(a.first_name || ' ' || a.last_name, a.username) as author_name, a.username as author_username,
                   COALESCE(ap.first_name || ' ' || ap.last_name, ap.username) as approver_name, ap.username as approver_username
            FROM governance_policies p
            JOIN users a ON p.author_user_id = a.id
            LEFT JOIN users ap ON p.approver_user_id = ap.id
            WHERE 1=1
        """
        params: List[Any] = []
        if category:
            query += " AND p.category = ?"
            params.append(category)
        if scope_type:
            query += " AND p.scope_type = ?"
            params.append(scope_type)
        if scope_id:
            query += " AND p.scope_id = ?"
            params.append(scope_id)
        if status:
            query += " AND p.status = ?"
            params.append(status)

        query += " ORDER BY p.id DESC;"
        cur.execute(query, params)
        return [dict(r) for r in cur.fetchall()]

    # =========================================================================
    # 5. HIERARCHICAL CONFIGURATION MANAGEMENT & INHERITANCE
    # =========================================================================

    @staticmethod
    def set_config(
        conn: sqlite3.Connection,
        scope_type: str,
        scope_id: str,
        config_key: str,
        config_value: str,
        is_secret: int = 0,
        description: Optional[str] = None,
        user_id: int = 1
    ) -> Dict[str, Any]:
        """Set or update an explicit configuration key for a specific organizational scope."""
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO institutional_configs (
                scope_type, scope_id, config_key, config_value, is_secret, description, updated_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(scope_type, scope_id, config_key) DO UPDATE SET
                config_value = excluded.config_value,
                is_secret = excluded.is_secret,
                description = COALESCE(excluded.description, institutional_configs.description),
                updated_by_user_id = excluded.updated_by_user_id,
                updated_at = CURRENT_TIMESTAMP;
        """, (scope_type, str(scope_id), config_key, config_value, is_secret, description, user_id))

        GovernanceService._log_audit(
            conn,
            user_id=user_id,
            action="governance.config.set",
            target_entity="institutional_configs",
            target_id=f"{scope_type}:{scope_id}:{config_key}",
            details={"scope_type": scope_type, "scope_id": scope_id, "key": config_key, "is_secret": is_secret}
        )
        conn.commit()

        cur.execute("SELECT * FROM institutional_configs WHERE scope_type = ? AND scope_id = ? AND config_key = ?;", (scope_type, str(scope_id), config_key))
        return dict(cur.fetchone())

    @staticmethod
    def get_effective_config(
        conn: sqlite3.Connection,
        config_key: str,
        department_id: Optional[int] = None,
        hostel_id: Optional[int] = None,
        campus_id: Optional[int] = None,
        institution_id: int = 1,
        fallback_default: str = ""
    ) -> Dict[str, Any]:
        """Resolve effective configuration via 4-tier inheritance cascade:

        Department -> Hostel -> Campus -> Institution -> Fallback Default.
        """
        cur = conn.cursor()

        resolution_path = []

        # 1. Department override
        if department_id:
            cur.execute("SELECT config_value, is_secret FROM institutional_configs WHERE scope_type = 'department' AND scope_id = ? AND config_key = ?;", (str(department_id), config_key))
            row = cur.fetchone()
            if row:
                resolution_path.append("department")
                return {
                    "config_key": config_key,
                    "effective_value": row["config_value"] if not row["is_secret"] else "********",
                    "resolved_scope": "department",
                    "resolved_scope_id": str(department_id),
                    "is_override": True,
                    "is_secret": bool(row["is_secret"])
                }

        # 2. Hostel override
        if hostel_id:
            cur.execute("SELECT config_value, is_secret FROM institutional_configs WHERE scope_type = 'hostel' AND scope_id = ? AND config_key = ?;", (str(hostel_id), config_key))
            row = cur.fetchone()
            if row:
                resolution_path.append("hostel")
                return {
                    "config_key": config_key,
                    "effective_value": row["config_value"] if not row["is_secret"] else "********",
                    "resolved_scope": "hostel",
                    "resolved_scope_id": str(hostel_id),
                    "is_override": True,
                    "is_secret": bool(row["is_secret"])
                }

        # 3. Campus override
        if campus_id:
            cur.execute("SELECT config_value, is_secret FROM institutional_configs WHERE scope_type = 'campus' AND scope_id = ? AND config_key = ?;", (str(campus_id), config_key))
            row = cur.fetchone()
            if row:
                resolution_path.append("campus")
                return {
                    "config_key": config_key,
                    "effective_value": row["config_value"] if not row["is_secret"] else "********",
                    "resolved_scope": "campus",
                    "resolved_scope_id": str(campus_id),
                    "is_override": True,
                    "is_secret": bool(row["is_secret"])
                }

        # 4. Institution root
        cur.execute("SELECT config_value, is_secret FROM institutional_configs WHERE scope_type = 'institution' AND scope_id = ? AND config_key = ?;", (str(institution_id), config_key))
        row = cur.fetchone()
        if row:
            return {
                "config_key": config_key,
                "effective_value": row["config_value"] if not row["is_secret"] else "********",
                "resolved_scope": "institution",
                "resolved_scope_id": str(institution_id),
                "is_override": False,
                "is_secret": bool(row["is_secret"])
            }

        # 5. Fallback default
        return {
            "config_key": config_key,
            "effective_value": fallback_default,
            "resolved_scope": "system_default",
            "resolved_scope_id": "0",
            "is_override": False,
            "is_secret": False
        }

    @staticmethod
    def list_configs_for_scope(conn: sqlite3.Connection, scope_type: str, scope_id: str) -> List[Dict[str, Any]]:
        """List all explicitly configured keys for a specific scope."""
        cur = conn.cursor()
        cur.execute("""
            SELECT c.*, u.username as updated_by_username
            FROM institutional_configs c
            LEFT JOIN users u ON c.updated_by_user_id = u.id
            WHERE c.scope_type = ? AND c.scope_id = ?
            ORDER BY c.config_key ASC;
        """, (scope_type, str(scope_id)))
        configs = []
        for r in cur.fetchall():
            d = dict(r)
            if d.get("is_secret"):
                d["config_value"] = "********"
            configs.append(d)
        return configs

    # =========================================================================
    # 6. ADMINISTRATIVE CALENDAR
    # =========================================================================

    @staticmethod
    def create_calendar_event(
        conn: sqlite3.Connection,
        title: str,
        category: str,
        start_time: str,
        end_time: str,
        user_id: int,
        description: Optional[str] = None,
        scope_type: str = "institution",
        scope_id: str = "1",
        responsible_department_id: Optional[int] = None,
        responsible_user_id: Optional[int] = None,
        reminder_lead_hours: int = 24,
        is_recurring: int = 0
    ) -> Dict[str, Any]:
        """Create a scheduled institutional administrative calendar event."""
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO institutional_calendar_events (
                title, category, description, start_time, end_time,
                scope_type, scope_id, responsible_department_id,
                responsible_user_id, status, reminder_lead_hours,
                is_recurring, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled', ?, ?, ?);
        """, (title, category, description, start_time, end_time, scope_type, scope_id, responsible_department_id, responsible_user_id, reminder_lead_hours, is_recurring, user_id))

        event_id = cur.lastrowid
        conn.commit()
        return GovernanceService.get_calendar_event_by_id(conn, event_id)

    @staticmethod
    def get_calendar_event_by_id(conn: sqlite3.Connection, event_id: int) -> Dict[str, Any]:
        """Get calendar event details with responsible party info."""
        cur = conn.cursor()
        cur.execute("""
            SELECT e.*, d.name as department_name, COALESCE(u.first_name || ' ' || u.last_name, u.username) as responsible_user_name,
                   c.username as created_by_username
            FROM institutional_calendar_events e
            LEFT JOIN departments d ON e.responsible_department_id = d.id
            LEFT JOIN users u ON e.responsible_user_id = u.id
            LEFT JOIN users c ON e.created_by_user_id = c.id
            WHERE e.id = ?;
        """, (event_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Calendar event {event_id} not found.")
        return dict(row)

    @staticmethod
    def list_calendar_events(
        conn: sqlite3.Connection,
        scope_type: Optional[str] = None,
        scope_id: Optional[str] = None,
        category: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List calendar events with filtering."""
        cur = conn.cursor()
        query = """
            SELECT e.*, d.name as department_name, COALESCE(u.first_name || ' ' || u.last_name, u.username) as responsible_user_name
            FROM institutional_calendar_events e
            LEFT JOIN departments d ON e.responsible_department_id = d.id
            LEFT JOIN users u ON e.responsible_user_id = u.id
            WHERE 1=1
        """
        params: List[Any] = []
        if scope_type:
            query += " AND e.scope_type = ?"
            params.append(scope_type)
        if scope_id:
            query += " AND e.scope_id = ?"
            params.append(scope_id)
        if category:
            query += " AND e.category = ?"
            params.append(category)
        if status:
            query += " AND e.status = ?"
            params.append(status)

        query += " ORDER BY e.start_time ASC;"
        cur.execute(query, params)
        return [dict(r) for r in cur.fetchall()]

    @staticmethod
    def update_calendar_event(
        conn: sqlite3.Connection,
        event_id: int,
        title: Optional[str] = None,
        status: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update administrative calendar event details or status."""
        cur = conn.cursor()
        cur.execute("""
            UPDATE institutional_calendar_events
            SET title = COALESCE(?, title),
                status = COALESCE(?, status),
                start_time = COALESCE(?, start_time),
                end_time = COALESCE(?, end_time),
                description = COALESCE(?, description),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (title, status, start_time, end_time, description, event_id))
        conn.commit()
        return GovernanceService.get_calendar_event_by_id(conn, event_id)

    @staticmethod
    def delete_calendar_event(conn: sqlite3.Connection, event_id: int) -> bool:
        """Cancel or remove a calendar event."""
        cur = conn.cursor()
        cur.execute("DELETE FROM institutional_calendar_events WHERE id = ?;", (event_id,))
        conn.commit()
        return cur.rowcount > 0

    # =========================================================================
    # 7. INSPECTIONS & GOVERNANCE COMPLIANCE
    # =========================================================================

    @staticmethod
    def schedule_inspection(
        conn: sqlite3.Connection,
        title: str,
        category: str,
        scope_type: str,
        scope_id: str,
        scheduled_date: str,
        lead_inspector_user_id: int,
        user_id: int,
        secondary_inspector_user_id: Optional[int] = None,
        checklist: Optional[List[Dict[str, Any]]] = None,
        inspection_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """Schedule a structured compliance inspection."""
        cur = conn.cursor()

        if not inspection_code:
            cur.execute("SELECT COUNT(*) FROM governance_inspections;")
            seq = cur.fetchone()[0] + 1
            inspection_code = f"INSP-{datetime.now().year}-{seq:04d}"

        chk_json = json.dumps(checklist or [
            {"item": "Fire exits and extinguishers inspected", "status": "Pending"},
            {"item": "First aid and medical emergency kits stocked", "status": "Pending"},
            {"item": "Dining hygiene and refrigeration temperatures checked", "status": "Pending"},
            {"item": "Sanitation and water purification compliance verified", "status": "Pending"}
        ])

        cur.execute("""
            INSERT INTO governance_inspections (
                inspection_code, title, category, scope_type, scope_id,
                scheduled_date, status, lead_inspector_user_id,
                secondary_inspector_user_id, checklist_json
            ) VALUES (?, ?, ?, ?, ?, ?, 'Scheduled', ?, ?, ?);
        """, (inspection_code, title, category, scope_type, str(scope_id), scheduled_date, lead_inspector_user_id, secondary_inspector_user_id, chk_json))

        inspection_id = cur.lastrowid
        GovernanceService._log_audit(
            conn,
            user_id=user_id,
            action="governance.inspection.schedule",
            target_entity="governance_inspections",
            target_id=str(inspection_id),
            details={"code": inspection_code, "category": category, "scope": f"{scope_type}:{scope_id}"}
        )
        conn.commit()
        return GovernanceService.get_inspection_detail(conn, inspection_id)

    @staticmethod
    def record_inspection_findings(
        conn: sqlite3.Connection,
        inspection_id: int,
        checklist_results: List[Dict[str, Any]],
        lead_inspector_user_id: int,
        overall_remarks: Optional[str] = None
    ) -> Dict[str, Any]:
        """Record checklist inspection findings, compute score, and generate corrective action tickets."""
        cur = conn.cursor()
        cur.execute("SELECT * FROM governance_inspections WHERE id = ?;", (inspection_id,))
        insp = cur.fetchone()
        if not insp:
            raise ValueError(f"Inspection {inspection_id} not found.")

        total_items = len(checklist_results)
        passed_items = sum(1 for it in checklist_results if it.get("status") in ("Passed", "Compliant", "OK"))
        failed_items = [it for it in checklist_results if it.get("status") in ("Failed", "Non_Compliant", "Deficient")]

        score_percent = round((passed_items / total_items) * 100.0, 1) if total_items > 0 else 100.0

        # Auto-create corrective actions for failed items
        due_str = datetime.now().strftime("%Y-%m-%d")
        for f_item in failed_items:
            sev = f_item.get("severity", "Medium")
            desc = f_item.get("item", "Unspecified deficiency")
            cur.execute("""
                INSERT INTO inspection_corrective_actions (
                    inspection_id, item_description, severity, corrective_action_required,
                    assigned_owner_user_id, due_date, status
                ) VALUES (?, ?, ?, ?, ?, ?, 'Pending');
            """, (inspection_id, desc, sev, f"Remediate {desc} per compliance standard", lead_inspector_user_id, due_str))

        status_val = "Findings_Identified" if failed_items else "Completed"

        cur.execute("""
            UPDATE governance_inspections
            SET checklist_json = ?,
                score_percent = ?,
                overall_remarks = ?,
                status = ?,
                completed_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (json.dumps(checklist_results), score_percent, overall_remarks, status_val, inspection_id))

        conn.commit()
        return GovernanceService.get_inspection_detail(conn, inspection_id)

    @staticmethod
    def update_corrective_action(
        conn: sqlite3.Connection,
        action_id: int,
        status: str,
        user_id: int,
        remediation_notes: Optional[str] = None,
        evidence_attachment_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update remediation progress on a corrective action."""
        cur = conn.cursor()
        remediated_at = datetime.now().isoformat() if status in ("Remediated", "Verified") else None
        verified_by = user_id if status == "Verified" else None
        verified_at = datetime.now().isoformat() if status == "Verified" else None

        cur.execute("""
            UPDATE inspection_corrective_actions
            SET status = ?,
                remediation_notes = COALESCE(?, remediation_notes),
                evidence_attachment_url = COALESCE(?, evidence_attachment_url),
                remediated_at = COALESCE(?, remediated_at),
                verified_by_user_id = COALESCE(?, verified_by_user_id),
                verified_at = COALESCE(?, verified_at),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (status, remediation_notes, evidence_attachment_url, remediated_at, verified_by, verified_at, action_id))

        conn.commit()
        cur.execute("SELECT * FROM inspection_corrective_actions WHERE id = ?;", (action_id,))
        return dict(cur.fetchone())

    @staticmethod
    def verify_and_close_inspection(
        conn: sqlite3.Connection,
        inspection_id: int,
        user_id: int,
        remarks: Optional[str] = None
    ) -> Dict[str, Any]:
        """Formally close an inspection once all corrective actions have been verified."""
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM inspection_corrective_actions WHERE inspection_id = ? AND status NOT IN ('Verified', 'Remediated');", (inspection_id,))
        unresolved = cur.fetchone()[0]

        if unresolved > 0:
            status_val = "Escalated"
        else:
            status_val = "Verified_Closed"

        cur.execute("""
            UPDATE governance_inspections
            SET status = ?,
                closed_at = CURRENT_TIMESTAMP,
                closed_by_user_id = ?,
                overall_remarks = COALESCE(? || ' | Closed: ' || ?, ?),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (status_val, user_id, remarks or "", remarks or "", remarks or "", inspection_id))

        conn.commit()
        return GovernanceService.get_inspection_detail(conn, inspection_id)

    @staticmethod
    def get_inspection_detail(conn: sqlite3.Connection, inspection_id: int) -> Dict[str, Any]:
        """Get inspection details with checklists and corrective actions."""
        cur = conn.cursor()
        cur.execute("""
            SELECT i.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as lead_inspector_name, u.email as lead_inspector_email,
                   COALESCE(u2.first_name || ' ' || u2.last_name, u2.username) as secondary_inspector_name, cl.username as closed_by_username
            FROM governance_inspections i
            JOIN users u ON i.lead_inspector_user_id = u.id
            LEFT JOIN users u2 ON i.secondary_inspector_user_id = u2.id
            LEFT JOIN users cl ON i.closed_by_user_id = cl.id
            WHERE i.id = ?;
        """, (inspection_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Inspection {inspection_id} not found.")

        insp_dict = dict(row)
        try:
            insp_dict["checklist"] = json.loads(insp_dict.get("checklist_json") or "[]")
        except Exception:
            insp_dict["checklist"] = []

        # Corrective actions
        cur.execute("""
            SELECT a.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as owner_name, v.username as verified_by_username
            FROM inspection_corrective_actions a
            LEFT JOIN users u ON a.assigned_owner_user_id = u.id
            LEFT JOIN users v ON a.verified_by_user_id = v.id
            WHERE a.inspection_id = ?
            ORDER BY a.id ASC;
        """, (inspection_id,))
        insp_dict["corrective_actions"] = [dict(a) for a in cur.fetchall()]

        return insp_dict

    @staticmethod
    def list_inspections(
        conn: sqlite3.Connection,
        scope_type: Optional[str] = None,
        scope_id: Optional[str] = None,
        status: Optional[str] = None,
        category: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List inspections with filtering."""
        cur = conn.cursor()
        query = """
            SELECT i.*, COALESCE(u.first_name || ' ' || u.last_name, u.username) as lead_inspector_name
            FROM governance_inspections i
            JOIN users u ON i.lead_inspector_user_id = u.id
            WHERE 1=1
        """
        params: List[Any] = []
        if scope_type:
            query += " AND i.scope_type = ?"
            params.append(scope_type)
        if scope_id:
            query += " AND i.scope_id = ?"
            params.append(scope_id)
        if status:
            query += " AND i.status = ?"
            params.append(status)
        if category:
            query += " AND i.category = ?"
            params.append(category)

        query += " ORDER BY i.id DESC;"
        cur.execute(query, params)
        inspections = []
        for r in cur.fetchall():
            d = dict(r)
            try:
                d["checklist"] = json.loads(d.get("checklist_json") or "[]")
            except Exception:
                d["checklist"] = []
            inspections.append(d)
        return inspections

    # =========================================================================
    # INTERNAL AUDIT HELPER
    # =========================================================================

    @staticmethod
    def _log_audit(
        conn: sqlite3.Connection,
        user_id: int,
        action: str,
        target_entity: str,
        target_id: str,
        details: Dict[str, Any]
    ) -> None:
        """Internal helper to write immutable audit trail with sensitive value redaction."""
        try:
            safe_details = {}
            for k, v in details.items():
                if any(sec in k.lower() for sec in ("password", "token", "secret", "hash")):
                    safe_details[k] = "********"
                else:
                    safe_details[k] = v

            cur = conn.cursor()
            cur.execute("SELECT username FROM users WHERE id = ?;", (user_id,))
            u_row = cur.fetchone()
            uname = u_row["username"] if u_row else "system"

            cur.execute("""
                INSERT INTO audit_logs (
                    user_id, username, action, entity_name, entity_id, details
                ) VALUES (?, ?, ?, ?, ?, ?);
            """, (user_id, uname, action, target_entity, target_id, json.dumps(safe_details, default=str)))
        except Exception as e:
            logger.warning(f"Failed to record governance audit log: {e}")
