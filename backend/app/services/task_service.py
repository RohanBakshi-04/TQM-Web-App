"""Centralized Task, SLA, Escalation & Work Assignment Service (Module 4.23 - Phase 38)
"""

import json
import logging
import uuid
from datetime import datetime, timedelta, time
from typing import Dict, Any, List, Optional

from fastapi import HTTPException
from backend.app.database.connection import get_db_connection
from backend.app.models.task_dto import (
    TaskCreateDTO,
    TaskUpdateDTO,
    TaskStatusTransitionDTO,
    TaskAssignmentDTO,
    TaskDeclineDTO,
    TaskProgressDTO,
    TaskCommentDTO,
    TaskChecklistCreateDTO,
    TaskChecklistItemUpdateDTO,
    TaskEvidenceUploadDTO,
    TaskDependencyCreateDTO,
    TaskDependencyOverrideDTO,
    TaskReassignmentDTO,
    TaskVerificationDTO,
    SLAPolicyCreateDTO,
    EscalationPolicyCreateDTO,
    RecurringTaskCreateDTO,
    WorkloadCapacityUpdateDTO
)

logger = logging.getLogger("hms_task_engine")


class CentralizedTaskEngine:
    """Enterprise centralized task, work assignment, SLA timer, and escalation orchestration engine."""

    # -------------------------------------------------------------------------
    # A. Task Categories
    # -------------------------------------------------------------------------
    @classmethod
    def list_categories(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            cur = conn.cursor()
            query = "SELECT * FROM task_categories"
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY category_name ASC;"
            cur.execute(query)
            return [dict(r) for r in cur.fetchall()]

    @classmethod
    def get_category_by_code(cls, code: str) -> Optional[Dict[str, Any]]:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_categories WHERE LOWER(category_code) = LOWER(?);", (code.strip(),))
            r = cur.fetchone()
            return dict(r) if r else None

    # -------------------------------------------------------------------------
    # B. SLA & Business Hours Calculator
    # -------------------------------------------------------------------------
    @classmethod
    def calculate_deadline(cls, start_dt: datetime, target_minutes: int, calendar_mode: str, business_start: str = "09:00", business_end: str = "18:00") -> datetime:
        """Calculate exact SLA deadline respecting calendar hours vs business hours."""
        if calendar_mode == "Calendar_Hours":
            return start_dt + timedelta(minutes=target_minutes)

        # Business Hours calculation
        b_start_h, b_start_m = map(int, business_start.split(":"))
        b_end_h, b_end_m = map(int, business_end.split(":"))
        daily_minutes = (b_end_h * 60 + b_end_m) - (b_start_h * 60 + b_start_m)
        if daily_minutes <= 0:
            daily_minutes = 480 # fallback 8 hours

        current = start_dt
        remaining_minutes = target_minutes

        # Advance to business hours start if currently before
        day_start = current.replace(hour=b_start_h, minute=b_start_m, second=0, microsecond=0)
        day_end = current.replace(hour=b_end_h, minute=b_end_m, second=0, microsecond=0)

        if current < day_start:
            current = day_start
        elif current > day_end:
            current = day_start + timedelta(days=1)
            day_end = day_end + timedelta(days=1)

        while remaining_minutes > 0:
            # Skip weekends (Sunday=6)
            if current.weekday() == 6:
                current = (current + timedelta(days=1)).replace(hour=b_start_h, minute=b_start_m, second=0, microsecond=0)
                day_end = current.replace(hour=b_end_h, minute=b_end_m, second=0, microsecond=0)
                continue

            available_today = (day_end - current).total_seconds() / 60.0
            if available_today <= 0:
                current = (current + timedelta(days=1)).replace(hour=b_start_h, minute=b_start_m, second=0, microsecond=0)
                day_end = current.replace(hour=b_end_h, minute=b_end_m, second=0, microsecond=0)
                continue

            if remaining_minutes <= available_today:
                return current + timedelta(minutes=remaining_minutes)
            else:
                remaining_minutes -= int(available_today)
                current = (current + timedelta(days=1)).replace(hour=b_start_h, minute=b_start_m, second=0, microsecond=0)
                day_end = current.replace(hour=b_end_h, minute=b_end_m, second=0, microsecond=0)

        return current

    # -------------------------------------------------------------------------
    # C. Task Creation & Assignment
    # -------------------------------------------------------------------------
    @classmethod
    def create_task(cls, payload: TaskCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a centralized operational task, calculate SLA timers, assign assignees, and dispatch notification."""
        creator_id = current_user.get("user_id") or current_user.get("id") or 1

        with get_db_connection() as conn:
            cur = conn.cursor()

            # 1. Resolve Category
            cur.execute("SELECT * FROM task_categories WHERE LOWER(category_code) = LOWER(?) AND is_active = 1;", (payload.category_code.strip(),))
            cat = cur.fetchone()
            if not cat:
                raise HTTPException(status_code=400, detail=f"Active task category '{payload.category_code}' not found.")
            category_id = cat["id"]

            # 2. Resolve SLA Policy
            sla_policy = None
            if payload.sla_policy_code:
                cur.execute("SELECT * FROM sla_policies WHERE policy_code = ? AND is_active = 1;", (payload.sla_policy_code.strip(),))
                sla_policy = cur.fetchone()
            
            if not sla_policy:
                # Fallback to category & priority policy
                cur.execute("""
                    SELECT * FROM sla_policies
                    WHERE task_category_id = ? AND priority = ? AND is_active = 1
                    ORDER BY id DESC LIMIT 1;
                """, (category_id, payload.priority))
                sla_policy = cur.fetchone()

            if not sla_policy:
                # Global fallback
                cur.execute("SELECT * FROM sla_policies WHERE policy_code = 'SLA-GEN-DEFAULT' AND is_active = 1;")
                sla_policy = cur.fetchone()

            sla_policy_id = sla_policy["id"] if sla_policy else None

            # 3. Calculate Deadlines
            now = datetime.now()
            res_target_min = sla_policy["resolution_target_minutes"] if sla_policy else 1440
            cal_mode = sla_policy["calendar_mode"] if sla_policy else "Calendar_Hours"
            b_start = sla_policy["business_start_time"] if sla_policy else "09:00"
            b_end = sla_policy["business_end_time"] if sla_policy else "18:00"

            res_deadline = cls.calculate_deadline(now, res_target_min, cal_mode, b_start, b_end)
            due_date_str = payload.due_date or res_deadline.strftime("%Y-%m-%d %H:%M:%S")

            # Response and Start deadlines
            resp_target_min = sla_policy["response_target_minutes"] if sla_policy else 60
            start_target_min = sla_policy["start_target_minutes"] if sla_policy else 120
            resp_deadline = cls.calculate_deadline(now, resp_target_min, cal_mode, b_start, b_end)
            start_deadline = cls.calculate_deadline(now, start_target_min, cal_mode, b_start, b_end)

            task_number = f"TSK-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
            initial_status = "Assigned" if payload.assigned_user_id or payload.assigned_role or (payload.team_members and len(payload.team_members) > 0) else "Open"

            req_evidence = payload.requires_evidence if payload.requires_evidence is not None else cat["requires_evidence"]
            req_verif = payload.requires_verification if payload.requires_verification is not None else cat["requires_verification"]

            cur.execute("""
                INSERT INTO task_records (
                    task_number, title, description, task_category_id, source_module,
                    source_record_type, source_record_id, source_reference,
                    institution_id, campus_id, hostel_id, building_or_location,
                    creator_user_id, assignment_mode, assigned_user_id, assigned_department_id,
                    assigned_role, priority, status, sla_policy_id, scheduled_start_date,
                    due_date, requires_evidence, requires_verification, workflow_instance_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                task_number,
                payload.title.strip(),
                payload.description,
                category_id,
                payload.source_module,
                payload.source_record_type,
                payload.source_record_id,
                payload.source_reference,
                payload.institution_id,
                payload.campus_id,
                payload.hostel_id,
                payload.building_or_location,
                creator_id,
                payload.assignment_mode,
                payload.assigned_user_id,
                payload.assigned_department_id,
                payload.assigned_role,
                payload.priority,
                initial_status,
                sla_policy_id,
                payload.scheduled_start_date or now.strftime("%Y-%m-%d %H:%M:%S"),
                due_date_str,
                req_evidence,
                req_verif,
                payload.workflow_instance_id
            ))
            task_id = cur.lastrowid

            # 4. Insert SLA execution record
            if sla_policy_id:
                cur.execute("""
                    INSERT INTO sla_execution_records (
                        task_id, sla_policy_id, sla_clock_started_at, response_deadline,
                        start_deadline, resolution_deadline
                    ) VALUES (?, ?, ?, ?, ?, ?);
                """, (
                    task_id,
                    sla_policy_id,
                    now.strftime("%Y-%m-%d %H:%M:%S"),
                    resp_deadline.strftime("%Y-%m-%d %H:%M:%S"),
                    start_deadline.strftime("%Y-%m-%d %H:%M:%S"),
                    res_deadline.strftime("%Y-%m-%d %H:%M:%S")
                ))

            # 5. Insert Primary Assignment
            if payload.assigned_user_id:
                cur.execute("""
                    INSERT INTO task_assignments (
                        task_id, assignee_type, user_id, is_primary, assigned_by_user_id
                    ) VALUES (?, 'User', ?, 1, ?);
                """, (task_id, payload.assigned_user_id, creator_id))

            elif payload.assigned_role:
                cur.execute("""
                    INSERT INTO task_assignments (
                        task_id, assignee_type, role_name, is_primary, assigned_by_user_id
                    ) VALUES (?, 'Role_Group', ?, 1, ?);
                """, (task_id, payload.assigned_role, creator_id))

            # 6. Insert Team Members if Team Assignment
            if payload.team_members:
                for member in payload.team_members:
                    # member can be a Pydantic DTO or dict
                    uid = member.user_id if hasattr(member, 'user_id') else member.get("user_id")
                    trole = member.team_role if hasattr(member, 'team_role') else member.get("team_role", "Supporting")
                    resp = member.responsibilities if hasattr(member, 'responsibilities') else member.get("responsibilities")
                    cur.execute("""
                        INSERT OR IGNORE INTO task_team_members (task_id, user_id, team_role, responsibilities)
                        VALUES (?, ?, ?, ?);
                    """, (task_id, uid, trole, resp))

            # 7. Checklists
            if payload.initial_checklists and len(payload.initial_checklists) > 0:
                cur.execute("""
                    INSERT INTO task_checklists (task_id, checklist_title, total_items)
                    VALUES (?, 'Standard Task Checklist', ?);
                """, (task_id, len(payload.initial_checklists)))
                chk_id = cur.lastrowid
                for idx, item_desc in enumerate(payload.initial_checklists, 1):
                    cur.execute("""
                        INSERT INTO task_checklist_items (checklist_id, task_id, item_order, description, is_mandatory)
                        VALUES (?, ?, ?, ?, 1);
                    """, (chk_id, task_id, idx, item_desc))

            # 8. Activity Event
            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'CREATED', ?, 'Task Created', ?);
            """, (task_id, creator_id, f"Task '{payload.title}' initiated with priority {payload.priority}"))

            conn.commit()

        # Trigger notification through Prompt 36 Notification Engine
        try:
            from backend.app.services.notification_service import NotificationService
            from backend.app.models.notification_dto import UnifiedNotificationDispatch
            recipients = [payload.assigned_user_id] if payload.assigned_user_id else [creator_id]
            prio_map = {"Critical": "Critical", "High": "High", "Medium": "Normal", "Low": "Low"}
            notif_prio = prio_map.get(payload.priority, "Normal")
            NotificationService.dispatch_notification(
                UnifiedNotificationDispatch(
                    event_code="BULK_BROADCAST_ALERT",
                    recipient_user_ids=recipients,
                    priority=notif_prio,
                    channels=["in_app"],
                    context_data={
                        "title": f"New Task Assigned: {payload.title}",
                        "message": f"Task {task_number} due by {due_date_str}."
                    }
                ),
                current_user
            )
        except Exception as e:
            logger.warning(f"Notification dispatch on task creation skipped: {e}")

        return cls.get_task(task_id)

    # -------------------------------------------------------------------------
    # D. Task Retrieval & Listing
    # -------------------------------------------------------------------------
    @classmethod
    def get_task(cls, task_identifier: Any) -> Dict[str, Any]:
        """Retrieve complete task details, SLA tracking, team members, checklists, dependencies, and history."""
        with get_db_connection() as conn:
            cur = conn.cursor()
            if isinstance(task_identifier, int) or (isinstance(task_identifier, str) and task_identifier.isdigit()):
                cur.execute("SELECT t.*, tc.category_name, tc.category_code, u.username as creator_username FROM task_records t JOIN task_categories tc ON tc.id = t.task_category_id JOIN users u ON u.id = t.creator_user_id WHERE t.id = ?;", (int(task_identifier),))
            else:
                cur.execute("SELECT t.*, tc.category_name, tc.category_code, u.username as creator_username FROM task_records t JOIN task_categories tc ON tc.id = t.task_category_id JOIN users u ON u.id = t.creator_user_id WHERE t.task_number = ?;", (str(task_identifier).strip(),))

            task = cur.fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Task record not found.")

            task_dict = dict(task)
            task_id = task_dict["id"]

            # SLA Execution details
            cur.execute("SELECT * FROM sla_execution_records WHERE task_id = ? ORDER BY id DESC LIMIT 1;", (task_id,))
            sla_rec = cur.fetchone()
            task_dict["sla_record"] = dict(sla_rec) if sla_rec else None

            # Assignments
            cur.execute("SELECT ta.*, u.username FROM task_assignments ta LEFT JOIN users u ON u.id = ta.user_id WHERE ta.task_id = ? ORDER BY ta.id DESC;", (task_id,))
            task_dict["assignments"] = [dict(r) for r in cur.fetchall()]

            # Team members
            cur.execute("SELECT tm.*, u.username, u.email FROM task_team_members tm JOIN users u ON u.id = tm.user_id WHERE tm.task_id = ?;", (task_id,))
            task_dict["team_members"] = [dict(r) for r in cur.fetchall()]

            # Checklists & Items
            cur.execute("SELECT * FROM task_checklists WHERE task_id = ?;", (task_id,))
            checklists = [dict(c) for c in cur.fetchall()]
            for chk in checklists:
                cur.execute("SELECT * FROM task_checklist_items WHERE checklist_id = ? ORDER BY item_order ASC;", (chk["id"],))
                chk["items"] = [dict(i) for i in cur.fetchall()]
            task_dict["checklists"] = checklists

            # Evidence references
            cur.execute("SELECT te.*, u.username as uploaded_by_username FROM task_evidence_references te JOIN users u ON u.id = te.uploaded_by_user_id WHERE te.task_id = ? ORDER BY te.id DESC;", (task_id,))
            task_dict["evidence"] = [dict(r) for r in cur.fetchall()]

            # Dependencies
            cur.execute("""
                SELECT td.*, tr.task_number as prereq_task_number, tr.title as prereq_title, tr.status as prereq_status
                FROM task_dependencies td
                JOIN task_records tr ON tr.id = td.prerequisite_task_id
                WHERE td.task_id = ?;
            """, (task_id,))
            task_dict["dependencies"] = [dict(r) for r in cur.fetchall()]

            # Comments
            cur.execute("SELECT tc.*, u.username as author_username FROM task_comments tc JOIN users u ON u.id = tc.author_user_id WHERE tc.task_id = ? ORDER BY tc.id ASC;", (task_id,))
            task_dict["comments"] = [dict(r) for r in cur.fetchall()]

            # Activity Events
            cur.execute("SELECT tae.*, u.username as actor_username FROM task_activity_events tae LEFT JOIN users u ON u.id = tae.actor_user_id WHERE tae.task_id = ? ORDER BY tae.id DESC;", (task_id,))
            task_dict["activity_timeline"] = [dict(r) for r in cur.fetchall()]

            # Verification record
            cur.execute("SELECT tv.*, u.username as verifier_username FROM task_verification_records tv JOIN users u ON u.id = tv.verifier_user_id WHERE tv.task_id = ? ORDER BY tv.id DESC LIMIT 1;", (task_id,))
            verif = cur.fetchone()
            if verif:
                v_dict = dict(verif)
                v_dict["decision"] = v_dict["verification_decision"]
                task_dict["verification"] = v_dict
            else:
                task_dict["verification"] = None

            return task_dict

    @classmethod
    def list_tasks(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List operational tasks with multi-attribute filtering, scope enforcement, and overdue tags."""
        with get_db_connection() as conn:
            cur = conn.cursor()
            query = """
                SELECT t.*, tc.category_name, tc.category_code, u.username as assigned_username
                FROM task_records t
                JOIN task_categories tc ON tc.id = t.task_category_id
                LEFT JOIN users u ON u.id = t.assigned_user_id
                WHERE 1=1
            """
            params: List[Any] = []

            if filters.get("status"):
                query += " AND t.status = ?"
                params.append(filters["status"])

            if filters.get("priority"):
                query += " AND t.priority = ?"
                params.append(filters["priority"])

            if filters.get("category_code"):
                query += " AND LOWER(tc.category_code) = LOWER(?)"
                params.append(filters["category_code"])

            if filters.get("source_module"):
                query += " AND t.source_module = ?"
                params.append(filters["source_module"])

            if filters.get("assigned_user_id"):
                query += " AND (t.assigned_user_id = ? OR t.id IN (SELECT task_id FROM task_team_members WHERE user_id = ?))"
                params.extend([filters["assigned_user_id"], filters["assigned_user_id"]])

            if filters.get("hostel_id"):
                query += " AND t.hostel_id = ?"
                params.append(filters["hostel_id"])

            if filters.get("overdue_only"):
                query += " AND t.due_date < CURRENT_TIMESTAMP AND t.status NOT IN ('Completed', 'Verified', 'Closed', 'Cancelled')"

            query += " ORDER BY t.id DESC LIMIT 100;"
            cur.execute(query, tuple(params))
            return [dict(r) for r in cur.fetchall()]

    # -------------------------------------------------------------------------
    # E. Lifecycle State Transitions & Work Execution
    # -------------------------------------------------------------------------
    @classmethod
    def transition_status(cls, task_id: int, payload: TaskStatusTransitionDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Perform verified status transition with prerequisite and mandatory evidence validation."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        new_status = payload.new_status.strip()

        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            task = cur.fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Task not found.")

            prev_status = task["status"]

            # If already in terminal state
            if prev_status in ("Closed", "Cancelled") and new_status != "Reopened":
                raise HTTPException(status_code=400, detail=f"Cannot transition finalized task from '{prev_status}'.")

            # Check Prerequisites if starting work
            if new_status == "In_Progress":
                cur.execute("""
                    SELECT td.*, tr.task_number, tr.status
                    FROM task_dependencies td
                    JOIN task_records tr ON tr.id = td.prerequisite_task_id
                    WHERE td.task_id = ? AND td.is_blocking = 1 AND td.override_at IS NULL;
                """, (task_id,))
                blockers = cur.fetchall()
                for b in blockers:
                    if b["status"] not in ("Completed", "Verified", "Closed"):
                        raise HTTPException(
                            status_code=400,
                            detail=f"Task start blocked: Prerequisite task {b['task_number']} is in '{b['status']}' state."
                        )

            # Check Evidence & Mandatory Checklists if completing work
            if new_status in ("Completed", "Awaiting_Verification"):
                if task["requires_evidence"]:
                    cur.execute("SELECT COUNT(*) as ev_cnt FROM task_evidence_references WHERE task_id = ?;", (task_id,))
                    if cur.fetchone()["ev_cnt"] == 0:
                        raise HTTPException(
                            status_code=400,
                            detail="Mandatory Completion Evidence Missing: Task category requires at least one uploaded document/photo."
                        )

                # Check uncompleted mandatory checklist items
                cur.execute("""
                    SELECT COUNT(*) as uncompleted_mandatory
                    FROM task_checklist_items
                    WHERE task_id = ? AND is_mandatory = 1 AND is_completed = 0;
                """, (task_id,))
                if cur.fetchone()["uncompleted_mandatory"] > 0:
                    raise HTTPException(
                        status_code=400,
                        detail="Checklist Incomplete: All mandatory checklist items must be completed before submission."
                    )

            # Manage SLA pause / resume
            if new_status in ("On_Hold", "Awaiting_Information"):
                valid_reasons = ('On_Hold', 'Awaiting_Information', 'Awaiting_Approval', 'Material_Shortage', 'Vendor_Delay', 'Authorized_Administrative_Pause')
                pause_reason_val = "On_Hold"
                if payload.reason in valid_reasons:
                    pause_reason_val = payload.reason
                elif new_status == "Awaiting_Information":
                    pause_reason_val = "Awaiting_Information"
                elif payload.reason and ("vendor" in payload.reason.lower() or "part" in payload.reason.lower()):
                    pause_reason_val = "Vendor_Delay"

                cur.execute("""
                    INSERT INTO sla_pause_history (task_id, pause_reason, paused_by_user_id)
                    VALUES (?, ?, ?);
                """, (task_id, pause_reason_val, actor_id))

            elif prev_status in ("On_Hold", "Awaiting_Information") and new_status in ("In_Progress", "Accepted"):
                cur.execute("""
                    SELECT * FROM sla_pause_history
                    WHERE task_id = ? AND resumed_at IS NULL
                    ORDER BY id DESC LIMIT 1;
                """, (task_id,))
                active_pause = cur.fetchone()
                if active_pause:
                    paused_at_dt = datetime.strptime(active_pause["paused_at"], "%Y-%m-%d %H:%M:%S") if " " in str(active_pause["paused_at"]) else datetime.now()
                    now_dt = datetime.now()
                    duration_sec = int((now_dt - paused_at_dt).total_seconds())
                    cur.execute("""
                        UPDATE sla_pause_history
                        SET resumed_at = CURRENT_TIMESTAMP, pause_duration_seconds = ?, resumed_by_user_id = ?
                        WHERE id = ?;
                    """, (duration_sec, actor_id, active_pause["id"]))

                    cur.execute("""
                        UPDATE sla_execution_records
                        SET total_paused_seconds = total_paused_seconds + ?
                        WHERE task_id = ?;
                    """, (duration_sec, task_id))

            # Update completion timestamp
            completed_at_val = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if new_status in ("Completed", "Awaiting_Verification") else task["completed_at"]
            verified_at_val = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if new_status == "Verified" else task["verified_at"]
            closed_at_val = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if new_status == "Closed" else task["closed_at"]

            # If task requires independent verification, transition Completed to Awaiting_Verification
            actual_new_status = new_status
            if new_status == "Completed" and task["requires_verification"]:
                actual_new_status = "Awaiting_Verification"

            cur.execute("""
                UPDATE task_records
                SET status = ?, completed_at = ?, verified_at = ?, closed_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (actual_new_status, completed_at_val, verified_at_val, closed_at_val, task_id))

            # Record status history
            cur.execute("""
                INSERT INTO task_status_history (task_id, from_status, to_status, actor_user_id, reason, supporting_evidence_ref)
                VALUES (?, ?, ?, ?, ?, ?);
            """, (task_id, prev_status, actual_new_status, actor_id, payload.reason, payload.supporting_evidence_ref))

            # Record activity event
            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'STATUS_CHANGE', ?, ?, ?);
            """, (task_id, actor_id, f"Status changed to {actual_new_status}", payload.reason or f"Transition from {prev_status} to {actual_new_status}"))

            conn.commit()

        return cls.get_task(task_id)

    @classmethod
    def accept_task(cls, task_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Acknowledge and accept assigned task, recording response SLA metric."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            task = cur.fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Task not found.")

            now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cur.execute("""
                UPDATE task_records
                SET status = 'Accepted', acknowledged_at = COALESCE(acknowledged_at, ?), accepted_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (now_str, now_str, task_id))

            # Update SLA response seconds
            cur.execute("SELECT * FROM sla_execution_records WHERE task_id = ?;", (task_id,))
            sla_rec = cur.fetchone()
            if sla_rec:
                clock_started = datetime.strptime(sla_rec["sla_clock_started_at"], "%Y-%m-%d %H:%M:%S") if " " in str(sla_rec["sla_clock_started_at"]) else datetime.now()
                resp_seconds = int((datetime.now() - clock_started).total_seconds())
                cur.execute("UPDATE sla_execution_records SET actual_response_seconds = ? WHERE id = ?;", (resp_seconds, sla_rec["id"]))

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'ACCEPTED', ?, 'Assignment Accepted', 'Assignee formally accepted task responsibility.');
            """, (task_id, actor_id))

            conn.commit()

        return cls.get_task(task_id)

    @classmethod
    def decline_task(cls, task_id: int, payload: TaskDeclineDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Decline task assignment with justification and return to supervisor/unassigned queue."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            task = cur.fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Task not found.")

            cur.execute("""
                UPDATE task_assignments
                SET status = 'Declined', declined_reason = ?, declined_at = CURRENT_TIMESTAMP
                WHERE task_id = ? AND user_id = ? AND status = 'Active';
            """, (payload.reason, task_id, actor_id))

            cur.execute("""
                UPDATE task_records
                SET status = 'Open', assigned_user_id = NULL, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (task_id,))

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'DECLINED', ?, 'Assignment Declined', ?);
            """, (task_id, actor_id, f"Declined: {payload.reason}"))

            conn.commit()

        return cls.get_task(task_id)

    @classmethod
    def start_work(cls, task_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Start task execution, validating all dependency prerequisites."""
        return cls.transition_status(task_id, TaskStatusTransitionDTO(new_status="In_Progress", reason="Work commenced by assignee"), current_user)

    @classmethod
    def update_progress(cls, task_id: int, payload: TaskProgressDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update task completion percentage and record activity log."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Task not found.")

            cur.execute("""
                UPDATE task_records
                SET progress_percentage = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (payload.progress_percentage, task_id))

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'PROGRESS_UPDATED', ?, 'Progress Updated', ?);
            """, (task_id, actor_id, f"Progress updated to {payload.progress_percentage}%: {payload.remarks or 'Ongoing execution'}"))

            conn.commit()

        return cls.get_task(task_id)

    # -------------------------------------------------------------------------
    # F. Controlled Reassignment
    # -------------------------------------------------------------------------
    @classmethod
    def reassign_task(cls, task_id: int, payload: TaskReassignmentDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Controlled task reassignment preserving historical assignments and workload."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            task = cur.fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Task not found.")

            # Deactivate active assignments
            cur.execute("""
                UPDATE task_assignments
                SET status = 'Reassigned'
                WHERE task_id = ? AND status = 'Active';
            """, (task_id,))

            new_user_id = payload.new_assigned_user_id
            new_role = payload.new_assigned_role

            cur.execute("""
                UPDATE task_records
                SET assigned_user_id = ?, assigned_role = ?, status = 'Assigned', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (new_user_id, new_role, task_id))

            # Record new assignment
            cur.execute("""
                INSERT INTO task_assignments (
                    task_id, assignee_type, user_id, role_name, is_primary, assignment_reason, assigned_by_user_id
                ) VALUES (?, ?, ?, ?, 1, ?, ?);
            """, (task_id, "User" if new_user_id else "Role_Group", new_user_id, new_role, payload.reason, actor_id))

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'REASSIGNED', ?, 'Task Reassigned', ?);
            """, (task_id, actor_id, f"Reassigned to user {new_user_id or new_role}: {payload.reason}"))

            conn.commit()

        return cls.get_task(task_id)

    # -------------------------------------------------------------------------
    # G. Checklists & Evidence
    # -------------------------------------------------------------------------
    @classmethod
    def update_checklist_item(cls, item_id: int, payload: TaskChecklistItemUpdateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Check or uncheck checklist item, updating parent checklist completed count."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_checklist_items WHERE id = ?;", (item_id,))
            item = cur.fetchone()
            if not item:
                raise HTTPException(status_code=404, detail="Checklist item not found.")

            completed_at_val = datetime.now().strftime("%Y-%m-%d %H:%M:%S") if payload.is_completed else None
            completed_by = actor_id if payload.is_completed else None

            cur.execute("""
                UPDATE task_checklist_items
                SET is_completed = ?, completed_by_user_id = ?, completed_at = ?, remarks = ?, evidence_reference = ?
                WHERE id = ?;
            """, (1 if payload.is_completed else 0, completed_by, completed_at_val, payload.remarks, payload.evidence_reference, item_id))

            # Recalculate parent checklist total
            chk_id = item["checklist_id"]
            cur.execute("SELECT COUNT(*) as comp_cnt FROM task_checklist_items WHERE checklist_id = ? AND is_completed = 1;", (chk_id,))
            comp_cnt = cur.fetchone()["comp_cnt"]
            cur.execute("UPDATE task_checklists SET completed_items = ? WHERE id = ?;", (comp_cnt, chk_id))

            conn.commit()

        return {"item_id": item_id, "is_completed": payload.is_completed, "completed_items": comp_cnt}

    @classmethod
    def upload_evidence(cls, task_id: int, payload: TaskEvidenceUploadDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Attach completion evidence (photo, document, inspection sheet) to task."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Task not found.")

            cur.execute("""
                INSERT INTO task_evidence_references (
                    task_id, evidence_type, file_name, file_url, file_size_bytes, mime_type,
                    document_management_id, description, uploaded_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                task_id,
                payload.evidence_type,
                payload.file_name.strip(),
                payload.file_url.strip(),
                payload.file_size_bytes,
                payload.mime_type,
                payload.document_management_id,
                payload.description,
                actor_id
            ))
            ev_id = cur.lastrowid

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'EVIDENCE_SUBMITTED', ?, 'Evidence Attached', ?);
            """, (task_id, actor_id, f"Uploaded {payload.evidence_type}: {payload.file_name}"))

            conn.commit()

        return {"evidence_id": ev_id, "task_id": task_id, "file_name": payload.file_name}

    # -------------------------------------------------------------------------
    # H. Task Dependencies with Anti-Circular Validation
    # -------------------------------------------------------------------------
    @classmethod
    def add_dependency(cls, task_id: int, payload: TaskDependencyCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Establish task dependency with strict directed acyclic graph (DAG) cycle detection."""
        prereq_id = payload.prerequisite_task_id
        if task_id == prereq_id:
            raise HTTPException(status_code=400, detail="A task cannot depend on itself.")

        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id FROM task_records WHERE id = ?;", (task_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Target task not found.")

            cur.execute("SELECT id FROM task_records WHERE id = ?;", (prereq_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Prerequisite task not found.")

            # Cycle Check: Traverse prerequisites of prereq_id to see if task_id is reachable
            visited = set()
            queue = [prereq_id]
            while queue:
                curr = queue.pop(0)
                if curr == task_id:
                    raise HTTPException(
                        status_code=400,
                        detail="Circular task dependency detected. Cannot create dependency loop."
                    )
                if curr not in visited:
                    visited.add(curr)
                    cur.execute("SELECT prerequisite_task_id FROM task_dependencies WHERE task_id = ?;", (curr,))
                    for r in cur.fetchall():
                        queue.append(r["prerequisite_task_id"])

            cur.execute("""
                INSERT OR IGNORE INTO task_dependencies (task_id, prerequisite_task_id, dependency_type, is_blocking)
                VALUES (?, ?, ?, ?);
            """, (task_id, prereq_id, payload.dependency_type, 1 if payload.is_blocking else 0))

            conn.commit()

        return {"task_id": task_id, "prerequisite_task_id": prereq_id, "status": "Linked"}

    @classmethod
    def override_dependency(cls, task_id: int, prereq_id: int, payload: TaskDependencyOverrideDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Authorized supervisor override of a blocking task dependency."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                UPDATE task_dependencies
                SET override_reason = ?, override_by_user_id = ?, override_at = CURRENT_TIMESTAMP
                WHERE task_id = ? AND prerequisite_task_id = ?;
            """, (payload.override_reason, actor_id, task_id, prereq_id))

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'DEPENDENCY_OVERRIDE', ?, 'Dependency Overridden', ?);
            """, (task_id, actor_id, f"Overrode prerequisite {prereq_id}: {payload.override_reason}"))

            conn.commit()

        return {"task_id": task_id, "prerequisite_task_id": prereq_id, "status": "Overridden"}

    # -------------------------------------------------------------------------
    # I. Completion Verification (Separation of Duties)
    # -------------------------------------------------------------------------
    @classmethod
    def verify_completion(cls, task_id: int, payload: TaskVerificationDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Independent verification of completed work with strict SoD checks."""
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        roles = current_user.get("roles", [])
        verifier_role = roles[0] if roles else "Supervisor"

        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM task_records WHERE id = ?;", (task_id,))
            task = cur.fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Task not found.")

            # SoD Check: Creator or primary worker cannot independently verify their own task
            if actor_id == task["creator_user_id"] or actor_id == task["assigned_user_id"]:
                is_super_admin = any(r in (1, "super_admin", "Super Admin") for r in roles)
                if not is_super_admin:
                    raise HTTPException(
                        status_code=403,
                        detail="SoD Violation: Task creator or assignee cannot independently verify their own work."
                    )

            decision = payload.decision
            if decision == "Verified_Approved":
                new_status = "Verified"
                cur.execute("UPDATE task_records SET status = 'Verified', verified_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (task_id,))
            elif decision == "Requires_Rework":
                new_status = "Reopened"
                cur.execute("UPDATE task_records SET status = 'Reopened', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (task_id,))
            else:
                new_status = "Awaiting_Information"
                cur.execute("UPDATE task_records SET status = 'Awaiting_Information', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (task_id,))

            cur.execute("""
                INSERT INTO task_verification_records (
                    task_id, verifier_user_id, verifier_role, verification_decision, quality_rating, notes
                ) VALUES (?, ?, ?, ?, ?, ?);
            """, (task_id, actor_id, str(verifier_role), decision, payload.quality_rating, payload.notes))

            cur.execute("""
                INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                VALUES (?, 'VERIFIED', ?, 'Task Verification Decision', ?);
            """, (task_id, actor_id, f"Verification: {decision} by {verifier_role} - {payload.notes or 'Standard signoff'}"))

            conn.commit()

        return cls.get_task(task_id)

    # -------------------------------------------------------------------------
    # J. Comments & Blocker Reporting
    # -------------------------------------------------------------------------
    @classmethod
    def add_comment(cls, task_id: int, payload: TaskCommentDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        actor_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id FROM task_records WHERE id = ?;", (task_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Task not found.")

            cur.execute("""
                INSERT INTO task_comments (task_id, author_user_id, comment_text, is_internal, is_blocker_report)
                VALUES (?, ?, ?, ?, ?);
            """, (task_id, actor_id, payload.comment_text, 1 if payload.is_internal else 0, 1 if payload.is_blocker_report else 0))
            comment_id = cur.lastrowid

            if payload.is_blocker_report:
                cur.execute("UPDATE task_records SET status = 'Blocked', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (task_id,))
                cur.execute("""
                    INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                    VALUES (?, 'BLOCKER_REPORTED', ?, 'Blocker Reported', ?);
                """, (task_id, actor_id, f"Work blocked: {payload.comment_text}"))

            conn.commit()

        return {"comment_id": comment_id, "task_id": task_id, "is_blocker": payload.is_blocker_report}

    # -------------------------------------------------------------------------
    # K. Recurring Task Engine
    # -------------------------------------------------------------------------
    @classmethod
    def create_recurring_definition(cls, payload: RecurringTaskCreateDTO, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT id FROM task_categories WHERE LOWER(category_code) = LOWER(?);", (payload.category_code.strip(),))
            cat = cur.fetchone()
            if not cat:
                raise HTTPException(status_code=400, detail="Invalid task category code.")

            sla_id = None
            if payload.sla_policy_code:
                cur.execute("SELECT id FROM sla_policies WHERE policy_code = ?;", (payload.sla_policy_code.strip(),))
                sla = cur.fetchone()
                if sla:
                    sla_id = sla["id"]

            cur.execute("""
                INSERT INTO recurring_task_definitions (
                    recurrence_code, title, description, task_category_id, source_module,
                    frequency, interval_value, days_of_week, day_of_month, start_date, end_date,
                    scheduled_time, assignment_mode, assigned_role, assigned_user_id,
                    assigned_department_id, hostel_id, sla_policy_id, next_generation_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.recurrence_code.strip(),
                payload.title.strip(),
                payload.description,
                cat["id"],
                payload.source_module,
                payload.frequency,
                payload.interval_value,
                payload.days_of_week,
                payload.day_of_month,
                payload.start_date,
                payload.end_date,
                payload.scheduled_time,
                payload.assignment_mode,
                payload.assigned_role,
                payload.assigned_user_id,
                payload.assigned_department_id,
                payload.hostel_id,
                sla_id,
                payload.start_date
            ))
            rec_id = cur.lastrowid
            conn.commit()

        return {"id": rec_id, "recurrence_code": payload.recurrence_code, "status": "Active"}

    @classmethod
    def generate_recurring_tasks(cls) -> List[Dict[str, Any]]:
        """Idempotently trigger and generate scheduled recurring tasks."""
        today_str = datetime.now().strftime("%Y-%m-%d")
        generated: List[Dict[str, Any]] = []

        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("""
                SELECT r.*, tc.category_code
                FROM recurring_task_definitions r
                JOIN task_categories tc ON tc.id = r.task_category_id
                WHERE r.is_active = 1
                  AND r.start_date <= ?
                  AND (r.end_date IS NULL OR r.end_date >= ?)
                  AND (r.last_generated_at IS NULL OR DATE(r.last_generated_at) < ?);
            """, (today_str, today_str, today_str))

            defs = cur.fetchall()
            for r_def in defs:
                now = datetime.now()
                task_number = f"TSK-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
                due_date_str = (now + timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")

                cur.execute("""
                    INSERT INTO task_records (
                        task_number, title, description, task_category_id, source_module,
                        creator_user_id, assignment_mode, assigned_user_id, assigned_role,
                        priority, status, scheduled_start_date, due_date, is_recurring, recurring_task_id
                    ) VALUES (?, ?, ?, ?, ?, 1, ?, ?, ?, 'Medium', 'Assigned', ?, ?, 1, ?);
                """, (
                    task_number,
                    r_def["title"],
                    r_def["description"],
                    r_def["task_category_id"],
                    r_def["source_module"],
                    r_def["assignment_mode"],
                    r_def["assigned_user_id"],
                    r_def["assigned_role"],
                    now.strftime("%Y-%m-%d %H:%M:%S"),
                    due_date_str,
                    r_def["id"]
                ))
                new_task_id = cur.lastrowid

                # Update definition last_generated_at
                cur.execute("""
                    UPDATE recurring_task_definitions
                    SET last_generated_at = ?
                    WHERE id = ?;
                """, (now.strftime("%Y-%m-%d %H:%M:%S"), r_def["id"]))

                generated.append({"task_id": new_task_id, "task_number": task_number, "recurrence_code": r_def["recurrence_code"]})

            conn.commit()

        return generated

    # -------------------------------------------------------------------------
    # L. Escalation & Breach Evaluation Engine
    # -------------------------------------------------------------------------
    @classmethod
    def evaluate_sla_and_escalate(cls) -> List[Dict[str, Any]]:
        """Identify overdue tasks and trigger configured escalation chains."""
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        escalations: List[Dict[str, Any]] = []

        with get_db_connection() as conn:
            cur = conn.cursor()
            # Find active tasks with breached resolution deadlines
            cur.execute("""
                SELECT t.id as task_id, t.task_number, t.title, t.priority,
                       s.id as sla_rec_id, s.resolution_deadline, s.sla_policy_id
                FROM task_records t
                JOIN sla_execution_records s ON s.task_id = t.id
                WHERE t.status NOT IN ('Completed', 'Verified', 'Closed', 'Cancelled')
                  AND s.resolution_deadline < ?
                  AND s.is_resolution_breached = 0;
            """, (now_str,))

            breached_tasks = cur.fetchall()
            for b in breached_tasks:
                task_id = b["task_id"]
                # Mark breach in SLA record
                cur.execute("""
                    UPDATE sla_execution_records
                    SET is_resolution_breached = 1, resolution_breach_at = CURRENT_TIMESTAMP, breach_reason = 'Resolution target deadline elapsed'
                    WHERE id = ?;
                """, (b["sla_rec_id"],))

                # Look up matching escalation policy
                cur.execute("""
                    SELECT * FROM escalation_policies
                    WHERE (sla_policy_id = ? OR sla_policy_id IS NULL)
                      AND trigger_event = 'Deadline_Breached'
                      AND is_active = 1
                    ORDER BY escalation_level ASC LIMIT 1;
                """, (b["sla_policy_id"],))
                esc_pol = cur.fetchone()

                level = esc_pol["escalation_level"] if esc_pol else 3
                target_role = esc_pol["target_role"] if esc_pol else "hostel_admin"
                target_user = esc_pol["target_user_id"] if esc_pol else None

                cur.execute("""
                    INSERT INTO escalation_records (
                        task_id, escalation_policy_id, escalation_level, trigger_reason,
                        escalated_to_role, escalated_to_user_id
                    ) VALUES (?, ?, ?, 'Resolution deadline breached', ?, ?);
                """, (task_id, esc_pol["id"] if esc_pol else None, level, target_role, target_user))

                cur.execute("""
                    INSERT INTO task_activity_events (task_id, event_type, actor_user_id, title, description)
                    VALUES (?, 'ESCALATED', 1, 'Task Escalated', ?);
                """, (task_id, f"Escalated to {target_role} (Level {level}) due to SLA breach"))

                escalations.append({
                    "task_id": task_id,
                    "task_number": b["task_number"],
                    "escalation_level": level,
                    "target_role": target_role
                })

            conn.commit()

        return escalations

    # -------------------------------------------------------------------------
    # M. Dashboards, Workload & Analytics
    # -------------------------------------------------------------------------
    @classmethod
    def get_dashboard_metrics(cls, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate real-time task KPIs, workload distributions, and SLA compliance."""
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        with get_db_connection() as conn:
            cur = conn.cursor()

            cur.execute("SELECT COUNT(*) as total_tasks FROM task_records;")
            total_tasks = cur.fetchone()["total_tasks"]

            cur.execute("SELECT COUNT(*) as open_tasks FROM task_records WHERE status IN ('Open', 'Assigned', 'Accepted', 'In_Progress');")
            open_tasks = cur.fetchone()["open_tasks"]

            cur.execute("SELECT COUNT(*) as completed_tasks FROM task_records WHERE status IN ('Completed', 'Verified', 'Closed');")
            completed_tasks = cur.fetchone()["completed_tasks"]

            cur.execute("SELECT COUNT(*) as overdue_tasks FROM task_records WHERE due_date < CURRENT_TIMESTAMP AND status NOT IN ('Completed', 'Verified', 'Closed', 'Cancelled');")
            overdue_tasks = cur.fetchone()["overdue_tasks"]

            cur.execute("SELECT COUNT(*) as my_tasks FROM task_records WHERE (assigned_user_id = ? OR id IN (SELECT task_id FROM task_team_members WHERE user_id = ?)) AND status NOT IN ('Closed', 'Cancelled');", (user_id, user_id))
            my_tasks = cur.fetchone()["my_tasks"]

            cur.execute("SELECT COUNT(*) as awaiting_verification FROM task_records WHERE status = 'Awaiting_Verification';")
            awaiting_verif = cur.fetchone()["awaiting_verification"]

            # SLA Compliance %
            cur.execute("SELECT COUNT(*) as total_sla, SUM(CASE WHEN is_resolution_breached = 0 THEN 1 ELSE 0 END) as compliant_sla FROM sla_execution_records;")
            sla_stats = cur.fetchone()
            t_sla = sla_stats["total_sla"] or 0
            c_sla = sla_stats["compliant_sla"] or 0
            compliance_pct = round((c_sla / t_sla * 100), 1) if t_sla > 0 else 100.0

            # Priority breakdown
            cur.execute("SELECT priority, COUNT(*) as cnt FROM task_records WHERE status NOT IN ('Closed', 'Cancelled') GROUP BY priority;")
            priority_dist = {r["priority"]: r["cnt"] for r in cur.fetchall()}

            # Category breakdown
            cur.execute("""
                SELECT tc.category_name, COUNT(t.id) as cnt
                FROM task_records t
                JOIN task_categories tc ON tc.id = t.task_category_id
                WHERE t.status NOT IN ('Closed', 'Cancelled')
                GROUP BY tc.category_name;
            """)
            category_dist = {r["category_name"]: r["cnt"] for r in cur.fetchall()}

            return {
                "total_tasks": total_tasks,
                "open_tasks": open_tasks,
                "completed_tasks": completed_tasks,
                "overdue_tasks": overdue_tasks,
                "my_tasks": my_tasks,
                "awaiting_verification": awaiting_verif,
                "sla_compliance_percent": compliance_pct,
                "priority_distribution": priority_dist,
                "category_distribution": category_dist
            }

    @classmethod
    def get_task_report(cls, report_type: str, current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate structured analytical reports across tasks, SLAs, workloads, and escalations."""
        with get_db_connection() as conn:
            cur = conn.cursor()
            if report_type == "overdue_tasks":
                cur.execute("""
                    SELECT t.task_number, t.title, t.priority, t.status, t.due_date, tc.category_name, u.username as assignee
                    FROM task_records t
                    JOIN task_categories tc ON tc.id = t.task_category_id
                    LEFT JOIN users u ON u.id = t.assigned_user_id
                    WHERE t.due_date < CURRENT_TIMESTAMP AND t.status NOT IN ('Completed', 'Verified', 'Closed', 'Cancelled')
                    ORDER BY t.due_date ASC;
                """)
                return [dict(r) for r in cur.fetchall()]

            elif report_type == "sla_breaches":
                cur.execute("""
                    SELECT t.task_number, t.title, s.resolution_deadline, s.resolution_breach_at, s.breach_reason, tc.category_name
                    FROM sla_execution_records s
                    JOIN task_records t ON t.id = s.task_id
                    JOIN task_categories tc ON tc.id = t.task_category_id
                    WHERE s.is_resolution_breached = 1
                    ORDER BY s.resolution_breach_at DESC;
                """)
                return [dict(r) for r in cur.fetchall()]

            elif report_type == "employee_workload":
                cur.execute("""
                    SELECT u.id as user_id, u.username, u.email,
                           COUNT(t.id) as active_tasks_count,
                           SUM(CASE WHEN t.priority = 'Critical' THEN 1 ELSE 0 END) as critical_tasks,
                           SUM(CASE WHEN t.due_date < CURRENT_TIMESTAMP THEN 1 ELSE 0 END) as overdue_tasks
                    FROM users u
                    LEFT JOIN task_records t ON t.assigned_user_id = u.id AND t.status NOT IN ('Closed', 'Cancelled')
                    WHERE u.is_active = 1
                    GROUP BY u.id
                    HAVING active_tasks_count > 0
                    ORDER BY active_tasks_count DESC;
                """)
                return [dict(r) for r in cur.fetchall()]

            elif report_type == "verification_queue":
                cur.execute("""
                    SELECT t.task_number, t.title, t.priority, t.completed_at, tc.category_name, u.username as worker
                    FROM task_records t
                    JOIN task_categories tc ON tc.id = t.task_category_id
                    LEFT JOIN users u ON u.id = t.assigned_user_id
                    WHERE t.status = 'Awaiting_Verification'
                    ORDER BY t.completed_at ASC;
                """)
                return [dict(r) for r in cur.fetchall()]

            else:
                # Default general task register report
                cur.execute("""
                    SELECT t.task_number, t.title, t.priority, t.status, t.due_date, tc.category_name, u.username as assignee
                    FROM task_records t
                    JOIN task_categories tc ON tc.id = t.task_category_id
                    LEFT JOIN users u ON u.id = t.assigned_user_id
                    ORDER BY t.id DESC LIMIT 100;
                """)
                return [dict(r) for r in cur.fetchall()]
