"""Department Operations & Administration Service for SA-04.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Reduce Response Time (< 10ms SLA), Poka-Yoke Maker-Checker Isolation, Zero-Defect Delivery
"""

from datetime import datetime, timedelta, timezone
import json
import sqlite3
import time
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from backend.app.models.department_operations_dto import (
    DepartmentAnnouncementCreate,
    DepartmentAnnouncementResponse,
    DepartmentApprovalCreate,
    DepartmentApprovalDecision,
    DepartmentApprovalListResponse,
    DepartmentApprovalResponse,
    DepartmentCommandCenterSummary,
    DepartmentDocumentCreate,
    DepartmentDocumentResponse,
    DepartmentMeetingCreate,
    DepartmentMeetingResponse,
    DepartmentMeetingUpdate,
    DepartmentRequestCreate,
    DepartmentRequestListResponse,
    DepartmentRequestResponse,
    DepartmentRequestUpdate,
    DepartmentResourceCreate,
    DepartmentResourceResponse,
    DepartmentResourceUpdate,
    DepartmentSLAPolicyCreate,
    DepartmentSLAPolicyResponse,
    DepartmentTaskCommentCreate,
    DepartmentTaskCommentResponse,
    DepartmentTaskCreate,
    DepartmentTaskListResponse,
    DepartmentTaskResponse,
    DepartmentTaskUpdate,
)
from backend.app.services.cache_invalidation import CacheInvalidator
from backend.app.utils.logger import logger


