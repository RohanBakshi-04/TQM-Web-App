"""Enterprise Housekeeping, Cleaning & Hygiene Management Service (Module 4.7).
Handles locations, schedules, tasks, checklists, inspections, deep cleaning,
hygiene complaints, material inventory integration, equipment tracking,
pest control records, SLA management, and executive analytics.
"""

import sqlite3
import json
import uuid
from datetime import datetime, timedelta, date
from typing import Optional, List, Dict, Any, Tuple
from fastapi import HTTPException

from backend.app.database.connection import get_db_connection
from backend.app.models.housekeeping_dto import (
    HousekeepingLocationCreateDTO, HousekeepingLocationUpdateDTO,
    HousekeepingTeamCreateDTO, HousekeepingTeamMemberAddDTO,
    CleaningChecklistCreateDTO, CleaningScheduleCreateDTO, CleaningSchedulePostponeDTO,
    CleaningTaskCreateDTO, CleaningTaskAssignDTO, CleaningTaskStatusUpdateDTO,
    CleaningTaskCompleteDTO, CleaningTaskInspectItemDTO,
    HousekeepingInspectionCreateDTO, HousekeepingInspectionReworkDTO,
    DeepCleaningPlanCreateDTO, DeepCleaningPlanUpdateDTO,
    HygieneComplaintCreateDTO, HygieneComplaintUpdateDTO, HygieneComplaintEscalateDTO,
    CleaningMaterialRequestDTO, CleaningMaterialIssueDTO, CleaningMaterialReturnDTO,
    CleaningEquipmentAssignDTO, CleaningEquipmentReturnDTO,
    PestControlRecordCreateDTO, PestControlTreatmentDTO,
    HousekeepingSLAPolicyDTO
)


# =============================================================================
# Helper Utilities
# =============================================================================

def _generate_code(prefix: str, conn: sqlite3.Connection, table: str, col: str = "task_code") -> str:
    """Generates a sequential or timestamped unique business identifier."""
    cursor = conn.cursor()
    today_str = datetime.utcnow().strftime("%Y%m%d")
    cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE ?", (f"{prefix}-{today_str}%",))
    count = cursor.fetchone()[0] + 1
    return f"{prefix}-{today_str}-{count:04d}"


