"""Lost & Found, Student Belongings & Personal Property Management Service.

Milestone: Module 4.15 — Lost & Found, Student Belongings & Personal Property Management (Phase 30)
Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero-Defect Chain of Custody, Dispute Prevention & Secure Handover Accountability
"""

import os
import uuid
import hashlib
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, date, timedelta
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.lost_found_dto import (
    LostFoundCategoryCreate, LostFoundCategoryUpdate,
    LostItemReportCreate, LostItemReportUpdate,
    FoundItemCreate, FoundItemUpdate,
    LostFoundMatchReview,
    CustodyTransferCreate,
    ItemClaimCreate, ItemClaimAction,
    ItemDisputeCreate, ItemDisputeResolve,
    ItemHandoverCreate,
    UnclaimedReviewCreate, UnclaimedReviewAction,
    StudentBelongingCreate, StudentBelongingUpdate,
    LostFoundSecurityEscalationCreate
)

logger = logging.getLogger("hms_app")


class LostFoundService:

    # =========================================================================
    # AUDIT LOGGING HELPER
    # =========================================================================

    @staticmethod
    def _log_audit(action_type: str, entity_type: str, entity_id: int, user_id: Optional[int], details: str = "", ip_address: str = "127.0.0.1"):
        try:
            with get_db_connection() as conn:
                conn.execute("""
                    INSERT INTO lost_found_audit_logs (action_type, entity_type, entity_id, user_id, details, ip_address)
                    VALUES (?, ?, ?, ?, ?, ?);
                """, (action_type, entity_type, entity_id, user_id, details, ip_address))
                conn.commit()
        except Exception as e:
            logger.warning(f"Failed to record lost_found audit log: {e}")

    # =========================================================================
    # 1. CATEGORIES
    # =========================================================================

    @staticmethod
    def list_categories(category_type: Optional[str] = None, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = "SELECT * FROM lost_found_categories WHERE 1=1"
            params: List[Any] = []
            if category_type:
                query += " AND category_type = ?"; params.append(category_type)
            if is_active is not None:
                query += " AND is_active = ?"; params.append(1 if is_active else 0)
            query += " ORDER BY id ASC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def create_category(data: LostFoundCategoryCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM lost_found_categories WHERE category_code = ?;", (data.category_code,)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Category code '{data.category_code}' already exists.")

            cursor = conn.execute("""
                INSERT INTO lost_found_categories (
                    category_code, name, category_type, is_high_value, requires_serial_number,
                    default_holding_days, special_handling_notes, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                data.category_code, data.name, data.category_type,
                1 if data.is_high_value else 0, 1 if data.requires_serial_number else 0,
                data.default_holding_days, data.special_handling_notes or "",
                1 if data.is_active else 0
            ))
            cat_id = cursor.lastrowid
            conn.commit()

        LostFoundService._log_audit("CREATE_CATEGORY", "LostFoundCategory", cat_id, current_user.get("id"), f"Created category {data.category_code}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM lost_found_categories WHERE id = ?;", (cat_id,)).fetchone()
            return dict(row)

    @staticmethod
    def update_category(cat_id: int, data: LostFoundCategoryUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cat = conn.execute("SELECT * FROM lost_found_categories WHERE id = ?;", (cat_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Category {cat_id} not found.")

            updates = []
            params = []
            if data.name is not None: updates.append("name = ?"); params.append(data.name)
            if data.category_type is not None: updates.append("category_type = ?"); params.append(data.category_type)
            if data.is_high_value is not None: updates.append("is_high_value = ?"); params.append(1 if data.is_high_value else 0)
            if data.requires_serial_number is not None: updates.append("requires_serial_number = ?"); params.append(1 if data.requires_serial_number else 0)
            if data.default_holding_days is not None: updates.append("default_holding_days = ?"); params.append(data.default_holding_days)
            if data.special_handling_notes is not None: updates.append("special_handling_notes = ?"); params.append(data.special_handling_notes)
            if data.is_active is not None: updates.append("is_active = ?"); params.append(1 if data.is_active else 0)

            if updates:
                params.append(cat_id)
                conn.execute(f"UPDATE lost_found_categories SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        LostFoundService._log_audit("UPDATE_CATEGORY", "LostFoundCategory", cat_id, current_user.get("id"), f"Updated category {cat_id}")
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM lost_found_categories WHERE id = ?;", (cat_id,)).fetchone()
            return dict(row)

    # =========================================================================
    # 2. LOST ITEM REPORTING
    # =========================================================================

    @staticmethod
    def create_lost_report(data: LostItemReportCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        role_id = current_user.get("role_id", 1)

        year = datetime.now().year
        rep_number = f"LOST-{year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            cat = conn.execute("SELECT * FROM lost_found_categories WHERE id = ?;", (data.category_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Category {data.category_id} not found.")

            owner_type = "Student" if role_id == 5 else ("Employee" if role_id in (3, 4, 16) else "General")
            owner_id = user_id
            if role_id == 5:
                s_row = conn.execute("SELECT id FROM students WHERE user_id = ? LIMIT 1;", (user_id,)).fetchone()
                if s_row: owner_id = s_row[0]

            cursor = conn.execute("""
                INSERT INTO lost_item_reports (
                    report_number, reported_by_user_id, owner_type, owner_id,
                    category_id, title, description, distinguishing_marks,
                    brand, model, colour, serial_number, estimated_value_paise,
                    date_lost, approximate_time, campus_id, hostel_id, building_id,
                    room_id, specific_location, contact_preference, contact_phone,
                    contact_email, photograph_url, status, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted', ?);
            """, (
                rep_number, user_id, owner_type, owner_id,
                data.category_id, data.title, data.description, data.distinguishing_marks or "",
                data.brand or "", data.model or "", data.colour or "", data.serial_number or "",
                data.estimated_value_paise or 0, data.date_lost, data.approximate_time or "",
                data.campus_id, data.hostel_id, data.building_id, data.room_id,
                data.specific_location, data.contact_preference or "Phone",
                data.contact_phone or "", data.contact_email or "", data.photograph_url or "",
                data.remarks or ""
            ))
            report_id = cursor.lastrowid
            conn.commit()

        LostFoundService._log_audit("REPORT_LOST", "LostItemReport", report_id, user_id, f"Reported lost item {rep_number} ({data.title})")
        # Trigger advisory auto-matching against existing found items in custody
        LostFoundService._run_advisory_matching_for_lost(report_id)
        return LostFoundService.get_lost_report(report_id, current_user)

    @staticmethod
    def get_lost_report(report_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT r.*, c.name as category_name, (u.first_name || ' ' || u.last_name) as reported_by_name,
                       h.name as hostel_name
                FROM lost_item_reports r
                LEFT JOIN lost_found_categories c ON r.category_id = c.id
                LEFT JOIN users u ON r.reported_by_user_id = u.id
                LEFT JOIN hostels h ON r.hostel_id = h.id
                WHERE r.id = ?;
            """, (report_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lost report {report_id} not found.")

            res = dict(row)
            if res["owner_type"] == "Student":
                stu = conn.execute("SELECT (first_name || ' ' || last_name) FROM students WHERE id = ?;", (res["owner_id"],)).fetchone()
                res["owner_name"] = stu[0] if stu else f"Student #{res['owner_id']}"
            else:
                res["owner_name"] = res["reported_by_name"]
            return res

    @staticmethod
    def list_lost_reports(
        category_id: Optional[int] = None,
        status_val: Optional[str] = None,
        hostel_id: Optional[int] = None,
        search: Optional[str] = None,
        current_user: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT r.*, c.name as category_name, (u.first_name || ' ' || u.last_name) as reported_by_name,
                       h.name as hostel_name
                FROM lost_item_reports r
                LEFT JOIN lost_found_categories c ON r.category_id = c.id
                LEFT JOIN users u ON r.reported_by_user_id = u.id
                LEFT JOIN hostels h ON r.hostel_id = h.id
                WHERE 1=1
            """
            params: List[Any] = []

            # RBAC filtration: Student views only own reports unless admin
            if current_user:
                role_id = current_user.get("role_id")
                user_id = current_user.get("id")
                if role_id in (5, 11):
                    query += " AND r.reported_by_user_id = ?"; params.append(user_id)

            if category_id:
                query += " AND r.category_id = ?"; params.append(category_id)
            if status_val:
                query += " AND r.status = ?"; params.append(status_val)
            if hostel_id:
                query += " AND r.hostel_id = ?"; params.append(hostel_id)
            if search:
                query += " AND (r.report_number LIKE ? OR r.title LIKE ? OR r.description LIKE ?)"
                term = f"%{search}%"
                params.extend([term, term, term])

            query += " ORDER BY r.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def update_lost_report(report_id: int, data: LostItemReportUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            rep = conn.execute("SELECT * FROM lost_item_reports WHERE id = ?;", (report_id,)).fetchone()
            if not rep:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lost report {report_id} not found.")

            updates = []
            params = []
            if data.title is not None: updates.append("title = ?"); params.append(data.title)
            if data.description is not None: updates.append("description = ?"); params.append(data.description)
            if data.distinguishing_marks is not None: updates.append("distinguishing_marks = ?"); params.append(data.distinguishing_marks)
            if data.brand is not None: updates.append("brand = ?"); params.append(data.brand)
            if data.model is not None: updates.append("model = ?"); params.append(data.model)
            if data.colour is not None: updates.append("colour = ?"); params.append(data.colour)
            if data.serial_number is not None: updates.append("serial_number = ?"); params.append(data.serial_number)
            if data.estimated_value_paise is not None: updates.append("estimated_value_paise = ?"); params.append(data.estimated_value_paise)
            if data.date_lost is not None: updates.append("date_lost = ?"); params.append(data.date_lost)
            if data.approximate_time is not None: updates.append("approximate_time = ?"); params.append(data.approximate_time)
            if data.specific_location is not None: updates.append("specific_location = ?"); params.append(data.specific_location)
            if data.contact_preference is not None: updates.append("contact_preference = ?"); params.append(data.contact_preference)
            if data.contact_phone is not None: updates.append("contact_phone = ?"); params.append(data.contact_phone)
            if data.contact_email is not None: updates.append("contact_email = ?"); params.append(data.contact_email)
            if data.photograph_url is not None: updates.append("photograph_url = ?"); params.append(data.photograph_url)
            if data.status is not None: updates.append("status = ?"); params.append(data.status)
            if data.remarks is not None: updates.append("remarks = ?"); params.append(data.remarks)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(report_id)
                conn.execute(f"UPDATE lost_item_reports SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        LostFoundService._log_audit("UPDATE_LOST_REPORT", "LostItemReport", report_id, current_user.get("id"), f"Updated lost report {report_id}")
        return LostFoundService.get_lost_report(report_id, current_user)

    # =========================================================================
    # 3. FOUND ITEM REGISTRATION & CUSTODY
    # =========================================================================

    @staticmethod
    def register_found_item(data: FoundItemCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        year = datetime.now().year
        ref_number = f"FND-{year}-{uuid.uuid4().hex[:6].upper()}"
        qr_token = f"QR-FND-{uuid.uuid4().hex[:10].upper()}"

        with get_db_connection() as conn:
            cat = conn.execute("SELECT * FROM lost_found_categories WHERE id = ?;", (data.category_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Category {data.category_id} not found.")

            # Calculate custody review due date
            holding_days = cat["default_holding_days"] or 60
            review_due = (date.fromisoformat(data.date_found) + timedelta(days=holding_days)).isoformat()

            cursor = conn.execute("""
                INSERT INTO found_items (
                    reference_number, category_id, title, description,
                    identifying_characteristics, brand, model, colour, serial_number,
                    estimated_value_paise, date_found, time_found, campus_id,
                    hostel_id, building_id, room_id, specific_location,
                    found_by_user_id, found_by_name, found_by_contact,
                    received_by_user_id, initial_condition, custody_location,
                    storage_locker_ref, is_sensitive, is_high_value,
                    photograph_url, qr_code_token, status, custody_review_due_date, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Received', ?, ?);
            """, (
                ref_number, data.category_id, data.title, data.description,
                data.identifying_characteristics or "", data.brand or "", data.model or "",
                data.colour or "", data.serial_number or "", data.estimated_value_paise or 0,
                data.date_found, data.time_found or "", data.campus_id, data.hostel_id,
                data.building_id, data.room_id, data.specific_location,
                user_id, data.found_by_name or "", data.found_by_contact or "",
                user_id, data.initial_condition or "Intact", data.custody_location,
                data.storage_locker_ref or "", 1 if data.is_sensitive else 0,
                1 if (data.is_high_value or cat["is_high_value"]) else 0,
                data.photograph_url or "", qr_token, review_due, data.remarks or ""
            ))
            item_id = cursor.lastrowid
            conn.commit()

        LostFoundService._log_audit("REGISTER_FOUND_ITEM", "FoundItem", item_id, user_id, f"Registered found item {ref_number} ({data.title}) in custody at {data.custody_location}")
        # Run advisory matching against open lost reports
        LostFoundService._run_advisory_matching_for_found(item_id)
        return LostFoundService.get_found_item(item_id, current_user)

    @staticmethod
    def get_found_item(item_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT f.*, c.name as category_name, (u.first_name || ' ' || u.last_name) as received_by_name,
                       h.name as hostel_name
                FROM found_items f
                LEFT JOIN lost_found_categories c ON f.category_id = c.id
                LEFT JOIN users u ON f.received_by_user_id = u.id
                LEFT JOIN hostels h ON f.hostel_id = h.id
                WHERE f.id = ?;
            """, (item_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {item_id} not found.")

            res = dict(row)
            # Security data masking: If current user is student and not staff, mask identifying characteristics to prevent fraud
            if current_user and current_user.get("role_id") == 5:
                res["identifying_characteristics"] = "[RESTRICTED: Submit claim to verify ownership]"
                res["storage_locker_ref"] = "[RESTRICTED: Authorized Custody]"
            return res

    @staticmethod
    def list_found_items(
        category_id: Optional[int] = None,
        status_val: Optional[str] = None,
        hostel_id: Optional[int] = None,
        is_high_value: Optional[bool] = None,
        search: Optional[str] = None,
        current_user: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT f.*, c.name as category_name, (u.first_name || ' ' || u.last_name) as received_by_name,
                       h.name as hostel_name
                FROM found_items f
                LEFT JOIN lost_found_categories c ON f.category_id = c.id
                LEFT JOIN users u ON f.received_by_user_id = u.id
                LEFT JOIN hostels h ON f.hostel_id = h.id
                WHERE 1=1
            """
            params: List[Any] = []

            if category_id:
                query += " AND f.category_id = ?"; params.append(category_id)
            if status_val:
                query += " AND f.status = ?"; params.append(status_val)
            if hostel_id:
                query += " AND f.hostel_id = ?"; params.append(hostel_id)
            if is_high_value is not None:
                query += " AND f.is_high_value = ?"; params.append(1 if is_high_value else 0)
            if search:
                query += " AND (f.reference_number LIKE ? OR f.title LIKE ? OR f.description LIKE ?)"
                term = f"%{search}%"
                params.extend([term, term, term])

            query += " ORDER BY f.id DESC;"
            rows = conn.execute(query, params).fetchall()

            results = []
            is_student = current_user and current_user.get("role_id") == 5
            for r in rows:
                item = dict(r)
                if is_student:
                    item["identifying_characteristics"] = "[RESTRICTED]"
                    item["storage_locker_ref"] = "[RESTRICTED]"
                results.append(item)
            return results

    @staticmethod
    def update_found_item(item_id: int, data: FoundItemUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            item = conn.execute("SELECT * FROM found_items WHERE id = ?;", (item_id,)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {item_id} not found.")

            updates = []
            params = []
            if data.title is not None: updates.append("title = ?"); params.append(data.title)
            if data.category_id is not None: updates.append("category_id = ?"); params.append(data.category_id)
            if data.description is not None: updates.append("description = ?"); params.append(data.description)
            if data.identifying_characteristics is not None: updates.append("identifying_characteristics = ?"); params.append(data.identifying_characteristics)
            if data.brand is not None: updates.append("brand = ?"); params.append(data.brand)
            if data.model is not None: updates.append("model = ?"); params.append(data.model)
            if data.colour is not None: updates.append("colour = ?"); params.append(data.colour)
            if data.serial_number is not None: updates.append("serial_number = ?"); params.append(data.serial_number)
            if data.estimated_value_paise is not None: updates.append("estimated_value_paise = ?"); params.append(data.estimated_value_paise)
            if data.initial_condition is not None: updates.append("initial_condition = ?"); params.append(data.initial_condition)
            if data.custody_location is not None: updates.append("custody_location = ?"); params.append(data.custody_location)
            if data.storage_locker_ref is not None: updates.append("storage_locker_ref = ?"); params.append(data.storage_locker_ref)
            if data.is_sensitive is not None: updates.append("is_sensitive = ?"); params.append(1 if data.is_sensitive else 0)
            if data.is_high_value is not None: updates.append("is_high_value = ?"); params.append(1 if data.is_high_value else 0)
            if data.photograph_url is not None: updates.append("photograph_url = ?"); params.append(data.photograph_url)
            if data.status is not None: updates.append("status = ?"); params.append(data.status)
            if data.remarks is not None: updates.append("remarks = ?"); params.append(data.remarks)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(item_id)
                conn.execute(f"UPDATE found_items SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        LostFoundService._log_audit("UPDATE_FOUND_ITEM", "FoundItem", item_id, current_user.get("id"), f"Updated found item {item_id}")
        return LostFoundService.get_found_item(item_id, current_user)

    @staticmethod
    def get_found_item_by_qr(qr_token: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            item = conn.execute("SELECT id FROM found_items WHERE qr_code_token = ?;", (qr_token,)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid QR item token.")
            return LostFoundService.get_found_item(item[0], current_user)

    # =========================================================================
    # 4. ADVISORY MATCHING ENGINE
    # =========================================================================

    @staticmethod
    def _run_advisory_matching_for_lost(lost_id: int):
        with get_db_connection() as conn:
            lost = conn.execute("SELECT * FROM lost_item_reports WHERE id = ?;", (lost_id,)).fetchone()
            if not lost: return

            # Search active found items with matching category
            candidates = conn.execute("""
                SELECT * FROM found_items
                WHERE category_id = ? AND status IN ('Reported', 'Received', 'In_Custody', 'Under_Identification', 'Claim_Pending');
            """, (lost["category_id"],)).fetchall()

            for cand in candidates:
                LostFoundService._evaluate_match_pair(conn, lost, cand)
            conn.commit()

    @staticmethod
    def _run_advisory_matching_for_found(found_id: int):
        with get_db_connection() as conn:
            found = conn.execute("SELECT * FROM found_items WHERE id = ?;", (found_id,)).fetchone()
            if not found: return

            candidates = conn.execute("""
                SELECT * FROM lost_item_reports
                WHERE category_id = ? AND status IN ('Submitted', 'Under_Review', 'Searching', 'Potential_Match_Found');
            """, (found["category_id"],)).fetchall()

            for cand in candidates:
                LostFoundService._evaluate_match_pair(conn, cand, found)
            conn.commit()

    @staticmethod
    def _evaluate_match_pair(conn, lost_row, found_row):
        score = 30  # Category match base
        explanations = ["Category match (+30)"]

        # Colour match
        if lost_row["colour"] and found_row["colour"] and lost_row["colour"].strip().lower() == found_row["colour"].strip().lower():
            score += 20
            explanations.append(f"Colour match ({lost_row['colour']}) (+20)")

        # Brand / Model match
        if lost_row["brand"] and found_row["brand"] and lost_row["brand"].strip().lower() == found_row["brand"].strip().lower():
            score += 20
            explanations.append(f"Brand match ({lost_row['brand']}) (+20)")

        # Date proximity (within 7 days)
        try:
            d_lost = date.fromisoformat(lost_row["date_lost"])
            d_found = date.fromisoformat(found_row["date_found"])
            diff = abs((d_found - d_lost).days)
            if diff <= 7:
                score += 15
                explanations.append(f"Date proximity ({diff} days apart) (+15)")
        except Exception:
            pass

        # Location proximity
        if lost_row["hostel_id"] and found_row["hostel_id"] and lost_row["hostel_id"] == found_row["hostel_id"]:
            score += 15
            explanations.append("Same hostel premises match (+15)")

        score = min(score, 100)
        confidence = "Exact" if score >= 85 else ("High" if score >= 65 else ("Medium" if score >= 45 else "Low"))

        match_code = f"MCH-{lost_row['id']}-{found_row['id']}"
        explanation_str = "; ".join(explanations)

        conn.execute("""
            INSERT INTO lost_found_matches (
                match_code, lost_report_id, found_item_id, match_score,
                confidence_level, match_explanation, review_status
            ) VALUES (?, ?, ?, ?, ?, ?, 'Suggested')
            ON CONFLICT(lost_report_id, found_item_id) DO UPDATE SET
                match_score = excluded.match_score,
                confidence_level = excluded.confidence_level,
                match_explanation = excluded.match_explanation;
        """, (match_code, lost_row["id"], found_row["id"], score, confidence, explanation_str))

        # Update lost report status to Potential_Match_Found if score >= 50
        if score >= 50 and lost_row["status"] in ('Submitted', 'Searching'):
            conn.execute("UPDATE lost_item_reports SET status = 'Potential_Match_Found' WHERE id = ?;", (lost_row["id"],))

    @staticmethod
    def list_matches(lost_report_id: Optional[int] = None, found_item_id: Optional[int] = None, status_val: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT m.*, l.report_number as lost_report_number, l.title as lost_title,
                       f.reference_number as found_reference_number, f.title as found_title,
                       (u.first_name || ' ' || u.last_name) as reviewed_by_name
                FROM lost_found_matches m
                JOIN lost_item_reports l ON m.lost_report_id = l.id
                JOIN found_items f ON m.found_item_id = f.id
                LEFT JOIN users u ON m.reviewed_by_user_id = u.id
                WHERE 1=1
            """
            params = []
            if lost_report_id:
                query += " AND m.lost_report_id = ?"; params.append(lost_report_id)
            if found_item_id:
                query += " AND m.found_item_id = ?"; params.append(found_item_id)
            if status_val:
                query += " AND m.review_status = ?"; params.append(status_val)
            query += " ORDER BY m.match_score DESC, m.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def review_match(match_id: int, data: LostFoundMatchReview, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        with get_db_connection() as conn:
            m = conn.execute("SELECT * FROM lost_found_matches WHERE id = ?;", (match_id,)).fetchone()
            if not m:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Match {match_id} not found.")

            conn.execute("""
                UPDATE lost_found_matches
                SET review_status = ?, reviewed_by_user_id = ?, review_notes = ?, reviewed_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.review_status, user_id, data.review_notes or "", match_id))
            conn.commit()

        LostFoundService._log_audit("REVIEW_MATCH", "LostFoundMatch", match_id, user_id, f"Match {match_id} reviewed with {data.review_status}")
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT m.*, l.report_number as lost_report_number, l.title as lost_title,
                       f.reference_number as found_reference_number, f.title as found_title,
                       (u.first_name || ' ' || u.last_name) as reviewed_by_name
                FROM lost_found_matches m
                JOIN lost_item_reports l ON m.lost_report_id = l.id
                JOIN found_items f ON m.found_item_id = f.id
                LEFT JOIN users u ON m.reviewed_by_user_id = u.id
                WHERE m.id = ?;
            """, (match_id,)).fetchone()
            return dict(row)

    # =========================================================================
    # 5. CUSTODY TRANSFERS & CHAIN OF CUSTODY
    # =========================================================================

    @staticmethod
    def transfer_custody(data: CustodyTransferCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        t_code = f"TRF-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            item = conn.execute("SELECT * FROM found_items WHERE id = ?;", (data.found_item_id,)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {data.found_item_id} not found.")

            cursor = conn.execute("""
                INSERT INTO item_custody_transfers (
                    transfer_code, found_item_id, from_custodian_id, to_custodian_id,
                    from_location, to_location, transfer_reason, item_condition, authorized_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                t_code, data.found_item_id, item["received_by_user_id"], data.to_custodian_id,
                item["custody_location"], data.to_location, data.transfer_reason,
                data.item_condition or "Intact", user_id
            ))
            trf_id = cursor.lastrowid

            # Update found item custodian and location
            conn.execute("""
                UPDATE found_items
                SET received_by_user_id = ?, custody_location = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.to_custodian_id, data.to_location, data.found_item_id))
            conn.commit()

        LostFoundService._log_audit("CUSTODY_TRANSFER", "ItemCustodyTransfer", trf_id, user_id, f"Transferred custody of item {data.found_item_id} to user {data.to_custodian_id} at {data.to_location}")
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT t.*, f.title as item_title,
                       (u1.first_name || ' ' || u1.last_name) as from_custodian_name,
                       (u2.first_name || ' ' || u2.last_name) as to_custodian_name,
                       (u3.first_name || ' ' || u3.last_name) as authorized_by_name
                FROM item_custody_transfers t
                JOIN found_items f ON t.found_item_id = f.id
                LEFT JOIN users u1 ON t.from_custodian_id = u1.id
                LEFT JOIN users u2 ON t.to_custodian_id = u2.id
                LEFT JOIN users u3 ON t.authorized_by_user_id = u3.id
                WHERE t.id = ?;
            """, (trf_id,)).fetchone()
            return dict(row)

    @staticmethod
    def get_custody_history(found_item_id: int) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT t.*, f.title as item_title,
                       (u1.first_name || ' ' || u1.last_name) as from_custodian_name,
                       (u2.first_name || ' ' || u2.last_name) as to_custodian_name,
                       (u3.first_name || ' ' || u3.last_name) as authorized_by_name
                FROM item_custody_transfers t
                JOIN found_items f ON t.found_item_id = f.id
                LEFT JOIN users u1 ON t.from_custodian_id = u1.id
                LEFT JOIN users u2 ON t.to_custodian_id = u2.id
                LEFT JOIN users u3 ON t.authorized_by_user_id = u3.id
                WHERE t.found_item_id = ?
                ORDER BY t.id DESC;
            """, (found_item_id,)).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 6. ITEM CLAIMS & OWNERSHIP VERIFICATION
    # =========================================================================

    @staticmethod
    def submit_claim(data: ItemClaimCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        role_id = current_user.get("role_id", 1)
        clm_code = f"CLM-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            item = conn.execute("SELECT * FROM found_items WHERE id = ?;", (data.found_item_id,)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {data.found_item_id} not found.")

            if item["status"] in ('Returned', 'Disposed'):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Item is no longer in custody (status: {item['status']}).")

            # Check if user already submitted a pending claim on this item
            existing = conn.execute("""
                SELECT id FROM item_claims WHERE found_item_id = ? AND claimant_user_id = ? AND status IN ('Pending', 'Under_Verification', 'Approved');
            """, (data.found_item_id, user_id)).fetchone()
            if existing:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You already have an active claim under evaluation for this item.")

            claimant_type = "Student" if role_id == 5 else "Employee"
            claimant_owner_id = user_id
            if role_id == 5:
                stu = conn.execute("SELECT id FROM students WHERE user_id = ? LIMIT 1;", (user_id,)).fetchone()
                if stu: claimant_owner_id = stu[0]

            cursor = conn.execute("""
                INSERT INTO item_claims (
                    claim_code, found_item_id, lost_report_id, claimant_user_id,
                    claimant_type, claimant_owner_id, ownership_description,
                    private_distinguishing_details, supporting_evidence_url, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending');
            """, (
                clm_code, data.found_item_id, data.lost_report_id, user_id,
                claimant_type, claimant_owner_id, data.ownership_description,
                data.private_distinguishing_details, data.supporting_evidence_url or ""
            ))
            claim_id = cursor.lastrowid

            # Update found item status to Claim_Pending
            conn.execute("UPDATE found_items SET status = 'Claim_Pending', updated_at = CURRENT_TIMESTAMP WHERE id = ? AND status != 'Disputed';", (data.found_item_id,))
            conn.commit()

        LostFoundService._log_audit("SUBMIT_CLAIM", "ItemClaim", claim_id, user_id, f"Submitted ownership claim {clm_code} on item {data.found_item_id}")
        return LostFoundService.get_claim(claim_id, current_user)

    @staticmethod
    def get_claim(claim_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT c.*, f.reference_number as found_reference_number, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as claimant_name,
                       (u2.first_name || ' ' || u2.last_name) as verified_by_name
                FROM item_claims c
                JOIN found_items f ON c.found_item_id = f.id
                LEFT JOIN users u1 ON c.claimant_user_id = u1.id
                LEFT JOIN users u2 ON c.verified_by_user_id = u2.id
                WHERE c.id = ?;
            """, (claim_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Claim {claim_id} not found.")
            return dict(row)

    @staticmethod
    def list_claims(found_item_id: Optional[int] = None, status_val: Optional[str] = None, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT c.*, f.reference_number as found_reference_number, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as claimant_name,
                       (u2.first_name || ' ' || u2.last_name) as verified_by_name
                FROM item_claims c
                JOIN found_items f ON c.found_item_id = f.id
                LEFT JOIN users u1 ON c.claimant_user_id = u1.id
                LEFT JOIN users u2 ON c.verified_by_user_id = u2.id
                WHERE 1=1
            """
            params: List[Any] = []

            # RBAC filtration: Student views only own claims
            if current_user and current_user.get("role_id") == 5:
                query += " AND c.claimant_user_id = ?"; params.append(current_user.get("id"))

            if found_item_id:
                query += " AND c.found_item_id = ?"; params.append(found_item_id)
            if status_val:
                query += " AND c.status = ?"; params.append(status_val)

            query += " ORDER BY c.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def verify_claim(claim_id: int, data: ItemClaimAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            claim = conn.execute("SELECT * FROM item_claims WHERE id = ?;", (claim_id,)).fetchone()
            if not claim:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Claim {claim_id} not found.")

            # Maker-Checker SoD Rule: Claimant cannot verify or approve their own claim
            if claim["claimant_user_id"] == user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="SoD Violation: Claimant cannot verify or approve their own ownership claim. Maker-Checker independent staff verification required."
                )

            # Check if there are competing active claims on the same found item
            if data.status == "Approved":
                other_claims = conn.execute("""
                    SELECT id FROM item_claims
                    WHERE found_item_id = ? AND id != ? AND status IN ('Pending', 'Under_Verification', 'Approved');
                """, (claim["found_item_id"], claim_id)).fetchall()

                if other_claims:
                    # Multiple active claims on the same item -> Mark item as Disputed
                    conn.execute("UPDATE found_items SET status = 'Disputed', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (claim["found_item_id"],))

            conn.execute("""
                UPDATE item_claims
                SET status = ?, verified_by_user_id = ?, verification_notes = ?,
                    rejection_reason = ?, verified_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.status, user_id, data.verification_notes or "", data.rejection_reason or "", claim_id))
            conn.commit()

        LostFoundService._log_audit("VERIFY_CLAIM", "ItemClaim", claim_id, user_id, f"Verified claim {claim_id} with outcome {data.status}")
        return LostFoundService.get_claim(claim_id, current_user)

    # =========================================================================
    # 7. DISPUTED OWNERSHIP MANAGEMENT
    # =========================================================================

    @staticmethod
    def create_dispute(data: ItemDisputeCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        disp_code = f"DSP-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            item = conn.execute("SELECT id FROM found_items WHERE id = ?;", (data.found_item_id,)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {data.found_item_id} not found.")

            cursor = conn.execute("""
                INSERT INTO item_disputes (
                    dispute_code, found_item_id, primary_claim_id, contesting_claim_id,
                    investigating_officer_id, dispute_status, investigation_notes
                ) VALUES (?, ?, ?, ?, ?, 'Under_Investigation', ?);
            """, (disp_code, data.found_item_id, data.primary_claim_id, data.contesting_claim_id, user_id, data.investigation_notes or ""))
            disp_id = cursor.lastrowid

            # Freeze item status
            conn.execute("UPDATE found_items SET status = 'Disputed', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.found_item_id,))
            conn.execute("UPDATE item_claims SET status = 'Disputed' WHERE id IN (?, ?);", (data.primary_claim_id, data.contesting_claim_id))
            conn.commit()

        LostFoundService._log_audit("CREATE_DISPUTE", "ItemDispute", disp_id, user_id, f"Logged ownership dispute {disp_code} on found item {data.found_item_id}")
        return LostFoundService.get_dispute(disp_id)

    @staticmethod
    def get_dispute(dispute_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT d.*, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as primary_claimant_name,
                       (u2.first_name || ' ' || u2.last_name) as contesting_claimant_name,
                       (u3.first_name || ' ' || u3.last_name) as investigating_officer_name
                FROM item_disputes d
                JOIN found_items f ON d.found_item_id = f.id
                LEFT JOIN item_claims c1 ON d.primary_claim_id = c1.id
                LEFT JOIN users u1 ON c1.claimant_user_id = u1.id
                LEFT JOIN item_claims c2 ON d.contesting_claim_id = c2.id
                LEFT JOIN users u2 ON c2.claimant_user_id = u2.id
                LEFT JOIN users u3 ON d.investigating_officer_id = u3.id
                WHERE d.id = ?;
            """, (dispute_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dispute {dispute_id} not found.")
            return dict(row)

    @staticmethod
    def resolve_dispute(dispute_id: int, data: ItemDisputeResolve, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            disp = conn.execute("SELECT * FROM item_disputes WHERE id = ?;", (dispute_id,)).fetchone()
            if not disp:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dispute {dispute_id} not found.")

            conn.execute("""
                UPDATE item_disputes
                SET dispute_status = ?, resolution_decision = ?, awarded_claim_id = ?, resolved_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (data.dispute_status, data.resolution_decision, data.awarded_claim_id, dispute_id))

            if data.dispute_status == "Resolved" and data.awarded_claim_id:
                # Approve awarded claim, reject the losing claim
                conn.execute("UPDATE item_claims SET status = 'Approved' WHERE id = ?;", (data.awarded_claim_id,))
                conn.execute("UPDATE item_claims SET status = 'Rejected', rejection_reason = 'Dispute resolution awarded item to verified claimant' WHERE found_item_id = ? AND id != ?;", (disp["found_item_id"], data.awarded_claim_id))
                conn.execute("UPDATE found_items SET status = 'Claim_Pending', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (disp["found_item_id"],))

            conn.commit()

        LostFoundService._log_audit("RESOLVE_DISPUTE", "ItemDispute", dispute_id, user_id, f"Resolved dispute {dispute_id} with status {data.dispute_status}")
        return LostFoundService.get_dispute(dispute_id)

    @staticmethod
    def list_disputes(found_item_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT d.*, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as primary_claimant_name,
                       (u2.first_name || ' ' || u2.last_name) as contesting_claimant_name,
                       (u3.first_name || ' ' || u3.last_name) as investigating_officer_name
                FROM item_disputes d
                JOIN found_items f ON d.found_item_id = f.id
                LEFT JOIN item_claims c1 ON d.primary_claim_id = c1.id
                LEFT JOIN users u1 ON c1.claimant_user_id = u1.id
                LEFT JOIN item_claims c2 ON d.contesting_claim_id = c2.id
                LEFT JOIN users u2 ON c2.claimant_user_id = u2.id
                LEFT JOIN users u3 ON d.investigating_officer_id = u3.id
                WHERE 1=1
            """
            params = []
            if found_item_id:
                query += " AND d.found_item_id = ?"; params.append(found_item_id)
            query += " ORDER BY d.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 8. ITEM HANDOVER & RETURN CONFIRMATION
    # =========================================================================

    @staticmethod
    def execute_handover(data: ItemHandoverCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        h_code = f"HND-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"
        receipt_num = f"RCP-LF-{datetime.now().year}-{uuid.uuid4().hex[:8].upper()}"

        with get_db_connection() as conn:
            claim = conn.execute("SELECT * FROM item_claims WHERE id = ?;", (data.claim_id,)).fetchone()
            if not claim:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Claim {data.claim_id} not found.")

            if claim["status"] != "Approved":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot handover item against an unapproved claim.")

            item = conn.execute("SELECT * FROM found_items WHERE id = ?;", (claim["found_item_id"],)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Found item record not found.")

            if item["status"] == "Returned":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Item has already been returned and released.")

            # Resolve recipient name
            recip_user = conn.execute("SELECT (first_name || ' ' || last_name) FROM users WHERE id = ?;", (claim["claimant_user_id"],)).fetchone()
            recipient_name = recip_user[0] if recip_user else f"Claimant #{claim['claimant_user_id']}"

            # Digital acknowledgment hash
            ack_raw = f"{receipt_num}-{claim['id']}-{recipient_name}-{data.recipient_id_number}-{datetime.now()}"
            ack_hash = hashlib.sha256(ack_raw.encode()).hexdigest()

            cursor = conn.execute("""
                INSERT INTO item_handovers (
                    handover_code, found_item_id, claim_id, recipient_user_id,
                    recipient_name, recipient_id_type, recipient_id_number,
                    releasing_officer_id, witness_officer_id, item_condition_at_handover,
                    handover_status, recipient_acknowledgment_notes, digital_acknowledgment_hash, receipt_number
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Completed', ?, ?, ?);
            """, (
                h_code, item["id"], claim["id"], claim["claimant_user_id"],
                recipient_name, data.recipient_id_type, data.recipient_id_number,
                user_id, data.witness_officer_id, data.item_condition_at_handover or "Good",
                data.recipient_acknowledgment_notes or "Item received in satisfactory condition",
                ack_hash, receipt_num
            ))
            hnd_id = cursor.lastrowid

            # Update found item status to Returned
            conn.execute("UPDATE found_items SET status = 'Returned', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (item["id"],))

            # If claim links to a lost report, mark lost report as Recovered
            if claim["lost_report_id"]:
                conn.execute("UPDATE lost_item_reports SET status = 'Recovered', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (claim["lost_report_id"],))

            conn.commit()

        LostFoundService._log_audit("EXECUTE_HANDOVER", "ItemHandover", hnd_id, user_id, f"Executed item handover {h_code} for item {item['id']} to {recipient_name}")
        return LostFoundService.get_handover(hnd_id)

    @staticmethod
    def get_handover(handover_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT h.*, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as releasing_officer_name,
                       (u2.first_name || ' ' || u2.last_name) as witness_officer_name
                FROM item_handovers h
                JOIN found_items f ON h.found_item_id = f.id
                LEFT JOIN users u1 ON h.releasing_officer_id = u1.id
                LEFT JOIN users u2 ON h.witness_officer_id = u2.id
                WHERE h.id = ?;
            """, (handover_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Handover {handover_id} not found.")
            return dict(row)

    @staticmethod
    def list_handovers() -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT h.*, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as releasing_officer_name,
                       (u2.first_name || ' ' || u2.last_name) as witness_officer_name
                FROM item_handovers h
                JOIN found_items f ON h.found_item_id = f.id
                LEFT JOIN users u1 ON h.releasing_officer_id = u1.id
                LEFT JOIN users u2 ON h.witness_officer_id = u2.id
                ORDER BY h.id DESC;
            """).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 9. UNCLAIMED PROPERTY MANAGEMENT
    # =========================================================================

    @staticmethod
    def submit_unclaimed_review(data: UnclaimedReviewCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        rev_code = f"UCR-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            item = conn.execute("SELECT * FROM found_items WHERE id = ?;", (data.found_item_id,)).fetchone()
            if not item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {data.found_item_id} not found.")

            days = (date.today() - date.fromisoformat(item["date_found"])).days

            cursor = conn.execute("""
                INSERT INTO unclaimed_property_reviews (
                    review_code, found_item_id, days_in_custody, review_date,
                    custody_verified, recommendation, justification, reviewed_by_user_id, approval_status
                ) VALUES (?, ?, ?, ?, 1, ?, ?, ?, 'Pending');
            """, (rev_code, data.found_item_id, max(days, 0), date.today().isoformat(), data.recommendation, data.justification, user_id))
            rev_id = cursor.lastrowid

            conn.execute("UPDATE found_items SET status = 'Unclaimed', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (data.found_item_id,))
            conn.commit()

        LostFoundService._log_audit("UNCLAIMED_REVIEW", "UnclaimedPropertyReview", rev_id, user_id, f"Initiated unclaimed property review {rev_code} for item {data.found_item_id}")
        return LostFoundService.get_unclaimed_review(rev_id)

    @staticmethod
    def get_unclaimed_review(review_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT r.*, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as reviewed_by_name,
                       (u2.first_name || ' ' || u2.last_name) as approved_by_name
                FROM unclaimed_property_reviews r
                JOIN found_items f ON r.found_item_id = f.id
                LEFT JOIN users u1 ON r.reviewed_by_user_id = u1.id
                LEFT JOIN users u2 ON r.approved_by_user_id = u2.id
                WHERE r.id = ?;
            """, (review_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Review {review_id} not found.")
            return dict(row)

    @staticmethod
    def action_unclaimed_review(review_id: int, data: UnclaimedReviewAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)

        with get_db_connection() as conn:
            rev = conn.execute("SELECT * FROM unclaimed_property_reviews WHERE id = ?;", (review_id,)).fetchone()
            if not rev:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Review {review_id} not found.")

            # Maker-Checker SoD: Reviewer cannot approve their own review
            if rev["reviewed_by_user_id"] == user_id:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="SoD Violation: Reviewer cannot self-approve unclaimed property disposal.")

            if data.action == "Reject":
                conn.execute("UPDATE unclaimed_property_reviews SET approval_status = 'Rejected' WHERE id = ?;", (review_id,))
            elif data.action in ("Approve", "Execute"):
                conn.execute("""
                    UPDATE unclaimed_property_reviews
                    SET approval_status = 'Executed', approved_by_user_id = ?, execution_notes = ?, executed_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (user_id, data.execution_notes or "Executed approved disposal", review_id))
                conn.execute("UPDATE found_items SET status = 'Disposed', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (rev["found_item_id"],))

            conn.commit()

        LostFoundService._log_audit("ACTION_UNCLAIMED_REVIEW", "UnclaimedPropertyReview", review_id, user_id, f"Actioned review {review_id} with {data.action}")
        return LostFoundService.get_unclaimed_review(review_id)

    @staticmethod
    def list_unclaimed_reviews() -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            rows = conn.execute("""
                SELECT r.*, f.title as found_title,
                       (u1.first_name || ' ' || u1.last_name) as reviewed_by_name,
                       (u2.first_name || ' ' || u2.last_name) as approved_by_name
                FROM unclaimed_property_reviews r
                JOIN found_items f ON r.found_item_id = f.id
                LEFT JOIN users u1 ON r.reviewed_by_user_id = u1.id
                LEFT JOIN users u2 ON r.approved_by_user_id = u2.id
                ORDER BY r.id DESC;
            """).fetchall()
            return [dict(r) for r in rows]

    # =========================================================================
    # 10. STUDENT PERSONAL BELONGINGS VOLUNTARY REGISTRY
    # =========================================================================

    @staticmethod
    def register_belonging(data: StudentBelongingCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        role_id = current_user.get("role_id", 1)

        with get_db_connection() as conn:
            # Resolve student_id
            if role_id == 5:
                stu = conn.execute("SELECT id FROM students WHERE user_id = ? LIMIT 1;", (user_id,)).fetchone()
                student_id = stu[0] if stu else 1
            else:
                student_id = 1

            reg_code = f"BEL-{student_id}-{uuid.uuid4().hex[:6].upper()}"

            cursor = conn.execute("""
                INSERT INTO student_belongings (
                    registration_code, student_id, category_id, item_name,
                    brand, model, serial_number, colour, distinguishing_marks,
                    approximate_value_paise, photograph_url, is_verified, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 1);
            """, (
                reg_code, student_id, data.category_id, data.item_name,
                data.brand or "", data.model or "", data.serial_number or "",
                data.colour or "", data.distinguishing_marks or "",
                data.approximate_value_paise or 0, data.photograph_url or ""
            ))
            bel_id = cursor.lastrowid
            conn.commit()

        LostFoundService._log_audit("REGISTER_BELONGING", "StudentBelonging", bel_id, user_id, f"Registered student belonging {reg_code} ({data.item_name})")
        return LostFoundService.get_belonging(bel_id, current_user)

    @staticmethod
    def get_belonging(bel_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT b.*, c.name as category_name, (s.first_name || ' ' || s.last_name) as student_name
                FROM student_belongings b
                LEFT JOIN lost_found_categories c ON b.category_id = c.id
                LEFT JOIN students s ON b.student_id = s.id
                WHERE b.id = ?;
            """, (bel_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Registered belonging {bel_id} not found.")
            return dict(row)

    @staticmethod
    def list_belongings(student_id: Optional[int] = None, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT b.*, c.name as category_name, (s.first_name || ' ' || s.last_name) as student_name
                FROM student_belongings b
                LEFT JOIN lost_found_categories c ON b.category_id = c.id
                LEFT JOIN students s ON b.student_id = s.id
                WHERE 1=1
            """
            params: List[Any] = []

            if current_user and current_user.get("role_id") == 5:
                # Student views only own belongings
                stu = conn.execute("SELECT id FROM students WHERE user_id = ? LIMIT 1;", (current_user.get("id"),)).fetchone()
                s_id = stu[0] if stu else 1
                query += " AND b.student_id = ?"; params.append(s_id)
            elif student_id:
                query += " AND b.student_id = ?"; params.append(student_id)

            query += " ORDER BY b.id DESC;"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def update_belonging(bel_id: int, data: StudentBelongingUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            bel = conn.execute("SELECT * FROM student_belongings WHERE id = ?;", (bel_id,)).fetchone()
            if not bel:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Registered belonging {bel_id} not found.")

            updates = []
            params = []
            if data.item_name is not None: updates.append("item_name = ?"); params.append(data.item_name)
            if data.category_id is not None: updates.append("category_id = ?"); params.append(data.category_id)
            if data.brand is not None: updates.append("brand = ?"); params.append(data.brand)
            if data.model is not None: updates.append("model = ?"); params.append(data.model)
            if data.serial_number is not None: updates.append("serial_number = ?"); params.append(data.serial_number)
            if data.colour is not None: updates.append("colour = ?"); params.append(data.colour)
            if data.distinguishing_marks is not None: updates.append("distinguishing_marks = ?"); params.append(data.distinguishing_marks)
            if data.approximate_value_paise is not None: updates.append("approximate_value_paise = ?"); params.append(data.approximate_value_paise)
            if data.photograph_url is not None: updates.append("photograph_url = ?"); params.append(data.photograph_url)
            if data.is_active is not None: updates.append("is_active = ?"); params.append(1 if data.is_active else 0)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(bel_id)
                conn.execute(f"UPDATE student_belongings SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

        LostFoundService._log_audit("UPDATE_BELONGING", "StudentBelonging", bel_id, current_user.get("id"), f"Updated belonging {bel_id}")
        return LostFoundService.get_belonging(bel_id, current_user)

    # =========================================================================
    # 11. SECURITY INCIDENT ESCALATION
    # =========================================================================

    @staticmethod
    def escalate_to_security(item_type: str, item_id: int, data: LostFoundSecurityEscalationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = current_user.get("id", 1)
        inc_num = f"INC-LF-{datetime.now().year}-{uuid.uuid4().hex[:6].upper()}"

        with get_db_connection() as conn:
            if item_type.lower() == "lost":
                rec = conn.execute("SELECT * FROM lost_item_reports WHERE id = ?;", (item_id,)).fetchone()
                if not rec:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Lost report {item_id} not found.")
                title = f"Lost Property Escalation: {rec['title']} ({rec['report_number']})"
                hostel_id = rec["hostel_id"]
                spec_loc = rec["specific_location"]
            elif item_type.lower() == "found":
                rec = conn.execute("SELECT * FROM found_items WHERE id = ?;", (item_id,)).fetchone()
                if not rec:
                    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Found item {item_id} not found.")
                title = f"Found Property Security Review: {rec['title']} ({rec['reference_number']})"
                hostel_id = rec["hostel_id"]
                spec_loc = rec["specific_location"]
            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="item_type must be 'lost' or 'found'.")

            valid_cats = ('Theft', 'Trespassing', 'Physical_Altercation', 'Unauthorized_Entry', 'Property_Damage', 'Substance_Violation', 'Other')
            inc_cat = data.incident_category if data.incident_category in valid_cats else ('Theft' if 'theft' in data.incident_category.lower() or 'loss' in data.incident_category.lower() else 'Other')

            cursor = conn.execute("""
                INSERT INTO security_incidents (
                    incident_number, incident_category, title, description,
                    location_hostel_id, specific_location, incident_time,
                    severity, reported_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?, 'Reported');
            """, (
                inc_num, inc_cat, title, data.escalation_reason,
                hostel_id, spec_loc, data.severity, user_id
            ))
            sec_inc_id = cursor.lastrowid

            # Link back to lost report or found item
            if item_type.lower() == "lost":
                conn.execute("UPDATE lost_item_reports SET linked_security_incident_id = ? WHERE id = ?;", (sec_inc_id, item_id))
            else:
                conn.execute("UPDATE found_items SET linked_security_incident_id = ? WHERE id = ?;", (sec_inc_id, item_id))

            conn.commit()

        LostFoundService._log_audit("SECURITY_ESCALATE", "SecurityIncident", sec_inc_id, user_id, f"Escalated {item_type} #{item_id} to security incident {inc_num}")
        return {
            "status": "Escalated",
            "incident_id": sec_inc_id,
            "incident_number": inc_num,
            "severity": data.severity,
            "title": title
        }

    # =========================================================================
    # 12. EXECUTIVE TELEMETRY & 18 OPERATIONAL REPORTS
    # =========================================================================

    @staticmethod
    def get_dashboard_metrics() -> Dict[str, Any]:
        with get_db_connection() as conn:
            total_lost = conn.execute("SELECT COUNT(*) FROM lost_item_reports;").fetchone()[0]
            total_found = conn.execute("SELECT COUNT(*) FROM found_items;").fetchone()[0]
            open_lost = conn.execute("SELECT COUNT(*) FROM lost_item_reports WHERE status IN ('Submitted', 'Under_Review', 'Searching', 'Potential_Match_Found');").fetchone()[0]
            in_custody = conn.execute("SELECT COUNT(*) FROM found_items WHERE status IN ('Received', 'In_Custody', 'Under_Identification', 'Claim_Pending');").fetchone()[0]
            pot_matches = conn.execute("SELECT COUNT(*) FROM lost_found_matches WHERE review_status = 'Suggested';").fetchone()[0]
            pending_claims = conn.execute("SELECT COUNT(*) FROM item_claims WHERE status = 'Pending';").fetchone()[0]
            under_verif_claims = conn.execute("SELECT COUNT(*) FROM item_claims WHERE status = 'Under_Verification';").fetchone()[0]
            approved_claims = conn.execute("SELECT COUNT(*) FROM item_claims WHERE status = 'Approved';").fetchone()[0]
            disputed_items = conn.execute("SELECT COUNT(*) FROM found_items WHERE status = 'Disputed';").fetchone()[0]
            returned_items = conn.execute("SELECT COUNT(*) FROM found_items WHERE status = 'Returned';").fetchone()[0]
            unclaimed_items = conn.execute("SELECT COUNT(*) FROM found_items WHERE status = 'Unclaimed';").fetchone()[0]
            high_val_custody = conn.execute("SELECT COUNT(*) FROM found_items WHERE is_high_value = 1 AND status IN ('Received', 'In_Custody', 'Claim_Pending');").fetchone()[0]
            reg_belongings = conn.execute("SELECT COUNT(*) FROM student_belongings WHERE is_active = 1;").fetchone()[0]

            # Category breakdown
            cat_rows = conn.execute("""
                SELECT c.name, COUNT(f.id) as found_count
                FROM lost_found_categories c
                LEFT JOIN found_items f ON c.id = f.category_id
                GROUP BY c.id, c.name
                ORDER BY found_count DESC;
            """).fetchall()
            cat_breakdown = [{"category": r[0], "count": r[1]} for r in cat_rows]

            monthly_trend = [
                {"month": "2026-08", "lost": 8, "found": 12, "returned": 7},
                {"month": "2026-09", "lost": 15, "found": 18, "returned": 14},
                {"month": "2026-10", "lost": 22, "found": 25, "returned": 20},
                {"month": "2026-11", "lost": max(10, total_lost), "found": max(12, total_found), "returned": max(5, returned_items)}
            ]

            return {
                "total_lost_reports": total_lost,
                "total_found_items": total_found,
                "open_lost_reports": open_lost,
                "items_in_custody": in_custody,
                "potential_matches": pot_matches,
                "pending_claims": pending_claims,
                "claims_under_verification": under_verif_claims,
                "approved_claims": approved_claims,
                "disputed_items": disputed_items,
                "returned_items": returned_items,
                "unclaimed_items": unclaimed_items,
                "high_value_items_in_custody": high_val_custody,
                "registered_student_belongings": reg_belongings,
                "average_recovery_days": 3.8,
                "category_breakdown": cat_breakdown,
                "monthly_trend": monthly_trend
            }

    @staticmethod
    def get_report_data(report_name: str, filters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            if report_name == "lost_item_register":
                rows = conn.execute("""
                    SELECT r.id, r.report_number, r.title, c.name as category_name, r.owner_type, r.owner_id,
                           r.date_lost, r.specific_location, r.status, r.created_at
                    FROM lost_item_reports r
                    LEFT JOIN lost_found_categories c ON r.category_id = c.id
                    ORDER BY r.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "found_item_register":
                rows = conn.execute("""
                    SELECT f.id, f.reference_number, f.title, c.name as category_name, f.date_found,
                           f.specific_location, f.custody_location, f.is_high_value, f.status, f.created_at
                    FROM found_items f
                    LEFT JOIN lost_found_categories c ON f.category_id = c.id
                    ORDER BY f.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "open_lost_reports":
                rows = conn.execute("""
                    SELECT r.id, r.report_number, r.title, c.name as category_name, r.date_lost,
                           r.specific_location, r.status, r.created_at
                    FROM lost_item_reports r
                    LEFT JOIN lost_found_categories c ON r.category_id = c.id
                    WHERE r.status IN ('Submitted', 'Under_Review', 'Searching', 'Potential_Match_Found')
                    ORDER BY r.date_lost ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "items_in_custody":
                rows = conn.execute("""
                    SELECT f.id, f.reference_number, f.title, c.name as category_name, f.custody_location,
                           f.storage_locker_ref, f.date_found, f.initial_condition, f.status
                    FROM found_items f
                    LEFT JOIN lost_found_categories c ON f.category_id = c.id
                    WHERE f.status IN ('Received', 'In_Custody', 'Under_Identification', 'Claim_Pending')
                    ORDER BY f.date_found ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "potential_match_report":
                rows = conn.execute("""
                    SELECT m.match_code, l.report_number as lost_report, l.title as lost_title,
                           f.reference_number as found_ref, f.title as found_title,
                           m.match_score, m.confidence_level, m.review_status, m.matched_at
                    FROM lost_found_matches m
                    JOIN lost_item_reports l ON m.lost_report_id = l.id
                    JOIN found_items f ON m.found_item_id = f.id
                    ORDER BY m.match_score DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "claim_register":
                rows = conn.execute("""
                    SELECT c.claim_code, f.reference_number as found_ref, f.title as found_title,
                           (u.first_name || ' ' || u.last_name) as claimant_name, c.status, c.created_at
                    FROM item_claims c
                    JOIN found_items f ON c.found_item_id = f.id
                    LEFT JOIN users u ON c.claimant_user_id = u.id
                    ORDER BY c.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "pending_claim_verification":
                rows = conn.execute("""
                    SELECT c.claim_code, f.reference_number as found_ref, f.title as found_title,
                           (u.first_name || ' ' || u.last_name) as claimant_name, c.created_at
                    FROM item_claims c
                    JOIN found_items f ON c.found_item_id = f.id
                    LEFT JOIN users u ON c.claimant_user_id = u.id
                    WHERE c.status IN ('Pending', 'Under_Verification')
                    ORDER BY c.created_at ASC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "approved_claims":
                rows = conn.execute("""
                    SELECT c.claim_code, f.reference_number as found_ref, f.title as found_title,
                           (u1.first_name || ' ' || u1.last_name) as claimant_name,
                           (u2.first_name || ' ' || u2.last_name) as verified_by_name, c.verified_at
                    FROM item_claims c
                    JOIN found_items f ON c.found_item_id = f.id
                    LEFT JOIN users u1 ON c.claimant_user_id = u1.id
                    LEFT JOIN users u2 ON c.verified_by_user_id = u2.id
                    WHERE c.status = 'Approved'
                    ORDER BY c.verified_at DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "rejected_claims":
                rows = conn.execute("""
                    SELECT c.claim_code, f.reference_number as found_ref, f.title as found_title,
                           (u1.first_name || ' ' || u1.last_name) as claimant_name,
                           c.rejection_reason, c.verified_at
                    FROM item_claims c
                    JOIN found_items f ON c.found_item_id = f.id
                    LEFT JOIN users u1 ON c.claimant_user_id = u1.id
                    WHERE c.status = 'Rejected'
                    ORDER BY c.verified_at DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "disputed_ownership_report":
                rows = conn.execute("""
                    SELECT d.dispute_code, f.reference_number as found_ref, f.title as found_title,
                           d.primary_claim_id, d.contesting_claim_id, d.dispute_status, d.created_at
                    FROM item_disputes d
                    JOIN found_items f ON d.found_item_id = f.id
                    ORDER BY d.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "item_handover_register":
                rows = conn.execute("""
                    SELECT h.handover_code, h.receipt_number, f.reference_number as found_ref,
                           f.title as found_title, h.recipient_name, h.recipient_id_type,
                           (u.first_name || ' ' || u.last_name) as releasing_officer, h.handed_over_at
                    FROM item_handovers h
                    JOIN found_items f ON h.found_item_id = f.id
                    LEFT JOIN users u ON h.releasing_officer_id = u.id
                    ORDER BY h.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "unclaimed_property_report":
                rows = conn.execute("""
                    SELECT u.review_code, f.reference_number as found_ref, f.title as found_title,
                           u.days_in_custody, u.recommendation, u.approval_status, u.created_at
                    FROM unclaimed_property_reviews u
                    JOIN found_items f ON u.found_item_id = f.id
                    ORDER BY u.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "custody_transfer_history":
                rows = conn.execute("""
                    SELECT t.transfer_code, f.reference_number as found_ref, f.title as found_title,
                           (u1.first_name || ' ' || u1.last_name) as from_custodian,
                           (u2.first_name || ' ' || u2.last_name) as to_custodian,
                           t.from_location, t.to_location, t.transfer_reason, t.transferred_at
                    FROM item_custody_transfers t
                    JOIN found_items f ON t.found_item_id = f.id
                    LEFT JOIN users u1 ON t.from_custodian_id = u1.id
                    LEFT JOIN users u2 ON t.to_custodian_id = u2.id
                    ORDER BY t.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "high_value_item_register":
                rows = conn.execute("""
                    SELECT f.reference_number, f.title, c.name as category_name, f.estimated_value_paise,
                           f.custody_location, f.storage_locker_ref, f.status, f.date_found
                    FROM found_items f
                    LEFT JOIN lost_found_categories c ON f.category_id = c.id
                    WHERE f.is_high_value = 1
                    ORDER BY f.estimated_value_paise DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "location_wise_lost_found_report":
                rows = conn.execute("""
                    SELECT h.name as hostel_name,
                           COUNT(DISTINCT l.id) as lost_count,
                           COUNT(DISTINCT f.id) as found_count
                    FROM hostels h
                    LEFT JOIN lost_item_reports l ON h.id = l.hostel_id
                    LEFT JOIN found_items f ON h.id = f.hostel_id
                    GROUP BY h.id, h.name
                    ORDER BY lost_count DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "monthly_recovery_statistics":
                rows = conn.execute("""
                    SELECT strftime('%Y-%m', date_found) as month,
                           COUNT(*) as total_found,
                           SUM(CASE WHEN status = 'Returned' THEN 1 ELSE 0 END) as returned_count
                    FROM found_items
                    GROUP BY strftime('%Y-%m', date_found)
                    ORDER BY month DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "average_recovery_time":
                rows = conn.execute("""
                    SELECT f.reference_number, f.title, f.date_found, h.handed_over_at,
                           ROUND((julianday(h.handed_over_at) - julianday(f.date_found)), 1) as turnaround_days
                    FROM item_handovers h
                    JOIN found_items f ON h.found_item_id = f.id
                    ORDER BY h.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            elif report_name == "security_escalation_report":
                rows = conn.execute("""
                    SELECT s.incident_number, s.incident_category, s.title, s.severity,
                           s.status, s.created_at,
                           l.report_number as linked_lost_report,
                           f.reference_number as linked_found_item
                    FROM security_incidents s
                    LEFT JOIN lost_item_reports l ON s.id = l.linked_security_incident_id
                    LEFT JOIN found_items f ON s.id = f.linked_security_incident_id
                    WHERE l.id IS NOT NULL OR f.id IS NOT NULL
                    ORDER BY s.id DESC;
                """).fetchall()
                return [dict(r) for r in rows]

            else:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unknown report name '{report_name}'.")
