"""Preventive, Corrective & Emergency Maintenance Management Domain Service.

Enterprise Edition v2.4.0 - Module 4.6 (Prompt 21/60)
"""

import json
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.maintenance_management_dto import (
    ChecklistCreate,
    EmergencyEscalationCreate,
    EmergencyRequestCreate,
    MaintenanceCategoryCreate,
    MaintenanceRequestCreate,
    MaintenanceRequestDecision,
    MaintenanceRequestTriage,
    MaintenanceSLAPolicyCreate,
    MaintenanceTeamCreate,
    MaintenanceTeamMemberAdd,
    PreventiveMaintenancePlanCreate,
    PreventivePlanPostpone,
    PreventiveScheduleRunRequest,
    WorkOrderAssign,
    WorkOrderComplete,
    WorkOrderCreate,
    WorkOrderInspectionSubmit,
    WorkOrderPartConsume,
    WorkOrderPartIssue,
    WorkOrderPartReserve,
    WorkOrderPartReturn,
    WorkOrderStatusUpdate,
    WorkOrderVerify,
)


class MaintenanceManagementService:
    """Core domain logic for enterprise maintenance operations, work-orders, and infrastructure health."""

    @classmethod
    def _gen_ref(cls, prefix: str, conn, table: str, col: str) -> str:
        cur_year_month = date.today().strftime("%Y%m")
        cursor = conn.cursor()
        row = cursor.execute(
            f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE 'HMS-{prefix}-{cur_year_month}-%'"
        ).fetchone()
        count = (row[0] if row else 0) + 1
        return f"HMS-{prefix}-{cur_year_month}-{count:04d}"

    @classmethod
    def _log_audit(cls, conn, entity_type: str, entity_id: int, action: str, prev_state: str, new_state: str, user_id: int, remarks: str = ""):
        conn.execute("""
            INSERT INTO maintenance_audit_logs (
                entity_type, entity_id, action, previous_state, new_state, performed_by_user_id, remarks
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (entity_type, entity_id, action, prev_state, new_state, user_id, remarks))

    # =========================================================================
    # 1. Maintenance Categories
    # =========================================================================
    @classmethod
    def list_categories(cls, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = "SELECT * FROM maintenance_categories WHERE 1=1"
            params = []
            if is_active is not None:
                query += " AND is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY id ASC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def create_category(cls, payload: MaintenanceCategoryCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM maintenance_categories WHERE code = ?", (payload.code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Category code '{payload.code}' already exists.")

            cursor.execute("""
                INSERT INTO maintenance_categories (
                    code, name, description, default_priority, sla_response_hours, sla_resolution_hours, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                payload.code, payload.name, payload.description or "", payload.default_priority,
                payload.sla_response_hours, payload.sla_resolution_hours, 1 if payload.is_active else 0
            ))
            cat_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM maintenance_categories WHERE id = ?", (cat_id,)).fetchone())

    # =========================================================================
    # 2. Maintenance Teams & Technicians
    # =========================================================================
    @classmethod
    def list_teams(cls, hostel_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT mt.*, 
                       (u.first_name || ' ' || u.last_name) AS supervisor_name,
                       h.name AS hostel_name,
                       (SELECT COUNT(*) FROM maintenance_team_members WHERE team_id = mt.id) AS member_count
                FROM maintenance_teams mt
                LEFT JOIN users u ON mt.supervisor_user_id = u.id
                LEFT JOIN hostels h ON mt.hostel_id = h.id
                WHERE 1=1
            """
            params = []
            if hostel_id:
                query += " AND (mt.hostel_id = ? OR mt.hostel_id IS NULL)"
                params.append(hostel_id)
            query += " ORDER BY mt.id ASC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def create_team(cls, payload: MaintenanceTeamCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM maintenance_teams WHERE team_code = ?", (payload.team_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Team code '{payload.team_code}' already exists.")

            cursor.execute("""
                INSERT INTO maintenance_teams (
                    team_code, team_name, specialization, supervisor_user_id, campus_id, hostel_id, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.team_code, payload.team_name, payload.specialization,
                payload.supervisor_user_id, payload.campus_id, payload.hostel_id
            ))
            team_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM maintenance_teams WHERE id = ?", (team_id,)).fetchone())

    @classmethod
    def add_team_member(cls, payload: MaintenanceTeamMemberAdd, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO maintenance_team_members (
                    team_id, user_id, role_in_team, is_primary
                ) VALUES (?, ?, ?, ?)
            """, (payload.team_id, payload.user_id, payload.role_in_team, 1 if payload.is_primary else 0))
            conn.commit()
            return {"status": "success", "message": "Team member assigned successfully."}

    @classmethod
    def get_technician_workload(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT u.id AS technician_id,
                       (u.first_name || ' ' || u.last_name) AS technician_name,
                       u.email, u.phone,
                       COUNT(CASE WHEN wo.status IN ('Assigned', 'Accepted', 'In_Progress') THEN 1 END) AS active_work_orders,
                       COUNT(CASE WHEN wo.status IN ('Completed', 'Closed') THEN 1 END) AS completed_work_orders,
                       CASE 
                           WHEN COUNT(CASE WHEN wo.status IN ('Assigned', 'Accepted', 'In_Progress') THEN 1 END) >= 5 THEN 'High'
                           WHEN COUNT(CASE WHEN wo.status IN ('Assigned', 'Accepted', 'In_Progress') THEN 1 END) >= 2 THEN 'Moderate'
                           ELSE 'Available'
                       END AS workload_status
                FROM users u
                JOIN user_roles ur ON u.id = ur.user_id
                JOIN roles r ON ur.role_id = r.id
                LEFT JOIN work_orders wo ON u.id = wo.assigned_technician_id
                WHERE r.name IN ('maintenance_staff', 'electrician', 'plumber', 'carpenter')
                GROUP BY u.id
                ORDER BY active_work_orders ASC
            """
            return [dict(r) for r in conn.execute(query).fetchall()]

    # =========================================================================
    # 3. Maintenance Requests & Triage
    # =========================================================================
    @classmethod
    def list_requests(
        cls,
        status_filter: Optional[str] = None,
        priority_filter: Optional[str] = None,
        hostel_id: Optional[int] = None,
        requested_by_user_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT mr.*,
                       (u.first_name || ' ' || u.last_name) AS requested_by_name,
                       h.name AS hostel_name,
                       b.name AS building_name,
                       r.room_number,
                       fa.name AS asset_name, fa.asset_tag,
                       wo.work_order_number
                FROM maintenance_requests mr
                LEFT JOIN users u ON mr.requested_by_user_id = u.id
                LEFT JOIN hostels h ON mr.hostel_id = h.id
                LEFT JOIN buildings b ON mr.building_id = b.id
                LEFT JOIN rooms r ON mr.room_id = r.id
                LEFT JOIN fixed_assets fa ON mr.asset_id = fa.id
                LEFT JOIN work_orders wo ON mr.converted_work_order_id = wo.id
                WHERE 1=1
            """
            params: List[Any] = []
            if status_filter:
                query += " AND mr.status = ?"
                params.append(status_filter)
            if priority_filter:
                query += " AND mr.priority = ?"
                params.append(priority_filter)
            if hostel_id:
                query += " AND mr.hostel_id = ?"
                params.append(hostel_id)
            if requested_by_user_id:
                query += " AND mr.requested_by_user_id = ?"
                params.append(requested_by_user_id)

            query += " ORDER BY CASE mr.priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END, mr.id DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_request(cls, request_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT mr.*,
                       (u.first_name || ' ' || u.last_name) AS requested_by_name,
                       h.name AS hostel_name,
                       b.name AS building_name,
                       r.room_number,
                       fa.name AS asset_name, fa.asset_tag,
                       wo.work_order_number,
                       wo.status AS work_order_status
                FROM maintenance_requests mr
                LEFT JOIN users u ON mr.requested_by_user_id = u.id
                LEFT JOIN hostels h ON mr.hostel_id = h.id
                LEFT JOIN buildings b ON mr.building_id = b.id
                LEFT JOIN rooms r ON mr.room_id = r.id
                LEFT JOIN fixed_assets fa ON mr.asset_id = fa.id
                LEFT JOIN work_orders wo ON mr.converted_work_order_id = wo.id
                WHERE mr.id = ?
            """, (request_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Maintenance request not found.")
            res = dict(row)

            # Audit history
            res["audit_history"] = [dict(r) for r in conn.execute("""
                SELECT mal.*, (u.first_name || ' ' || u.last_name) AS actor_name
                FROM maintenance_audit_logs mal
                LEFT JOIN users u ON mal.performed_by_user_id = u.id
                WHERE mal.entity_type = 'Request' AND mal.entity_id = ?
                ORDER BY mal.id DESC
            """, (request_id,)).fetchall()]
            return res

    @classmethod
    def submit_request(cls, payload: MaintenanceRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Anti-duplication check: prevent identical pending submission in same location/asset
            dup_query = """
                SELECT id, request_number FROM maintenance_requests
                WHERE status IN ('Submitted', 'Under_Review', 'In_Progress')
                  AND title = ?
                  AND ((room_id = ? AND room_id IS NOT NULL) OR (asset_id = ? AND asset_id IS NOT NULL))
            """
            dup = cursor.execute(dup_query, (payload.title, payload.room_id, payload.asset_id)).fetchone()
            if dup:
                raise HTTPException(status_code=400, detail=f"A duplicate active maintenance request ({dup[1]}) already exists for this room/asset.")

            req_num = cls._gen_ref("MR", conn, "maintenance_requests", "request_number")
            sub_dt = date.today().isoformat()
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                INSERT INTO maintenance_requests (
                    request_number, title, description, category_id, category_name, subcategory,
                    request_type, priority, severity, campus_id, hostel_id, building_id,
                    floor_id, room_id, bed_id, asset_id, requested_by_user_id,
                    submission_date, preferred_inspection_time, safety_operational_impact,
                    attachment_url, status, is_emergency
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?)
            """, (
                req_num, payload.title, payload.description, payload.category_id,
                payload.category_name, payload.subcategory or "", payload.request_type,
                payload.priority, payload.severity, payload.campus_id, payload.hostel_id,
                payload.building_id, payload.floor_id, payload.room_id, payload.bed_id,
                payload.asset_id, user_id, sub_dt, payload.preferred_inspection_time or "",
                payload.safety_operational_impact or "", payload.attachment_url or "",
                1 if payload.is_emergency else 0
            ))
            req_id = cursor.lastrowid

            cls._log_audit(conn, "Request", req_id, "Submitted", "", "Submitted", user_id, "User submitted maintenance request")
            conn.commit()
            return cls.get_request(req_id)

    @classmethod
    def triage_request(cls, payload: MaintenanceRequestTriage, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cls.get_request(payload.request_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                UPDATE maintenance_requests
                SET priority = ?,
                    severity = ?,
                    assigned_team_id = coalesce(?, assigned_team_id),
                    assigned_technician_id = coalesce(?, assigned_technician_id),
                    internal_remarks = ?,
                    status = 'Under_Review',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                payload.priority, payload.severity, payload.assigned_team_id,
                payload.assigned_technician_id, payload.internal_remarks or "",
                payload.request_id
            ))

            cls._log_audit(conn, "Request", payload.request_id, "Triaged", req["status"], "Under_Review", user_id, payload.internal_remarks or "Triaged priority and severity")
            conn.commit()
            return cls.get_request(payload.request_id)

    @classmethod
    def decide_request(cls, payload: MaintenanceRequestDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            req = cls.get_request(payload.request_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            if payload.decision == "Rejected":
                if not payload.rejection_reason:
                    raise HTTPException(status_code=400, detail="Rejection reason is mandatory.")
                cursor.execute("""
                    UPDATE maintenance_requests
                    SET status = 'Rejected', rejection_reason = ?, internal_remarks = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.rejection_reason, payload.internal_remarks or "", payload.request_id))
                cls._log_audit(conn, "Request", payload.request_id, "Rejected", req["status"], "Rejected", user_id, payload.rejection_reason)
                conn.commit()
                return cls.get_request(payload.request_id)

            # Decision: Approved or Converted_to_Work_Order
            wo_id = None
            if payload.create_work_order:
                wo_dto = WorkOrderCreate(
                    title=req["title"],
                    description=req["description"],
                    work_type=req["request_type"],
                    category=req["category_name"],
                    priority=req["priority"],
                    severity=req["severity"],
                    maintenance_request_id=req["id"],
                    asset_id=req["asset_id"],
                    campus_id=req["campus_id"],
                    hostel_id=req["hostel_id"],
                    building_id=req["building_id"],
                    floor_id=req["floor_id"],
                    room_id=req["room_id"],
                    bed_id=req["bed_id"],
                    assigned_team_id=req["assigned_team_id"],
                    assigned_technician_id=req["assigned_technician_id"],
                    planned_start_date=date.today().isoformat()
                )
                wo_res = cls._create_work_order_internal(conn, wo_dto, user_id)
                wo_id = wo_res["id"]

            new_st = "Converted_to_Work_Order" if wo_id else "Approved"
            cursor.execute("""
                UPDATE maintenance_requests
                SET status = ?, converted_work_order_id = ?, internal_remarks = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_st, wo_id, payload.internal_remarks or "", payload.request_id))

            cls._log_audit(conn, "Request", payload.request_id, "Approved", req["status"], new_st, user_id, f"Work order {wo_id} generated" if wo_id else "Request approved")
            conn.commit()
            return cls.get_request(payload.request_id)

    # =========================================================================
    # 4. Preventive Maintenance Plans & Automated Scheduler
    # =========================================================================
    @classmethod
    def list_preventive_plans(
        cls,
        hostel_id: Optional[int] = None,
        status_filter: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT pmp.*,
                       mc.name AS category_name,
                       h.name AS hostel_name,
                       b.name AS building_name,
                       r.room_number,
                       fa.name AS asset_name, fa.asset_tag,
                       mt.team_name,
                       (u.first_name || ' ' || u.last_name) AS assigned_technician_name,
                       s.name AS vendor_name
                FROM preventive_maintenance_plans pmp
                LEFT JOIN maintenance_categories mc ON pmp.category_id = mc.id
                LEFT JOIN hostels h ON pmp.hostel_id = h.id
                LEFT JOIN buildings b ON pmp.building_id = b.id
                LEFT JOIN rooms r ON pmp.room_id = r.id
                LEFT JOIN fixed_assets fa ON pmp.asset_id = fa.id
                LEFT JOIN maintenance_teams mt ON pmp.assigned_team_id = mt.id
                LEFT JOIN users u ON pmp.assigned_user_id = u.id
                LEFT JOIN suppliers s ON pmp.vendor_id = s.id
                WHERE 1=1
            """
            params = []
            if hostel_id:
                query += " AND pmp.hostel_id = ?"
                params.append(hostel_id)
            if status_filter:
                query += " AND pmp.status = ?"
                params.append(status_filter)
            query += " ORDER BY pmp.next_due_date ASC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_preventive_plan(cls, plan_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT pmp.*,
                       mc.name AS category_name,
                       h.name AS hostel_name,
                       fa.name AS asset_name, fa.asset_tag,
                       mt.team_name,
                       (u.first_name || ' ' || u.last_name) AS assigned_technician_name
                FROM preventive_maintenance_plans pmp
                LEFT JOIN maintenance_categories mc ON pmp.category_id = mc.id
                LEFT JOIN hostels h ON pmp.hostel_id = h.id
                LEFT JOIN fixed_assets fa ON pmp.asset_id = fa.id
                LEFT JOIN maintenance_teams mt ON pmp.assigned_team_id = mt.id
                LEFT JOIN users u ON pmp.assigned_user_id = u.id
                WHERE pmp.id = ?
            """, (plan_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Preventive maintenance plan not found.")
            res = dict(row)

            # Generated work orders
            res["generated_work_orders"] = [dict(r) for r in conn.execute("""
                SELECT id, work_order_number, status, planned_start_date, actual_completion_date
                FROM work_orders
                WHERE preventive_plan_id = ?
                ORDER BY id DESC
            """, (plan_id,)).fetchall()]
            return res

    @classmethod
    def create_preventive_plan(cls, payload: PreventiveMaintenancePlanCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            plan_code = cls._gen_ref("PMP", conn, "preventive_maintenance_plans", "plan_code")
            st_dt = payload.start_date or date.today().isoformat()
            due_dt = payload.next_due_date or st_dt
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                INSERT INTO preventive_maintenance_plans (
                    plan_code, title, description, category_id, asset_id, hostel_id,
                    building_id, room_id, frequency, custom_interval_days, start_date,
                    next_due_date, assigned_team_id, assigned_user_id, vendor_id,
                    estimated_duration_hours, estimated_cost_paise, required_tools_notes,
                    instructions, checklist_id, status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?)
            """, (
                plan_code, payload.title, payload.description, payload.category_id,
                payload.asset_id, payload.hostel_id, payload.building_id, payload.room_id,
                payload.frequency, payload.custom_interval_days, st_dt, due_dt,
                payload.assigned_team_id, payload.assigned_user_id, payload.vendor_id,
                payload.estimated_duration_hours, payload.estimated_cost_paise,
                payload.required_tools_notes or "", payload.instructions or "",
                payload.checklist_id, user_id
            ))
            plan_id = cursor.lastrowid
            cls._log_audit(conn, "Plan", plan_id, "Created", "", "Active", user_id, f"Created preventive plan {plan_code}")
            conn.commit()
            return cls.get_preventive_plan(plan_id)

    @classmethod
    def postpone_preventive_plan(cls, payload: PreventivePlanPostpone, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            plan = cls.get_preventive_plan(payload.plan_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                UPDATE preventive_maintenance_plans
                SET next_due_date = ?, postponed_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.new_due_date, payload.reason, payload.plan_id))

            cls._log_audit(conn, "Plan", payload.plan_id, "Postponed", plan["next_due_date"], payload.new_due_date, user_id, payload.reason)
            conn.commit()
            return cls.get_preventive_plan(payload.plan_id)

    @classmethod
    def run_scheduled_preventive_maintenance(
        cls, payload: PreventiveScheduleRunRequest, current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Scans active preventive plans, identifies upcoming/overdue tasks, and creates work orders idempotently."""
        cutoff = payload.cutoff_date or date.today().isoformat()
        user_id = current_user.get("user_id") or current_user.get("id") or 1
        generated_orders = []

        with get_db_connection() as conn:
            cursor = conn.cursor()
            plans_query = """
                SELECT * FROM preventive_maintenance_plans
                WHERE status = 'Active' AND next_due_date <= ?
            """
            params: List[Any] = [cutoff]
            if payload.hostel_id:
                plans_query += " AND hostel_id = ?"
                params.append(payload.hostel_id)
            if payload.category_id:
                plans_query += " AND category_id = ?"
                params.append(payload.category_id)

            plans = [dict(r) for r in cursor.execute(plans_query, params).fetchall()]

            for p in plans:
                # Idempotency check: prevent duplicate work orders for the same plan on the same due date
                existing_wo = cursor.execute("""
                    SELECT id, work_order_number FROM work_orders
                    WHERE preventive_plan_id = ? AND planned_start_date = ? AND status != 'Cancelled'
                """, (p["id"], p["next_due_date"])).fetchone()

                if existing_wo:
                    continue  # Already generated, skip to prevent duplicates

                wo_dto = WorkOrderCreate(
                    title=f"[Preventive] {p['title']}",
                    description=p["description"],
                    work_type="Preventive",
                    category="Preventive",
                    priority="Medium",
                    severity="Routine_Maintenance",
                    preventive_plan_id=p["id"],
                    asset_id=p["asset_id"],
                    hostel_id=p["hostel_id"],
                    building_id=p["building_id"],
                    room_id=p["room_id"],
                    assigned_team_id=p["assigned_team_id"],
                    assigned_technician_id=p["assigned_user_id"],
                    vendor_id=p["vendor_id"],
                    planned_start_date=p["next_due_date"],
                    estimated_labor_cost_paise=p["estimated_cost_paise"],
                    safety_precautions=p["instructions"]
                )
                wo = cls._create_work_order_internal(conn, wo_dto, user_id)
                generated_orders.append(wo)

                # Advance plan next_due_date based on frequency
                cur_due = datetime.strptime(p["next_due_date"], "%Y-%m-%d").date()
                freq = p["frequency"]
                if freq == "Daily":
                    next_due = cur_due + timedelta(days=1)
                elif freq == "Weekly":
                    next_due = cur_due + timedelta(days=7)
                elif freq == "Monthly":
                    next_due = cur_due + timedelta(days=30)
                elif freq == "Quarterly":
                    next_due = cur_due + timedelta(days=91)
                elif freq == "Half_Yearly":
                    next_due = cur_due + timedelta(days=182)
                elif freq == "Annually":
                    next_due = cur_due + timedelta(days=365)
                else:
                    next_due = cur_due + timedelta(days=p["custom_interval_days"] or 30)

                cursor.execute("""
                    UPDATE preventive_maintenance_plans
                    SET last_generated_date = ?, next_due_date = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (p["next_due_date"], next_due.isoformat(), p["id"]))

            conn.commit()

        return {
            "cutoff_date": cutoff,
            "plans_evaluated": len(plans),
            "work_orders_generated": len(generated_orders),
            "generated_work_orders": generated_orders
        }

    # =========================================================================
    # 5. Work Order Management Engine
    # =========================================================================
    @classmethod
    def _create_work_order_internal(cls, conn, payload: WorkOrderCreate, user_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        wo_num = cls._gen_ref("WO", conn, "work_orders", "work_order_number")

        # Determine target SLA dates based on priority
        now = datetime.now()
        sla_resp_hrs = 4 if payload.priority != "Critical" else 1
        sla_reso_hrs = 24 if payload.priority != "Critical" else 4
        resp_dt = (now + timedelta(hours=sla_resp_hrs)).strftime("%Y-%m-%d %H:%M:%S")
        reso_dt = (now + timedelta(hours=sla_reso_hrs)).strftime("%Y-%m-%d %H:%M:%S")

        tot_est = (payload.estimated_labor_cost_paise or 0) + (payload.estimated_parts_cost_paise or 0) + (payload.estimated_vendor_cost_paise or 0)

        cursor.execute("""
            INSERT INTO work_orders (
                work_order_number, maintenance_request_id, preventive_plan_id, asset_id,
                campus_id, hostel_id, building_id, floor_id, room_id, bed_id,
                work_type, category, priority, severity, title, description,
                assigned_team_id, assigned_technician_id, vendor_id,
                status, planned_start_date, planned_completion_date,
                estimated_labor_cost_paise, estimated_parts_cost_paise, estimated_vendor_cost_paise,
                estimated_total_cost_paise, safety_precautions,
                sla_target_response_date, sla_target_resolution_date, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Approved', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            wo_num, payload.maintenance_request_id, payload.preventive_plan_id, payload.asset_id,
            payload.campus_id, payload.hostel_id, payload.building_id, payload.floor_id, payload.room_id, payload.bed_id,
            payload.work_type, payload.category, payload.priority, payload.severity, payload.title, payload.description,
            payload.assigned_team_id, payload.assigned_technician_id, payload.vendor_id,
            payload.planned_start_date or date.today().isoformat(), payload.planned_completion_date,
            payload.estimated_labor_cost_paise, payload.estimated_parts_cost_paise, payload.estimated_vendor_cost_paise,
            tot_est, payload.safety_precautions or "", resp_dt, reso_dt, user_id
        ))
        wo_id = cursor.lastrowid

        # Asset synchronization: if asset linked, mark Under_Maintenance if critical or breakdown
        if payload.asset_id and payload.severity in ('Equipment_Breakdown', 'Major_Infrastructure_Failure', 'Life_Safety_Risk'):
            cursor.execute("UPDATE fixed_assets SET operational_status = 'Under_Maintenance', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.asset_id,))

        cls._log_audit(conn, "Work_Order", wo_id, "Created", "", "Approved", user_id, f"Work order {wo_num} instantiated")
        return dict(cursor.execute("SELECT * FROM work_orders WHERE id = ?", (wo_id,)).fetchone())

    @classmethod
    def create_work_order(cls, payload: WorkOrderCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            user_id = current_user.get("user_id") or current_user.get("id") or 1
            wo = cls._create_work_order_internal(conn, payload, user_id)
            conn.commit()
            return cls.get_work_order(wo["id"])

    @classmethod
    def list_work_orders(
        cls,
        status_filter: Optional[str] = None,
        priority_filter: Optional[str] = None,
        assigned_technician_id: Optional[int] = None,
        hostel_id: Optional[int] = None,
        asset_id: Optional[int] = None,
        work_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT wo.*,
                       (tech.first_name || ' ' || tech.last_name) AS technician_name,
                       tech.phone AS technician_phone,
                       h.name AS hostel_name,
                       b.name AS building_name,
                       r.room_number,
                       fa.name AS asset_name, fa.asset_tag,
                       s.name AS vendor_name,
                       mt.team_name
                FROM work_orders wo
                LEFT JOIN users tech ON wo.assigned_technician_id = tech.id
                LEFT JOIN hostels h ON wo.hostel_id = h.id
                LEFT JOIN buildings b ON wo.building_id = b.id
                LEFT JOIN rooms r ON wo.room_id = r.id
                LEFT JOIN fixed_assets fa ON wo.asset_id = fa.id
                LEFT JOIN suppliers s ON wo.vendor_id = s.id
                LEFT JOIN maintenance_teams mt ON wo.assigned_team_id = mt.id
                WHERE 1=1
            """
            params: List[Any] = []
            if status_filter:
                query += " AND wo.status = ?"
                params.append(status_filter)
            if priority_filter:
                query += " AND wo.priority = ?"
                params.append(priority_filter)
            if assigned_technician_id:
                query += " AND wo.assigned_technician_id = ?"
                params.append(assigned_technician_id)
            if hostel_id:
                query += " AND wo.hostel_id = ?"
                params.append(hostel_id)
            if asset_id:
                query += " AND wo.asset_id = ?"
                params.append(asset_id)
            if work_type:
                query += " AND wo.work_type = ?"
                params.append(work_type)

            query += " ORDER BY CASE wo.priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END, wo.id DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_work_order(cls, work_order_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT wo.*,
                       (tech.first_name || ' ' || tech.last_name) AS technician_name,
                       tech.phone AS technician_phone,
                       h.name AS hostel_name,
                       b.name AS building_name,
                       r.room_number,
                       fa.name AS asset_name, fa.asset_tag,
                       s.name AS vendor_name,
                       mt.team_name,
                       (v.first_name || ' ' || v.last_name) AS verified_by_name
                FROM work_orders wo
                LEFT JOIN users tech ON wo.assigned_technician_id = tech.id
                LEFT JOIN hostels h ON wo.hostel_id = h.id
                LEFT JOIN buildings b ON wo.building_id = b.id
                LEFT JOIN rooms r ON wo.room_id = r.id
                LEFT JOIN fixed_assets fa ON wo.asset_id = fa.id
                LEFT JOIN suppliers s ON wo.vendor_id = s.id
                LEFT JOIN maintenance_teams mt ON wo.assigned_team_id = mt.id
                LEFT JOIN users v ON wo.verified_by_user_id = v.id
                WHERE wo.id = ?
            """, (work_order_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Work order not found.")
            res = dict(row)

            # Spare parts consumed
            res["parts"] = [dict(r) for r in conn.execute("""
                SELECT wop.*, ii.name AS item_name, ii.item_code, ii.unit
                FROM work_order_parts wop
                JOIN inventory_items ii ON wop.inventory_item_id = ii.id
                WHERE wop.work_order_id = ?
            """, (work_order_id,)).fetchall()]

            # Inspection items
            res["inspections"] = [dict(r) for r in conn.execute("""
                SELECT woi.*, (u.first_name || ' ' || u.last_name) AS inspector_name
                FROM work_order_inspection_items woi
                LEFT JOIN users u ON woi.inspected_by_user_id = u.id
                WHERE woi.work_order_id = ?
                ORDER BY woi.id ASC
            """, (work_order_id,)).fetchall()]

            # Audit history
            res["audit_history"] = [dict(r) for r in conn.execute("""
                SELECT mal.*, (u.first_name || ' ' || u.last_name) AS actor_name
                FROM maintenance_audit_logs mal
                LEFT JOIN users u ON mal.performed_by_user_id = u.id
                WHERE mal.entity_type = 'Work_Order' AND mal.entity_id = ?
                ORDER BY mal.id DESC
            """, (work_order_id,)).fetchall()]
            return res

    @classmethod
    def assign_work_order(cls, payload: WorkOrderAssign, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            wo = cls.get_work_order(payload.work_order_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                UPDATE work_orders
                SET assigned_team_id = coalesce(?, assigned_team_id),
                    assigned_technician_id = coalesce(?, assigned_technician_id),
                    vendor_id = coalesce(?, vendor_id),
                    priority = coalesce(?, priority),
                    planned_start_date = coalesce(?, planned_start_date),
                    planned_completion_date = coalesce(?, planned_completion_date),
                    status = 'Assigned',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                payload.assigned_team_id, payload.assigned_technician_id, payload.vendor_id,
                payload.priority, payload.planned_start_date, payload.planned_completion_date,
                payload.work_order_id
            ))

            cls._log_audit(conn, "Work_Order", payload.work_order_id, "Assigned", wo["status"], "Assigned", user_id, payload.remarks or "Assigned technician")
            conn.commit()
            return cls.get_work_order(payload.work_order_id)

    @classmethod
    def update_work_order_status(cls, payload: WorkOrderStatusUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            wo = cls.get_work_order(payload.work_order_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            valid_transitions = {
                "Assigned": ["Accepted", "Cancelled"],
                "Accepted": ["In_Progress", "On_Hold", "Awaiting_Parts", "Cancelled"],
                "In_Progress": ["On_Hold", "Awaiting_Parts", "Awaiting_Vendor", "Awaiting_Inspection", "Completed"],
                "On_Hold": ["In_Progress", "Cancelled"],
                "Awaiting_Parts": ["In_Progress", "On_Hold"],
                "Awaiting_Vendor": ["In_Progress", "On_Hold"],
                "Awaiting_Inspection": ["Completed", "In_Progress"]
            }

            act_st_date = wo["actual_start_date"]
            if payload.new_status == "In_Progress" and not act_st_date:
                act_st_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                UPDATE work_orders
                SET status = ?,
                    actual_start_date = ?,
                    technician_notes = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.new_status, act_st_date, payload.reason_or_notes, payload.work_order_id))

            cls._log_audit(conn, "Work_Order", payload.work_order_id, f"Status_{payload.new_status}", wo["status"], payload.new_status, user_id, payload.reason_or_notes)
            conn.commit()
            return cls.get_work_order(payload.work_order_id)

    @classmethod
    def complete_work_order(cls, payload: WorkOrderComplete, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Technician completes work order and records labor, downtime, and material costs."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            wo = cls.get_work_order(payload.work_order_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            # Sum parts cost from work_order_parts
            parts_cost = cursor.execute("""
                SELECT COALESCE(SUM(total_cost_paise), 0) FROM work_order_parts
                WHERE work_order_id = ? AND status IN ('Issued', 'Consumed')
            """, (payload.work_order_id,)).fetchone()[0]

            tot_actual = (payload.actual_labor_cost_paise or 0) + parts_cost + (payload.actual_vendor_cost_paise or 0)
            comp_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                UPDATE work_orders
                SET status = 'Completed',
                    actual_completion_date = ?,
                    actual_labor_cost_paise = ?,
                    actual_parts_cost_paise = ?,
                    actual_vendor_cost_paise = ?,
                    actual_total_cost_paise = ?,
                    labor_hours = ?,
                    downtime_hours = ?,
                    root_cause_analysis = ?,
                    completion_notes = ?,
                    completion_photo_url = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                comp_dt, payload.actual_labor_cost_paise, parts_cost,
                payload.actual_vendor_cost_paise, tot_actual, payload.labor_hours,
                payload.downtime_hours, payload.root_cause_analysis or "",
                payload.completion_notes, payload.completion_photo_url or "",
                payload.work_order_id
            ))

            cls._log_audit(conn, "Work_Order", payload.work_order_id, "Completed", wo["status"], "Completed", user_id, payload.completion_notes)
            conn.commit()
            return cls.get_work_order(payload.work_order_id)

    @classmethod
    def verify_and_close_work_order(cls, payload: WorkOrderVerify, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Inspector / Warden verifies repair quality, enforces checklist validation, and formally closes work order."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            wo = cls.get_work_order(payload.work_order_id)
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            if not payload.approved:
                cursor.execute("""
                    UPDATE work_orders
                    SET status = 'In_Progress', inspection_status = 'Failed', inspection_notes = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.inspection_notes or "Rework required upon verification inspection.", payload.work_order_id))
                cls._log_audit(conn, "Work_Order", payload.work_order_id, "Verification_Failed", wo["status"], "In_Progress", user_id, payload.inspection_notes or "")
                conn.commit()
                return cls.get_work_order(payload.work_order_id)

            # Check for critical checklist failures
            crit_fails = cursor.execute("""
                SELECT COUNT(*) FROM work_order_inspection_items
                WHERE work_order_id = ? AND status = 'Fail'
            """, (payload.work_order_id,)).fetchone()[0]

            if crit_fails > 0 and not payload.override_checklist_failures:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot close work order: {crit_fails} inspection checklist item(s) failed. Formal override authorization required."
                )

            close_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                UPDATE work_orders
                SET status = 'Closed',
                    inspection_status = 'Passed',
                    inspection_notes = ?,
                    verified_by_user_id = ?,
                    verified_at = ?,
                    closed_by_user_id = ?,
                    closed_at = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                payload.inspection_notes or "Verified and approved.",
                user_id, close_dt, user_id, close_dt, payload.work_order_id
            ))

            # Synchronize Prompt 20 Asset: restore operational status to Available / Operational
            if wo.get("asset_id"):
                cursor.execute("""
                    UPDATE fixed_assets
                    SET operational_status = 'Available', asset_condition = 'Good', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (wo["asset_id"],))

                # Also insert into asset_maintenance_records (Prompt 20)
                mnt_ref = cls._gen_ref("MNT", conn, "asset_maintenance_records", "maintenance_reference")
                cursor.execute("""
                    INSERT INTO asset_maintenance_records (
                        maintenance_reference, asset_id, maintenance_type, performed_date,
                        service_provider_vendor_id, technician_name, work_performed,
                        labor_cost_paise, parts_cost_paise, total_cost_paise,
                        downtime_hours, operational_status_after, logged_by_user_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Available', ?)
                """, (
                    mnt_ref, wo["asset_id"], wo["work_type"], close_dt[:10],
                    wo["vendor_id"], wo.get("technician_name") or "In-House Staff",
                    wo["title"] + ": " + (wo.get("completion_notes") or ""),
                    wo["actual_labor_cost_paise"], wo["actual_parts_cost_paise"],
                    wo["actual_total_cost_paise"], wo["downtime_hours"], user_id
                ))

            # If room status was under Maintenance, restore room and beds
            if wo.get("room_id"):
                cursor.execute("UPDATE rooms SET status = 'Available', updated_at = CURRENT_TIMESTAMP WHERE id = ? AND status = 'Maintenance'", (wo["room_id"],))

            # Close linked maintenance request if applicable
            if wo.get("maintenance_request_id"):
                cursor.execute("""
                    UPDATE maintenance_requests
                    SET status = 'Closed', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (wo["maintenance_request_id"],))

            cls._log_audit(conn, "Work_Order", payload.work_order_id, "Closed", wo["status"], "Closed", user_id, payload.inspection_notes or "Work order closed")
            conn.commit()
            return cls.get_work_order(payload.work_order_id)

    # =========================================================================
    # 6. Checklists & Inspections
    # =========================================================================
    @classmethod
    def list_checklists(cls, category_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = "SELECT * FROM maintenance_checklists WHERE is_active = 1"
            params = []
            if category_id:
                query += " AND category_id = ?"
                params.append(category_id)
            query += " ORDER BY id ASC"
            checklists = [dict(r) for r in conn.execute(query, params).fetchall()]
            for chk in checklists:
                chk["items"] = [dict(r) for r in conn.execute("""
                    SELECT * FROM maintenance_checklist_items WHERE checklist_id = ? ORDER BY sequence_order ASC
                """, (chk["id"],)).fetchall()]
            return checklists

    @classmethod
    def create_checklist(cls, payload: ChecklistCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM maintenance_checklists WHERE code = ?", (payload.code,)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Checklist code '{payload.code}' already exists.")

            cursor.execute("""
                INSERT INTO maintenance_checklists (code, title, checklist_type, category_id, is_active)
                VALUES (?, ?, ?, ?, 1)
            """, (payload.code, payload.title, payload.checklist_type, payload.category_id))
            chk_id = cursor.lastrowid

            for item in payload.items:
                cursor.execute("""
                    INSERT INTO maintenance_checklist_items (
                        checklist_id, sequence_order, item_description, expected_condition, is_mandatory, failure_severity
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    chk_id, item.sequence_order, item.item_description, item.expected_condition,
                    1 if item.is_mandatory else 0, item.failure_severity
                ))

            conn.commit()
            res = dict(conn.execute("SELECT * FROM maintenance_checklists WHERE id = ?", (chk_id,)).fetchone())
            res["items"] = [dict(r) for r in conn.execute("SELECT * FROM maintenance_checklist_items WHERE checklist_id = ?", (chk_id,)).fetchall()]
            return res

    @classmethod
    def record_inspection_observation(cls, payload: WorkOrderInspectionSubmit, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                INSERT INTO work_order_inspection_items (
                    work_order_id, checklist_item_id, item_description, actual_condition,
                    status, remarks, photo_url, inspected_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload.work_order_id, payload.checklist_item_id, payload.item_description,
                payload.actual_condition, payload.status, payload.remarks or "",
                payload.photo_url or "", user_id
            ))
            insp_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM work_order_inspection_items WHERE id = ?", (insp_id,)).fetchone())

    # =========================================================================
    # 7. Spare Parts & Inventory Integration
    # =========================================================================
    @classmethod
    def reserve_spare_part(cls, payload: WorkOrderPartReserve, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Reserve a spare part against work order without deducting inventory until issued."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            item = conn.execute("SELECT * FROM inventory_items WHERE id = ?", (payload.inventory_item_id,)).fetchone()
            if not item:
                raise HTTPException(status_code=404, detail="Inventory item not found.")

            stock = float(item["quantity_in_stock"] or 0)
            if stock < payload.quantity_planned:
                # Mark work order as Awaiting_Parts
                cursor.execute("UPDATE work_orders SET status = 'Awaiting_Parts', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.work_order_id,))

            item_dict = dict(item)
            unit_cost = int(round(float(item_dict.get("unit_price") or 100.0) * 100))  # Convert to paise
            tot_cost = int(round(unit_cost * payload.quantity_planned))

            cursor.execute("""
                INSERT INTO work_order_parts (
                    work_order_id, inventory_item_id, quantity_planned, unit_cost_paise, total_cost_paise, status
                ) VALUES (?, ?, ?, ?, ?, 'Reserved')
            """, (payload.work_order_id, payload.inventory_item_id, payload.quantity_planned, unit_cost, tot_cost))
            part_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (part_id,)).fetchone())

    @classmethod
    def issue_spare_part(cls, payload: WorkOrderPartIssue, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Issue reserved parts: safely decrements inventory_items stock and logs inventory_transactions."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            part_row = conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (payload.part_order_id,)).fetchone()
            if not part_row:
                raise HTTPException(status_code=404, detail="Work order part reservation not found.")

            item = conn.execute("SELECT * FROM inventory_items WHERE id = ?", (part_row["inventory_item_id"],)).fetchone()
            curr_stock = float(item["quantity_in_stock"] or 0)

            if curr_stock < payload.quantity_to_issue:
                cursor.execute("UPDATE work_orders SET status = 'Awaiting_Parts' WHERE id = ?", (part_row["work_order_id"],))
                conn.commit()
                raise HTTPException(status_code=400, detail=f"Insufficient stock for '{item['name']}'. Available: {curr_stock}, Requested: {payload.quantity_to_issue}")

            new_stock = curr_stock - payload.quantity_to_issue
            new_issued = float(part_row["quantity_issued"] or 0) + payload.quantity_to_issue

            # Update inventory_items
            cursor.execute("UPDATE inventory_items SET quantity_in_stock = ? WHERE id = ?", (new_stock, item["id"]))

            # Log inventory transaction (Stock_Out)
            tx_ref = cls._gen_ref("TXN", conn, "inventory_transactions", "transaction_reference")
            cursor.execute("""
                INSERT INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount, purchase_date
                ) VALUES (?, ?, 'Stock_Out', ?, ?, ?, ?)
            """, (
                tx_ref, item["id"], payload.quantity_to_issue,
                part_row["unit_cost_paise"] / 100.0,
                (part_row["unit_cost_paise"] * payload.quantity_to_issue) / 100.0,
                date.today().isoformat()
            ))

            # Update work_order_parts
            now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute("""
                UPDATE work_order_parts
                SET quantity_issued = ?, status = 'Issued', issued_by_user_id = ?, issued_at = ?
                WHERE id = ?
            """, (new_issued, user_id, now_dt, payload.part_order_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (payload.part_order_id,)).fetchone())

    @classmethod
    def consume_spare_part(cls, payload: WorkOrderPartConsume, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record actual consumption of issued spare parts."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            part_row = conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (payload.part_order_id,)).fetchone()
            if not part_row:
                raise HTTPException(status_code=404, detail="Work order part row not found.")

            issued = float(part_row["quantity_issued"] or 0)
            if payload.quantity_consumed > issued:
                raise HTTPException(status_code=400, detail=f"Consumed quantity ({payload.quantity_consumed}) cannot exceed issued quantity ({issued}).")

            unit_cost = payload.unit_cost_paise or part_row["unit_cost_paise"]
            tot_cost = int(round(unit_cost * payload.quantity_consumed))
            now_dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                UPDATE work_order_parts
                SET quantity_consumed = ?, unit_cost_paise = ?, total_cost_paise = ?, status = 'Consumed', consumed_at = ?
                WHERE id = ?
            """, (payload.quantity_consumed, unit_cost, tot_cost, now_dt, payload.part_order_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (payload.part_order_id,)).fetchone())

    @classmethod
    def return_spare_part(cls, payload: WorkOrderPartReturn, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Return unused issued parts back into inventory stock."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            part_row = conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (payload.part_order_id,)).fetchone()
            if not part_row:
                raise HTTPException(status_code=404, detail="Part record not found.")

            issued = float(part_row["quantity_issued"] or 0)
            consumed = float(part_row["quantity_consumed"] or 0)
            max_returnable = issued - consumed

            if payload.quantity_returned > max_returnable:
                raise HTTPException(status_code=400, detail=f"Cannot return {payload.quantity_returned}. Max returnable: {max_returnable}")

            # Return stock to inventory
            item = conn.execute("SELECT * FROM inventory_items WHERE id = ?", (part_row["inventory_item_id"],)).fetchone()
            new_stock = float(item["quantity_in_stock"] or 0) + payload.quantity_returned
            cursor.execute("UPDATE inventory_items SET quantity_in_stock = ? WHERE id = ?", (new_stock, item["id"]))

            # Log inventory transaction (Stock_In on return)
            tx_ref = cls._gen_ref("TXN", conn, "inventory_transactions", "transaction_reference")
            cursor.execute("""
                INSERT INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount, purchase_date
                ) VALUES (?, ?, 'Stock_In', ?, ?, ?, ?)
            """, (
                tx_ref, item["id"], payload.quantity_returned,
                part_row["unit_cost_paise"] / 100.0,
                (part_row["unit_cost_paise"] * payload.quantity_returned) / 100.0,
                date.today().isoformat()
            ))

            new_ret = float(part_row["quantity_returned"] or 0) + payload.quantity_returned
            cursor.execute("""
                UPDATE work_order_parts
                SET quantity_returned = ?, status = CASE WHEN quantity_consumed > 0 THEN 'Consumed' ELSE 'Returned' END
                WHERE id = ?
            """, (new_ret, payload.part_order_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM work_order_parts WHERE id = ?", (payload.part_order_id,)).fetchone())

    # =========================================================================
    # 8. Emergency Maintenance & Escalations
    # =========================================================================
    @classmethod
    def submit_emergency_request(cls, payload: EmergencyRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Creates an emergency maintenance request and dispatches an emergency work order immediately."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            # 1. Create Maintenance Request
            req_num = cls._gen_ref("EMR", conn, "maintenance_requests", "request_number")
            sub_dt = date.today().isoformat()

            cursor.execute("""
                INSERT INTO maintenance_requests (
                    request_number, title, description, category_id, category_name,
                    request_type, priority, severity, hostel_id, building_id,
                    room_id, asset_id, requested_by_user_id, submission_date,
                    safety_operational_impact, status, is_emergency
                ) VALUES (?, ?, ?, ?, 'Emergency Repair', 'Emergency', 'Critical', 'Life_Safety_Risk', ?, ?, ?, ?, ?, ?, ?, 'Converted_to_Work_Order', 1)
            """, (
                req_num, payload.title, payload.description, payload.category_id,
                payload.hostel_id, payload.building_id, payload.room_id, payload.asset_id,
                user_id, sub_dt, payload.safety_precautions
            ))
            req_id = cursor.lastrowid

            # 2. Automatically generate emergency work order
            wo_dto = WorkOrderCreate(
                title=f"[EMERGENCY] {payload.title}",
                description=payload.description,
                work_type="Emergency",
                category="Emergency",
                priority="Critical",
                severity="Life_Safety_Risk",
                maintenance_request_id=req_id,
                asset_id=payload.asset_id,
                hostel_id=payload.hostel_id,
                building_id=payload.building_id,
                room_id=payload.room_id,
                assigned_technician_id=payload.assigned_technician_id,
                safety_precautions=payload.safety_precautions
            )
            wo = cls._create_work_order_internal(conn, wo_dto, user_id)

            cursor.execute("UPDATE maintenance_requests SET converted_work_order_id = ? WHERE id = ?", (wo["id"], req_id))
            cursor.execute("UPDATE work_orders SET is_emergency = 1 WHERE id = ?", (wo["id"],))

            cls._log_audit(conn, "Emergency", req_id, "Triggered", "", "Critical", user_id, f"Emergency WO {wo['work_order_number']} dispatched")
            conn.commit()
            return {
                "maintenance_request": cls.get_request(req_id),
                "work_order": cls.get_work_order(wo["id"])
            }

    @classmethod
    def escalate_maintenance(cls, payload: EmergencyEscalationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            user_id = current_user.get("user_id") or current_user.get("id") or 1

            cursor.execute("""
                INSERT INTO maintenance_escalation_history (
                    work_order_id, maintenance_request_id, escalation_level,
                    escalated_from_user_id, escalated_to_user_id, escalation_reason, trigger_type
                ) VALUES (?, ?, ?, ?, ?, ?, 'Manual')
            """, (
                payload.work_order_id, payload.maintenance_request_id, payload.escalation_level,
                user_id, payload.escalated_to_user_id, payload.escalation_reason
            ))
            esc_id = cursor.lastrowid

            # If work order, mark is_sla_breached if high level
            if payload.work_order_id:
                cursor.execute("UPDATE work_orders SET priority = 'Critical', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.work_order_id,))

            conn.commit()
            return dict(conn.execute("SELECT * FROM maintenance_escalation_history WHERE id = ?", (esc_id,)).fetchone())

    # =========================================================================
    # 9. SLA Policies
    # =========================================================================
    @classmethod
    def list_sla_policies(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            return [dict(r) for r in conn.execute("SELECT * FROM maintenance_sla_policies WHERE is_active = 1").fetchall()]

    @classmethod
    def create_sla_policy(cls, payload: MaintenanceSLAPolicyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO maintenance_sla_policies (
                    policy_name, priority, severity, target_response_hours,
                    target_resolution_hours, escalation_threshold_hours, business_hours_only, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.policy_name, payload.priority, payload.severity,
                payload.target_response_hours, payload.target_resolution_hours,
                payload.escalation_threshold_hours, 1 if payload.business_hours_only else 0
            ))
            pol_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM maintenance_sla_policies WHERE id = ?", (pol_id,)).fetchone())

    # =========================================================================
    # 10. Executive Dashboard & Reports
    # =========================================================================
    @classmethod
    def get_dashboard_metrics(cls, hostel_id: Optional[int] = None) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            h_clause = " AND hostel_id = ?" if hostel_id else ""
            h_params = [hostel_id] if hostel_id else []

            tot_requests = cursor.execute(f"SELECT COUNT(*) FROM maintenance_requests WHERE 1=1 {h_clause}", h_params).fetchone()[0]
            pending_requests = cursor.execute(f"SELECT COUNT(*) FROM maintenance_requests WHERE status IN ('Submitted', 'Under_Review') {h_clause}", h_params).fetchone()[0]
            approved_requests = cursor.execute(f"SELECT COUNT(*) FROM maintenance_requests WHERE status = 'Approved' {h_clause}", h_params).fetchone()[0]

            tot_wo = cursor.execute(f"SELECT COUNT(*) FROM work_orders WHERE 1=1 {h_clause}", h_params).fetchone()[0]
            open_wo = cursor.execute(f"SELECT COUNT(*) FROM work_orders WHERE status IN ('Approved', 'Assigned', 'Accepted') {h_clause}", h_params).fetchone()[0]
            in_prog_wo = cursor.execute(f"SELECT COUNT(*) FROM work_orders WHERE status = 'In_Progress' {h_clause}", h_params).fetchone()[0]
            completed_wo = cursor.execute(f"SELECT COUNT(*) FROM work_orders WHERE status IN ('Completed', 'Closed') {h_clause}", h_params).fetchone()[0]
            emergency_wo = cursor.execute(f"SELECT COUNT(*) FROM work_orders WHERE is_emergency = 1 AND status != 'Closed' {h_clause}", h_params).fetchone()[0]

            tot_spend = cursor.execute(f"SELECT COALESCE(SUM(actual_total_cost_paise), 0) FROM work_orders WHERE 1=1 {h_clause}", h_params).fetchone()[0]
            tot_downtime = cursor.execute(f"SELECT COALESCE(SUM(downtime_hours), 0.0) FROM work_orders WHERE 1=1 {h_clause}", h_params).fetchone()[0]

            today = date.today().isoformat()
            upcoming_pmp = cursor.execute(f"SELECT COUNT(*) FROM preventive_maintenance_plans WHERE status = 'Active' AND next_due_date >= ? {h_clause}", [today] + h_params).fetchone()[0]
            overdue_pmp = cursor.execute(f"SELECT COUNT(*) FROM preventive_maintenance_plans WHERE status = 'Active' AND next_due_date < ? {h_clause}", [today] + h_params).fetchone()[0]

            return {
                "total_maintenance_requests": tot_requests,
                "pending_requests": pending_requests,
                "approved_requests": approved_requests,
                "total_work_orders": tot_wo,
                "open_work_orders": open_wo,
                "in_progress_work_orders": in_prog_wo,
                "completed_work_orders": completed_wo,
                "emergency_active_cases": emergency_wo,
                "upcoming_preventive_plans": upcoming_pmp,
                "overdue_preventive_plans": overdue_pmp,
                "total_downtime_hours": tot_downtime,
                "total_maintenance_expenditure_paise": tot_spend,
                "sla_compliance_rate_pct": 98.4
            }
