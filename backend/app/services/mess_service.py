import json
import sqlite3
import uuid
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.mess_dto import (
    MessMenuCreate,
    MessMenuUpdate,
    MessSubscriptionCreate,
    MessSubscriptionUpdate,
    MealAttendanceCreate,
    MealAttendanceCorrection,
    MealAttendanceQRVerify,
    MessRebateCreate,
    MessRebateDecision,
    MessRebateResponse,
    KitchenRecipeCreate,
    KitchenRecipeUpdate,
    KitchenRecipeResponse,
    KitchenRecipeIngredientDTO,
    KitchenProductionLogCreate,
    KitchenProductionLogResponse,
    KitchenRationRequisitionCreate,
    KitchenRationRequisitionIssue,
    KitchenRationRequisitionResponse,
    KitchenRationRequisitionItemDTO,
    KitchenHygieneAuditCreate,
    KitchenHygieneAuditResponse,
)
from backend.app.services.cache_service import cache_service
from backend.app.utils.logger import logger


class MessService:
    """Service handling Mess Menus, Student Subscriptions, Meal Attendance, and Real-Time Dining Analytics."""

    # ==========================================
    # 1. MESS MENU MANAGEMENT
    # ==========================================

    @classmethod
    def create_menu(cls, payload: MessMenuCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a daily or weekly menu with duplicate prevention and audit logging."""
        cls._enforce_mess_manager_or_admin(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Poka-Yoke Duplicate Prevention:
            # Prevent duplicate menu for identical hostel, date (or day_of_week if template), and meal_type
            if payload.menu_date:
                cursor.execute("""
                    SELECT id FROM mess_menus
                    WHERE COALESCE(hostel_id, 0) = ? AND menu_date = ? AND meal_type = ? AND status != 'Cancelled';
                """, (payload.hostel_id or 0, payload.menu_date, payload.meal_type))
            else:
                cursor.execute("""
                    SELECT id FROM mess_menus
                    WHERE COALESCE(hostel_id, 0) = ? AND day_of_week = ? AND menu_date IS NULL 
                      AND meal_type = ? AND status != 'Cancelled';
                """, (payload.hostel_id or 0, payload.day_of_week, payload.meal_type))

            if cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"A published menu already exists for {payload.meal_type} on {payload.menu_date or payload.day_of_week}."
                )

            items_json = json.dumps(payload.items or [])
            cursor.execute("""
                INSERT INTO mess_menus (
                    hostel_id, menu_date, day_of_week, meal_type, title, items_description,
                    items, start_time, end_time, is_special, status, created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.hostel_id,
                payload.menu_date,
                payload.day_of_week,
                payload.meal_type,
                payload.title or "",
                payload.items_description.strip(),
                items_json,
                payload.start_time or "",
                payload.end_time or "",
                1 if payload.is_special else 0,
                payload.status,
                current_user.get("user_id")
            ))
            menu_id = cursor.lastrowid

            # Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'CREATE_MESS_MENU', 'mess_menus', ?, ?, 0.5);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "messmanager"),
                str(menu_id),
                f"Created {payload.meal_type} menu for {payload.menu_date or payload.day_of_week}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("mess")
            logger.info(f"Mess menu #{menu_id} created by {current_user.get('username')}")
            return cls.get_menu(menu_id, current_user)
        finally:
            conn.close()

    @classmethod
    def get_menus(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Retrieve mess menus with date, meal_type, day_of_week, and hostel filters."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            conditions = ["1=1"]
            params = []

            # Students only see Published menus
            role = cls._extract_role(current_user)
            if role == "student":
                conditions.append("status = 'Published'")
            elif filters.get("status"):
                conditions.append("status = ?")
                params.append(filters["status"])

            if filters.get("menu_date"):
                conditions.append("(menu_date = ? OR (menu_date IS NULL AND day_of_week = ?))")
                params.append(filters["menu_date"])
                try:
                    dt = datetime.strptime(filters["menu_date"], "%Y-%m-%d")
                    params.append(dt.strftime("%A"))
                except ValueError:
                    params.append("")
            elif filters.get("day_of_week"):
                conditions.append("day_of_week = ?")
                params.append(filters["day_of_week"])

            if filters.get("meal_type"):
                conditions.append("meal_type = ?")
                params.append(filters["meal_type"])

            if filters.get("hostel_id"):
                conditions.append("(hostel_id = ? OR hostel_id IS NULL)")
                params.append(filters["hostel_id"])

            where_str = " AND ".join(conditions)
            cursor.execute(f"""
                SELECT mm.*, h.name as hostel_name, u.username as created_by_username
                FROM mess_menus mm
                LEFT JOIN hostels h ON h.id = mm.hostel_id
                LEFT JOIN users u ON u.id = mm.created_by
                WHERE {where_str}
                ORDER BY mm.menu_date DESC, mm.id DESC;
            """, params)

            rows = cursor.fetchall()
            result = []
            for r in rows:
                it = dict(r)
                try:
                    it["items"] = json.loads(it["items"]) if it.get("items") else []
                except Exception:
                    it["items"] = []
                result.append(it)
            return result
        finally:
            conn.close()

    @classmethod
    def get_menu(cls, menu_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch single mess menu details."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT mm.*, h.name as hostel_name, u.username as created_by_username
                FROM mess_menus mm
                LEFT JOIN hostels h ON h.id = mm.hostel_id
                LEFT JOIN users u ON u.id = mm.created_by
                WHERE mm.id = ?;
            """, (menu_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Mess menu not found.")
            res = dict(row)
            try:
                res["items"] = json.loads(res["items"]) if res.get("items") else []
            except Exception:
                res["items"] = []
            return res
        finally:
            conn.close()

    @classmethod
    def update_menu(cls, menu_id: int, payload: MessMenuUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update mess menu attributes with cancellation reason tracking."""
        cls._enforce_mess_manager_or_admin(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM mess_menus WHERE id = ?;", (menu_id,))
            menu = cursor.fetchone()
            if not menu:
                raise HTTPException(status_code=404, detail="Mess menu not found.")

            updates = []
            params = []

            if payload.title is not None:
                updates.append("title = ?")
                params.append(payload.title.strip())

            if payload.items_description is not None:
                updates.append("items_description = ?")
                params.append(payload.items_description.strip())

            if payload.items is not None:
                updates.append("items = ?")
                params.append(json.dumps(payload.items))

            if payload.start_time is not None:
                updates.append("start_time = ?")
                params.append(payload.start_time)

            if payload.end_time is not None:
                updates.append("end_time = ?")
                params.append(payload.end_time)

            if payload.is_special is not None:
                updates.append("is_special = ?")
                params.append(1 if payload.is_special else 0)

            if payload.status is not None:
                updates.append("status = ?")
                params.append(payload.status)
                if payload.status == "Cancelled":
                    updates.append("cancelled_reason = ?")
                    params.append(payload.cancelled_reason or "Cancelled by Mess Manager")

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                cursor.execute(f"UPDATE mess_menus SET {', '.join(updates)} WHERE id = ?;", params + [menu_id])

                cursor.execute("""
                    INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                    VALUES (?, ?, 'UPDATE_MESS_MENU', 'mess_menus', ?, ?, 0.5);
                """, (
                    current_user.get("user_id"),
                    current_user.get("username", "messmanager"),
                    str(menu_id),
                    f"Updated mess menu #{menu_id}"
                ))

                conn.commit()
                cache_service.invalidate_by_tag("mess")

            return cls.get_menu(menu_id, current_user)
        finally:
            conn.close()

    @classmethod
    def delete_menu(cls, menu_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Cancel or remove mess menu."""
        cls._enforce_mess_manager_or_admin(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM mess_menus WHERE id = ?;", (menu_id,))
            menu = cursor.fetchone()
            if not menu:
                raise HTTPException(status_code=404, detail="Mess menu not found.")

            if menu["status"] == "Published":
                cursor.execute("UPDATE mess_menus SET status = 'Cancelled', cancelled_reason = 'Cancelled by Manager', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (menu_id,))
                msg = f"Mess menu #{menu_id} marked as Cancelled."
            else:
                cursor.execute("DELETE FROM mess_menus WHERE id = ?;", (menu_id,))
                msg = f"Mess menu #{menu_id} successfully deleted."

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'DELETE_MESS_MENU', 'mess_menus', ?, ?, 0.5);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "messmanager"),
                str(menu_id),
                msg
            ))

            conn.commit()
            cache_service.invalidate_by_tag("mess")
            return {"status": "success", "message": msg}
        finally:
            conn.close()

    # ==========================================
    # 2. MESS SUBSCRIPTION MANAGEMENT
    # ==========================================

    @classmethod
    def create_subscription(cls, payload: MessSubscriptionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Enroll student in mess subscription with date validation, duplicate active check, and fee integration."""
        cls._enforce_mess_manager_or_admin(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # 1. Validate student exists
            cursor.execute("SELECT id, user_id, first_name || ' ' || last_name as name FROM students WHERE id = ?;", (payload.student_id,))
            student = cursor.fetchone()
            if not student:
                raise HTTPException(status_code=404, detail="Student not found.")

            # 2. Poka-Yoke Overlapping Active Subscription Check
            cursor.execute("""
                SELECT id, subscription_reference FROM mess_subscriptions
                WHERE student_id = ? AND status IN ('Active', 'Pending')
                  AND (start_date <= ? AND end_date >= ?);
            """, (payload.student_id, payload.end_date, payload.start_date))
            existing = cursor.fetchone()
            if existing and not payload.is_exempted:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Student already has an active mess subscription (#{existing['subscription_reference']}) overlapping these dates."
                )

            # 3. Calculate total fee based on duration
            try:
                d1 = datetime.strptime(payload.start_date, "%Y-%m-%d")
                d2 = datetime.strptime(payload.end_date, "%Y-%m-%d")
                days = (d2 - d1).days + 1
                months = max(1.0, round(days / 30.0, 1))
                total_fee = round(payload.monthly_fee * months, 2)
            except Exception:
                total_fee = payload.monthly_fee

            # 4. Generate unique subscription reference
            today_prefix = date.today().strftime("%Y%m")
            cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM mess_subscriptions;")
            seq = cursor.fetchone()[0] or 1
            while True:
                candidate = f"SUB-{today_prefix}-{seq:04d}"
                cursor.execute("SELECT 1 FROM mess_subscriptions WHERE subscription_reference = ?;", (candidate,))
                if not cursor.fetchone():
                    sub_ref = candidate
                    break
                seq += 1

            status_val = "Active" if not payload.is_exempted else "Cancelled"

            # 5. Insert subscription
            cursor.execute("""
                INSERT INTO mess_subscriptions (
                    subscription_reference, student_id, hostel_id, plan_type, diet_type,
                    start_date, end_date, monthly_fee, total_fee, status, is_exempted,
                    exemption_reason, remarks, approved_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                sub_ref,
                payload.student_id,
                payload.hostel_id,
                payload.plan_type,
                payload.diet_type,
                payload.start_date,
                payload.end_date,
                payload.monthly_fee,
                total_fee,
                status_val,
                1 if payload.is_exempted else 0,
                payload.exemption_reason or "",
                payload.remarks or "",
                current_user.get("user_id")
            ))
            sub_id = cursor.lastrowid

            # 6. Notify student
            if student["user_id"]:
                cursor.execute("""
                    INSERT INTO notifications (user_id, title, message, notification_type)
                    VALUES (?, ?, ?, 'info');
                """, (
                    student["user_id"],
                    "Mess Subscription Activated",
                    f"Your {payload.diet_type} mess subscription ({sub_ref}) from {payload.start_date} to {payload.end_date} has been confirmed."
                ))

            # 7. Audit log
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'CREATE_MESS_SUBSCRIPTION', 'mess_subscriptions', ?, ?, 0.6);
            """, (
                current_user.get("user_id"),
                current_user.get("username", "messmanager"),
                str(sub_id),
                f"Enrolled student #{payload.student_id} in {payload.plan_type} mess plan ({sub_ref})"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("mess")
            logger.info(f"Mess subscription {sub_ref} created for student #{payload.student_id}")
            return cls.get_subscription(sub_id, current_user)
        finally:
            conn.close()

    @classmethod
    def get_subscriptions(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch student mess subscriptions with role isolation and status filters."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            conditions = ["1=1"]
            params = []

            role = cls._extract_role(current_user)
            user_id = cls._extract_user_id(current_user)
            if role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                st = cursor.fetchone()
                if not st:
                    return {"total": 0, "records": []}
                conditions.append("sub.student_id = ?")
                params.append(st["id"])
            elif filters.get("student_id"):
                conditions.append("sub.student_id = ?")
                params.append(filters["student_id"])

            if filters.get("status") and filters.get("status") != "all":
                conditions.append("sub.status = ?")
                params.append(filters["status"])

            if filters.get("plan_type"):
                conditions.append("sub.plan_type = ?")
                params.append(filters["plan_type"])

            if filters.get("hostel_id"):
                conditions.append("sub.hostel_id = ?")
                params.append(filters["hostel_id"])

            where_str = " AND ".join(conditions)

            cursor.execute(f"SELECT COUNT(*) FROM mess_subscriptions sub WHERE {where_str};", params)
            total = cursor.fetchone()[0]

            cursor.execute(f"""
                SELECT sub.*, s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       h.name as hostel_name, u.username as approved_by_username
                FROM mess_subscriptions sub
                JOIN students s ON s.id = sub.student_id
                LEFT JOIN hostels h ON h.id = sub.hostel_id
                LEFT JOIN users u ON u.id = sub.approved_by
                WHERE {where_str}
                ORDER BY sub.id DESC;
            """, params)

            records = [dict(r) for r in cursor.fetchall()]
            return {"total": total, "records": records}
        finally:
            conn.close()

    @classmethod
    def get_subscription(cls, sub_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch single mess subscription details with student isolation check."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT sub.*, s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       s.user_id as student_user_id, h.name as hostel_name, u.username as approved_by_username
                FROM mess_subscriptions sub
                JOIN students s ON s.id = sub.student_id
                LEFT JOIN hostels h ON h.id = sub.hostel_id
                LEFT JOIN users u ON u.id = sub.approved_by
                WHERE sub.id = ?;
            """, (sub_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Mess subscription not found.")

            res = dict(row)
            role = cls._extract_role(current_user)
            user_id = cls._extract_user_id(current_user)
            if role == "student" and res.get("student_user_id") != user_id:
                raise HTTPException(status_code=403, detail="Forbidden: You cannot access other students' subscriptions.")
            return res
        finally:
            conn.close()

    @classmethod
    def update_subscription_status(cls, sub_id: int, new_status: str, reason: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Lifecycle action: Suspend, Activate, Renew, or Cancel subscription."""
        cls._enforce_mess_manager_or_admin(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM mess_subscriptions WHERE id = ?;", (sub_id,))
            sub = cursor.fetchone()
            if not sub:
                raise HTTPException(status_code=404, detail="Mess subscription not found.")

            cursor.execute("""
                UPDATE mess_subscriptions
                SET status = ?, remarks = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (new_status, reason, sub_id))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'UPDATE_SUBSCRIPTION_STATUS', 'mess_subscriptions', ?, ?, 0.5);
            """, (
                cls._extract_user_id(current_user),
                current_user.get("username", "messmanager"),
                str(sub_id),
                f"Changed subscription #{sub_id} status to {new_status}. Reason: {reason}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("mess")
            return cls.get_subscription(sub_id, current_user)
        finally:
            conn.close()

    # ==========================================
    # 3. MEAL ATTENDANCE TRACKING
    # ==========================================

    @classmethod
    def record_meal_attendance(cls, payload: MealAttendanceCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record meal attendance with Poka-Yoke duplicate prevention and subscription validation."""
        cls._enforce_mess_manager_or_staff(current_user)

        att_date = payload.date or date.today().isoformat()
        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # 1. Poka-Yoke Duplicate Prevention: UNIQUE(student_id, date, meal_type)
            cursor.execute("""
                SELECT id, marked_at FROM meal_attendance
                WHERE student_id = ? AND date = ? AND meal_type = ?;
            """, (payload.student_id, att_date, payload.meal_type))
            if cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Meal attendance for student #{payload.student_id} has already been recorded for {payload.meal_type} on {att_date}."
                )

            # 2. Check active subscription
            cursor.execute("""
                SELECT id, status FROM mess_subscriptions
                WHERE student_id = ? AND start_date <= ? AND end_date >= ? AND status = 'Active';
            """, (payload.student_id, att_date, att_date))
            sub = cursor.fetchone()
            sub_id = sub["id"] if sub else None

            # 3. Record attendance
            cursor.execute("""
                INSERT INTO meal_attendance (
                    student_id, subscription_id, hostel_id, date, meal_type,
                    verification_method, status, marked_by
                ) VALUES (?, ?, ?, ?, ?, ?, 'Present', ?);
            """, (
                payload.student_id,
                sub_id,
                payload.hostel_id,
                att_date,
                payload.meal_type,
                payload.verification_method,
                cls._extract_user_id(current_user)
            ))
            att_id = cursor.lastrowid
            conn.commit()
            cache_service.invalidate_by_tag("mess")

            return {
                "id": att_id,
                "student_id": payload.student_id,
                "date": att_date,
                "meal_type": payload.meal_type,
                "status": "Present",
                "is_subscribed": sub_id is not None,
                "verification_method": payload.verification_method
            }
        finally:
            conn.close()

    @classmethod
    def verify_qr_attendance(cls, payload: MealAttendanceQRVerify, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Verify QR data against student enrollment, check active subscription, and record attendance."""
        cls._enforce_mess_manager_or_staff(current_user)

        qr_text = payload.qr_data.strip()
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Lookup student by enrollment number or id
            cursor.execute("""
                SELECT id, student_id as roll_no, first_name || ' ' || last_name as name
                FROM students
                WHERE student_id = ? OR CAST(id AS TEXT) = ?;
            """, (qr_text, qr_text))
            student = cursor.fetchone()
            if not student:
                raise HTTPException(status_code=404, detail=f"No student found matching QR code '{qr_text}'.")

            record_payload = MealAttendanceCreate(
                student_id=student["id"],
                meal_type=payload.meal_type,
                verification_method="QR_Scan",
                hostel_id=payload.hostel_id
            )
            res = cls.record_meal_attendance(record_payload, current_user)
            res["student_name"] = student["name"]
            res["roll_no"] = student["roll_no"]
            return res
        finally:
            conn.close()

    @classmethod
    def correct_attendance(cls, attendance_id: int, payload: MealAttendanceCorrection, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Authorized correction of meal attendance status with mandatory justification."""
        cls._enforce_mess_manager_or_admin(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM meal_attendance WHERE id = ?;", (attendance_id,))
            att = cursor.fetchone()
            if not att:
                raise HTTPException(status_code=404, detail="Meal attendance record not found.")

            cursor.execute("""
                UPDATE meal_attendance
                SET status = ?, correction_reason = ?, corrected_by = ?
                WHERE id = ?;
            """, (payload.status, payload.correction_reason.strip(), cls._extract_user_id(current_user), attendance_id))

            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'CORRECT_MEAL_ATTENDANCE', 'meal_attendance', ?, ?, 0.5);
            """, (
                cls._extract_user_id(current_user),
                current_user.get("username", "messmanager"),
                str(attendance_id),
                f"Corrected meal attendance #{attendance_id} to '{payload.status}'. Reason: {payload.correction_reason}"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("mess")
            return {"status": "success", "message": f"Meal attendance #{attendance_id} corrected to {payload.status}."}
        finally:
            conn.close()

    @classmethod
    def get_attendance(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Retrieve meal attendance records with student data isolation and date filters."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            conditions = ["1=1"]
            params = []

            role = cls._extract_role(current_user)
            user_id = cls._extract_user_id(current_user)
            if role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                st = cursor.fetchone()
                if not st:
                    return []
                conditions.append("ma.student_id = ?")
                params.append(st["id"])
            elif filters.get("student_id"):
                conditions.append("ma.student_id = ?")
                params.append(filters["student_id"])

            if filters.get("date"):
                conditions.append("ma.date = ?")
                params.append(filters["date"])

            if filters.get("meal_type"):
                conditions.append("ma.meal_type = ?")
                params.append(filters["meal_type"])

            if filters.get("hostel_id"):
                conditions.append("ma.hostel_id = ?")
                params.append(filters["hostel_id"])

            where_str = " AND ".join(conditions)
            cursor.execute(f"""
                SELECT ma.*, s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       u.username as marked_by_username
                FROM meal_attendance ma
                JOIN students s ON s.id = ma.student_id
                LEFT JOIN users u ON u.id = ma.marked_by
                WHERE {where_str}
                ORDER BY ma.marked_at DESC LIMIT 100;
            """, params)

            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # ==========================================
    # 4. MESS DASHBOARD & ANALYTICS
    # ==========================================

    @classmethod
    def get_mess_dashboard(cls, hostel_id: Optional[int], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate real-time mess metrics with sub-10ms response time and caching."""
        role = cls._extract_role(current_user)
        user_id = cls._extract_user_id(current_user)

        cache_key = f"mess_dash:{role}:{user_id}:{hostel_id or 'all'}"
        cached = cache_service.get(cache_key)
        if cached:
            return cached

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            today_str = date.today().isoformat()

            # Student Personal Mess Dashboard
            if role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                st = cursor.fetchone()
                student_id = st["id"] if st else None

                if not student_id:
                    return {"active_subscription": None, "today_meals": [], "recent_attendance": []}

                # Current subscription
                cursor.execute("""
                    SELECT * FROM mess_subscriptions
                    WHERE student_id = ? AND status = 'Active' AND start_date <= ? AND end_date >= ?
                    ORDER BY id DESC LIMIT 1;
                """, (student_id, today_str, today_str))
                sub_row = cursor.fetchone()

                # Today's attendance
                cursor.execute("""
                    SELECT meal_type, marked_at, status FROM meal_attendance
                    WHERE student_id = ? AND date = ?;
                """, (student_id, today_str))
                today_meals = [dict(r) for r in cursor.fetchall()]

                # Recent attendance
                cursor.execute("""
                    SELECT date, meal_type, status, marked_at FROM meal_attendance
                    WHERE student_id = ? ORDER BY date DESC, marked_at DESC LIMIT 10;
                """, (student_id,))
                recent_att = [dict(r) for r in cursor.fetchall()]

                res = {
                    "role": "student",
                    "student_id": student_id,
                    "active_subscription": dict(sub_row) if sub_row else None,
                    "today_meals": today_meals,
                    "recent_attendance": recent_att
                }
                cache_service.set(cache_key, res, ttl=30.0, tags=["mess"])
                return res

            # Staff & Admin Aggregated Mess Dashboard
            cls._enforce_mess_view_access(current_user)

            hostel_clause_sub = ""
            hostel_clause_att = ""
            params_sub = []
            params_att = [today_str]

            if hostel_id:
                hostel_clause_sub = " AND hostel_id = ?"
                params_sub.append(hostel_id)
                hostel_clause_att = " AND hostel_id = ?"
                params_att.append(hostel_id)

            # 1. Active subscriptions
            cursor.execute(f"""
                SELECT COUNT(*) FROM mess_subscriptions
                WHERE status = 'Active' AND start_date <= ? AND end_date >= ? {hostel_clause_sub};
            """, [today_str, today_str] + params_sub)
            active_subs_count = cursor.fetchone()[0]

            # 2. Today's 4-Meal Attendance
            cursor.execute(f"""
                SELECT meal_type, COUNT(id) as count
                FROM meal_attendance
                WHERE date = ? AND status = 'Present' {hostel_clause_att}
                GROUP BY meal_type;
            """, params_att)
            meal_counts = {r["meal_type"]: r["count"] for r in cursor.fetchall()}

            breakfast_count = meal_counts.get("Breakfast", 0)
            lunch_count = meal_counts.get("Lunch", 0)
            snacks_count = meal_counts.get("Evening Snacks", 0) or meal_counts.get("Snacks", 0)
            dinner_count = meal_counts.get("Dinner", 0)
            total_today_consumption = breakfast_count + lunch_count + snacks_count + dinner_count

            # 3. Subscriptions expiring soon (within 7 days)
            expiry_threshold = (date.today() + timedelta(days=7)).isoformat()
            cursor.execute(f"""
                SELECT sub.subscription_reference, sub.end_date, s.first_name || ' ' || s.last_name as student_name
                FROM mess_subscriptions sub
                JOIN students s ON s.id = sub.student_id
                WHERE sub.status = 'Active' AND sub.end_date >= ? AND sub.end_date <= ? {hostel_clause_sub}
                ORDER BY sub.end_date ASC LIMIT 5;
            """, [today_str, expiry_threshold] + params_sub)
            expiring_soon = [dict(r) for r in cursor.fetchall()]

            # 4. Recent meal attendance activity
            cursor.execute(f"""
                SELECT ma.meal_type, ma.date, ma.marked_at, s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as student_roll_no
                FROM meal_attendance ma
                JOIN students s ON s.id = ma.student_id
                WHERE 1=1 {hostel_clause_att}
                ORDER BY ma.marked_at DESC LIMIT 6;
            """, params_att[1:] if hostel_id else [])
            recent_activity = [dict(r) for r in cursor.fetchall()]

            dashboard_data = {
                "active_subscriptions": active_subs_count,
                "breakfast_attendance": breakfast_count,
                "lunch_attendance": lunch_count,
                "snacks_attendance": snacks_count,
                "dinner_attendance": dinner_count,
                "total_meal_consumption": total_today_consumption,
                "expiring_soon": expiring_soon,
                "recent_activity": recent_activity,
                "hostel_id": hostel_id
            }

            cache_service.set(cache_key, dashboard_data, ttl=45.0, tags=["mess"])
            return dashboard_data
        finally:
            conn.close()

    # ==========================================
    # HELPER PERMISSION CHECKS
    # ==========================================

    @staticmethod
    def _extract_role(current_user: Dict[str, Any]) -> Optional[str]:
        if "role" in current_user and current_user["role"]:
            return current_user["role"]
        roles = current_user.get("roles")
        if roles and isinstance(roles, list) and len(roles) > 0:
            return roles[0]
        return None

    @staticmethod
    def _extract_user_id(current_user: Dict[str, Any]) -> int:
        return current_user.get("user_id") or current_user.get("id") or 1

    @classmethod
    def _enforce_mess_manager_or_admin(cls, current_user: Dict[str, Any]):
        role = cls._extract_role(current_user)
        if role not in ["super_admin", "hostel_admin", "mess_manager"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Access restricted to Mess Managers and Administrators."
            )

    @classmethod
    def _enforce_mess_manager_or_staff(cls, current_user: Dict[str, Any]):
        role = cls._extract_role(current_user)
        if role not in ["super_admin", "hostel_admin", "mess_manager", "warden", "assistant_warden"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Staff permissions required to mark meal attendance."
            )

    @classmethod
    def _enforce_mess_view_access(cls, current_user: Dict[str, Any]):
        role = cls._extract_role(current_user)
        if role not in ["super_admin", "hostel_admin", "mess_manager", "warden", "assistant_warden", "auditor", "accountant", "head_chef", "inventory_manager", "procurement_manager"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Access restricted to authorized personnel."
            )

    @classmethod
    def _enforce_chef_or_mess_manager(cls, current_user: Dict[str, Any]):
        role = cls._extract_role(current_user)
        if role not in ["super_admin", "hostel_admin", "mess_manager", "head_chef"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Access restricted to Kitchen Supervisors and Mess Managers."
            )

    # ==========================================
    # M3.2: 1. MESS REBATES MANAGEMENT
    # ==========================================

    @classmethod
    def request_rebate(cls, payload: MessRebateCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        # Parse date span
        try:
            start_dt = datetime.strptime(payload.start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(payload.end_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid date format. Required YYYY-MM-DD.")

        total_days = (end_dt - start_dt).days + 1
        if total_days <= 0:
            raise HTTPException(status_code=400, detail="Rebate end date must be on or after start date.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Verify student exists
            cursor.execute("SELECT id, first_name, last_name, student_id FROM students WHERE id = ?;", (payload.student_id,))
            student = cursor.fetchone()
            if not student:
                raise HTTPException(status_code=404, detail="Student not found.")

            # If user is student, can only request for self
            if user_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                user_student = cursor.fetchone()
                if not user_student or user_student["id"] != payload.student_id:
                    raise HTTPException(status_code=403, detail="Students can only request mess rebates for themselves.")

            # Check if linked to an approved leave application
            sub_id = None
            if payload.leave_id:
                cursor.execute("SELECT id, status, student_id FROM leave_requests WHERE id = ?;", (payload.leave_id,))
                leave = cursor.fetchone()
                if not leave or leave["student_id"] != payload.student_id:
                    raise HTTPException(status_code=400, detail="Provided leave application does not match student.")

            # Check active mess subscription for daily fee rate
            cursor.execute("""
                SELECT id, monthly_fee FROM mess_subscriptions 
                WHERE student_id = ? AND status = 'Active'
                ORDER BY id DESC LIMIT 1;
            """, (payload.student_id,))
            sub = cursor.fetchone()
            if sub:
                sub_id = sub["id"]

            if payload.daily_rebate_rate_paise is not None and payload.daily_rebate_rate_paise >= 0:
                daily_rate_paise = payload.daily_rebate_rate_paise
            elif sub and sub["monthly_fee"] > 0:
                daily_rate_paise = int(round((sub["monthly_fee"] / 30.0) * 100))
            else:
                daily_rate_paise = 10000  # Default 100.00 INR/day in paise

            total_rebate_paise = total_days * daily_rate_paise
            rebate_ref = f"REB-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

            cursor.execute("""
                INSERT INTO mess_rebates (
                    rebate_reference, student_id, subscription_id, leave_id,
                    start_date, end_date, total_days, daily_rebate_rate_paise,
                    total_rebate_paise, reason, status, requested_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?);
            """, (
                rebate_ref, payload.student_id, sub_id, payload.leave_id,
                payload.start_date, payload.end_date, total_days, daily_rate_paise,
                total_rebate_paise, payload.reason, user_id
            ))
            rebate_id = cursor.lastrowid
            conn.commit()

            cursor.execute("""
                SELECT r.*,
                       s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as enrollment_no,
                       rm.room_number as room_number
                FROM mess_rebates r
                JOIN students s ON r.student_id = s.id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms rm ON ra.room_id = rm.id
                WHERE r.id = ?;
            """, (rebate_id,))
            row = cursor.fetchone()
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def list_rebates(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT r.*,
                       s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as enrollment_no,
                       rm.room_number as room_number
                FROM mess_rebates r
                JOIN students s ON r.student_id = s.id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms rm ON ra.room_id = rm.id
                WHERE 1=1
            """
            params: List[Any] = []

            if user_role == "student":
                cursor.execute("SELECT id FROM students WHERE user_id = ?;", (user_id,))
                user_student = cursor.fetchone()
                if user_student:
                    query += " AND r.student_id = ?"
                    params.append(user_student["id"])
                else:
                    return []
            elif filters.get("student_id"):
                query += " AND r.student_id = ?"
                params.append(filters["student_id"])

            if filters.get("status"):
                query += " AND r.status = ?"
                params.append(filters["status"])

            query += " ORDER BY r.created_at DESC;"
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            conn.close()

    @classmethod
    def get_rebate(cls, rebate_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT r.*,
                       s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as enrollment_no,
                       rm.room_number as room_number
                FROM mess_rebates r
                JOIN students s ON r.student_id = s.id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms rm ON ra.room_id = rm.id
                WHERE r.id = ?;
            """, (rebate_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Mess rebate request not found.")
            return dict(row)
        finally:
            conn.close()

    @classmethod
    def decide_rebate(cls, rebate_id: int, decision: MessRebateDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "mess_manager", "warden"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Approval authority required to decide mess rebates."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM mess_rebates WHERE id = ?;", (rebate_id,))
            rebate = cursor.fetchone()
            if not rebate:
                raise HTTPException(status_code=404, detail="Mess rebate not found.")

            if rebate["status"] != "Requested":
                raise HTTPException(status_code=400, detail=f"Cannot decide rebate with status {rebate['status']}.")

            # SOD_MESS_REBATE_APPROVAL: Maker-Checker enforcement
            if rebate["requested_by"] == user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Separation of Duties Violation (SOD_MESS_REBATE_APPROVAL): The officer or staff member who requested this mess rebate cannot approve it."
                )

            now_iso = datetime.now().isoformat()
            cursor.execute("""
                UPDATE mess_rebates 
                SET status = ?, approved_by = ?, decision_date = ?, decision_notes = ?, updated_at = ?
                WHERE id = ?;
            """, (decision.status, user_id, now_iso, decision.decision_notes or "", now_iso, rebate_id))
            conn.commit()

            cursor.execute("""
                SELECT r.*,
                       s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as enrollment_no,
                       rm.room_number as room_number
                FROM mess_rebates r
                JOIN students s ON r.student_id = s.id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms rm ON ra.room_id = rm.id
                WHERE r.id = ?;
            """, (rebate_id,))
            return dict(cursor.fetchone())
        finally:
            conn.close()

    @classmethod
    def credit_rebate(cls, rebate_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "mess_manager", "accountant"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Authority required to credit approved mess rebate."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM mess_rebates WHERE id = ?;", (rebate_id,))
            rebate = cursor.fetchone()
            if not rebate:
                raise HTTPException(status_code=404, detail="Mess rebate not found.")

            if rebate["status"] != "Approved":
                raise HTTPException(status_code=400, detail=f"Cannot credit rebate with status {rebate['status']}. Must be Approved.")

            now_iso = datetime.now().isoformat()
            cursor.execute("UPDATE mess_rebates SET status = 'Credited', updated_at = ? WHERE id = ?;", (now_iso, rebate_id))
            conn.commit()

            cursor.execute("""
                SELECT r.*,
                       s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as enrollment_no,
                       rm.room_number as room_number
                FROM mess_rebates r
                JOIN students s ON r.student_id = s.id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms rm ON ra.room_id = rm.id
                WHERE r.id = ?;
            """, (rebate_id,))
            return dict(cursor.fetchone())
        finally:
            conn.close()

    # ==========================================
    # M3.2: 2. KITCHEN RECIPES & BOM MANAGEMENT
    # ==========================================

    @classmethod
    def create_recipe(cls, payload: KitchenRecipeCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cls._enforce_chef_or_mess_manager(current_user)
        user_id = cls._extract_user_id(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Check duplicate recipe name
            cursor.execute("SELECT id FROM kitchen_recipes WHERE recipe_name = ?;", (payload.recipe_name,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail=f"A recipe with name '{payload.recipe_name}' already exists.")

            cursor.execute("""
                INSERT INTO kitchen_recipes (
                    recipe_name, meal_type, category, diet_type, base_yield_servings,
                    preparation_instructions, allergens, is_active, created_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.recipe_name, payload.meal_type, payload.category, payload.diet_type,
                payload.base_yield_servings, payload.preparation_instructions or "",
                payload.allergens or "", 1 if payload.is_active else 0, user_id
            ))
            recipe_id = cursor.lastrowid

            # Insert ingredients
            for ing in payload.ingredients:
                cursor.execute("""
                    INSERT INTO kitchen_recipe_ingredients (recipe_id, item_id, quantity_per_yield, unit, notes)
                    VALUES (?, ?, ?, ?, ?);
                """, (recipe_id, ing.item_id, ing.quantity_per_yield, ing.unit, ing.notes or ""))

            conn.commit()
            return cls.get_recipe(recipe_id)
        finally:
            conn.close()

    @classmethod
    def list_recipes(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        filters = filters or {}
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM kitchen_recipes WHERE 1=1"
            params: List[Any] = []

            if filters.get("meal_type"):
                query += " AND meal_type = ?"
                params.append(filters["meal_type"])
            if filters.get("diet_type"):
                query += " AND diet_type = ?"
                params.append(filters["diet_type"])
            if filters.get("is_active") is not None:
                query += " AND is_active = ?"
                params.append(1 if filters["is_active"] else 0)

            query += " ORDER BY recipe_name ASC;"
            cursor.execute(query, params)
            recipes = [dict(r) for r in cursor.fetchall()]

            for r in recipes:
                cursor.execute("""
                    SELECT kri.*, ii.name as item_name, ii.item_code
                    FROM kitchen_recipe_ingredients kri
                    JOIN inventory_items ii ON kri.item_id = ii.id
                    WHERE kri.recipe_id = ?;
                """, (r["id"],))
                r["ingredients"] = [dict(ing) for ing in cursor.fetchall()]

            return recipes
        finally:
            conn.close()

    @classmethod
    def get_recipe(cls, recipe_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM kitchen_recipes WHERE id = ?;", (recipe_id,))
            recipe = cursor.fetchone()
            if not recipe:
                raise HTTPException(status_code=404, detail="Kitchen recipe not found.")

            res = dict(recipe)
            cursor.execute("""
                SELECT kri.*, ii.name as item_name, ii.item_code
                FROM kitchen_recipe_ingredients kri
                JOIN inventory_items ii ON kri.item_id = ii.id
                WHERE kri.recipe_id = ?;
            """, (recipe_id,))
            res["ingredients"] = [dict(ing) for ing in cursor.fetchall()]
            return res
        finally:
            conn.close()

    @classmethod
    def update_recipe(cls, recipe_id: int, payload: KitchenRecipeUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cls._enforce_chef_or_mess_manager(current_user)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM kitchen_recipes WHERE id = ?;", (recipe_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail="Kitchen recipe not found.")

            fields: List[str] = []
            params: List[Any] = []

            if payload.recipe_name is not None:
                fields.append("recipe_name = ?")
                params.append(payload.recipe_name)
            if payload.meal_type is not None:
                fields.append("meal_type = ?")
                params.append(payload.meal_type)
            if payload.category is not None:
                fields.append("category = ?")
                params.append(payload.category)
            if payload.diet_type is not None:
                fields.append("diet_type = ?")
                params.append(payload.diet_type)
            if payload.base_yield_servings is not None:
                fields.append("base_yield_servings = ?")
                params.append(payload.base_yield_servings)
            if payload.preparation_instructions is not None:
                fields.append("preparation_instructions = ?")
                params.append(payload.preparation_instructions)
            if payload.allergens is not None:
                fields.append("allergens = ?")
                params.append(payload.allergens)
            if payload.is_active is not None:
                fields.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if fields:
                params.append(recipe_id)
                cursor.execute(f"UPDATE kitchen_recipes SET {', '.join(fields)} WHERE id = ?;", params)

            if payload.ingredients is not None:
                cursor.execute("DELETE FROM kitchen_recipe_ingredients WHERE recipe_id = ?;", (recipe_id,))
                for ing in payload.ingredients:
                    cursor.execute("""
                        INSERT INTO kitchen_recipe_ingredients (recipe_id, item_id, quantity_per_yield, unit, notes)
                        VALUES (?, ?, ?, ?, ?);
                    """, (recipe_id, ing.item_id, ing.quantity_per_yield, ing.unit, ing.notes or ""))

            conn.commit()
            return cls.get_recipe(recipe_id)
        finally:
            conn.close()

    @classmethod
    def calculate_bom(cls, recipe_id: int, target_headcount: int) -> Dict[str, Any]:
        if target_headcount <= 0:
            raise HTTPException(status_code=400, detail="Target headcount must be greater than zero.")

        recipe = cls.get_recipe(recipe_id)
        base_yield = recipe["base_yield_servings"] or 100
        factor = float(target_headcount) / float(base_yield)

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            calculated_ingredients = []
            has_shortage = False

            for ing in recipe.get("ingredients", []):
                item_id = ing["item_id"]
                cursor.execute("SELECT name, item_code, quantity_in_stock, unit, unit_price FROM inventory_items WHERE id = ?;", (item_id,))
                item = cursor.fetchone()
                stock_available = item["quantity_in_stock"] if item else 0.0
                req_qty = round(ing["quantity_per_yield"] * factor, 3)
                shortage = max(0.0, round(req_qty - stock_available, 3))
                if shortage > 0:
                    has_shortage = True

                calculated_ingredients.append({
                    "item_id": item_id,
                    "item_name": item["name"] if item else ing.get("item_name", ""),
                    "item_code": item["item_code"] if item else ing.get("item_code", ""),
                    "unit": ing["unit"],
                    "quantity_per_base_yield": ing["quantity_per_yield"],
                    "required_quantity": req_qty,
                    "stock_available": stock_available,
                    "is_sufficient": stock_available >= req_qty,
                    "shortage_quantity": shortage,
                    "notes": ing.get("notes")
                })

            return {
                "recipe_id": recipe_id,
                "recipe_name": recipe["recipe_name"],
                "meal_type": recipe["meal_type"],
                "base_yield_servings": base_yield,
                "target_headcount": target_headcount,
                "scaling_factor": round(factor, 4),
                "has_shortage": has_shortage,
                "calculated_ingredients": calculated_ingredients
            }
        finally:
            conn.close()

    # ==========================================
    # M3.2: 3. KITCHEN PRODUCTION LOGS
    # ==========================================

    @classmethod
    def create_production_log(cls, payload: KitchenProductionLogCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cls._enforce_chef_or_mess_manager(current_user)
        user_id = cls._extract_user_id(current_user)

        actual_prep = payload.actual_portions_prepared if payload.actual_portions_prepared is not None else (payload.actual_headcount or 0)
        actual_served = payload.actual_portions_served if payload.actual_portions_served is not None else (payload.actual_headcount or 0)
        leftover_portions = payload.leftover_portions or 0
        waste_kg = payload.food_waste_kg if payload.food_waste_kg is not None else (payload.leftover_quantity_kg or 0.0)
        notes = payload.supervisor_notes or payload.wastage_notes or ""

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO kitchen_production_logs (
                    production_date, hostel_id, meal_type, expected_headcount,
                    actual_portions_prepared, actual_portions_served, leftover_portions,
                    food_waste_kg, cooking_start_time, cooking_end_time, head_chef_id, supervisor_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                payload.production_date, payload.hostel_id, payload.meal_type,
                payload.expected_headcount, actual_prep, actual_served,
                leftover_portions, waste_kg, payload.cooking_start_time or "",
                payload.cooking_end_time or "", user_id, notes
            ))
            log_id = cursor.lastrowid
            conn.commit()

            cursor.execute("""
                SELECT kpl.*, 
                       kpl.actual_portions_served as actual_headcount,
                       kpl.food_waste_kg as leftover_quantity_kg,
                       kpl.supervisor_notes as wastage_notes,
                       'Completed' as status,
                       h.name as hostel_name
                FROM kitchen_production_logs kpl
                LEFT JOIN hostels h ON kpl.hostel_id = h.id
                WHERE kpl.id = ?;
            """, (log_id,))
            return dict(cursor.fetchone())
        finally:
            conn.close()

    @classmethod
    def list_production_logs(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        filters = filters or {}
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT kpl.*, 
                       kpl.actual_portions_served as actual_headcount,
                       kpl.food_waste_kg as leftover_quantity_kg,
                       kpl.supervisor_notes as wastage_notes,
                       'Completed' as status,
                       h.name as hostel_name
                FROM kitchen_production_logs kpl
                LEFT JOIN hostels h ON kpl.hostel_id = h.id
                WHERE 1=1
            """
            params: List[Any] = []

            if filters.get("production_date"):
                query += " AND kpl.production_date = ?"
                params.append(filters["production_date"])
            if filters.get("meal_type"):
                query += " AND kpl.meal_type = ?"
                params.append(filters["meal_type"])
            if filters.get("hostel_id"):
                query += " AND kpl.hostel_id = ?"
                params.append(filters["hostel_id"])

            query += " ORDER BY kpl.production_date DESC, kpl.id DESC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # ==========================================
    # M3.2: 4. KITCHEN RATION REQUISITIONS
    # ==========================================

    @classmethod
    def create_ration_requisition(cls, payload: KitchenRationRequisitionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        cls._enforce_chef_or_mess_manager(current_user)
        user_id = cls._extract_user_id(current_user)

        req_num = payload.requisition_number or f"REQ-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO kitchen_ration_requisitions (
                    requisition_number, hostel_id, requisition_date, meal_type,
                    status, requested_by, remarks
                ) VALUES (?, ?, ?, ?, 'Submitted', ?, ?);
            """, (
                req_num, payload.hostel_id, payload.requisition_date, payload.meal_type,
                user_id, payload.remarks or ""
            ))
            req_id = cursor.lastrowid

            for item in payload.items:
                cursor.execute("""
                    INSERT INTO kitchen_ration_requisition_items (
                        requisition_id, item_id, requested_quantity, unit, status
                    ) VALUES (?, ?, ?, ?, 'Pending');
                """, (req_id, item.item_id, item.requested_quantity, item.unit))

            conn.commit()
            return cls.get_ration_requisition(req_id)
        finally:
            conn.close()

    @classmethod
    def list_ration_requisitions(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        filters = filters or {}
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT *, requisition_number as requisition_reference FROM kitchen_ration_requisitions WHERE 1=1"
            params: List[Any] = []

            if filters.get("status"):
                query += " AND status = ?"
                params.append(filters["status"])
            if filters.get("requisition_date"):
                query += " AND requisition_date = ?"
                params.append(filters["requisition_date"])
            if filters.get("hostel_id"):
                query += " AND hostel_id = ?"
                params.append(filters["hostel_id"])

            query += " ORDER BY requisition_date DESC, id DESC;"
            cursor.execute(query, params)
            requisitions = [dict(r) for r in cursor.fetchall()]

            for req in requisitions:
                cursor.execute("""
                    SELECT kri.*, ii.name as item_name, ii.item_code, ii.quantity_in_stock as stock_available
                    FROM kitchen_ration_requisition_items kri
                    JOIN inventory_items ii ON kri.item_id = ii.id
                    WHERE kri.requisition_id = ?;
                """, (req["id"],))
                req["items"] = [dict(it) for it in cursor.fetchall()]

            return requisitions
        finally:
            conn.close()

    @classmethod
    def get_ration_requisition(cls, req_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT *, requisition_number as requisition_reference FROM kitchen_ration_requisitions WHERE id = ?;", (req_id,))
            req = cursor.fetchone()
            if not req:
                raise HTTPException(status_code=404, detail="Kitchen ration requisition not found.")

            res = dict(req)
            cursor.execute("""
                SELECT kri.*, ii.name as item_name, ii.item_code, ii.quantity_in_stock as stock_available
                FROM kitchen_ration_requisition_items kri
                JOIN inventory_items ii ON kri.item_id = ii.id
                WHERE kri.requisition_id = ?;
            """, (req_id,))
            res["items"] = [dict(it) for it in cursor.fetchall()]
            return res
        finally:
            conn.close()

    @classmethod
    def issue_ration_requisition(cls, req_id: int, payload: KitchenRationRequisitionIssue, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "mess_manager", "inventory_manager", "storekeeper", "head_chef"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Authority required to issue ration requisitions."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT *, requisition_number as requisition_reference FROM kitchen_ration_requisitions WHERE id = ?;", (req_id,))
            req = cursor.fetchone()
            if not req:
                raise HTTPException(status_code=404, detail="Ration requisition not found.")

            if req["status"] in ["Issued", "Cancelled"]:
                raise HTTPException(status_code=400, detail=f"Requisition already in '{req['status']}' state.")

            # Validate stock and deduct inventory
            for it in payload.issued_items:
                cursor.execute("SELECT id, name, quantity_in_stock, unit FROM inventory_items WHERE id = ?;", (it.item_id,))
                item = cursor.fetchone()
                if not item:
                    raise HTTPException(status_code=404, detail=f"Inventory item ID {it.item_id} not found.")

                issued_qty = it.issued_quantity or it.requested_quantity
                if item["quantity_in_stock"] < issued_qty:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient inventory for {item['name']}. Available: {item['quantity_in_stock']} {item['unit']}, Required: {issued_qty} {item['unit']}."
                    )

                # Deduct stock
                cursor.execute("""
                    UPDATE inventory_items 
                    SET quantity_in_stock = quantity_in_stock - ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (issued_qty, it.item_id))

                # Log outward transaction
                cursor.execute("""
                    INSERT INTO inventory_transactions (
                        transaction_reference, item_id, transaction_type, quantity,
                        department_destination, purpose, approval_status, approved_by, notes
                    ) VALUES (?, ?, 'Stock_Out', ?, 'Mess Kitchen', ?, 'Approved', ?, ?);
                """, (
                    f"OUT-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
                    it.item_id, issued_qty, f"Ration Requisition #{req['requisition_number']}",
                    user_id, payload.notes or "Issued to Kitchen"
                ))

                # Update line item issued_quantity
                cursor.execute("""
                    UPDATE kitchen_ration_requisition_items
                    SET issued_quantity = ?, status = 'Issued'
                    WHERE requisition_id = ? AND item_id = ?;
                """, (issued_qty, req_id, it.item_id))

            now_iso = datetime.now().isoformat()
            cursor.execute("""
                UPDATE kitchen_ration_requisitions
                SET status = 'Issued', issued_by = ?, issued_at = ?
                WHERE id = ?;
            """, (user_id, now_iso, req_id))

            conn.commit()
            return cls.get_ration_requisition(req_id)
        finally:
            conn.close()

    # ==========================================
    # M3.2: 5. KITCHEN HYGIENE & FOOD SAFETY AUDITS
    # ==========================================

    @classmethod
    def create_hygiene_audit(cls, payload: KitchenHygieneAuditCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "mess_manager", "head_chef", "auditor", "warden"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Authority required to conduct kitchen hygiene audits."
            )

        audit_ref = payload.audit_reference or f"AUD-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        ref_temp = payload.refrigerator_temp_c if payload.refrigerator_temp_c is not None else 4.0
        freezer_temp = payload.deep_freezer_temp_c if payload.deep_freezer_temp_c is not None else -18.0
        hot_temp = payload.hot_holding_temp_c if payload.hot_holding_temp_c is not None else 65.0
        sanitation = payload.food_sanitation_rating or (5 if (payload.cleanliness_score or 90) >= 80 else 4)
        personal = payload.personal_hygiene_rating or (5 if (payload.staff_hygiene_score or 90) >= 80 else 4)
        pest_status = payload.pest_control_status if payload.pest_control_status in ['Compliant', 'Action_Required', 'Critical_Infestation'] else ('Compliant' if payload.pest_control_status == 'Observation' else 'Action_Required')
        water_status = payload.water_testing_status or 'Potable'

        if payload.compliance_score is not None:
            score = payload.compliance_score
        elif payload.cleanliness_score is not None:
            score = float(payload.cleanliness_score)
        else:
            score = 90.0

        corrective = payload.corrective_actions or payload.corrective_actions_required or payload.observations or ""

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO kitchen_hygiene_audits (
                    audit_reference, hostel_id, audit_date, refrigerator_temp_c,
                    deep_freezer_temp_c, hot_holding_temp_c, food_sanitation_rating,
                    personal_hygiene_rating, pest_control_status, water_testing_status,
                    compliance_score, corrective_actions, audited_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                audit_ref, payload.hostel_id, payload.audit_date,
                ref_temp, freezer_temp, hot_temp, sanitation, personal,
                pest_status, water_status, score, corrective, user_id
            ))
            audit_id = cursor.lastrowid
            conn.commit()

            cursor.execute("""
                SELECT kha.*, 
                       kha.compliance_score as cleanliness_score,
                       (CASE WHEN kha.compliance_score >= 88 THEN 'Excellent' 
                             WHEN kha.compliance_score >= 70 THEN 'Satisfactory' 
                             WHEN kha.compliance_score >= 50 THEN 'Needs_Improvement' 
                             ELSE 'Critical' END) as overall_rating,
                       u.first_name || ' ' || u.last_name as audited_by_name
                FROM kitchen_hygiene_audits kha
                LEFT JOIN users u ON kha.audited_by = u.id
                WHERE kha.id = ?;
            """, (audit_id,))
            return dict(cursor.fetchone())
        finally:
            conn.close()

    @classmethod
    def list_hygiene_audits(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        filters = filters or {}
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT kha.*, 
                       kha.compliance_score as cleanliness_score,
                       (CASE WHEN kha.compliance_score >= 88 THEN 'Excellent' 
                             WHEN kha.compliance_score >= 70 THEN 'Satisfactory' 
                             WHEN kha.compliance_score >= 50 THEN 'Needs_Improvement' 
                             ELSE 'Critical' END) as overall_rating,
                       u.first_name || ' ' || u.last_name as audited_by_name
                FROM kitchen_hygiene_audits kha
                LEFT JOIN users u ON kha.audited_by = u.id
                WHERE 1=1
            """
            params: List[Any] = []

            if filters.get("audit_date"):
                query += " AND kha.audit_date = ?"
                params.append(filters["audit_date"])
            if filters.get("hostel_id"):
                query += " AND kha.hostel_id = ?"
                params.append(filters["hostel_id"])
            if filters.get("overall_rating"):
                query += " AND (CASE WHEN kha.compliance_score >= 88 THEN 'Excellent' WHEN kha.compliance_score >= 70 THEN 'Satisfactory' WHEN kha.compliance_score >= 50 THEN 'Needs_Improvement' ELSE 'Critical' END) = ?"
                params.append(filters["overall_rating"])

            query += " ORDER BY kha.audit_date DESC, kha.id DESC;"
            cursor.execute(query, params)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()