class DepartmentOperationsService:
    """Enterprise Operational Engine for SA-04: Tasks, Workflows, Service Desk, SLA, Meetings & Resources."""

    @staticmethod
    def _log_audit(
        conn: sqlite3.Connection,
        user_id: Optional[int],
        username: Optional[str],
        action: str,
        entity_name: str,
        entity_id: Any,
        details: str,
        latency_ms: float = 0.5,
    ) -> None:
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (user_id, username or "system", action, entity_name, str(entity_id), details, latency_ms),
            )
            conn.commit()
        except Exception as e:
            logger.warning(f"Failed to record operational audit log: {e}")

    # =============================================================
    # Domain 1: Command Center Aggregation Cockpit
    # =============================================================

    @classmethod
    def get_command_center_summary(cls, conn: sqlite3.Connection, dept_id: int) -> DepartmentCommandCenterSummary:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT d.id, d.code, d.name, d.category, d.status,
                   CASE WHEN uh.id IS NOT NULL THEN (uh.first_name || ' ' || uh.last_name) ELSE NULL END AS head_name
            FROM departments d
            LEFT JOIN users uh ON d.head_user_id = uh.id
            WHERE d.id = ?;
            """,
            (dept_id,),
        )
        dept = cursor.fetchone()
        if not dept:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # 1. Active staff count
        cursor.execute("SELECT COUNT(*) FROM department_employee_assignments WHERE department_id = ? AND status = 'Active';", (dept_id,))
        staff_cnt = cursor.fetchone()[0]

        # 2. Tasks telemetry
        cursor.execute(
            """
            SELECT 
                COUNT(*) AS total_open,
                SUM(CASE WHEN priority = 'Urgent' THEN 1 ELSE 0 END) AS urgent_cnt,
                SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS comp_cnt,
                SUM(CASE WHEN status = 'Completed' AND completed_at IS NOT NULL AND due_date IS NOT NULL AND completed_at > due_date THEN 1 ELSE 0 END) AS overdue_comp_cnt
            FROM department_tasks
            WHERE department_id = ? AND status NOT IN ('Completed', 'Cancelled', 'Rejected');
            """,
            (dept_id,),
        )
        task_open_row = cursor.fetchone()
        open_tasks = task_open_row["total_open"] or 0
        urgent_tasks = task_open_row["urgent_cnt"] or 0

        # Completed tasks count for SLA
        cursor.execute(
            """
            SELECT 
                COUNT(*) AS total_comp,
                SUM(CASE WHEN completed_at IS NOT NULL AND due_date IS NOT NULL AND completed_at > due_date THEN 1 ELSE 0 END) AS overdue_cnt
            FROM department_tasks
            WHERE department_id = ? AND status = 'Completed';
            """,
            (dept_id,),
        )
        task_comp_row = cursor.fetchone()
        comp_tasks = task_comp_row["total_comp"] or 0
        overdue_comp = task_comp_row["overdue_cnt"] or 0

        if comp_tasks > 0:
            on_time = max(0, comp_tasks - overdue_comp)
            sla_rate = round((on_time / comp_tasks) * 100.0, 1)
        else:
            sla_rate = 100.0

        # 3. Pending approvals
        cursor.execute("SELECT COUNT(*) FROM department_approvals WHERE department_id = ? AND status = 'Pending';", (dept_id,))
        pending_appr = cursor.fetchone()[0]

        # 4. Open service desk requests
        cursor.execute(
            """
            SELECT COUNT(*) FROM department_requests
            WHERE receiving_department_id = ? AND status NOT IN ('Resolved', 'Verified', 'Closed', 'Rejected');
            """,
            (dept_id,),
        )
        open_requests = cursor.fetchone()[0]

        # 5. Active announcements
        cursor.execute("SELECT COUNT(*) FROM department_announcements WHERE department_id = ? AND is_active = 1;", (dept_id,))
        active_ann = cursor.fetchone()[0]

        # 6. Resources count
        cursor.execute("SELECT COUNT(*) FROM department_resources WHERE department_id = ? AND is_active = 1;", (dept_id,))
        res_cnt = cursor.fetchone()[0]

        # 7. Upcoming meetings
        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute(
            """
            SELECT COUNT(*) FROM department_meetings
            WHERE department_id = ? AND status = 'Scheduled' AND scheduled_at >= ?;
            """,
            (dept_id, today_str),
        )
        meetings_cnt = cursor.fetchone()[0]

        # 8. Budget telemetry (synthetic/baseline demonstration metrics in paise)
        # 10,00,000 INR = 100000000 paise base allocation per department
        base_budget_paise = 100000000
        # Calculate expenditure from completed tasks and active resources
        expended_paise = min(base_budget_paise, (comp_tasks * 2500000) + (res_cnt * 1500000))
        util_pct = round((expended_paise / base_budget_paise) * 100.0, 1) if base_budget_paise > 0 else 0.0

        elapsed_ms = (time.perf_counter() - t0) * 1000
        logger.debug(f"get_command_center_summary for Dept #{dept_id} computed in {elapsed_ms:.2f}ms.")

        return DepartmentCommandCenterSummary(
            department_id=dept["id"],
            department_code=dept["code"],
            department_name=dept["name"],
            category=dept["category"] or "Administration",
            status=dept["status"] or "Active",
            head_user_name=dept["head_name"],
            active_staff_count=staff_cnt,
            open_tasks_count=open_tasks,
            urgent_tasks_count=urgent_tasks,
            pending_approvals_count=pending_appr,
            open_service_requests_count=open_requests,
            active_announcements_count=active_ann,
            total_resources_count=res_cnt,
            upcoming_meetings_count=meetings_cnt,
            sla_compliance_rate=sla_rate,
            budget_allocated_paise=base_budget_paise,
            budget_expended_paise=expended_paise,
            budget_utilization_pct=util_pct,
        )

    # =============================================================
    # Domain 2: Tasks & Action Item Engine
    # =============================================================

    @classmethod
    def list_tasks(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        status_filter: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_user_id: Optional[int] = None,
    ) -> DepartmentTaskListResponse:
        cursor = conn.cursor()
        query = """
            SELECT 
                t.id, t.task_number, t.department_id, d.name AS department_name,
                t.title, t.description, t.category, t.priority, t.status,
                t.assigned_user_id, (ua.first_name || ' ' || ua.last_name) AS assigned_user_name,
                t.assigned_team, t.created_by_user_id, (uc.first_name || ' ' || uc.last_name) AS created_by_user_name,
                t.reviewer_user_id, (ur.first_name || ' ' || ur.last_name) AS reviewer_user_name,
                t.start_date, t.due_date, t.completed_at, t.estimated_hours, t.actual_hours,
                t.created_at, t.updated_at,
                (SELECT COUNT(*) FROM department_task_comments c WHERE c.task_id = t.id) AS comments_count
            FROM department_tasks t
            JOIN departments d ON t.department_id = d.id
            LEFT JOIN users ua ON t.assigned_user_id = ua.id
            JOIN users uc ON t.created_by_user_id = uc.id
            LEFT JOIN users ur ON t.reviewer_user_id = ur.id
            WHERE t.department_id = ?
        """
        params: List[Any] = [dept_id]

        if status_filter:
            query += " AND t.status = ?"
            params.append(status_filter)
        if priority:
            query += " AND t.priority = ?"
            params.append(priority)
        if assigned_user_id is not None:
            query += " AND t.assigned_user_id = ?"
            params.append(assigned_user_id)

        query += " ORDER BY t.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        items: List[DepartmentTaskResponse] = []
        in_prog_cnt = 0
        comp_cnt = 0
        urg_cnt = 0
        overdue_cnt = 0
        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        for r in rows:
            st = r["status"]
            pri = r["priority"]
            due = r["due_date"]
            is_od = bool(due and due < now_str and st not in ('Completed', 'Cancelled', 'Rejected'))

            if st in ('In_Progress', 'Assigned', 'Accepted', 'Under_Review'):
                in_prog_cnt += 1
            elif st == 'Completed':
                comp_cnt += 1
            if pri == 'Urgent':
                urg_cnt += 1
            if is_od:
                overdue_cnt += 1

            items.append(
                DepartmentTaskResponse(
                    id=r["id"],
                    task_number=r["task_number"],
                    department_id=r["department_id"],
                    department_name=r["department_name"],
                    title=r["title"],
                    description=r["description"],
                    category=r["category"] or "General",
                    priority=pri,
                    status=st,
                    assigned_user_id=r["assigned_user_id"],
                    assigned_user_name=r["assigned_user_name"],
                    assigned_team=r["assigned_team"],
                    created_by_user_id=r["created_by_user_id"],
                    created_by_user_name=r["created_by_user_name"],
                    reviewer_user_id=r["reviewer_user_id"],
                    reviewer_user_name=r["reviewer_user_name"],
                    start_date=r["start_date"],
                    due_date=due,
                    completed_at=str(r["completed_at"]) if r["completed_at"] else None,
                    estimated_hours=r["estimated_hours"] or 0.0,
                    actual_hours=r["actual_hours"] or 0.0,
                    is_overdue=is_od,
                    comments_count=r["comments_count"] or 0,
                    created_at=str(r["created_at"]) if r["created_at"] else None,
                    updated_at=str(r["updated_at"]) if r["updated_at"] else None,
                )
            )

        return DepartmentTaskListResponse(
            items=items,
            total=len(items),
            in_progress_count=in_prog_cnt,
            completed_count=comp_cnt,
            urgent_count=urg_cnt,
            overdue_count=overdue_cnt,
        )

    @classmethod
    def create_task(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentTaskCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentTaskResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        # Validate department
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # Validate assigned user if given
        if data.assigned_user_id:
            cursor.execute("SELECT id, is_active FROM users WHERE id = ?;", (data.assigned_user_id,))
            u = cursor.fetchone()
            if not u or not u[1]:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Assigned user #{data.assigned_user_id} is invalid or inactive.")

        # Generate unique task number
        year_str = datetime.now(timezone.utc).strftime("%Y")
        cursor.execute("SELECT COUNT(*) FROM department_tasks WHERE task_number LIKE ?;", (f"TSK-{year_str}-%",))
        seq = cursor.fetchone()[0] + 1
        task_num = f"TSK-{year_str}-{seq:04d}"

        user_id = current_user.get("user_id") or current_user.get("id")
        initial_status = "Assigned" if data.assigned_user_id else "Pending_Assignment"

        cursor.execute(
            """
            INSERT INTO department_tasks (
                task_number, department_id, title, description, category,
                priority, status, assigned_user_id, assigned_team, created_by_user_id,
                reviewer_user_id, start_date, due_date, estimated_hours
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                task_num,
                dept_id,
                data.title.strip(),
                data.description or "",
                data.category or "General",
                data.priority,
                initial_status,
                data.assigned_user_id,
                data.assigned_team,
                user_id,
                data.reviewer_user_id,
                data.start_date,
                data.due_date,
                data.estimated_hours or 0.0,
            ),
        )
        task_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            user_id,
            current_user.get("username"),
            "DEPARTMENT_TASK_CREATED",
            "department_tasks",
            task_id,
            f"Created task {task_num} in Department #{dept_id}",
            elapsed_ms,
        )

        return cls.get_task_by_id(conn, task_id)

    @classmethod
    def get_task_by_id(cls, conn: sqlite3.Connection, task_id: int) -> DepartmentTaskResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                t.id, t.task_number, t.department_id, d.name AS department_name,
                t.title, t.description, t.category, t.priority, t.status,
                t.assigned_user_id, (ua.first_name || ' ' || ua.last_name) AS assigned_user_name,
                t.assigned_team, t.created_by_user_id, (uc.first_name || ' ' || uc.last_name) AS created_by_user_name,
                t.reviewer_user_id, (ur.first_name || ' ' || ur.last_name) AS reviewer_user_name,
                t.start_date, t.due_date, t.completed_at, t.estimated_hours, t.actual_hours,
                t.created_at, t.updated_at,
                (SELECT COUNT(*) FROM department_task_comments c WHERE c.task_id = t.id) AS comments_count
            FROM department_tasks t
            JOIN departments d ON t.department_id = d.id
            LEFT JOIN users ua ON t.assigned_user_id = ua.id
            JOIN users uc ON t.created_by_user_id = uc.id
            LEFT JOIN users ur ON t.reviewer_user_id = ur.id
            WHERE t.id = ?;
            """,
            (task_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task #{task_id} not found.")

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        due = r["due_date"]
        is_od = bool(due and due < now_str and r["status"] not in ('Completed', 'Cancelled', 'Rejected'))

        return DepartmentTaskResponse(
            id=r["id"],
            task_number=r["task_number"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            title=r["title"],
            description=r["description"],
            category=r["category"] or "General",
            priority=r["priority"],
            status=r["status"],
            assigned_user_id=r["assigned_user_id"],
            assigned_user_name=r["assigned_user_name"],
            assigned_team=r["assigned_team"],
            created_by_user_id=r["created_by_user_id"],
            created_by_user_name=r["created_by_user_name"],
            reviewer_user_id=r["reviewer_user_id"],
            reviewer_user_name=r["reviewer_user_name"],
            start_date=r["start_date"],
            due_date=due,
            completed_at=str(r["completed_at"]) if r["completed_at"] else None,
            estimated_hours=r["estimated_hours"] or 0.0,
            actual_hours=r["actual_hours"] or 0.0,
            is_overdue=is_od,
            comments_count=r["comments_count"] or 0,
            created_at=str(r["created_at"]) if r["created_at"] else None,
            updated_at=str(r["updated_at"]) if r["updated_at"] else None,
        )

    @classmethod
    def update_task(
        cls,
        conn: sqlite3.Connection,
        task_id: int,
        data: DepartmentTaskUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentTaskResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id, department_id, status FROM department_tasks WHERE id = ?;", (task_id,))
        task = cursor.fetchone()
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task #{task_id} not found.")

        dept_id = task["department_id"]
        fields: List[str] = []
        vals: List[Any] = []

        if data.title is not None:
            fields.append("title = ?")
            vals.append(data.title.strip())
        if data.description is not None:
            fields.append("description = ?")
            vals.append(data.description.strip())
        if data.category is not None:
            fields.append("category = ?")
            vals.append(data.category.strip())
        if data.priority is not None:
            fields.append("priority = ?")
            vals.append(data.priority)
        if data.status is not None:
            fields.append("status = ?")
            vals.append(data.status)
            if data.status == "Completed":
                fields.append("completed_at = CURRENT_TIMESTAMP")
        if data.assigned_user_id is not None:
            fields.append("assigned_user_id = ?")
            vals.append(data.assigned_user_id)
        if data.assigned_team is not None:
            fields.append("assigned_team = ?")
            vals.append(data.assigned_team)
        if data.reviewer_user_id is not None:
            fields.append("reviewer_user_id = ?")
            vals.append(data.reviewer_user_id)
        if data.start_date is not None:
            fields.append("start_date = ?")
            vals.append(data.start_date)
        if data.due_date is not None:
            fields.append("due_date = ?")
            vals.append(data.due_date)
        if data.actual_hours is not None:
            fields.append("actual_hours = ?")
            vals.append(data.actual_hours)
        if data.estimated_hours is not None:
            fields.append("estimated_hours = ?")
            vals.append(data.estimated_hours)

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(task_id)
            cursor.execute(f"UPDATE department_tasks SET {', '.join(fields)} WHERE id = ?;", vals)
            conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)
        return cls.get_task_by_id(conn, task_id)

    @classmethod
    def add_task_comment(
        cls,
        conn: sqlite3.Connection,
        task_id: int,
        data: DepartmentTaskCommentCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentTaskCommentResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id, department_id FROM department_tasks WHERE id = ?;", (task_id,))
        task = cursor.fetchone()
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task #{task_id} not found.")

        user_id = current_user.get("user_id") or current_user.get("id")
        cursor.execute(
            """
            INSERT INTO department_task_comments (task_id, user_id, comment_text, is_internal)
            VALUES (?, ?, ?, ?);
            """,
            (task_id, user_id, data.comment_text.strip(), data.is_internal or 0),
        )
        comment_id = cursor.lastrowid
        conn.commit()

        cursor.execute(
            """
            SELECT c.id, c.task_id, c.user_id, (u.first_name || ' ' || u.last_name) AS user_name,
                   c.comment_text, c.is_internal, c.created_at
            FROM department_task_comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.id = ?;
            """,
            (comment_id,),
        )
        r = cursor.fetchone()

        return DepartmentTaskCommentResponse(
            id=r["id"],
            task_id=r["task_id"],
            user_id=r["user_id"],
            user_name=r["user_name"],
            comment_text=r["comment_text"],
            is_internal=r["is_internal"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    @classmethod
    def list_task_comments(cls, conn: sqlite3.Connection, task_id: int) -> List[DepartmentTaskCommentResponse]:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT c.id, c.task_id, c.user_id, (u.first_name || ' ' || u.last_name) AS user_name,
                   c.comment_text, c.is_internal, c.created_at
            FROM department_task_comments c
            JOIN users u ON c.user_id = u.id
            WHERE c.task_id = ?
            ORDER BY c.id ASC;
            """,
            (task_id,),
        )
        rows = cursor.fetchall()
        return [
            DepartmentTaskCommentResponse(
                id=r["id"],
                task_id=r["task_id"],
                user_id=r["user_id"],
                user_name=r["user_name"],
                comment_text=r["comment_text"],
                is_internal=r["is_internal"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
            )
            for r in rows
        ]

    # =============================================================
    # Domain 3: Workflow & Approval Engine (Maker-Checker Isolation)
    # =============================================================

    @classmethod
    def list_approvals(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        status_filter: Optional[str] = None,
        workflow_type: Optional[str] = None
    ) -> DepartmentApprovalListResponse:
        cursor = conn.cursor()
        query = """
            SELECT 
                a.id, a.approval_number, a.workflow_type, a.entity_type, a.entity_id,
                a.department_id, d.name AS department_name, a.step_number, a.title, a.description,
                a.status, a.requested_by_user_id, (ur.first_name || ' ' || ur.last_name) AS requested_by_name,
                a.approver_user_id, (ua.first_name || ' ' || ua.last_name) AS approver_name,
                a.comments, a.decision_at, a.deadline, a.created_at, a.updated_at
            FROM department_approvals a
            JOIN departments d ON a.department_id = d.id
            JOIN users ur ON a.requested_by_user_id = ur.id
            LEFT JOIN users ua ON a.approver_user_id = ua.id
            WHERE a.department_id = ?
        """
        params: List[Any] = [dept_id]

        if status_filter:
            query += " AND a.status = ?"
            params.append(status_filter)
        if workflow_type:
            query += " AND a.workflow_type = ?"
            params.append(workflow_type)

        query += " ORDER BY a.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        items: List[DepartmentApprovalResponse] = []
        pend_cnt = 0
        appr_cnt = 0
        rej_cnt = 0

        for r in rows:
            st = r["status"]
            if st == "Pending":
                pend_cnt += 1
            elif st == "Approved":
                appr_cnt += 1
            elif st == "Rejected":
                rej_cnt += 1

            items.append(
                DepartmentApprovalResponse(
                    id=r["id"],
                    approval_number=r["approval_number"],
                    workflow_type=r["workflow_type"],
                    entity_type=r["entity_type"],
                    entity_id=r["entity_id"],
                    department_id=r["department_id"],
                    department_name=r["department_name"],
                    step_number=r["step_number"],
                    title=r["title"],
                    description=r["description"],
                    status=st,
                    requested_by_user_id=r["requested_by_user_id"],
                    requested_by_name=r["requested_by_name"],
                    approver_user_id=r["approver_user_id"],
                    approver_name=r["approver_name"],
                    comments=r["comments"],
                    decision_at=str(r["decision_at"]) if r["decision_at"] else None,
                    deadline=r["deadline"],
                    created_at=str(r["created_at"]) if r["created_at"] else None,
                    updated_at=str(r["updated_at"]) if r["updated_at"] else None,
                )
            )

        return DepartmentApprovalListResponse(
            items=items,
            total=len(items),
            pending_count=pend_cnt,
            approved_count=appr_cnt,
            rejected_count=rej_cnt,
        )

    @classmethod
    def create_approval(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentApprovalCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentApprovalResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        # Validate department
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # Generate unique approval number
        year_str = datetime.now(timezone.utc).strftime("%Y")
        cursor.execute("SELECT COUNT(*) FROM department_approvals WHERE approval_number LIKE ?;", (f"APR-{year_str}-%",))
        seq = cursor.fetchone()[0] + 1
        appr_num = f"APR-{year_str}-{seq:04d}"

        user_id = current_user.get("user_id") or current_user.get("id")

        cursor.execute(
            """
            INSERT INTO department_approvals (
                approval_number, workflow_type, entity_type, entity_id, department_id,
                step_number, title, description, status, requested_by_user_id,
                approver_user_id, deadline
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?, ?, ?);
            """,
            (
                appr_num,
                data.workflow_type,
                data.entity_type,
                data.entity_id,
                dept_id,
                data.step_number or 1,
                data.title.strip(),
                data.description or "",
                user_id,
                data.approver_user_id,
                data.deadline,
            ),
        )
        approval_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            user_id,
            current_user.get("username"),
            "DEPARTMENT_APPROVAL_CREATED",
            "department_approvals",
            approval_id,
            f"Created approval request {appr_num} for {data.workflow_type}",
            elapsed_ms,
        )

        return cls.get_approval_by_id(conn, approval_id)

    @classmethod
    def get_approval_by_id(cls, conn: sqlite3.Connection, approval_id: int) -> DepartmentApprovalResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                a.id, a.approval_number, a.workflow_type, a.entity_type, a.entity_id,
                a.department_id, d.name AS department_name, a.step_number, a.title, a.description,
                a.status, a.requested_by_user_id, (ur.first_name || ' ' || ur.last_name) AS requested_by_name,
                a.approver_user_id, (ua.first_name || ' ' || ua.last_name) AS approver_name,
                a.comments, a.decision_at, a.deadline, a.created_at, a.updated_at
            FROM department_approvals a
            JOIN departments d ON a.department_id = d.id
            JOIN users ur ON a.requested_by_user_id = ur.id
            LEFT JOIN users ua ON a.approver_user_id = ua.id
            WHERE a.id = ?;
            """,
            (approval_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Approval #{approval_id} not found.")

        return DepartmentApprovalResponse(
            id=r["id"],
            approval_number=r["approval_number"],
            workflow_type=r["workflow_type"],
            entity_type=r["entity_type"],
            entity_id=r["entity_id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            step_number=r["step_number"],
            title=r["title"],
            description=r["description"],
            status=r["status"],
            requested_by_user_id=r["requested_by_user_id"],
            requested_by_name=r["requested_by_name"],
            approver_user_id=r["approver_user_id"],
            approver_name=r["approver_name"],
            comments=r["comments"],
            decision_at=str(r["decision_at"]) if r["decision_at"] else None,
            deadline=r["deadline"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
            updated_at=str(r["updated_at"]) if r["updated_at"] else None,
        )

    @classmethod
    def action_approval(
        cls,
        conn: sqlite3.Connection,
        approval_id: int,
        data: DepartmentApprovalDecision,
        current_user: Dict[str, Any]
    ) -> DepartmentApprovalResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        cursor.execute("SELECT id, department_id, approval_number, status, requested_by_user_id FROM department_approvals WHERE id = ?;", (approval_id,))
        appr = cursor.fetchone()
        if not appr:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Approval #{approval_id} not found.")

        if appr["status"] != "Pending":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Approval request {appr['approval_number']} has already been decided ({appr['status']})."
            )

        user_id = current_user.get("user_id") or current_user.get("id")

        # Poka-Yoke: Maker-Checker Enforcement: Requestor CANNOT approve their own request!
        if appr["requested_by_user_id"] == user_id and data.status == "Approved":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Poka-Yoke Maker-Checker Violation: You cannot approve a request submitted by yourself."
            )

        cursor.execute(
            """
            UPDATE department_approvals
            SET status = ?, approver_user_id = ?, comments = ?, decision_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
            """,
            (data.status, user_id, data.comments or "", approval_id),
        )
        conn.commit()

        dept_id = appr["department_id"]
        CacheInvalidator.on_department_operations_mutation(dept_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            user_id,
            current_user.get("username"),
            f"DEPARTMENT_APPROVAL_{data.status.upper()}",
            "department_approvals",
            approval_id,
            f"Approval {appr['approval_number']} marked as {data.status} by user #{user_id}",
            elapsed_ms,
        )

        return cls.get_approval_by_id(conn, approval_id)

    # =============================================================
    # Domain 4: Inter-Department Service Desk
    # =============================================================

    @classmethod
    def list_service_requests(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        as_receiving: bool = True,
        status_filter: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> DepartmentRequestListResponse:
        cursor = conn.cursor()
        col = "receiving_department_id" if as_receiving else "requesting_department_id"
        query = f"""
            SELECT 
                r.id, r.request_number, r.requesting_department_id, dreq.name AS requesting_department_name,
                r.receiving_department_id, drec.name AS receiving_department_name,
                r.category, r.priority, r.title, r.description, r.status,
                r.requested_by_user_id, (ur.first_name || ' ' || ur.last_name) AS requested_by_name,
                r.assigned_user_id, (ua.first_name || ' ' || ua.last_name) AS assigned_user_name,
                r.due_date, r.resolved_at, r.resolution_notes, r.sla_hours,
                r.created_at, r.updated_at
            FROM department_requests r
            JOIN departments dreq ON r.requesting_department_id = dreq.id
            JOIN departments drec ON r.receiving_department_id = drec.id
            JOIN users ur ON r.requested_by_user_id = ur.id
            LEFT JOIN users ua ON r.assigned_user_id = ua.id
            WHERE r.{col} = ?
        """
        params: List[Any] = [dept_id]

        if status_filter:
            query += " AND r.status = ?"
            params.append(status_filter)
        if priority:
            query += " AND r.priority = ?"
            params.append(priority)

        query += " ORDER BY r.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        items: List[DepartmentRequestResponse] = []
        sub_cnt = 0
        in_prog_cnt = 0
        res_cnt = 0
        esc_cnt = 0

        for r in rows:
            st = r["status"]
            if st == "Submitted":
                sub_cnt += 1
            elif st in ("Acknowledged", "Assigned", "In_Progress", "Waiting_For_Info"):
                in_prog_cnt += 1
            elif st in ("Resolved", "Verified", "Closed"):
                res_cnt += 1
            elif st == "Escalated":
                esc_cnt += 1

            items.append(
                DepartmentRequestResponse(
                    id=r["id"],
                    request_number=r["request_number"],
                    requesting_department_id=r["requesting_department_id"],
                    requesting_department_name=r["requesting_department_name"],
                    receiving_department_id=r["receiving_department_id"],
                    receiving_department_name=r["receiving_department_name"],
                    category=r["category"] or "General",
                    priority=r["priority"],
                    title=r["title"],
                    description=r["description"],
                    status=st,
                    requested_by_user_id=r["requested_by_user_id"],
                    requested_by_name=r["requested_by_name"],
                    assigned_user_id=r["assigned_user_id"],
                    assigned_user_name=r["assigned_user_name"],
                    due_date=r["due_date"],
                    resolved_at=str(r["resolved_at"]) if r["resolved_at"] else None,
                    resolution_notes=r["resolution_notes"],
                    sla_hours=r["sla_hours"] or 48,
                    created_at=str(r["created_at"]) if r["created_at"] else None,
                    updated_at=str(r["updated_at"]) if r["updated_at"] else None,
                )
            )

        return DepartmentRequestListResponse(
            items=items,
            total=len(items),
            submitted_count=sub_cnt,
            in_progress_count=in_prog_cnt,
            resolved_count=res_cnt,
            escalated_count=esc_cnt,
        )

    @classmethod
    def create_service_request(
        cls,
        conn: sqlite3.Connection,
        requesting_dept_id: int,
        data: DepartmentRequestCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentRequestResponse:
        t0 = time.perf_counter()
        cursor = conn.cursor()

        # Validate departments
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (requesting_dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Requesting department #{requesting_dept_id} not found.")

        cursor.execute("SELECT id FROM departments WHERE id = ?;", (data.receiving_department_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Receiving department #{data.receiving_department_id} not found.")

        # Poka-Yoke: Inter-department service request requires distinct departments
        if requesting_dept_id == data.receiving_department_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Inter-Department Service Desk is intended for cross-department requests. Use internal tasks for intra-department work."
            )

        # Lookup SLA Policy
        cursor.execute(
            """
            SELECT resolution_time_hours FROM department_sla_policies
            WHERE department_id = ? AND priority = ? AND is_active = 1;
            """,
            (data.receiving_department_id, data.priority),
        )
        sla_row = cursor.fetchone()
        sla_hours = sla_row[0] if sla_row else (data.sla_hours or 48)

        # Calculate due date
        due_date = data.due_date
        if not due_date:
            due_dt = datetime.now(timezone.utc) + timedelta(hours=sla_hours)
            due_date = due_dt.strftime("%Y-%m-%d %H:%M:%S")

        # Generate unique request number
        year_str = datetime.now(timezone.utc).strftime("%Y")
        cursor.execute("SELECT COUNT(*) FROM department_requests WHERE request_number LIKE ?;", (f"REQ-{year_str}-%",))
        seq = cursor.fetchone()[0] + 1
        req_num = f"REQ-{year_str}-{seq:04d}"

        user_id = current_user.get("user_id") or current_user.get("id")

        cursor.execute(
            """
            INSERT INTO department_requests (
                request_number, requesting_department_id, receiving_department_id,
                category, priority, title, description, status, requested_by_user_id,
                due_date, sla_hours
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?, ?);
            """,
            (
                req_num,
                requesting_dept_id,
                data.receiving_department_id,
                data.category or "General",
                data.priority,
                data.title.strip(),
                data.description.strip(),
                user_id,
                due_date,
                sla_hours,
            ),
        )
        req_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(requesting_dept_id)
        CacheInvalidator.on_department_operations_mutation(data.receiving_department_id)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        cls._log_audit(
            conn,
            user_id,
            current_user.get("username"),
            "DEPARTMENT_REQUEST_SUBMITTED",
            "department_requests",
            req_id,
            f"Submitted service request {req_num} from Dept #{requesting_dept_id} to Dept #{data.receiving_department_id}",
            elapsed_ms,
        )

        return cls.get_service_request_by_id(conn, req_id)

    @classmethod
    def get_service_request_by_id(cls, conn: sqlite3.Connection, req_id: int) -> DepartmentRequestResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                r.id, r.request_number, r.requesting_department_id, dreq.name AS requesting_department_name,
                r.receiving_department_id, drec.name AS receiving_department_name,
                r.category, r.priority, r.title, r.description, r.status,
                r.requested_by_user_id, (ur.first_name || ' ' || ur.last_name) AS requested_by_name,
                r.assigned_user_id, (ua.first_name || ' ' || ua.last_name) AS assigned_user_name,
                r.due_date, r.resolved_at, r.resolution_notes, r.sla_hours,
                r.created_at, r.updated_at
            FROM department_requests r
            JOIN departments dreq ON r.requesting_department_id = dreq.id
            JOIN departments drec ON r.receiving_department_id = drec.id
            JOIN users ur ON r.requested_by_user_id = ur.id
            LEFT JOIN users ua ON r.assigned_user_id = ua.id
            WHERE r.id = ?;
            """,
            (req_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Service request #{req_id} not found.")

        return DepartmentRequestResponse(
            id=r["id"],
            request_number=r["request_number"],
            requesting_department_id=r["requesting_department_id"],
            requesting_department_name=r["requesting_department_name"],
            receiving_department_id=r["receiving_department_id"],
            receiving_department_name=r["receiving_department_name"],
            category=r["category"] or "General",
            priority=r["priority"],
            title=r["title"],
            description=r["description"],
            status=r["status"],
            requested_by_user_id=r["requested_by_user_id"],
            requested_by_name=r["requested_by_name"],
            assigned_user_id=r["assigned_user_id"],
            assigned_user_name=r["assigned_user_name"],
            due_date=r["due_date"],
            resolved_at=str(r["resolved_at"]) if r["resolved_at"] else None,
            resolution_notes=r["resolution_notes"],
            sla_hours=r["sla_hours"] or 48,
            created_at=str(r["created_at"]) if r["created_at"] else None,
            updated_at=str(r["updated_at"]) if r["updated_at"] else None,
        )

    @classmethod
    def update_service_request(
        cls,
        conn: sqlite3.Connection,
        req_id: int,
        data: DepartmentRequestUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentRequestResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id, requesting_department_id, receiving_department_id, status FROM department_requests WHERE id = ?;", (req_id,))
        req = cursor.fetchone()
        if not req:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Request #{req_id} not found.")

        fields: List[str] = []
        vals: List[Any] = []

        if data.priority is not None:
            fields.append("priority = ?")
            vals.append(data.priority)
        if data.assigned_user_id is not None:
            fields.append("assigned_user_id = ?")
            vals.append(data.assigned_user_id)
        if data.resolution_notes is not None:
            fields.append("resolution_notes = ?")
            vals.append(data.resolution_notes.strip())
        if data.status is not None:
            fields.append("status = ?")
            vals.append(data.status)
            if data.status in ("Resolved", "Closed"):
                fields.append("resolved_at = CURRENT_TIMESTAMP")

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(req_id)
            cursor.execute(f"UPDATE department_requests SET {', '.join(fields)} WHERE id = ?;", vals)
            conn.commit()

        CacheInvalidator.on_department_operations_mutation(req["requesting_department_id"])
        CacheInvalidator.on_department_operations_mutation(req["receiving_department_id"])
        return cls.get_service_request_by_id(conn, req_id)

    # =============================================================
    # Domain 5: Communications & Announcements
    # =============================================================

    @classmethod
    def list_announcements(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        include_inactive: bool = False
    ) -> List[DepartmentAnnouncementResponse]:
        cursor = conn.cursor()
        query = """
            SELECT a.id, a.department_id, d.name AS department_name, a.title, a.content,
                   a.priority, a.target_scope, a.expires_at, a.created_by_user_id,
                   (u.first_name || ' ' || u.last_name) AS created_by_name, a.is_active, a.created_at
            FROM department_announcements a
            JOIN departments d ON a.department_id = d.id
            JOIN users u ON a.created_by_user_id = u.id
            WHERE a.department_id = ?
        """
        params: List[Any] = [dept_id]
        if not include_inactive:
            query += " AND a.is_active = 1"

        query += " ORDER BY a.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            DepartmentAnnouncementResponse(
                id=r["id"],
                department_id=r["department_id"],
                department_name=r["department_name"],
                title=r["title"],
                content=r["content"],
                priority=r["priority"],
                target_scope=r["target_scope"],
                expires_at=r["expires_at"],
                created_by_user_id=r["created_by_user_id"],
                created_by_name=r["created_by_name"],
                is_active=r["is_active"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
            )
            for r in rows
        ]

    @classmethod
    def create_announcement(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentAnnouncementCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentAnnouncementResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        user_id = current_user.get("user_id") or current_user.get("id")
        cursor.execute(
            """
            INSERT INTO department_announcements (
                department_id, title, content, priority, target_scope, expires_at, created_by_user_id, is_active
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1);
            """,
            (dept_id, data.title.strip(), data.content.strip(), data.priority, data.target_scope, data.expires_at, user_id),
        )
        ann_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)
        return cls._get_announcement_by_id(conn, ann_id)

    @classmethod
    def _get_announcement_by_id(cls, conn: sqlite3.Connection, ann_id: int) -> DepartmentAnnouncementResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT a.id, a.department_id, d.name AS department_name, a.title, a.content,
                   a.priority, a.target_scope, a.expires_at, a.created_by_user_id,
                   (u.first_name || ' ' || u.last_name) AS created_by_name, a.is_active, a.created_at
            FROM department_announcements a
            JOIN departments d ON a.department_id = d.id
            JOIN users u ON a.created_by_user_id = u.id
            WHERE a.id = ?;
            """,
            (ann_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Announcement #{ann_id} not found.")

        return DepartmentAnnouncementResponse(
            id=r["id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            title=r["title"],
            content=r["content"],
            priority=r["priority"],
            target_scope=r["target_scope"],
            expires_at=r["expires_at"],
            created_by_user_id=r["created_by_user_id"],
            created_by_name=r["created_by_name"],
            is_active=r["is_active"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    # =============================================================
    # Domain 6: Physical Resources & Equipment
    # =============================================================

    @classmethod
    def list_resources(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        condition: Optional[str] = None
    ) -> List[DepartmentResourceResponse]:
        cursor = conn.cursor()
        query = """
            SELECT res.id, res.department_id, d.name AS department_name, res.resource_name,
                   res.resource_type, res.asset_tag, res.serial_number, res.assigned_user_id,
                   (u.first_name || ' ' || u.last_name) AS assigned_user_name, res.condition_status,
                   res.is_active, res.allocated_at, res.notes, res.created_at, res.updated_at
            FROM department_resources res
            JOIN departments d ON res.department_id = d.id
            LEFT JOIN users u ON res.assigned_user_id = u.id
            WHERE res.department_id = ?
        """
        params: List[Any] = [dept_id]
        if condition:
            query += " AND res.condition_status = ?"
            params.append(condition)

        query += " ORDER BY res.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            DepartmentResourceResponse(
                id=r["id"],
                department_id=r["department_id"],
                department_name=r["department_name"],
                resource_name=r["resource_name"],
                resource_type=r["resource_type"],
                asset_tag=r["asset_tag"],
                serial_number=r["serial_number"],
                assigned_user_id=r["assigned_user_id"],
                assigned_user_name=r["assigned_user_name"],
                condition_status=r["condition_status"],
                is_active=r["is_active"],
                allocated_at=str(r["allocated_at"]) if r["allocated_at"] else None,
                notes=r["notes"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
                updated_at=str(r["updated_at"]) if r["updated_at"] else None,
            )
            for r in rows
        ]

    @classmethod
    def create_resource(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentResourceCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentResourceResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        # Check unique asset tag if provided
        if data.asset_tag:
            cursor.execute("SELECT id FROM department_resources WHERE asset_tag = ?;", (data.asset_tag,))
            if cursor.fetchone():
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Asset tag '{data.asset_tag}' already registered.")

        cursor.execute(
            """
            INSERT INTO department_resources (
                department_id, resource_name, resource_type, asset_tag, serial_number,
                assigned_user_id, condition_status, is_active, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?);
            """,
            (
                dept_id,
                data.resource_name.strip(),
                data.resource_type.strip(),
                data.asset_tag,
                data.serial_number,
                data.assigned_user_id,
                data.condition_status,
                data.notes or "",
            ),
        )
        res_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)
        return cls._get_resource_by_id(conn, res_id)

    @classmethod
    def update_resource(
        cls,
        conn: sqlite3.Connection,
        res_id: int,
        data: DepartmentResourceUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentResourceResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id, department_id FROM department_resources WHERE id = ?;", (res_id,))
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Resource #{res_id} not found.")

        fields: List[str] = []
        vals: List[Any] = []

        if data.resource_name is not None:
            fields.append("resource_name = ?")
            vals.append(data.resource_name.strip())
        if data.resource_type is not None:
            fields.append("resource_type = ?")
            vals.append(data.resource_type.strip())
        if data.assigned_user_id is not None:
            fields.append("assigned_user_id = ?")
            vals.append(data.assigned_user_id)
        if data.condition_status is not None:
            fields.append("condition_status = ?")
            vals.append(data.condition_status)
        if data.is_active is not None:
            fields.append("is_active = ?")
            vals.append(data.is_active)
        if data.notes is not None:
            fields.append("notes = ?")
            vals.append(data.notes.strip())

        if fields:
            fields.append("updated_at = CURRENT_TIMESTAMP")
            vals.append(res_id)
            cursor.execute(f"UPDATE department_resources SET {', '.join(fields)} WHERE id = ?;", vals)
            conn.commit()

        CacheInvalidator.on_department_operations_mutation(r["department_id"])
        return cls._get_resource_by_id(conn, res_id)

    @classmethod
    def _get_resource_by_id(cls, conn: sqlite3.Connection, res_id: int) -> DepartmentResourceResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT res.id, res.department_id, d.name AS department_name, res.resource_name,
                   res.resource_type, res.asset_tag, res.serial_number, res.assigned_user_id,
                   (u.first_name || ' ' || u.last_name) AS assigned_user_name, res.condition_status,
                   res.is_active, res.allocated_at, res.notes, res.created_at, res.updated_at
            FROM department_resources res
            JOIN departments d ON res.department_id = d.id
            LEFT JOIN users u ON res.assigned_user_id = u.id
            WHERE res.id = ?;
            """,
            (res_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Resource #{res_id} not found.")

        return DepartmentResourceResponse(
            id=r["id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            resource_name=r["resource_name"],
            resource_type=r["resource_type"],
            asset_tag=r["asset_tag"],
            serial_number=r["serial_number"],
            assigned_user_id=r["assigned_user_id"],
            assigned_user_name=r["assigned_user_name"],
            condition_status=r["condition_status"],
            is_active=r["is_active"],
            allocated_at=str(r["allocated_at"]) if r["allocated_at"] else None,
            notes=r["notes"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
            updated_at=str(r["updated_at"]) if r["updated_at"] else None,
        )

    # =============================================================
    # Domain 7: SLA Policies & Escalations
    # =============================================================

    @classmethod
    def list_sla_policies(cls, conn: sqlite3.Connection, dept_id: int) -> List[DepartmentSLAPolicyResponse]:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT p.id, p.department_id, p.priority, p.response_time_hours, p.resolution_time_hours,
                   p.escalation_contact_user_id, (u.first_name || ' ' || u.last_name) AS escalation_contact_name,
                   p.is_active, p.created_at
            FROM department_sla_policies p
            LEFT JOIN users u ON p.escalation_contact_user_id = u.id
            WHERE p.department_id = ?
            ORDER BY p.id ASC;
            """,
            (dept_id,),
        )
        rows = cursor.fetchall()
        return [
            DepartmentSLAPolicyResponse(
                id=r["id"],
                department_id=r["department_id"],
                priority=r["priority"],
                response_time_hours=r["response_time_hours"],
                resolution_time_hours=r["resolution_time_hours"],
                escalation_contact_user_id=r["escalation_contact_user_id"],
                escalation_contact_name=r["escalation_contact_name"],
                is_active=r["is_active"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
            )
            for r in rows
        ]

    @classmethod
    def upsert_sla_policy(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentSLAPolicyCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentSLAPolicyResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        cursor.execute(
            """
            INSERT INTO department_sla_policies (
                department_id, priority, response_time_hours, resolution_time_hours,
                escalation_contact_user_id, is_active
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(department_id, priority) DO UPDATE SET
                response_time_hours = excluded.response_time_hours,
                resolution_time_hours = excluded.resolution_time_hours,
                escalation_contact_user_id = excluded.escalation_contact_user_id,
                is_active = excluded.is_active;
            """,
            (dept_id, data.priority, data.response_time_hours, data.resolution_time_hours, data.escalation_contact_user_id, data.is_active if data.is_active is not None else 1),
        )
        conn.commit()

        cursor.execute(
            """
            SELECT p.id, p.department_id, p.priority, p.response_time_hours, p.resolution_time_hours,
                   p.escalation_contact_user_id, (u.first_name || ' ' || u.last_name) AS escalation_contact_name,
                   p.is_active, p.created_at
            FROM department_sla_policies p
            LEFT JOIN users u ON p.escalation_contact_user_id = u.id
            WHERE p.department_id = ? AND p.priority = ?;
            """,
            (dept_id, data.priority),
        )
        r = cursor.fetchone()

        return DepartmentSLAPolicyResponse(
            id=r["id"],
            department_id=r["department_id"],
            priority=r["priority"],
            response_time_hours=r["response_time_hours"],
            resolution_time_hours=r["resolution_time_hours"],
            escalation_contact_user_id=r["escalation_contact_user_id"],
            escalation_contact_name=r["escalation_contact_name"],
            is_active=r["is_active"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    # =============================================================
    # Domain 8: Meetings & Scheduling
    # =============================================================

    @classmethod
    def list_meetings(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        status_filter: Optional[str] = None
    ) -> List[DepartmentMeetingResponse]:
        cursor = conn.cursor()
        query = """
            SELECT m.id, m.department_id, d.name AS department_name, m.title, m.agenda,
                   m.scheduled_at, m.duration_minutes, m.location, m.meeting_link,
                   m.organizer_user_id, (u.first_name || ' ' || u.last_name) AS organizer_name,
                   m.minutes_of_meeting, m.status, m.created_at
            FROM department_meetings m
            JOIN departments d ON m.department_id = d.id
            JOIN users u ON m.organizer_user_id = u.id
            WHERE m.department_id = ?
        """
        params: List[Any] = [dept_id]
        if status_filter:
            query += " AND m.status = ?"
            params.append(status_filter)

        query += " ORDER BY m.scheduled_at ASC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            DepartmentMeetingResponse(
                id=r["id"],
                department_id=r["department_id"],
                department_name=r["department_name"],
                title=r["title"],
                agenda=r["agenda"],
                scheduled_at=str(r["scheduled_at"]),
                duration_minutes=r["duration_minutes"] or 60,
                location=r["location"] or "Conference Room",
                meeting_link=r["meeting_link"],
                organizer_user_id=r["organizer_user_id"],
                organizer_name=r["organizer_name"],
                minutes_of_meeting=r["minutes_of_meeting"],
                status=r["status"] or "Scheduled",
                created_at=str(r["created_at"]) if r["created_at"] else None,
            )
            for r in rows
        ]

    @classmethod
    def create_meeting(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentMeetingCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentMeetingResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        user_id = current_user.get("user_id") or current_user.get("id")
        cursor.execute(
            """
            INSERT INTO department_meetings (
                department_id, title, agenda, scheduled_at, duration_minutes,
                location, meeting_link, organizer_user_id, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled');
            """,
            (
                dept_id,
                data.title.strip(),
                data.agenda or "",
                data.scheduled_at,
                data.duration_minutes or 60,
                data.location or "Conference Room",
                data.meeting_link,
                user_id,
            ),
        )
        mtg_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)
        return cls._get_meeting_by_id(conn, mtg_id)

    @classmethod
    def update_meeting(
        cls,
        conn: sqlite3.Connection,
        mtg_id: int,
        data: DepartmentMeetingUpdate,
        current_user: Dict[str, Any]
    ) -> DepartmentMeetingResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id, department_id FROM department_meetings WHERE id = ?;", (mtg_id,))
        mtg = cursor.fetchone()
        if not mtg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Meeting #{mtg_id} not found.")

        fields: List[str] = []
        vals: List[Any] = []

        if data.title is not None:
            fields.append("title = ?")
            vals.append(data.title.strip())
        if data.agenda is not None:
            fields.append("agenda = ?")
            vals.append(data.agenda.strip())
        if data.scheduled_at is not None:
            fields.append("scheduled_at = ?")
            vals.append(data.scheduled_at)
        if data.duration_minutes is not None:
            fields.append("duration_minutes = ?")
            vals.append(data.duration_minutes)
        if data.location is not None:
            fields.append("location = ?")
            vals.append(data.location.strip())
        if data.meeting_link is not None:
            fields.append("meeting_link = ?")
            vals.append(data.meeting_link)
        if data.minutes_of_meeting is not None:
            fields.append("minutes_of_meeting = ?")
            vals.append(data.minutes_of_meeting.strip())
        if data.status is not None:
            fields.append("status = ?")
            vals.append(data.status)

        if fields:
            vals.append(mtg_id)
            cursor.execute(f"UPDATE department_meetings SET {', '.join(fields)} WHERE id = ?;", vals)
            conn.commit()

        CacheInvalidator.on_department_operations_mutation(mtg["department_id"])
        return cls._get_meeting_by_id(conn, mtg_id)

    @classmethod
    def _get_meeting_by_id(cls, conn: sqlite3.Connection, mtg_id: int) -> DepartmentMeetingResponse:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT m.id, m.department_id, d.name AS department_name, m.title, m.agenda,
                   m.scheduled_at, m.duration_minutes, m.location, m.meeting_link,
                   m.organizer_user_id, (u.first_name || ' ' || u.last_name) AS organizer_name,
                   m.minutes_of_meeting, m.status, m.created_at
            FROM department_meetings m
            JOIN departments d ON m.department_id = d.id
            JOIN users u ON m.organizer_user_id = u.id
            WHERE m.id = ?;
            """,
            (mtg_id,),
        )
        r = cursor.fetchone()
        if not r:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Meeting #{mtg_id} not found.")

        return DepartmentMeetingResponse(
            id=r["id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            title=r["title"],
            agenda=r["agenda"],
            scheduled_at=str(r["scheduled_at"]),
            duration_minutes=r["duration_minutes"] or 60,
            location=r["location"] or "Conference Room",
            meeting_link=r["meeting_link"],
            organizer_user_id=r["organizer_user_id"],
            organizer_name=r["organizer_name"],
            minutes_of_meeting=r["minutes_of_meeting"],
            status=r["status"] or "Scheduled",
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )

    # =============================================================
    # Domain 9: SOP & Operational Documents
    # =============================================================

    @classmethod
    def list_documents(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        document_type: Optional[str] = None
    ) -> List[DepartmentDocumentResponse]:
        cursor = conn.cursor()
        query = """
            SELECT doc.id, doc.department_id, d.name AS department_name, doc.title,
                   doc.document_type, doc.file_path, doc.version, doc.uploaded_by_user_id,
                   (u.first_name || ' ' || u.last_name) AS uploaded_by_name, doc.is_public_to_department, doc.created_at
            FROM department_documents doc
            JOIN departments d ON doc.department_id = d.id
            JOIN users u ON doc.uploaded_by_user_id = u.id
            WHERE doc.department_id = ?
        """
        params: List[Any] = [dept_id]
        if document_type:
            query += " AND doc.document_type = ?"
            params.append(document_type)

        query += " ORDER BY doc.id DESC;"
        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [
            DepartmentDocumentResponse(
                id=r["id"],
                department_id=r["department_id"],
                department_name=r["department_name"],
                title=r["title"],
                document_type=r["document_type"],
                file_path=r["file_path"],
                version=r["version"] or "1.0",
                uploaded_by_user_id=r["uploaded_by_user_id"],
                uploaded_by_name=r["uploaded_by_name"],
                is_public_to_department=r["is_public_to_department"],
                created_at=str(r["created_at"]) if r["created_at"] else None,
            )
            for r in rows
        ]

    @classmethod
    def create_document(
        cls,
        conn: sqlite3.Connection,
        dept_id: int,
        data: DepartmentDocumentCreate,
        current_user: Dict[str, Any]
    ) -> DepartmentDocumentResponse:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM departments WHERE id = ?;", (dept_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Department #{dept_id} not found.")

        user_id = current_user.get("user_id") or current_user.get("id")
        cursor.execute(
            """
            INSERT INTO department_documents (
                department_id, title, document_type, file_path, version,
                uploaded_by_user_id, is_public_to_department
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                dept_id,
                data.title.strip(),
                data.document_type,
                data.file_path.strip(),
                data.version or "1.0",
                user_id,
                data.is_public_to_department if data.is_public_to_department is not None else 1,
            ),
        )
        doc_id = cursor.lastrowid
        conn.commit()

        CacheInvalidator.on_department_operations_mutation(dept_id)

        cursor.execute(
            """
            SELECT doc.id, doc.department_id, d.name AS department_name, doc.title,
                   doc.document_type, doc.file_path, doc.version, doc.uploaded_by_user_id,
                   (u.first_name || ' ' || u.last_name) AS uploaded_by_name, doc.is_public_to_department, doc.created_at
            FROM department_documents doc
            JOIN departments d ON doc.department_id = d.id
            JOIN users u ON doc.uploaded_by_user_id = u.id
            WHERE doc.id = ?;
            """,
            (doc_id,),
        )
        r = cursor.fetchone()

        return DepartmentDocumentResponse(
            id=r["id"],
            department_id=r["department_id"],
            department_name=r["department_name"],
            title=r["title"],
            document_type=r["document_type"],
            file_path=r["file_path"],
            version=r["version"] or "1.0",
            uploaded_by_user_id=r["uploaded_by_user_id"],
            uploaded_by_name=r["uploaded_by_name"],
            is_public_to_department=r["is_public_to_department"],
            created_at=str(r["created_at"]) if r["created_at"] else None,
        )