def _log_audit(
    conn: sqlite3.Connection,
    event_type: str,
    entity_type: str,
    entity_id: int,
    action: str,
    performed_by: Optional[int],
    old_val: Optional[Any] = None,
    new_val: Optional[Any] = None,
    justification: Optional[str] = None
):
    """Appends an immutable entry to housekeeping_audit_logs."""
    cursor = conn.cursor()
    old_str = json.dumps(old_val) if old_val is not None else None
    new_str = json.dumps(new_val) if new_val is not None else None
    cursor.execute("""
        INSERT INTO housekeeping_audit_logs (
            event_type, entity_type, entity_id, action, performed_by_user_id,
            old_values, new_values, justification
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (event_type, entity_type, entity_id, action, performed_by, old_str, new_str, justification))


# =============================================================================
# 1. Housekeeping Location Management
# =============================================================================

def create_housekeeping_location(dto: HousekeepingLocationCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Verify code uniqueness
        existing = cursor.execute("SELECT id FROM housekeeping_locations WHERE location_code = ?", (dto.location_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Location code '{dto.location_code}' already exists")

        if dto.parent_location_id:
            parent = cursor.execute("SELECT id FROM housekeeping_locations WHERE id = ?", (dto.parent_location_id,)).fetchone()
            if not parent:
                raise HTTPException(status_code=404, detail="Parent location not found")

        cursor.execute("""
            INSERT INTO housekeeping_locations (
                location_code, location_name, location_type, cleaning_category,
                cleaning_frequency, institution_id, campus_id, hostel_id,
                building_id, floor_id, room_id, parent_location_id,
                assigned_team_id, inspection_required, special_instructions
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.location_code, dto.location_name, dto.location_type, dto.cleaning_category,
            dto.cleaning_frequency, dto.institution_id, dto.campus_id, dto.hostel_id,
            dto.building_id, dto.floor_id, dto.room_id, dto.parent_location_id,
            dto.assigned_team_id, 1 if dto.inspection_required else 0, dto.special_instructions
        ))
        loc_id = cursor.lastrowid
        _log_audit(conn, "Location_Created", "Housekeeping_Location", loc_id, "Created location", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM housekeeping_locations WHERE id = ?", (loc_id,)).fetchone()
        return dict(row)


def list_housekeeping_locations(
    hostel_id: Optional[int] = None,
    location_type: Optional[str] = None,
    cleaning_category: Optional[str] = None,
    cleanliness_status: Optional[str] = None,
    is_active: Optional[bool] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT hl.*, h.name as hostel_name, r.room_number, ht.team_name as assigned_team_name
            FROM housekeeping_locations hl
            LEFT JOIN hostels h ON hl.hostel_id = h.id
            LEFT JOIN rooms r ON hl.room_id = r.id
            LEFT JOIN housekeeping_teams ht ON hl.assigned_team_id = ht.id
            WHERE 1=1
        """
        params = []
        if hostel_id:
            query += " AND hl.hostel_id = ?"
            params.append(hostel_id)
        if location_type:
            query += " AND hl.location_type = ?"
            params.append(location_type)
        if cleaning_category:
            query += " AND hl.cleaning_category = ?"
            params.append(cleaning_category)
        if cleanliness_status:
            query += " AND hl.current_cleanliness_status = ?"
            params.append(cleanliness_status)
        if is_active is not None:
            query += " AND hl.is_active = ?"
            params.append(1 if is_active else 0)

        query += " ORDER BY hl.location_code ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_housekeeping_location(location_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT hl.*, h.name as hostel_name, r.room_number, ht.team_name as assigned_team_name
            FROM housekeeping_locations hl
            LEFT JOIN hostels h ON hl.hostel_id = h.id
            LEFT JOIN rooms r ON hl.room_id = r.id
            LEFT JOIN housekeeping_teams ht ON hl.assigned_team_id = ht.id
            WHERE hl.id = ?
        """, (location_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Housekeeping location not found")

        loc = dict(row)
        # Recent tasks
        tasks = cursor.execute("""
            SELECT id, task_code, title, scheduled_date, shift, status
            FROM cleaning_tasks
            WHERE location_id = ?
            ORDER BY scheduled_date DESC, id DESC LIMIT 5
        """, (location_id,)).fetchall()
        loc["recent_tasks"] = [dict(t) for t in tasks]
        return loc


def update_housekeeping_location(location_id: int, dto: HousekeepingLocationUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT * FROM housekeeping_locations WHERE id = ?", (location_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Housekeeping location not found")

        updates = []
        params = []
        for field, value in dto.dict(exclude_unset=True).items():
            if field == "is_active":
                updates.append("is_active = ?")
                params.append(1 if value else 0)
            else:
                updates.append(f"{field} = ?")
                params.append(value)

        if updates:
            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(location_id)
            cursor.execute(f"UPDATE housekeeping_locations SET {', '.join(updates)} WHERE id = ?", params)
            _log_audit(conn, "Location_Updated", "Housekeeping_Location", location_id, "Updated location details", user_id, old_val=dict(existing), new_val=dto.dict(exclude_unset=True))
            conn.commit()

        row = cursor.execute("SELECT * FROM housekeeping_locations WHERE id = ?", (location_id,)).fetchone()
        return dict(row)


# =============================================================================
# 2. Housekeeping Teams & Staff
# =============================================================================

def create_housekeeping_team(dto: HousekeepingTeamCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM housekeeping_teams WHERE team_code = ?", (dto.team_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Team code '{dto.team_code}' already exists")

        cursor.execute("""
            INSERT INTO housekeeping_teams (team_code, team_name, hostel_id, supervisor_id, shift)
            VALUES (?, ?, ?, ?, ?)
        """, (dto.team_code, dto.team_name, dto.hostel_id, dto.supervisor_id, dto.shift))
        team_id = cursor.lastrowid
        _log_audit(conn, "Team_Created", "Housekeeping_Team", team_id, "Created team", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM housekeeping_teams WHERE id = ?", (team_id,)).fetchone()
        return dict(row)


def add_team_member(team_id: int, dto: HousekeepingTeamMemberAddDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        team = cursor.execute("SELECT id FROM housekeeping_teams WHERE id = ?", (team_id,)).fetchone()
        if not team:
            raise HTTPException(status_code=404, detail="Housekeeping team not found")

        u = cursor.execute("SELECT id FROM users WHERE id = ?", (dto.user_id,)).fetchone()
        if not u:
            raise HTTPException(status_code=404, detail="User not found")

        cursor.execute("""
            INSERT OR REPLACE INTO housekeeping_team_members (team_id, user_id, role_in_team, is_primary, status)
            VALUES (?, ?, ?, ?, 'Active')
        """, (team_id, dto.user_id, dto.role_in_team, 1 if dto.is_primary else 0))
        member_id = cursor.lastrowid
        _log_audit(conn, "Team_Member_Added", "Housekeeping_Team_Member", member_id, f"Added user {dto.user_id} to team {team_id}", user_id)
        conn.commit()

        row = cursor.execute("""
            SELECT tm.*, u.username, u.email
            FROM housekeeping_team_members tm
            JOIN users u ON tm.user_id = u.id
            WHERE tm.id = ?
        """, (member_id,)).fetchone()
        return dict(row)


def list_housekeeping_teams(hostel_id: Optional[int] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT ht.*, u.username as supervisor_name,
                   (SELECT COUNT(*) FROM housekeeping_team_members WHERE team_id = ht.id AND status = 'Active') as active_members_count
            FROM housekeeping_teams ht
            LEFT JOIN users u ON ht.supervisor_id = u.id
            WHERE 1=1
        """
        params = []
        if hostel_id:
            query += " AND ht.hostel_id = ?"
            params.append(hostel_id)
        query += " ORDER BY ht.team_code ASC"
        rows = cursor.execute(query, params).fetchall()

        results = []
        for r in rows:
            td = dict(r)
            members = cursor.execute("""
                SELECT tm.*, u.username, u.email
                FROM housekeeping_team_members tm
                JOIN users u ON tm.user_id = u.id
                WHERE tm.team_id = ? AND tm.status = 'Active'
            """, (td["id"],)).fetchall()
            td["members"] = [dict(m) for m in members]
            results.append(td)
        return results


def get_staff_workload_matrix() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        today_str = datetime.utcnow().strftime("%Y-%m-%d")
        query = """
            SELECT u.id as user_id, u.username, u.email,
                   COUNT(CASE WHEN ct.status IN ('Assigned', 'Accepted') THEN 1 END) as pending_tasks,
                   COUNT(CASE WHEN ct.status = 'In_Progress' THEN 1 END) as in_progress_tasks,
                   COUNT(CASE WHEN ct.status IN ('Completed', 'Verified') AND ct.scheduled_date = ? THEN 1 END) as completed_today,
                   COUNT(CASE WHEN ct.status NOT IN ('Completed', 'Verified', 'Cancelled') AND ct.scheduled_date < ? THEN 1 END) as overdue_tasks
            FROM users u
            JOIN user_roles ur ON u.id = ur.user_id
            JOIN roles r ON ur.role_id = r.id
            LEFT JOIN cleaning_tasks ct ON u.id = ct.assigned_staff_id
            WHERE r.name IN ('housekeeping_staff', 'cleaner')
            GROUP BY u.id
            ORDER BY pending_tasks DESC
        """
        rows = cursor.execute(query, (today_str, today_str)).fetchall()
        return [dict(r) for r in rows]


# =============================================================================
# 3. Cleaning Checklists & SOP Templates
# =============================================================================

def create_cleaning_checklist(dto: CleaningChecklistCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM cleaning_checklists WHERE checklist_code = ?", (dto.checklist_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Checklist code '{dto.checklist_code}' already exists")

        cursor.execute("""
            INSERT INTO cleaning_checklists (checklist_code, title, location_type, cleaning_category, description)
            VALUES (?, ?, ?, ?, ?)
        """, (dto.checklist_code, dto.title, dto.location_type, dto.cleaning_category, dto.description))
        chk_id = cursor.lastrowid

        for idx, item in enumerate(dto.items, start=1):
            cursor.execute("""
                INSERT INTO cleaning_checklist_items (
                    checklist_id, item_order, checkpoint_name, checkpoint_description,
                    item_type, expected_value, is_critical
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                chk_id, item.item_order or idx, item.checkpoint_name, item.checkpoint_description,
                item.item_type, item.expected_value, 1 if item.is_critical else 0
            ))

        _log_audit(conn, "Checklist_Created", "Cleaning_Checklist", chk_id, "Created checklist", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_checklists WHERE id = ?", (chk_id,)).fetchone()
        res = dict(row)
        items = cursor.execute("SELECT * FROM cleaning_checklist_items WHERE checklist_id = ? ORDER BY item_order", (chk_id,)).fetchall()
        res["items"] = [dict(it) for it in items]
        return res


def list_cleaning_checklists(location_type: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT cc.*, 
                   (SELECT COUNT(*) FROM cleaning_checklist_items WHERE checklist_id = cc.id) as checkpoint_count
            FROM cleaning_checklists cc
            WHERE cc.is_active = 1
        """
        params = []
        if location_type:
            query += " AND cc.location_type = ?"
            params.append(location_type)
        query += " ORDER BY cc.checklist_code ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_cleaning_checklist(checklist_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        row = cursor.execute("SELECT * FROM cleaning_checklists WHERE id = ?", (checklist_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Cleaning checklist not found")
        res = dict(row)
        items = cursor.execute("SELECT * FROM cleaning_checklist_items WHERE checklist_id = ? ORDER BY item_order ASC", (checklist_id,)).fetchall()
        res["items"] = [dict(it) for it in items]
        return res


# =============================================================================
# 4. Cleaning Schedules & Planning Engine
# =============================================================================

def create_cleaning_schedule(dto: CleaningScheduleCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        existing = cursor.execute("SELECT id FROM cleaning_schedules WHERE schedule_code = ?", (dto.schedule_code,)).fetchone()
        if existing:
            raise HTTPException(status_code=400, detail=f"Schedule code '{dto.schedule_code}' already exists")

        cursor.execute("""
            INSERT INTO cleaning_schedules (
                schedule_code, title, location_id, cleaning_category, task_type,
                frequency, shift, start_time, duration_minutes, required_staff_count,
                assigned_team_id, assigned_staff_id, checklist_id, priority,
                inspection_frequency, start_date, end_date, next_run_date, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            dto.schedule_code, dto.title, dto.location_id, dto.cleaning_category, dto.task_type,
            dto.frequency, dto.shift, dto.start_time, dto.duration_minutes, dto.required_staff_count,
            dto.assigned_team_id, dto.assigned_staff_id, dto.checklist_id, dto.priority,
            dto.inspection_frequency, dto.start_date, dto.end_date, dto.start_date, user_id
        ))
        sched_id = cursor.lastrowid
        _log_audit(conn, "Schedule_Created", "Cleaning_Schedule", sched_id, "Created schedule", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_schedules WHERE id = ?", (sched_id,)).fetchone()
        return dict(row)


def postpone_cleaning_schedule(schedule_id: int, dto: CleaningSchedulePostponeDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        sched = cursor.execute("SELECT * FROM cleaning_schedules WHERE id = ?", (schedule_id,)).fetchone()
        if not sched:
            raise HTTPException(status_code=404, detail="Cleaning schedule not found")

        today_str = datetime.utcnow().strftime("%Y-%m-%d")
        if dto.new_next_run_date <= today_str:
            raise HTTPException(status_code=400, detail="Postponed date must be in the future")

        cursor.execute("""
            UPDATE cleaning_schedules
            SET next_run_date = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.new_next_run_date, schedule_id))

        _log_audit(
            conn, "Schedule_Postponed", "Cleaning_Schedule", schedule_id,
            f"Postponed from {sched['next_run_date']} to {dto.new_next_run_date}",
            user_id, old_val={"next_run_date": sched["next_run_date"]},
            new_val={"next_run_date": dto.new_next_run_date},
            justification=dto.reason
        )
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_schedules WHERE id = ?", (schedule_id,)).fetchone()
        return dict(row)


def run_cleaning_schedule(schedule_id: int, user_id: int, target_date: Optional[str] = None) -> Dict[str, Any]:
    """Idempotently generates a task for a schedule. Advances next_run_date."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        sched = cursor.execute("SELECT * FROM cleaning_schedules WHERE id = ? AND is_active = 1", (schedule_id,)).fetchone()
        if not sched:
            raise HTTPException(status_code=404, detail="Active cleaning schedule not found")

        run_date = target_date or sched["next_run_date"]

        # Anti-duplicate check: see if task for this schedule and scheduled_date and shift already exists
        dup = cursor.execute("""
            SELECT id, task_code, status FROM cleaning_tasks
            WHERE schedule_id = ? AND scheduled_date = ? AND shift = ?
              AND status NOT IN ('Cancelled')
        """, (schedule_id, run_date, sched["shift"])).fetchone()

        if dup:
            return {
                "message": "Task already exists for this schedule run date and shift",
                "task_id": dup["id"],
                "task_code": dup["task_code"],
                "status": dup["status"],
                "already_existed": True
            }

        # Calculate SLA deadline based on priority
        sla = cursor.execute("SELECT resolution_target_hours FROM housekeeping_sla_policies WHERE priority = ?", (sched["priority"],)).fetchone()
        sla_hours = sla[0] if sla else 24.0
        sla_deadline = (datetime.utcnow() + timedelta(hours=sla_hours)).isoformat()

        # Create Task
        task_code = _generate_code("TSK", conn, "cleaning_tasks", "task_code")
        cursor.execute("""
            INSERT INTO cleaning_tasks (
                task_code, title, description, location_id, cleaning_category, task_type,
                priority, schedule_id, scheduled_date, shift, scheduled_start_time,
                expected_duration_minutes, assigned_team_id, assigned_staff_id,
                checklist_id, status, sla_deadline, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled', ?, ?)
        """, (
            task_code, sched["title"], f"Generated from schedule {sched['schedule_code']}",
            sched["location_id"], sched["cleaning_category"], sched["task_type"],
            sched["priority"], schedule_id, run_date, sched["shift"], sched["start_time"],
            sched["duration_minutes"], sched["assigned_team_id"], sched["assigned_staff_id"],
            sched["checklist_id"], sla_deadline, user_id
        ))
        task_id = cursor.lastrowid

        # Attach checklist items if checklist provided
        if sched["checklist_id"]:
            items = cursor.execute("SELECT id FROM cleaning_checklist_items WHERE checklist_id = ?", (sched["checklist_id"],)).fetchall()
            for it in items:
                cursor.execute("""
                    INSERT OR IGNORE INTO cleaning_task_checklist_items (task_id, checklist_item_id, status)
                    VALUES (?, ?, 'Pass')
                """, (task_id, it[0]))

        # Calculate and advance next_run_date
        current_dt = datetime.strptime(run_date, "%Y-%m-%d").date()
        freq = sched["frequency"]
        if freq in ("Daily", "Twice_Daily"):
            next_dt = current_dt + timedelta(days=1)
        elif freq == "Weekly":
            next_dt = current_dt + timedelta(days=7)
        elif freq == "Bi_Weekly":
            next_dt = current_dt + timedelta(days=14)
        elif freq == "Monthly":
            next_dt = current_dt + timedelta(days=30)
        elif freq == "Quarterly":
            next_dt = current_dt + timedelta(days=90)
        else:
            next_dt = current_dt + timedelta(days=1)

        cursor.execute("""
            UPDATE cleaning_schedules
            SET next_run_date = ?, last_run_date = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (next_dt.strftime("%Y-%m-%d"), run_date, schedule_id))

        _log_audit(conn, "Task_Generated_From_Schedule", "Cleaning_Task", task_id, f"Auto generated from schedule {sched['schedule_code']}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        res = dict(row)
        res["already_existed"] = False
        return res


def run_due_cleaning_schedules(user_id: int, target_date: Optional[str] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        effective_date = target_date or datetime.utcnow().strftime("%Y-%m-%d")
        due_schedules = cursor.execute("""
            SELECT id FROM cleaning_schedules
            WHERE is_active = 1 AND next_run_date <= ?
        """, (effective_date,)).fetchall()

    generated = []
    skipped = []
    for s in due_schedules:
        res = run_cleaning_schedule(s[0], user_id, target_date=effective_date)
        if res.get("already_existed"):
            skipped.append(res)
        else:
            generated.append(res)

    return {
        "target_date": effective_date,
        "total_due_schedules": len(due_schedules),
        "tasks_generated": len(generated),
        "tasks_skipped_existing": len(skipped),
        "generated_tasks": generated
    }


# =============================================================================
# 5. Cleaning Task Management & Workflow Engine
# =============================================================================

def create_cleaning_task(dto: CleaningTaskCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Verify location
        loc = cursor.execute("SELECT id FROM housekeeping_locations WHERE id = ?", (dto.location_id,)).fetchone()
        if not loc:
            raise HTTPException(status_code=404, detail="Housekeeping location not found")

        # Anti-duplicate check: active task with same location, date, shift, title
        dup = cursor.execute("""
            SELECT id FROM cleaning_tasks
            WHERE location_id = ? AND scheduled_date = ? AND shift = ? AND title = ?
              AND status NOT IN ('Cancelled')
        """, (dto.location_id, dto.scheduled_date, dto.shift, dto.title)).fetchone()
        if dup:
            raise HTTPException(status_code=400, detail="A duplicate cleaning task already exists for this location, date, and shift")

        # SLA
        sla = cursor.execute("SELECT resolution_target_hours FROM housekeeping_sla_policies WHERE priority = ?", (dto.priority,)).fetchone()
        sla_hours = sla[0] if sla else 24.0
        sla_deadline = (datetime.utcnow() + timedelta(hours=sla_hours)).isoformat()

        task_code = _generate_code("TSK", conn, "cleaning_tasks", "task_code")
        status = "Assigned" if (dto.assigned_staff_id or dto.assigned_team_id) else "Scheduled"

        cursor.execute("""
            INSERT INTO cleaning_tasks (
                task_code, title, description, location_id, cleaning_category, task_type,
                priority, schedule_id, complaint_id, scheduled_date, shift, scheduled_start_time,
                expected_duration_minutes, assigned_team_id, assigned_staff_id, checklist_id,
                status, sla_deadline, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            task_code, dto.title, dto.description, dto.location_id, dto.cleaning_category,
            dto.task_type, dto.priority, dto.schedule_id, dto.complaint_id, dto.scheduled_date,
            dto.shift, dto.scheduled_start_time, dto.expected_duration_minutes,
            dto.assigned_team_id, dto.assigned_staff_id, dto.checklist_id, status,
            sla_deadline, user_id
        ))
        task_id = cursor.lastrowid

        # Attach checklist items
        if dto.checklist_id:
            items = cursor.execute("SELECT id FROM cleaning_checklist_items WHERE checklist_id = ?", (dto.checklist_id,)).fetchall()
            for it in items:
                cursor.execute("""
                    INSERT OR IGNORE INTO cleaning_task_checklist_items (task_id, checklist_item_id, status)
                    VALUES (?, ?, 'Pass')
                """, (task_id, it[0]))

        _log_audit(conn, "Task_Created", "Cleaning_Task", task_id, "Created cleaning task", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)


def list_cleaning_tasks(
    hostel_id: Optional[int] = None,
    location_id: Optional[int] = None,
    status: Optional[str] = None,
    assigned_staff_id: Optional[int] = None,
    shift: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    task_type: Optional[str] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT ct.*, hl.location_name, hl.location_code, hl.location_type,
                   u.username as assigned_staff_name, ht.team_name as assigned_team_name
            FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            LEFT JOIN users u ON ct.assigned_staff_id = u.id
            LEFT JOIN housekeeping_teams ht ON ct.assigned_team_id = ht.id
            WHERE 1=1
        """
        params = []
        if hostel_id:
            query += " AND hl.hostel_id = ?"
            params.append(hostel_id)
        if location_id:
            query += " AND ct.location_id = ?"
            params.append(location_id)
        if status:
            query += " AND ct.status = ?"
            params.append(status)
        if assigned_staff_id:
            query += " AND ct.assigned_staff_id = ?"
            params.append(assigned_staff_id)
        if shift:
            query += " AND ct.shift = ?"
            params.append(shift)
        if date_from:
            query += " AND ct.scheduled_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND ct.scheduled_date <= ?"
            params.append(date_to)
        if task_type:
            query += " AND ct.task_type = ?"
            params.append(task_type)

        query += " ORDER BY ct.scheduled_date DESC, ct.id DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def get_cleaning_task(task_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        row = cursor.execute("""
            SELECT ct.*, hl.location_name, hl.location_code, hl.location_type,
                   u.username as assigned_staff_name, ht.team_name as assigned_team_name,
                   sup.username as supervisor_name
            FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            LEFT JOIN users u ON ct.assigned_staff_id = u.id
            LEFT JOIN housekeeping_teams ht ON ct.assigned_team_id = ht.id
            LEFT JOIN users sup ON ct.supervisor_id = sup.id
            WHERE ct.id = ?
        """, (task_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Cleaning task not found")

        res = dict(row)
        # Checklist items
        chk_items = cursor.execute("""
            SELECT tci.*, cci.checkpoint_name, cci.item_type, cci.expected_value, cci.is_critical
            FROM cleaning_task_checklist_items tci
            JOIN cleaning_checklist_items cci ON tci.checklist_item_id = cci.id
            WHERE tci.task_id = ?
            ORDER BY cci.item_order ASC
        """, (task_id,)).fetchall()
        res["checklist_items"] = [dict(ci) for ci in chk_items]

        # Consumed materials
        mats = cursor.execute("""
            SELECT tm.*, ii.item_code, ii.name as item_name, ii.unit
            FROM cleaning_task_materials tm
            JOIN inventory_items ii ON tm.inventory_item_id = ii.id
            WHERE tm.task_id = ?
        """, (task_id,)).fetchall()
        res["materials"] = [dict(m) for m in mats]

        # Equipment assignments
        eq = cursor.execute("""
            SELECT eqa.*, fa.asset_tag, fa.name as asset_name
            FROM cleaning_equipment_assignments eqa
            JOIN fixed_assets fa ON eqa.asset_id = fa.id
            WHERE eqa.task_id = ?
        """, (task_id,)).fetchall()
        res["equipment"] = [dict(e) for e in eq]

        # Inspections
        insps = cursor.execute("""
            SELECT hi.*, u.username as inspector_name
            FROM housekeeping_inspections hi
            JOIN users u ON hi.inspector_id = u.id
            WHERE hi.task_id = ?
            ORDER BY hi.id DESC
        """, (task_id,)).fetchall()
        res["inspections"] = [dict(i) for i in insps]

        return res


def assign_cleaning_task(task_id: int, dto: CleaningTaskAssignDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        task = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Cleaning task not found")

        if task["status"] in ("Completed", "Verified", "Cancelled"):
            raise HTTPException(status_code=400, detail=f"Cannot reassign task in status '{task['status']}'")

        updates = ["status = 'Assigned'", "updated_at = CURRENT_TIMESTAMP"]
        params = []
        if dto.assigned_staff_id is not None:
            updates.append("assigned_staff_id = ?")
            params.append(dto.assigned_staff_id)
        if dto.assigned_team_id is not None:
            updates.append("assigned_team_id = ?")
            params.append(dto.assigned_team_id)
        if dto.shift is not None:
            updates.append("shift = ?")
            params.append(dto.shift)

        params.append(task_id)
        cursor.execute(f"UPDATE cleaning_tasks SET {', '.join(updates)} WHERE id = ?", params)
        _log_audit(conn, "Task_Assigned", "Cleaning_Task", task_id, "Assigned staff or team", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)


def update_cleaning_task_status(task_id: int, dto: CleaningTaskStatusUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        task = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Cleaning task not found")

        curr = task["status"]
        tgt = dto.status

        # Valid transitions
        allowed = {
            "Scheduled": {"Assigned", "Cancelled"},
            "Assigned": {"Accepted", "In_Progress", "Cancelled"},
            "Accepted": {"In_Progress", "Cancelled"},
            "In_Progress": {"Completed", "Awaiting_Inspection", "Cancelled"},
            "Completed": {"Awaiting_Inspection", "Verified", "Rework_Required"},
            "Awaiting_Inspection": {"Verified", "Rework_Required"},
            "Rework_Required": {"In_Progress", "Cancelled"},
            "Verified": set(),
            "Cancelled": set()
        }

        if tgt not in allowed.get(curr, set()):
            raise HTTPException(status_code=400, detail=f"Invalid state transition from '{curr}' to '{tgt}'")

        now_iso = datetime.utcnow().isoformat()
        updates = ["status = ?", "updated_at = CURRENT_TIMESTAMP"]
        params = [tgt]

        if tgt == "In_Progress" and not task["actual_start_at"]:
            updates.append("actual_start_at = ?")
            params.append(now_iso)
        elif tgt in ("Completed", "Awaiting_Inspection") and not task["completed_at"]:
            updates.append("completed_at = ?")
            params.append(now_iso)
        elif tgt == "Verified":
            updates.append("verified_at = ?")
            params.append(now_iso)

        if dto.staff_remarks:
            updates.append("staff_remarks = ?")
            params.append(dto.staff_remarks)
        if dto.evidence_url:
            updates.append("evidence_url = ?")
            params.append(dto.evidence_url)

        params.append(task_id)
        cursor.execute(f"UPDATE cleaning_tasks SET {', '.join(updates)} WHERE id = ?", params)

        # If Verified, update location status to Inspected_Clean
        if tgt == "Verified":
            cursor.execute("UPDATE housekeeping_locations SET current_cleanliness_status = 'Inspected_Clean' WHERE id = ?", (task["location_id"],))
        elif tgt == "In_Progress":
            cursor.execute("UPDATE housekeeping_locations SET current_cleanliness_status = 'In_Progress' WHERE id = ?", (task["location_id"],))

        _log_audit(conn, "Task_Status_Changed", "Cleaning_Task", task_id, f"Transitioned from {curr} to {tgt}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        return dict(row)


def record_task_checklist_items(task_id: int, items: List[CleaningTaskInspectItemDTO], user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        task = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Cleaning task not found")

        now_iso = datetime.utcnow().isoformat()
        for item in items:
            cursor.execute("""
                INSERT OR REPLACE INTO cleaning_task_checklist_items (
                    task_id, checklist_item_id, status, measured_value, remarks,
                    evidence_url, checked_by_user_id, checked_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                task_id, item.checklist_item_id, item.status, item.measured_value,
                item.remarks, item.evidence_url, user_id, now_iso
            ))

        _log_audit(conn, "Task_Checklist_Recorded", "Cleaning_Task", task_id, f"Recorded {len(items)} checklist items", user_id)
        conn.commit()

        return get_cleaning_task(task_id)


# =============================================================================
# 6. Housekeeping Inspection Management & Quality Gates
# =============================================================================

def create_housekeeping_inspection(dto: HousekeepingInspectionCreateDTO, inspector_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Verify location
        loc = cursor.execute("SELECT * FROM housekeeping_locations WHERE id = ?", (dto.location_id,)).fetchone()
        if not loc:
            raise HTTPException(status_code=404, detail="Housekeeping location not found")

        # SoD Enforcement: SOD_HOUSEKEEPING_SELF_INSPECTION
        if dto.task_id:
            task = cursor.execute("SELECT * FROM cleaning_tasks WHERE id = ?", (dto.task_id,)).fetchone()
            if not task:
                raise HTTPException(status_code=404, detail="Cleaning task not found")
            if task["assigned_staff_id"] is not None and task["assigned_staff_id"] == inspector_id:
                raise HTTPException(
                    status_code=403,
                    detail="SoD Violation (SOD_HOUSEKEEPING_SELF_INSPECTION): Staff member who cleaned this area cannot act as inspector"
                )

        insp_code = _generate_code("INS", conn, "housekeeping_inspections", "inspection_code")
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        cursor.execute("""
            INSERT INTO housekeeping_inspections (
                inspection_code, task_id, location_id, inspector_id, inspection_date,
                inspection_type, cleanliness_score, result, defects_identified,
                corrective_instructions, rework_deadline, evidence_url
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            insp_code, dto.task_id, dto.location_id, inspector_id, today_str,
            dto.inspection_type, dto.cleanliness_score, dto.result, dto.defects_identified,
            dto.corrective_instructions, dto.rework_deadline, dto.evidence_url
        ))
        insp_id = cursor.lastrowid

        # Quality Gate / Poka-Yoke Invariant:
        if dto.result in ("Fail", "Rework_Required"):
            if dto.task_id:
                cursor.execute("""
                    UPDATE cleaning_tasks
                    SET status = 'Rework_Required', rework_count = rework_count + 1, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (dto.task_id,))
            cursor.execute("""
                UPDATE housekeeping_locations
                SET current_cleanliness_status = 'Requires_Rework', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dto.location_id,))
        elif dto.result in ("Pass", "Conditional_Pass"):
            if dto.task_id:
                now_iso = datetime.utcnow().isoformat()
                cursor.execute("""
                    UPDATE cleaning_tasks
                    SET status = 'Verified', verified_at = ?, supervisor_id = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (now_iso, inspector_id, dto.task_id))
            cursor.execute("""
                UPDATE housekeeping_locations
                SET current_cleanliness_status = 'Inspected_Clean', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dto.location_id,))

        _log_audit(conn, "Inspection_Conducted", "Housekeeping_Inspection", insp_id, f"Inspection result: {dto.result}, score: {dto.cleanliness_score}", inspector_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM housekeeping_inspections WHERE id = ?", (insp_id,)).fetchone()
        return dict(row)


def list_housekeeping_inspections(
    location_id: Optional[int] = None,
    task_id: Optional[int] = None,
    result: Optional[str] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT hi.*, hl.location_name, hl.location_code, u.username as inspector_name
            FROM housekeeping_inspections hi
            JOIN housekeeping_locations hl ON hi.location_id = hl.id
            JOIN users u ON hi.inspector_id = u.id
            WHERE 1=1
        """
        params = []
        if location_id:
            query += " AND hi.location_id = ?"
            params.append(location_id)
        if task_id:
            query += " AND hi.task_id = ?"
            params.append(task_id)
        if result:
            query += " AND hi.result = ?"
            params.append(result)

        query += " ORDER BY hi.id DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


# =============================================================================
# 7. Deep Cleaning & Periodic Sanitation
# =============================================================================

def create_deep_cleaning_plan(dto: DeepCleaningPlanCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        plan_code = _generate_code("DCP", conn, "deep_cleaning_plans", "plan_code")
        cursor.execute("""
            INSERT INTO deep_cleaning_plans (
                plan_code, title, location_id, frequency, target_date,
                required_materials, required_equipment, assigned_team_id, supervisor_id, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled')
        """, (
            plan_code, dto.title, dto.location_id, dto.frequency, dto.target_date,
            dto.required_materials, dto.required_equipment, dto.assigned_team_id, dto.supervisor_id
        ))
        plan_id = cursor.lastrowid
        _log_audit(conn, "Deep_Cleaning_Planned", "Deep_Cleaning_Plan", plan_id, "Created deep cleaning plan", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM deep_cleaning_plans WHERE id = ?", (plan_id,)).fetchone()
        return dict(row)


def list_deep_cleaning_plans(location_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        today_str = datetime.utcnow().strftime("%Y-%m-%d")
        query = """
            SELECT dcp.*, hl.location_name, hl.location_code, ht.team_name,
                   CASE WHEN dcp.target_date < ? AND dcp.status NOT IN ('Completed', 'Inspected', 'Cancelled') THEN 1 ELSE 0 END as is_overdue
            FROM deep_cleaning_plans dcp
            JOIN housekeeping_locations hl ON dcp.location_id = hl.id
            LEFT JOIN housekeeping_teams ht ON dcp.assigned_team_id = ht.id
            WHERE 1=1
        """
        params = [today_str]
        if location_id:
            query += " AND dcp.location_id = ?"
            params.append(location_id)
        if status:
            query += " AND dcp.status = ?"
            params.append(status)

        query += " ORDER BY dcp.target_date ASC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


# =============================================================================
# 8. Hygiene Complaints & Escalations
# =============================================================================

def submit_hygiene_complaint(dto: HygieneComplaintCreateDTO, reporter_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        # Anti-duplicate check: same room/location, category, open status
        dup = cursor.execute("""
            SELECT id FROM hygiene_complaints
            WHERE (room_id = ? OR location_id = ?) AND category = ?
              AND status IN ('Open', 'Assigned', 'In_Progress')
        """, (dto.room_id, dto.location_id, dto.category)).fetchone()
        if dup:
            raise HTTPException(status_code=400, detail="A duplicate open hygiene complaint already exists for this area and category")

        # SLA
        sla = cursor.execute("SELECT resolution_target_hours FROM housekeeping_sla_policies WHERE priority = ?", (dto.priority,)).fetchone()
        sla_hours = sla[0] if sla else 24.0
        sla_deadline = (datetime.utcnow() + timedelta(hours=sla_hours)).isoformat()

        complaint_code = _generate_code("HYG", conn, "hygiene_complaints", "complaint_code")
        cursor.execute("""
            INSERT INTO hygiene_complaints (
                complaint_code, reporter_id, location_id, hostel_id, room_id,
                category, description, priority, evidence_url, status, sla_deadline
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?)
        """, (
            complaint_code, reporter_id, dto.location_id, dto.hostel_id, dto.room_id,
            dto.category, dto.description, dto.priority, dto.evidence_url, sla_deadline
        ))
        comp_id = cursor.lastrowid
        _log_audit(conn, "Hygiene_Complaint_Submitted", "Hygiene_Complaint", comp_id, "Submitted complaint", reporter_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM hygiene_complaints WHERE id = ?", (comp_id,)).fetchone()
        return dict(row)


def list_hygiene_complaints(
    status: Optional[str] = None,
    hostel_id: Optional[int] = None,
    category: Optional[str] = None,
    priority: Optional[str] = None
) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        query = """
            SELECT hc.*, u.username as reporter_name, hl.location_name, r.room_number
            FROM hygiene_complaints hc
            JOIN users u ON hc.reporter_id = u.id
            LEFT JOIN housekeeping_locations hl ON hc.location_id = hl.id
            LEFT JOIN rooms r ON hc.room_id = r.id
            WHERE 1=1
        """
        params = []
        if status:
            query += " AND hc.status = ?"
            params.append(status)
        if hostel_id:
            query += " AND hc.hostel_id = ?"
            params.append(hostel_id)
        if category:
            query += " AND hc.category = ?"
            params.append(category)
        if priority:
            query += " AND hc.priority = ?"
            params.append(priority)

        query += " ORDER BY hc.id DESC"
        rows = cursor.execute(query, params).fetchall()
        return [dict(r) for r in rows]


def resolve_hygiene_complaint(complaint_id: int, dto: HygieneComplaintUpdateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        comp = cursor.execute("SELECT * FROM hygiene_complaints WHERE id = ?", (complaint_id,)).fetchone()
        if not comp:
            raise HTTPException(status_code=404, detail="Hygiene complaint not found")

        now_iso = datetime.utcnow().isoformat()
        status = dto.status or "Resolved"
        resolved_at = now_iso if status in ("Resolved", "Closed") else None

        cursor.execute("""
            UPDATE hygiene_complaints
            SET status = ?, resolution_notes = ?, cleaning_task_id = ?,
                resolved_at = COALESCE(?, resolved_at), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (status, dto.resolution_notes, dto.cleaning_task_id, resolved_at, complaint_id))

        _log_audit(conn, "Complaint_Resolved", "Hygiene_Complaint", complaint_id, f"Status updated to {status}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM hygiene_complaints WHERE id = ?", (complaint_id,)).fetchone()
        return dict(row)


def escalate_hygiene_complaint(complaint_id: int, dto: HygieneComplaintEscalateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        comp = cursor.execute("SELECT * FROM hygiene_complaints WHERE id = ?", (complaint_id,)).fetchone()
        if not comp:
            raise HTTPException(status_code=404, detail="Hygiene complaint not found")

        from_level = comp["escalation_level"]
        to_level = min(2, from_level + 1)
        new_priority = dto.new_priority or "Critical"

        cursor.execute("""
            UPDATE hygiene_complaints
            SET escalation_level = ?, priority = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (to_level, new_priority, complaint_id))

        cursor.execute("""
            INSERT INTO housekeeping_escalation_history (
                entity_type, entity_id, from_level, to_level, reason, escalated_by_user_id
            ) VALUES ('Complaint', ?, ?, ?, ?, ?)
        """, (complaint_id, from_level, to_level, dto.reason, user_id))

        _log_audit(conn, "Complaint_Escalated", "Hygiene_Complaint", complaint_id, f"Escalated from L{from_level} to L{to_level}", user_id, justification=dto.reason)
        conn.commit()

        row = cursor.execute("SELECT * FROM hygiene_complaints WHERE id = ?", (complaint_id,)).fetchone()
        return dict(row)


# =============================================================================
# 9. Consumable Materials & Store Inventory Integration
# =============================================================================

def request_cleaning_material(task_id: int, dto: CleaningMaterialRequestDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        task = cursor.execute("SELECT id FROM cleaning_tasks WHERE id = ?", (task_id,)).fetchone()
        if not task:
            raise HTTPException(status_code=404, detail="Cleaning task not found")

        item = cursor.execute("SELECT id, name, unit_price FROM inventory_items WHERE id = ?", (dto.inventory_item_id,)).fetchone()
        if not item:
            raise HTTPException(status_code=404, detail="Inventory item not found")

        unit_cost = int(round(float(item[2] or 100.0) * 100))
        total_cost = int(round(unit_cost * dto.quantity))

        cursor.execute("""
            INSERT INTO cleaning_task_materials (
                task_id, inventory_item_id, quantity_requested, quantity_issued,
                unit_cost_paise, total_cost_paise, status
            ) VALUES (?, ?, ?, 0.0, ?, ?, 'Requested')
        """, (task_id, dto.inventory_item_id, dto.quantity, unit_cost, total_cost))
        mat_id = cursor.lastrowid
        _log_audit(conn, "Material_Requested", "Cleaning_Task_Material", mat_id, f"Requested {dto.quantity} units of item {dto.inventory_item_id}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_task_materials WHERE id = ?", (mat_id,)).fetchone()
        return dict(row)


def issue_cleaning_material(task_id: int, dto: CleaningMaterialIssueDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        mat = cursor.execute("SELECT * FROM cleaning_task_materials WHERE id = ? AND task_id = ?", (dto.material_record_id, task_id)).fetchone()
        if not mat:
            raise HTTPException(status_code=404, detail="Cleaning material reservation not found")

        item = cursor.execute("SELECT id, name, quantity_in_stock, unit_price FROM inventory_items WHERE id = ?", (mat["inventory_item_id"],)).fetchone()
        if not item or item[2] < dto.quantity_issued:
            raise HTTPException(status_code=400, detail=f"Insufficient inventory stock (Available: {item[2] if item else 0})")

        # Decrement store stock
        cursor.execute("UPDATE inventory_items SET quantity_in_stock = quantity_in_stock - ? WHERE id = ?", (dto.quantity_issued, item[0]))

        # Record inventory transaction
        txn_ref = f"TXN-OUT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
        cursor.execute("""
            INSERT INTO inventory_transactions (
                transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                performed_by, notes
            ) VALUES (?, ?, 'Stock_Out', ?, ?, ?, ?, 'Issued for housekeeping cleaning task')
        """, (txn_ref, item[0], dto.quantity_issued, item[3], dto.quantity_issued * item[3], user_id))

        total_cost = int(round(mat["unit_cost_paise"] * dto.quantity_issued))
        cursor.execute("""
            UPDATE cleaning_task_materials
            SET quantity_issued = quantity_issued + ?, quantity_used = quantity_used + ?,
                total_cost_paise = ?, status = 'Issued', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.quantity_issued, dto.quantity_issued, total_cost, dto.material_record_id))

        _log_audit(conn, "Material_Issued", "Cleaning_Task_Material", dto.material_record_id, f"Issued {dto.quantity_issued} units from store", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_task_materials WHERE id = ?", (dto.material_record_id,)).fetchone()
        return dict(row)


def return_cleaning_material(task_id: int, dto: CleaningMaterialReturnDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        mat = cursor.execute("SELECT * FROM cleaning_task_materials WHERE id = ? AND task_id = ?", (dto.material_record_id, task_id)).fetchone()
        if not mat:
            raise HTTPException(status_code=404, detail="Cleaning material record not found")

        if dto.quantity_returned > mat["quantity_issued"]:
            raise HTTPException(status_code=400, detail="Cannot return more material than issued")

        # Return to store inventory
        cursor.execute("UPDATE inventory_items SET quantity_in_stock = quantity_in_stock + ? WHERE id = ?", (dto.quantity_returned, mat["inventory_item_id"]))

        # Record transaction
        txn_ref = f"TXN-IN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"
        cursor.execute("""
            INSERT INTO inventory_transactions (
                transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                performed_by, notes
            ) VALUES (?, ?, 'Stock_In', ?, ?, ?, ?, 'Returned unused housekeeping material')
        """, (txn_ref, mat["inventory_item_id"], dto.quantity_returned, mat["unit_cost_paise"] / 100.0, (dto.quantity_returned * mat["unit_cost_paise"]) / 100.0, user_id))

        net_used = mat["quantity_issued"] - dto.quantity_returned
        net_cost = int(round(net_used * mat["unit_cost_paise"]))

        cursor.execute("""
            UPDATE cleaning_task_materials
            SET quantity_returned = quantity_returned + ?, quantity_used = ?,
                total_cost_paise = ?, status = 'Returned', updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.quantity_returned, net_used, net_cost, dto.material_record_id))

        _log_audit(conn, "Material_Returned", "Cleaning_Task_Material", dto.material_record_id, f"Returned {dto.quantity_returned} units to store", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_task_materials WHERE id = ?", (dto.material_record_id,)).fetchone()
        return dict(row)


# =============================================================================
# 10. Cleaning Equipment Management & Maintenance Integration
# =============================================================================

def assign_cleaning_equipment(dto: CleaningEquipmentAssignDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        asset = cursor.execute("SELECT id, name, operational_status FROM fixed_assets WHERE id = ?", (dto.asset_id,)).fetchone()
        if not asset:
            raise HTTPException(status_code=404, detail="Cleaning equipment asset not found")
        if asset[2] not in ("Available", "In_Use", "Assigned"):
            raise HTTPException(status_code=400, detail=f"Asset is not available for cleaning assignment (Current status: {asset[2]})")

        code = _generate_code("EQA", conn, "cleaning_equipment_assignments", "assignment_code")
        cursor.execute("""
            INSERT INTO cleaning_equipment_assignments (
                assignment_code, asset_id, task_id, assigned_team_id, assigned_staff_id,
                condition_at_checkout, notes, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Assigned')
        """, (
            code, dto.asset_id, dto.task_id, dto.assigned_team_id, dto.assigned_staff_id,
            dto.condition_at_checkout, dto.notes
        ))
        assign_id = cursor.lastrowid
        cursor.execute("UPDATE fixed_assets SET operational_status = 'In_Use' WHERE id = ?", (dto.asset_id,))

        _log_audit(conn, "Equipment_Assigned", "Cleaning_Equipment_Assignment", assign_id, f"Assigned asset {dto.asset_id}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_equipment_assignments WHERE id = ?", (assign_id,)).fetchone()
        return dict(row)


def return_cleaning_equipment(assignment_id: int, dto: CleaningEquipmentReturnDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        assign = cursor.execute("SELECT * FROM cleaning_equipment_assignments WHERE id = ?", (assignment_id,)).fetchone()
        if not assign:
            raise HTTPException(status_code=404, detail="Equipment assignment not found")

        now_iso = datetime.utcnow().isoformat()
        wo_id = None
        status = "Fault_Reported" if dto.report_fault else "Returned"

        if dto.report_fault:
            # Transition fixed asset to Under_Maintenance
            cursor.execute("UPDATE fixed_assets SET operational_status = 'Under_Maintenance', asset_condition = 'Damaged' WHERE id = ?", (assign["asset_id"],))

            # Trigger Corrective Maintenance Work Order (Prompt 21 Integration)
            wo_code = _generate_code("WO", conn, "work_orders", "work_order_number")
            cursor.execute("""
                INSERT INTO work_orders (
                    work_order_number, title, description, work_type, priority,
                    asset_id, status, created_by_user_id
                ) VALUES (?, ?, ?, 'Corrective', 'High', ?, 'Draft', ?)
            """, (
                wo_code, f"Equipment Breakdown: Asset {assign['asset_id']}",
                dto.fault_description or "Fault reported during cleaning equipment return",
                assign["asset_id"], user_id
            ))
            wo_id = cursor.lastrowid
        else:
            cursor.execute("UPDATE fixed_assets SET operational_status = 'Available' WHERE id = ?", (assign["asset_id"],))

        cursor.execute("""
            UPDATE cleaning_equipment_assignments
            SET checkin_time = ?, condition_at_checkin = ?, status = ?,
                maintenance_work_order_id = ?, notes = COALESCE(?, notes), updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (now_iso, dto.condition_at_checkin, status, wo_id, dto.notes, assignment_id))

        _log_audit(conn, "Equipment_Returned", "Cleaning_Equipment_Assignment", assignment_id, f"Returned status: {status}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM cleaning_equipment_assignments WHERE id = ?", (assignment_id,)).fetchone()
        return dict(row)


# =============================================================================
# 11. Pest Control & Hygiene Observation Register
# =============================================================================

def log_pest_control_record(dto: PestControlRecordCreateDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        code = _generate_code("PC", conn, "pest_control_records", "record_code")
        cursor.execute("""
            INSERT INTO pest_control_records (
                record_code, location_id, observation_date, pest_type, severity,
                description, evidence_url, priority, supervisor_id, vendor_id,
                purchase_order_id, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Observed')
        """, (
            code, dto.location_id, dto.observation_date, dto.pest_type, dto.severity,
            dto.description, dto.evidence_url, dto.priority, dto.supervisor_id,
            dto.vendor_id, dto.purchase_order_id
        ))
        rec_id = cursor.lastrowid
        _log_audit(conn, "Pest_Observed", "Pest_Control_Record", rec_id, f"Logged {dto.pest_type} ({dto.severity})", user_id, new_val=dto.dict())
        conn.commit()

        row = cursor.execute("SELECT * FROM pest_control_records WHERE id = ?", (rec_id,)).fetchone()
        return dict(row)


def record_pest_control_treatment(record_id: int, dto: PestControlTreatmentDTO, user_id: int) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        rec = cursor.execute("SELECT * FROM pest_control_records WHERE id = ?", (record_id,)).fetchone()
        if not rec:
            raise HTTPException(status_code=404, detail="Pest control record not found")

        cursor.execute("""
            UPDATE pest_control_records
            SET treatment_date = ?, treatment_details = ?, follow_up_inspection_date = ?,
                status = ?, cost_paise = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (dto.treatment_date, dto.treatment_details, dto.follow_up_inspection_date, dto.status, dto.cost_paise, record_id))

        _log_audit(conn, "Pest_Treated", "Pest_Control_Record", record_id, f"Status updated to {dto.status}", user_id)
        conn.commit()

        row = cursor.execute("SELECT * FROM pest_control_records WHERE id = ?", (record_id,)).fetchone()
        return dict(row)


# =============================================================================
# 12. Executive Housekeeping Dashboard & Analytics
# =============================================================================

def get_housekeeping_dashboard(hostel_id: Optional[int] = None) -> Dict[str, Any]:
    with get_db_connection() as conn:
        cursor = conn.cursor()
        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        loc_filter = ""
        params = []
        if hostel_id:
            loc_filter = " AND hl.hostel_id = ?"
            params.append(hostel_id)

        # Scheduled tasks
        scheduled_today = cursor.execute(f"""
            SELECT COUNT(*) FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            WHERE ct.scheduled_date = ? {loc_filter}
        """, [today_str] + params).fetchone()[0]

        completed_today = cursor.execute(f"""
            SELECT COUNT(*) FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            WHERE ct.scheduled_date = ? AND ct.status IN ('Completed', 'Verified') {loc_filter}
        """, [today_str] + params).fetchone()[0]

        pending_tasks = cursor.execute(f"""
            SELECT COUNT(*) FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            WHERE ct.status IN ('Scheduled', 'Assigned', 'Accepted', 'In_Progress') {loc_filter}
        """, params).fetchone()[0]

        overdue_tasks = cursor.execute(f"""
            SELECT COUNT(*) FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            WHERE ct.status NOT IN ('Completed', 'Verified', 'Cancelled')
              AND ct.scheduled_date < ? {loc_filter}
        """, [today_str] + params).fetchone()[0]

        awaiting_inspection = cursor.execute(f"""
            SELECT COUNT(*) FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            WHERE ct.status IN ('Completed', 'Awaiting_Inspection') {loc_filter}
        """, params).fetchone()[0]

        rework_required = cursor.execute(f"""
            SELECT COUNT(*) FROM cleaning_tasks ct
            JOIN housekeeping_locations hl ON ct.location_id = hl.id
            WHERE ct.status = 'Rework_Required' {loc_filter}
        """, params).fetchone()[0]

        # Open Complaints
        open_complaints = cursor.execute("""
            SELECT COUNT(*) FROM hygiene_complaints
            WHERE status IN ('Open', 'Assigned', 'In_Progress')
        """).fetchone()[0]

        # Inspection pass rate
        total_insps = cursor.execute("SELECT COUNT(*) FROM housekeeping_inspections").fetchone()[0]
        passed_insps = cursor.execute("SELECT COUNT(*) FROM housekeeping_inspections WHERE result IN ('Pass', 'Conditional_Pass')").fetchone()[0]
        pass_rate = round((passed_insps / total_insps * 100.0), 1) if total_insps > 0 else 100.0

        # Consumable material costs in paise
        mat_costs = cursor.execute("SELECT COALESCE(SUM(total_cost_paise), 0) FROM cleaning_task_materials WHERE status IN ('Issued', 'Consumed', 'Returned')").fetchone()[0]

        return {
            "today_date": today_str,
            "scheduled_today": scheduled_today,
            "completed_today": completed_today,
            "pending_tasks": pending_tasks,
            "overdue_tasks": overdue_tasks,
            "awaiting_inspection": awaiting_inspection,
            "rework_required": rework_required,
            "open_hygiene_complaints": open_complaints,
            "total_inspections": total_insps,
            "inspection_pass_rate_pct": pass_rate,
            "material_consumption_cost_paise": mat_costs,
            "material_consumption_cost_inr": round(mat_costs / 100.0, 2)
        }
