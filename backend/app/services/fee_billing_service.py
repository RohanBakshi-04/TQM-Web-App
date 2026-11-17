"""
Phase 11: Advanced Fee Structure, Billing & Invoice Management Service
Enterprise-grade financial calculations, idempotent bulk billing,
installment planning, late fee assessments, maker-checker adjustments,
payment allocations, and 18 standard operational reports.
"""
import io
import csv
import json
from datetime import datetime, date, timedelta
from typing import Dict, Any, List, Optional, Tuple
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.fee_billing_dto import (
    FeeCategoryCreate,
    FeeCategoryUpdate,
    FeeComponentCreate,
    AdvancedFeeStructureCreate,
    AdvancedFeeStructureUpdate,
    StudentFeeAssignmentCreate,
    BulkStudentFeeAssignmentCreate,
    BillingPeriodCreate,
    BillingRunExecuteRequest,
    InstallmentScheduleCreate,
    LateFeeRuleCreate,
    LateFeeAssessRequest,
    LateFeeWaiverRequest,
    FeeAdjustmentRequest,
    FeeAdjustmentDecision,
    PaymentAllocationCreate,
    InvoiceStatusUpdateRequest,
)


class FeeBillingService:

    # =========================================================================
    # 1. FEE CATEGORY MANAGEMENT
    # =========================================================================

    @classmethod
    def list_categories(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            query = "SELECT * FROM fee_categories WHERE 1=1"
            params = []
            if filters:
                if filters.get("category_type"):
                    query += " AND category_type = ?"
                    params.append(filters["category_type"])
                if filters.get("is_active") is not None:
                    query += " AND is_active = ?"
                    params.append(1 if filters["is_active"] else 0)
                if filters.get("institution_id"):
                    query += " AND (institution_id = ? OR institution_id IS NULL)"
                    params.append(filters["institution_id"])
            query += " ORDER BY name ASC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def create_category(cls, payload: FeeCategoryCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            existing = conn.execute(
                "SELECT id FROM fee_categories WHERE category_code = ?",
                (payload.category_code.strip(),)
            ).fetchone()
            if existing:
                raise HTTPException(status_code=409, detail=f"Category with code '{payload.category_code}' already exists.")

            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO fee_categories (
                    category_code, name, category_type, description,
                    accounting_code, institution_id, campus_id, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.category_code.strip().upper(),
                payload.name.strip(),
                payload.category_type.strip(),
                payload.description,
                payload.accounting_code,
                payload.institution_id,
                payload.campus_id
            ))
            cat_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM fee_categories WHERE id = ?", (cat_id,)).fetchone())
        finally:
            conn.close()

    @classmethod
    def update_category(cls, cat_id: int, payload: FeeCategoryUpdate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cat = conn.execute("SELECT * FROM fee_categories WHERE id = ?", (cat_id,)).fetchone()
            if not cat:
                raise HTTPException(status_code=404, detail="Fee category not found.")

            updates = []
            params = []
            if payload.name is not None:
                updates.append("name = ?")
                params.append(payload.name.strip())
            if payload.category_type is not None:
                updates.append("category_type = ?")
                params.append(payload.category_type.strip())
            if payload.description is not None:
                updates.append("description = ?")
                params.append(payload.description)
            if payload.accounting_code is not None:
                updates.append("accounting_code = ?")
                params.append(payload.accounting_code)
            if payload.is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(cat_id)
                conn.execute(f"UPDATE fee_categories SET {', '.join(updates)} WHERE id = ?", params)
                conn.commit()

            return dict(conn.execute("SELECT * FROM fee_categories WHERE id = ?", (cat_id,)).fetchone())
        finally:
            conn.close()

    # =========================================================================
    # 2. FEE STRUCTURE CONFIGURATION & CONTROLLED VERSIONING
    # =========================================================================

    @classmethod
    def list_structures(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            query = "SELECT * FROM fee_structures WHERE 1=1"
            params = []
            if filters:
                if filters.get("academic_year"):
                    query += " AND academic_year = ?"
                    params.append(filters["academic_year"])
                if filters.get("fee_category"):
                    query += " AND fee_category = ?"
                    params.append(filters["fee_category"])
                if filters.get("is_active") is not None:
                    query += " AND is_active = ?"
                    params.append(1 if filters["is_active"] else 0)
                if filters.get("institution_id"):
                    query += " AND (institution_id = ? OR institution_id IS NULL)"
                    params.append(filters["institution_id"])
            query += " ORDER BY id DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def create_structure(cls, payload: AdvancedFeeStructureCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            code = payload.code
            if not code:
                now_str = datetime.now().strftime("%Y")
                seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM fee_structures").fetchone()[0]
                code = f"HMS-FS-{now_str}-{seq:04d}"

            amount_rupees = round(payload.amount_paise / 100.0, 2)
            late_fine_rupees = round(payload.late_fine_amount_paise / 100.0, 2)

            cursor.execute("""
                INSERT INTO fee_structures (
                    name, code, fee_category, hostel_id, room_type, academic_year, semester,
                    amount, amount_paise, payment_frequency, is_mandatory, late_fine_amount,
                    late_fine_amount_paise, description, is_active, institution_id, campus_id,
                    programme, student_category, effective_start_date, effective_end_date,
                    version, approval_status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, 1, 'Active', ?)
            """, (
                payload.name.strip(),
                code,
                payload.fee_category,
                payload.hostel_id,
                payload.room_type,
                payload.academic_year,
                payload.semester,
                amount_rupees,
                payload.amount_paise,
                payload.payment_frequency,
                late_fine_rupees,
                payload.late_fine_amount_paise,
                payload.description or "",
                payload.institution_id,
                payload.campus_id,
                payload.programme,
                payload.student_category,
                payload.effective_start_date or date.today().isoformat(),
                payload.effective_end_date,
                user_id
            ))
            fs_id = cursor.lastrowid

            # Save initial version in fee_structure_versions
            components_data = payload.components or []
            cursor.execute("""
                INSERT INTO fee_structure_versions (
                    fee_structure_id, version_number, name, total_amount_paise,
                    components_json, effective_start_date, effective_end_date,
                    created_by_user_id, change_summary
                ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, 'Initial fee structure creation')
            """, (
                fs_id,
                payload.name.strip(),
                payload.amount_paise,
                json.dumps(components_data),
                payload.effective_start_date or date.today().isoformat(),
                payload.effective_end_date,
                user_id
            ))

            # Insert components if provided
            for comp in components_data:
                cursor.execute("""
                    INSERT INTO fee_components (
                        fee_structure_id, category_id, name, amount_paise, currency,
                        billing_frequency, is_mandatory, is_refundable, is_taxable,
                        tax_rate_percent, late_fee_applicable, installment_eligible, description
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    fs_id,
                    comp.get("category_id"),
                    comp.get("name", "Standard Fee"),
                    comp.get("amount_paise", payload.amount_paise),
                    comp.get("currency", "INR"),
                    comp.get("billing_frequency", payload.payment_frequency),
                    1 if comp.get("is_mandatory", True) else 0,
                    1 if comp.get("is_refundable", False) else 0,
                    1 if comp.get("is_taxable", False) else 0,
                    comp.get("tax_rate_percent", 0.0),
                    1 if comp.get("late_fee_applicable", True) else 0,
                    1 if comp.get("installment_eligible", True) else 0,
                    comp.get("description", "")
                ))

            conn.commit()
            return cls.get_structure(fs_id)
        finally:
            conn.close()

    @classmethod
    def get_structure(cls, fs_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM fee_structures WHERE id = ?", (fs_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Fee structure not found.")
            res = dict(row)
            # Fetch components
            comps = conn.execute("SELECT * FROM fee_components WHERE fee_structure_id = ?", (fs_id,)).fetchall()
            res["components"] = [dict(c) for c in comps]
            # Fetch versions
            vers = conn.execute("SELECT * FROM fee_structure_versions WHERE fee_structure_id = ? ORDER BY version_number DESC", (fs_id,)).fetchall()
            res["versions"] = [dict(v) for v in vers]
            return res
        finally:
            conn.close()

    @classmethod
    def update_structure(cls, fs_id: int, payload: AdvancedFeeStructureUpdate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            row = conn.execute("SELECT * FROM fee_structures WHERE id = ?", (fs_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Fee structure not found.")
            fs = dict(row)

            # Check if any invoices have already been generated for this structure
            inv_count = conn.execute("SELECT COUNT(*) FROM invoices WHERE fee_structure_id = ?", (fs_id,)).fetchone()[0]

            cursor = conn.cursor()
            new_version = fs.get("version", 1)

            if inv_count > 0 and payload.amount_paise is not None and payload.amount_paise != fs.get("amount_paise"):
                # Controlled revision mechanism: Poka-Yoke protects historical invoices!
                new_version = (fs.get("version") or 1) + 1
                comps = conn.execute("SELECT * FROM fee_components WHERE fee_structure_id = ?", (fs_id,)).fetchall()
                cursor.execute("""
                    INSERT INTO fee_structure_versions (
                        fee_structure_id, version_number, name, total_amount_paise,
                        components_json, effective_start_date, effective_end_date,
                        created_by_user_id, change_summary
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    fs_id,
                    new_version,
                    payload.name or fs["name"],
                    payload.amount_paise,
                    json.dumps([dict(c) for c in comps]),
                    payload.effective_start_date or fs.get("effective_start_date"),
                    payload.effective_end_date or fs.get("effective_end_date"),
                    user_id,
                    payload.change_summary or f"Version {new_version} update with protected historical invoices."
                ))

            updates = ["version = ?"]
            params = [new_version]

            if payload.name is not None:
                updates.append("name = ?")
                params.append(payload.name.strip())
            if payload.amount_paise is not None:
                updates.append("amount_paise = ?")
                params.append(payload.amount_paise)
                updates.append("amount = ?")
                params.append(round(payload.amount_paise / 100.0, 2))
            if payload.payment_frequency is not None:
                updates.append("payment_frequency = ?")
                params.append(payload.payment_frequency)
            if payload.late_fine_amount_paise is not None:
                updates.append("late_fine_amount_paise = ?")
                params.append(payload.late_fine_amount_paise)
                updates.append("late_fine_amount = ?")
                params.append(round(payload.late_fine_amount_paise / 100.0, 2))
            if payload.effective_start_date is not None:
                updates.append("effective_start_date = ?")
                params.append(payload.effective_start_date)
            if payload.effective_end_date is not None:
                updates.append("effective_end_date = ?")
                params.append(payload.effective_end_date)
            if payload.approval_status is not None:
                updates.append("approval_status = ?")
                params.append(payload.approval_status)
            if payload.is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if payload.is_active else 0)
            if payload.description is not None:
                updates.append("description = ?")
                params.append(payload.description)

            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(fs_id)
            cursor.execute(f"UPDATE fee_structures SET {', '.join(updates)} WHERE id = ?", params)
            conn.commit()
            return cls.get_structure(fs_id)
        finally:
            conn.close()

    # =========================================================================
    # 3. STUDENT FEE ASSIGNMENT ENGINE
    # =========================================================================

    @classmethod
    def assign_student_fee(cls, payload: StudentFeeAssignmentCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            # Validate student
            st = conn.execute("SELECT id, status FROM students WHERE id = ?", (payload.student_id,)).fetchone()
            if not st:
                raise HTTPException(status_code=404, detail="Student not found.")
            if st["status"] not in ("Active", "On Leave"):
                raise HTTPException(status_code=400, detail=f"Cannot assign fee structure to {st['status']} student.")

            # Validate fee structure
            fs = conn.execute("SELECT id, is_active FROM fee_structures WHERE id = ?", (payload.fee_structure_id,)).fetchone()
            if not fs or not fs["is_active"]:
                raise HTTPException(status_code=400, detail="Fee structure not found or is inactive.")

            # Poka-Yoke: Prevent duplicate active assignment
            dup = conn.execute("""
                SELECT id, assignment_code FROM student_fee_assignments
                WHERE student_id = ? AND fee_structure_id = ? AND academic_year = ? AND status = 'Active'
            """, (payload.student_id, payload.fee_structure_id, payload.academic_year)).fetchone()
            if dup:
                raise HTTPException(
                    status_code=409,
                    detail=f"Student already has an active fee assignment ({dup['assignment_code']}) for this fee structure and academic year."
                )

            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y%m")
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM student_fee_assignments").fetchone()[0]
            code = f"HMS-SFA-{now_str}-{seq:06d}"

            cursor.execute("""
                INSERT INTO student_fee_assignments (
                    assignment_code, student_id, fee_structure_id, academic_year,
                    semester, billing_period_id, status, assigned_by_user_id, remarks
                ) VALUES (?, ?, ?, ?, ?, ?, 'Active', ?, ?)
            """, (
                code,
                payload.student_id,
                payload.fee_structure_id,
                payload.academic_year,
                payload.semester,
                payload.billing_period_id,
                user_id,
                payload.remarks or ""
            ))
            assign_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM student_fee_assignments WHERE id = ?", (assign_id,)).fetchone())
        finally:
            conn.close()

    @classmethod
    def bulk_assign_fee(cls, payload: BulkStudentFeeAssignmentCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            # Validate fee structure
            fs = conn.execute("SELECT id, is_active, name FROM fee_structures WHERE id = ?", (payload.fee_structure_id,)).fetchone()
            if not fs or not fs["is_active"]:
                raise HTTPException(status_code=400, detail="Target fee structure is not active.")

            cursor = conn.cursor()
            # Select target cohort
            query = "SELECT s.id FROM students s WHERE s.status = 'Active'"
            params = []
            if payload.student_ids:
                placeholders = ",".join(["?"] * len(payload.student_ids))
                query += f" AND s.id IN ({placeholders})"
                params.extend(payload.student_ids)
            if payload.institution_id:
                query += " AND s.institution_id = ?"
                params.append(payload.institution_id)
            if payload.campus_id:
                query += " AND s.campus_id = ?"
                params.append(payload.campus_id)
            if payload.programme:
                query += " AND s.branch = ?"
                params.append(payload.programme)

            students = cursor.execute(query, params).fetchall()
            assigned_count = 0
            skipped_count = 0
            now_str = datetime.now().strftime("%Y%m")

            for st in students:
                st_id = st[0]
                # Check duplicate
                dup = cursor.execute("""
                    SELECT 1 FROM student_fee_assignments
                    WHERE student_id = ? AND fee_structure_id = ? AND academic_year = ? AND status = 'Active'
                """, (st_id, payload.fee_structure_id, payload.academic_year)).fetchone()
                if dup:
                    skipped_count += 1
                    continue

                seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM student_fee_assignments").fetchone()[0]
                code = f"HMS-SFA-{now_str}-{seq:06d}"
                cursor.execute("""
                    INSERT INTO student_fee_assignments (
                        assignment_code, student_id, fee_structure_id, academic_year,
                        semester, billing_period_id, status, assigned_by_user_id, remarks
                    ) VALUES (?, ?, ?, ?, ?, ?, 'Active', ?, 'Bulk assignment run')
                """, (
                    code,
                    st_id,
                    payload.fee_structure_id,
                    payload.academic_year,
                    payload.semester,
                    payload.billing_period_id,
                    user_id
                ))
                assigned_count += 1

            conn.commit()
            return {
                "fee_structure_id": payload.fee_structure_id,
                "fee_structure_name": fs["name"],
                "total_eligible": len(students),
                "assigned_count": assigned_count,
                "skipped_count": skipped_count
            }
        finally:
            conn.close()

    @classmethod
    def list_assignments(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            query = """
                SELECT sfa.*, s.first_name || ' ' || s.last_name as student_name,
                       s.student_id as admission_number, fs.name as fee_structure_name,
                       fs.amount_paise
                FROM student_fee_assignments sfa
                JOIN students s ON sfa.student_id = s.id
                JOIN fee_structures fs ON sfa.fee_structure_id = fs.id
                WHERE 1=1
            """
            params = []
            if filters:
                if filters.get("student_id"):
                    query += " AND sfa.student_id = ?"
                    params.append(filters["student_id"])
                if filters.get("fee_structure_id"):
                    query += " AND sfa.fee_structure_id = ?"
                    params.append(filters["fee_structure_id"])
                if filters.get("academic_year"):
                    query += " AND sfa.academic_year = ?"
                    params.append(filters["academic_year"])
                if filters.get("status"):
                    query += " AND sfa.status = ?"
                    params.append(filters["status"])
            query += " ORDER BY sfa.id DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =========================================================================
    # 4. BILLING PERIODS & BILLING RUN ENGINE
    # =========================================================================

    @classmethod
    def create_billing_period(cls, payload: BillingPeriodCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y%m")
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM billing_periods").fetchone()[0]
            code = f"BP-{now_str}-{seq:04d}"

            cursor.execute("""
                INSERT INTO billing_periods (
                    period_code, name, institution_id, campus_id, academic_year,
                    cycle_type, start_date, end_date, invoice_generation_date,
                    payment_due_date, status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Open', ?)
            """, (
                code,
                payload.name.strip(),
                payload.institution_id,
                payload.campus_id,
                payload.academic_year,
                payload.cycle_type,
                payload.start_date,
                payload.end_date,
                payload.invoice_generation_date or date.today().isoformat(),
                payload.payment_due_date,
                user_id
            ))
            bp_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM billing_periods WHERE id = ?", (bp_id,)).fetchone())
        finally:
            conn.close()

    @classmethod
    def list_billing_periods(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            query = "SELECT * FROM billing_periods WHERE 1=1"
            params = []
            if filters:
                if filters.get("academic_year"):
                    query += " AND academic_year = ?"
                    params.append(filters["academic_year"])
                if filters.get("cycle_type"):
                    query += " AND cycle_type = ?"
                    params.append(filters["cycle_type"])
                if filters.get("status"):
                    query += " AND status = ?"
                    params.append(filters["status"])
            query += " ORDER BY id DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def execute_billing_run(cls, payload: BillingRunExecuteRequest, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            bp = conn.execute("SELECT * FROM billing_periods WHERE id = ?", (payload.billing_period_id,)).fetchone()
            if not bp:
                raise HTTPException(status_code=404, detail="Billing period not found.")
            period = dict(bp)

            cursor = conn.cursor()
            # Find eligible assigned students
            query = """
                SELECT sfa.student_id, sfa.fee_structure_id, fs.name as structure_name,
                       fs.amount_paise, s.first_name || ' ' || s.last_name as student_name
                FROM student_fee_assignments sfa
                JOIN students s ON sfa.student_id = s.id
                JOIN fee_structures fs ON sfa.fee_structure_id = fs.id
                WHERE sfa.status = 'Active' AND s.status = 'Active'
            """
            params = []
            if payload.fee_structure_id:
                query += " AND sfa.fee_structure_id = ?"
                params.append(payload.fee_structure_id)
            if payload.academic_year:
                query += " AND sfa.academic_year = ?"
                params.append(payload.academic_year)

            candidates = cursor.execute(query, params).fetchall()
            eligible_count = len(candidates)
            generated_count = 0
            skipped_count = 0
            total_billed_paise = 0
            errors = []

            now_str = datetime.now().strftime("%Y%m")

            if payload.is_preview_only:
                # Return calculation breakdown without mutating
                for c in candidates:
                    # Check if invoice exists
                    dup = cursor.execute("""
                        SELECT id FROM invoices
                        WHERE student_id = ? AND fee_structure_id = ? AND billing_period_id = ?
                          AND status NOT IN ('Cancelled')
                    """, (c["student_id"], c["fee_structure_id"], payload.billing_period_id)).fetchone()
                    if dup:
                        skipped_count += 1
                    else:
                        generated_count += 1
                        total_billed_paise += c["amount_paise"]

                return {
                    "mode": "Preview",
                    "billing_period": period["name"],
                    "total_eligible": eligible_count,
                    "expected_invoices": generated_count,
                    "already_invoiced_or_skipped": skipped_count,
                    "expected_billed_paise": total_billed_paise,
                    "expected_billed_rupees": round(total_billed_paise / 100.0, 2)
                }

            # Execution Mode: Transactional & Idempotent Generation
            for c in candidates:
                st_id = c["student_id"]
                fs_id = c["fee_structure_id"]
                amt_paise = c["amount_paise"]

                # Poka-Yoke: Prevent duplicate invoice
                dup = cursor.execute("""
                    SELECT id FROM invoices
                    WHERE student_id = ? AND fee_structure_id = ? AND billing_period_id = ?
                      AND status NOT IN ('Cancelled')
                """, (st_id, fs_id, payload.billing_period_id)).fetchone()
                if dup:
                    skipped_count += 1
                    continue

                # Generate unique invoice number: HMS-INV-YYYYMM-XXXXXX
                seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM invoices").fetchone()[0]
                inv_number = f"HMS-INV-{now_str}-{seq:06d}"

                cursor.execute("""
                    INSERT INTO invoices (
                        invoice_number, student_id, fee_structure_id, issue_date, due_date,
                        total_amount, total_amount_paise, paid_amount, paid_amount_paise,
                        discount_amount, discount_amount_paise, fine_amount, fine_amount_paise,
                        status, remarks, billing_period_id, academic_year
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0.0, 0, 0.0, 0, 0.0, 0, 'Issued', ?, ?, ?)
                """, (
                    inv_number,
                    st_id,
                    fs_id,
                    date.today().isoformat(),
                    period["payment_due_date"],
                    round(amt_paise / 100.0, 2),
                    amt_paise,
                    f"Generated via billing run for period {period['name']}",
                    payload.billing_period_id,
                    period["academic_year"]
                ))
                inv_id = cursor.lastrowid

                # Copy components as line items into invoice_items
                comps = cursor.execute("SELECT * FROM fee_components WHERE fee_structure_id = ?", (fs_id,)).fetchall()
                if comps:
                    for comp in comps:
                        cursor.execute("""
                            INSERT INTO invoice_items (invoice_id, title, amount, amount_paise)
                            VALUES (?, ?, ?, ?)
                        """, (
                            inv_id,
                            comp["name"],
                            round(comp["amount_paise"] / 100.0, 2),
                            comp["amount_paise"]
                        ))
                else:
                    cursor.execute("""
                        INSERT INTO invoice_items (invoice_id, title, amount, amount_paise)
                        VALUES (?, ?, ?, ?)
                    """, (
                        inv_id,
                        c["structure_name"],
                        round(amt_paise / 100.0, 2),
                        amt_paise
                    ))

                # Record status history
                cursor.execute("""
                    INSERT INTO invoice_status_history (invoice_id, previous_status, new_status, change_reason, changed_by_user_id)
                    VALUES (?, NULL, 'Issued', 'Initial bulk billing generation', ?)
                """, (inv_id, user_id))

                generated_count += 1
                total_billed_paise += amt_paise

            # Record billing run
            seq_run = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM billing_runs").fetchone()[0]
            run_code = f"HMS-BRUN-{now_str}-{seq_run:06d}"
            cursor.execute("""
                INSERT INTO billing_runs (
                    run_code, billing_period_id, executed_by_user_id,
                    total_eligible, total_generated, total_skipped, total_billed_paise,
                    status, execution_log_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Completed', ?)
            """, (
                run_code,
                payload.billing_period_id,
                user_id,
                eligible_count,
                generated_count,
                skipped_count,
                total_billed_paise,
                json.dumps({"executed_at": datetime.now().isoformat(), "errors": errors})
            ))

            # Update billing period status
            cursor.execute("UPDATE billing_periods SET status = 'Invoiced', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.billing_period_id,))
            conn.commit()

            return {
                "run_code": run_code,
                "billing_period": period["name"],
                "total_eligible": eligible_count,
                "invoices_generated": generated_count,
                "skipped_count": skipped_count,
                "total_billed_paise": total_billed_paise,
                "total_billed_rupees": round(total_billed_paise / 100.0, 2)
            }
        finally:
            conn.close()

    # =========================================================================
    # 5. INSTALLMENT MANAGEMENT
    # =========================================================================

    @classmethod
    def create_installment_schedule(cls, payload: InstallmentScheduleCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            inv = conn.execute("SELECT * FROM invoices WHERE id = ?", (payload.invoice_id,)).fetchone()
            if not inv:
                raise HTTPException(status_code=404, detail="Invoice not found.")
            invoice = dict(inv)

            if invoice["status"] in ("Paid", "Cancelled", "Written Off"):
                raise HTTPException(status_code=400, detail=f"Cannot create installment plan for {invoice['status']} invoice.")

            net_payable_paise = (invoice.get("total_amount_paise") or 0) + (invoice.get("fine_amount_paise") or 0) - (invoice.get("discount_amount_paise") or 0)
            remaining_paise = net_payable_paise - (invoice.get("paid_amount_paise") or 0)

            if remaining_paise <= 0:
                raise HTTPException(status_code=400, detail="Invoice has zero remaining balance. No installments needed.")

            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y%m")
            num = payload.number_of_installments

            installments_data = []
            if payload.installments and len(payload.installments) == num:
                # Custom plan
                sum_due = sum(it.get("amount_due_paise", 0) for it in payload.installments)
                if sum_due != remaining_paise:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Sum of installments ({sum_due} paise) does not match remaining balance ({remaining_paise} paise)."
                    )
                installments_data = payload.installments
            else:
                # Equal plan
                base_amt = remaining_paise // num
                remainder = remaining_paise % num
                base_due = date.fromisoformat(invoice["due_date"]) if invoice.get("due_date") else date.today() + timedelta(days=30)
                for i in range(num):
                    amt = base_amt + (remainder if i == 0 else 0)
                    due = base_due + timedelta(days=30 * i)
                    installments_data.append({
                        "installment_number": i + 1,
                        "due_date": due.isoformat(),
                        "amount_due_paise": amt,
                        "notes": f"Installment {i+1} of {num}"
                    })

            # Clear old scheduled installments if any
            cursor.execute("DELETE FROM invoice_installments WHERE invoice_id = ? AND status = 'Scheduled'", (payload.invoice_id,))

            created_rows = []
            for item in installments_data:
                seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM invoice_installments").fetchone()[0]
                ref = f"HMS-INS-{now_str}-{seq:06d}"
                cursor.execute("""
                    INSERT INTO invoice_installments (
                        installment_reference, invoice_id, student_id, installment_number,
                        due_date, amount_due_paise, amount_paid_paise, status, notes
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, 'Scheduled', ?)
                """, (
                    ref,
                    payload.invoice_id,
                    invoice["student_id"],
                    item["installment_number"],
                    item["due_date"],
                    item["amount_due_paise"],
                    item.get("notes", "")
                ))
                created_rows.append(ref)

            cursor.execute("UPDATE invoices SET installment_plan_active = 1 WHERE id = ?", (payload.invoice_id,))
            conn.commit()

            return {
                "invoice_id": payload.invoice_id,
                "total_installments": len(created_rows),
                "remaining_paise": remaining_paise,
                "installment_references": created_rows
            }
        finally:
            conn.close()

    @classmethod
    def get_invoice_installments(cls, invoice_id: int) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            rows = conn.execute("""
                SELECT * FROM invoice_installments
                WHERE invoice_id = ?
                ORDER BY installment_number ASC
            """, (invoice_id,)).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =========================================================================
    # 6. LATE FEES & PENALTY ASSESSMENT
    # =========================================================================

    @classmethod
    def create_late_fee_rule(cls, payload: LateFeeRuleCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO late_fee_rules (
                    rule_name, institution_id, calculation_type,
                    rate_paise_or_percent, grace_period_days, maximum_cap_paise, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.rule_name.strip(),
                payload.institution_id,
                payload.calculation_type,
                payload.rate_paise_or_percent,
                payload.grace_period_days,
                payload.maximum_cap_paise
            ))
            rule_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM late_fee_rules WHERE id = ?", (rule_id,)).fetchone())
        finally:
            conn.close()

    @classmethod
    def list_late_fee_rules(cls) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            rows = conn.execute("SELECT * FROM late_fee_rules WHERE is_active = 1").fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @classmethod
    def assess_late_fees(cls, payload: LateFeeAssessRequest, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            rule = None
            if payload.rule_id:
                rule = cursor.execute("SELECT * FROM late_fee_rules WHERE id = ?", (payload.rule_id,)).fetchone()
            if not rule:
                rule = cursor.execute("SELECT * FROM late_fee_rules WHERE is_active = 1 ORDER BY id DESC LIMIT 1").fetchone()

            # Default rule if none configured
            rate = rule["rate_paise_or_percent"] if rule else 5000  # 50 rupees daily default
            calc_type = rule["calculation_type"] if rule else "Daily"
            grace = rule["grace_period_days"] if rule else 7
            max_cap = rule["maximum_cap_paise"] if rule else 100000

            as_of = date.fromisoformat(payload.as_of_date) if payload.as_of_date else date.today()

            query = "SELECT * FROM invoices WHERE status IN ('Issued', 'Partially Paid', 'Overdue')"
            params = []
            if payload.invoice_id:
                query += " AND id = ?"
                params.append(payload.invoice_id)

            invoices = cursor.execute(query, params).fetchall()
            assessed_count = 0
            total_penalty_paise = 0
            now_str = datetime.now().strftime("%Y%m")

            for inv in invoices:
                due = date.fromisoformat(inv["due_date"]) if inv["due_date"] else as_of
                grace_end = due + timedelta(days=grace)
                if as_of <= grace_end:
                    continue  # within grace period

                days_overdue = (as_of - grace_end).days
                if days_overdue <= 0:
                    continue

                # Check if assessment already applied for this invoice today
                existing = cursor.execute("""
                    SELECT id FROM late_fee_assessments
                    WHERE invoice_id = ? AND assessed_date = ? AND status = 'Applied'
                """, (inv["id"], as_of.isoformat())).fetchone()
                if existing:
                    continue

                if calc_type == "Daily":
                    penalty = int(rate * days_overdue)
                elif calc_type == "Fixed":
                    penalty = int(rate)
                elif calc_type == "Percentage":
                    unpaid_paise = (inv["total_amount_paise"] or 0) - (inv["paid_amount_paise"] or 0)
                    penalty = int(unpaid_paise * (rate / 100.0))
                else:
                    penalty = int(rate)

                if max_cap > 0 and penalty > max_cap:
                    penalty = max_cap

                seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM late_fee_assessments").fetchone()[0]
                code = f"HMS-LFA-{now_str}-{seq:06d}"
                cursor.execute("""
                    INSERT INTO late_fee_assessments (
                        assessment_code, invoice_id, student_id, assessed_date,
                        days_overdue, amount_paise, calculation_basis, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Applied')
                """, (
                    code,
                    inv["id"],
                    inv["student_id"],
                    as_of.isoformat(),
                    days_overdue,
                    penalty,
                    f"{calc_type} penalty of {rate} for {days_overdue} overdue days past grace period."
                ))

                # Update invoice fine amount and mark Overdue
                new_fine = (inv["fine_amount_paise"] or 0) + penalty
                cursor.execute("""
                    UPDATE invoices SET fine_amount_paise = ?, fine_amount = ?, status = 'Overdue', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_fine, round(new_fine / 100.0, 2), inv["id"]))

                assessed_count += 1
                total_penalty_paise += penalty

            conn.commit()
            return {
                "invoices_evaluated": len(invoices),
                "penalties_assessed": assessed_count,
                "total_penalty_paise": total_penalty_paise,
                "total_penalty_rupees": round(total_penalty_paise / 100.0, 2)
            }
        finally:
            conn.close()

    @classmethod
    def waive_late_fee(cls, assessment_id: int, payload: LateFeeWaiverRequest, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM late_fee_assessments WHERE id = ?", (assessment_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Late fee assessment not found.")
            lfa = dict(row)

            if lfa["status"] != "Applied":
                raise HTTPException(status_code=400, detail=f"Cannot waive assessment with status '{lfa['status']}'.")

            inv = cursor.execute("SELECT * FROM invoices WHERE id = ?", (lfa["invoice_id"],)).fetchone()
            if inv:
                new_fine = max(0, (inv["fine_amount_paise"] or 0) - lfa["amount_paise"])
                cursor.execute("""
                    UPDATE invoices SET fine_amount_paise = ?, fine_amount = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (new_fine, round(new_fine / 100.0, 2), inv["id"]))

            cursor.execute("""
                UPDATE late_fee_assessments
                SET status = 'Waived', waived_by_user_id = ?, waiver_reason = ?
                WHERE id = ?
            """, (user_id, payload.waiver_reason.strip(), assessment_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM late_fee_assessments WHERE id = ?", (assessment_id,)).fetchone())
        finally:
            conn.close()

    # =========================================================================
    # 7. FEE ADJUSTMENTS & MAKER-CHECKER WORKFLOW
    # =========================================================================

    @classmethod
    def request_adjustment(cls, payload: FeeAdjustmentRequest, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            inv = conn.execute("SELECT * FROM invoices WHERE id = ?", (payload.invoice_id,)).fetchone()
            if not inv:
                raise HTTPException(status_code=404, detail="Invoice not found.")
            invoice = dict(inv)

            if invoice["status"] in ("Cancelled", "Written Off"):
                raise HTTPException(status_code=400, detail=f"Cannot adjust a {invoice['status']} invoice.")

            cursor = conn.cursor()
            now_str = datetime.now().strftime("%Y%m")
            seq = cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM fee_adjustments").fetchone()[0]
            code = f"HMS-ADJ-{now_str}-{seq:06d}"

            cursor.execute("""
                INSERT INTO fee_adjustments (
                    adjustment_code, invoice_id, student_id, adjustment_type,
                    amount_paise, reason, supporting_document_ref, requested_by_user_id,
                    approval_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Pending')
            """, (
                code,
                payload.invoice_id,
                invoice["student_id"],
                payload.adjustment_type,
                payload.amount_paise,
                payload.reason.strip(),
                payload.supporting_document_ref,
                user_id
            ))
            adj_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM fee_adjustments WHERE id = ?", (adj_id,)).fetchone())
        finally:
            conn.close()

    @classmethod
    def decide_adjustment(cls, adj_id: int, payload: FeeAdjustmentDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            row = cursor.execute("SELECT * FROM fee_adjustments WHERE id = ?", (adj_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Fee adjustment request not found.")
            adj = dict(row)

            if adj["approval_status"] != "Pending":
                raise HTTPException(status_code=400, detail=f"Adjustment is already {adj['approval_status']}.")

            user_id = current_user.get("user_id") or current_user.get("id")
            roles = current_user.get("roles", [])

            # Maker-Checker enforcement: requester cannot approve their own adjustment unless super_admin
            if adj["requested_by_user_id"] == user_id and "super_admin" not in roles:
                raise HTTPException(
                    status_code=403,
                    detail="Maker-Checker Violation: You cannot approve a fee adjustment you requested."
                )

            dec_status = "Approved" if payload.action.lower() == "approved" else "Rejected"
            cursor.execute("""
                UPDATE fee_adjustments
                SET approval_status = ?, approved_by_user_id = ?, decision_date = CURRENT_TIMESTAMP,
                    decision_notes = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dec_status, user_id, payload.decision_notes, adj_id))

            if dec_status == "Approved":
                # Apply discount/adjustment to invoice
                inv = cursor.execute("SELECT * FROM invoices WHERE id = ?", (adj["invoice_id"],)).fetchone()
                if inv:
                    new_discount = (inv["discount_amount_paise"] or 0) + adj["amount_paise"]
                    cursor.execute("""
                        UPDATE invoices
                        SET discount_amount_paise = ?, discount_amount = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (new_discount, round(new_discount / 100.0, 2), adj["invoice_id"]))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM fee_adjustments WHERE id = ?", (adj_id,)).fetchone())
        finally:
            conn.close()

    @classmethod
    def list_adjustments(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        try:
            query = "SELECT * FROM fee_adjustments WHERE 1=1"
            params = []
            if filters:
                if filters.get("invoice_id"):
                    query += " AND invoice_id = ?"
                    params.append(filters["invoice_id"])
                if filters.get("student_id"):
                    query += " AND student_id = ?"
                    params.append(filters["student_id"])
                if filters.get("approval_status"):
                    query += " AND approval_status = ?"
                    params.append(filters["approval_status"])
            query += " ORDER BY id DESC"
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    # =========================================================================
    # 8. PAYMENT ALLOCATION & RECONCILIATION
    # =========================================================================

    @classmethod
    def allocate_payment(cls, payload: PaymentAllocationCreate, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            # Verify payment exists
            pmt_row = cursor.execute("SELECT * FROM payments WHERE id = ?", (payload.payment_id,)).fetchone()
            if not pmt_row:
                raise HTTPException(status_code=404, detail="Payment record not found.")
            pmt = dict(pmt_row)

            payment_total_paise = pmt.get("amount_paise") or int(pmt["amount"] * 100)

            # Check total already allocated for this payment
            allocated_so_far = cursor.execute(
                "SELECT COALESCE(SUM(allocated_amount_paise), 0) FROM payment_allocations WHERE payment_id = ?",
                (payload.payment_id,)
            ).fetchone()[0]

            available_to_allocate = payment_total_paise - allocated_so_far
            if payload.allocated_amount_paise > available_to_allocate:
                raise HTTPException(
                    status_code=400,
                    detail=f"Allocation amount ({payload.allocated_amount_paise} paise) exceeds available unallocated payment balance ({available_to_allocate} paise)."
                )

            # Verify invoice
            inv_row = cursor.execute("SELECT * FROM invoices WHERE id = ?", (payload.invoice_id,)).fetchone()
            if not inv_row:
                raise HTTPException(status_code=404, detail="Invoice not found.")
            inv = dict(inv_row)

            cursor.execute("""
                INSERT INTO payment_allocations (
                    payment_id, invoice_id, installment_id, allocated_amount_paise, allocated_by_user_id
                ) VALUES (?, ?, ?, ?, ?)
            """, (
                payload.payment_id,
                payload.invoice_id,
                payload.installment_id,
                payload.allocated_amount_paise,
                user_id
            ))
            alloc_id = cursor.lastrowid

            # Update invoice paid amount
            current_paid_paise = inv.get("paid_amount_paise") or 0
            new_paid_paise = current_paid_paise + payload.allocated_amount_paise
            net_total_paise = (inv.get("total_amount_paise") or 0) + (inv.get("fine_amount_paise") or 0) - (inv.get("discount_amount_paise") or 0)

            new_status = "Paid" if new_paid_paise >= net_total_paise else "Partially Paid"

            cursor.execute("""
                UPDATE invoices
                SET paid_amount_paise = ?, paid_amount = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_paid_paise, round(new_paid_paise / 100.0, 2), new_status, payload.invoice_id))

            # Update installment if provided
            if payload.installment_id:
                ins = cursor.execute("SELECT * FROM invoice_installments WHERE id = ?", (payload.installment_id,)).fetchone()
                if ins:
                    ins_paid = (ins["amount_paid_paise"] or 0) + payload.allocated_amount_paise
                    ins_status = "Paid" if ins_paid >= ins["amount_due_paise"] else "Partially Paid"
                    cursor.execute("""
                        UPDATE invoice_installments
                        SET amount_paid_paise = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (ins_paid, ins_status, payload.installment_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM payment_allocations WHERE id = ?", (alloc_id,)).fetchone())
        finally:
            conn.close()

    # =========================================================================
    # 9. INVOICE STATUS LIFECYCLE & TRANSITIONS
    # =========================================================================

    @classmethod
    def transition_invoice_status(cls, invoice_id: int, payload: InvoiceStatusUpdateRequest, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            inv = cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
            if not inv:
                raise HTTPException(status_code=404, detail="Invoice not found.")
            invoice = dict(inv)

            old_status = invoice["status"]
            new_status = payload.new_status

            valid_statuses = [
                "Draft", "Generated", "Issued", "Partially Paid", "Paid",
                "Overdue", "Cancelled", "Adjusted", "Written Off"
            ]
            if new_status not in valid_statuses:
                raise HTTPException(status_code=400, detail=f"Invalid invoice status '{new_status}'.")

            # Poka-Yoke: Prevent marking Paid if balance remains > 0
            net_total_paise = (invoice.get("total_amount_paise") or 0) + (invoice.get("fine_amount_paise") or 0) - (invoice.get("discount_amount_paise") or 0)
            paid_paise = invoice.get("paid_amount_paise") or 0
            if new_status == "Paid" and paid_paise < net_total_paise:
                raise HTTPException(
                    status_code=400,
                    detail=f"Cannot transition to 'Paid'. Outstanding balance of {net_total_paise - paid_paise} paise remains."
                )

            if new_status in ("Cancelled", "Written Off") and not payload.reason:
                raise HTTPException(status_code=400, detail=f"Mandatory reason required to mark invoice as {new_status}.")

            cursor.execute("""
                UPDATE invoices SET status = ?, cancellation_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_status, payload.reason or "", invoice_id))

            cursor.execute("""
                INSERT INTO invoice_status_history (
                    invoice_id, previous_status, new_status, change_reason, changed_by_user_id
                ) VALUES (?, ?, ?, ?, ?)
            """, (invoice_id, old_status, new_status, payload.reason, user_id))

            conn.commit()
            return dict(cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone())
        finally:
            conn.close()

    # =========================================================================
    # 10. STUDENT FEE PORTAL & STATEMENT
    # =========================================================================

    @classmethod
    def get_student_portal_summary(cls, student_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            st = conn.execute("SELECT id, student_id, first_name || ' ' || last_name as name FROM students WHERE id = ?", (student_id,)).fetchone()
            if not st:
                raise HTTPException(status_code=404, detail="Student not found.")

            # Invoices
            invoices = conn.execute("""
                SELECT id, invoice_number, issue_date, due_date, status,
                       total_amount_paise, paid_amount_paise, discount_amount_paise, fine_amount_paise
                FROM invoices WHERE student_id = ? ORDER BY id DESC
            """, (student_id,)).fetchall()

            total_invoiced_paise = sum(r["total_amount_paise"] or 0 for r in invoices)
            total_paid_paise = sum(r["paid_amount_paise"] or 0 for r in invoices)
            total_fine_paise = sum(r["fine_amount_paise"] or 0 for r in invoices)
            total_discount_paise = sum(r["discount_amount_paise"] or 0 for r in invoices)

            net_payable_paise = total_invoiced_paise + total_fine_paise - total_discount_paise
            outstanding_paise = max(0, net_payable_paise - total_paid_paise)

            # Active fee assignments
            assignments = conn.execute("""
                SELECT sfa.*, fs.name as fee_structure_name, fs.amount_paise
                FROM student_fee_assignments sfa
                JOIN fee_structures fs ON sfa.fee_structure_id = fs.id
                WHERE sfa.student_id = ? AND sfa.status = 'Active'
            """, (student_id,)).fetchall()

            return {
                "student_id": st["id"],
                "student_code": st["student_id"],
                "student_name": st["name"],
                "total_invoiced_paise": total_invoiced_paise,
                "total_paid_paise": total_paid_paise,
                "total_outstanding_paise": outstanding_paise,
                "total_outstanding_rupees": round(outstanding_paise / 100.0, 2),
                "invoices": [dict(i) for i in invoices],
                "active_fee_assignments": [dict(a) for a in assignments]
            }
        finally:
            conn.close()

    @classmethod
    def get_student_fee_statement(cls, student_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            summary = cls.get_student_portal_summary(student_id)
            # Fetch detailed payment transactions
            payments = conn.execute("""
                SELECT id, payment_reference, invoice_id, amount_paise, payment_method,
                       payment_date, transaction_id, status
                FROM payments WHERE student_id = ? ORDER BY payment_date DESC
            """, (student_id,)).fetchall()
            summary["payment_history"] = [dict(p) for p in payments]
            return summary
        finally:
            conn.close()

    # =========================================================================
    # 11. FINANCIAL CLEARANCE INTEGRATION
    # =========================================================================

    @classmethod
    def check_financial_clearance(cls, student_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            st = conn.execute("SELECT id, student_id, first_name || ' ' || last_name as name FROM students WHERE id = ?", (student_id,)).fetchone()
            if not st:
                raise HTTPException(status_code=404, detail="Student not found.")

            rows = conn.execute("""
                SELECT id, invoice_number, status, total_amount_paise, fine_amount_paise,
                       discount_amount_paise, paid_amount_paise
                FROM invoices
                WHERE student_id = ? AND status IN ('Issued', 'Partially Paid', 'Overdue')
            """, (student_id,)).fetchall()

            total_dues_paise = 0
            pending_invoices = []
            for r in rows:
                net = (r["total_amount_paise"] or 0) + (r["fine_amount_paise"] or 0) - (r["discount_amount_paise"] or 0)
                bal = max(0, net - (r["paid_amount_paise"] or 0))
                if bal > 0:
                    total_dues_paise += bal
                    pending_invoices.append({
                        "invoice_id": r["id"],
                        "invoice_number": r["invoice_number"],
                        "status": r["status"],
                        "unpaid_paise": bal
                    })

            is_cleared = (total_dues_paise == 0)
            return {
                "student_id": st["id"],
                "student_code": st["student_id"],
                "student_name": st["name"],
                "is_debt_free": is_cleared,
                "financial_clearance_status": "Cleared" if is_cleared else "Blocked",
                "total_outstanding_dues_paise": total_dues_paise,
                "total_outstanding_dues_rupees": round(total_dues_paise / 100.0, 2),
                "pending_invoices": pending_invoices
            }
        finally:
            conn.close()

    # =========================================================================
    # 12. REAL-TIME FINANCE DASHBOARD METRICS
    # =========================================================================

    @classmethod
    def get_dashboard_metrics(cls, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            c = conn.cursor()
            total_invoices = c.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
            total_invoiced_paise = c.execute("SELECT COALESCE(SUM(total_amount_paise), 0) FROM invoices WHERE status != 'Cancelled'").fetchone()[0]
            total_collected_paise = c.execute("SELECT COALESCE(SUM(paid_amount_paise), 0) FROM invoices WHERE status != 'Cancelled'").fetchone()[0]
            total_fines_paise = c.execute("SELECT COALESCE(SUM(fine_amount_paise), 0) FROM invoices WHERE status != 'Cancelled'").fetchone()[0]
            total_discounts_paise = c.execute("SELECT COALESCE(SUM(discount_amount_paise), 0) FROM invoices WHERE status != 'Cancelled'").fetchone()[0]

            net_payable = total_invoiced_paise + total_fines_paise - total_discounts_paise
            outstanding_paise = max(0, net_payable - total_collected_paise)

            overdue_paise = c.execute("SELECT COALESCE(SUM(total_amount_paise + fine_amount_paise - discount_amount_paise - paid_amount_paise), 0) FROM invoices WHERE status = 'Overdue'").fetchone()[0]

            paid_invoices = c.execute("SELECT COUNT(*) FROM invoices WHERE status = 'Paid'").fetchone()[0]
            partially_paid = c.execute("SELECT COUNT(*) FROM invoices WHERE status = 'Partially Paid'").fetchone()[0]
            overdue_count = c.execute("SELECT COUNT(*) FROM invoices WHERE status = 'Overdue'").fetchone()[0]
            cancelled_count = c.execute("SELECT COUNT(*) FROM invoices WHERE status = 'Cancelled'").fetchone()[0]

            pending_adjustments = c.execute("SELECT COUNT(*) FROM fee_adjustments WHERE approval_status = 'Pending'").fetchone()[0]
            active_installments = c.execute("SELECT COUNT(*) FROM invoice_installments WHERE status IN ('Scheduled', 'Due')").fetchone()[0]

            return {
                "total_invoices": total_invoices,
                "total_invoiced_paise": total_invoiced_paise,
                "total_invoiced_rupees": round(total_invoiced_paise / 100.0, 2),
                "total_collected_paise": total_collected_paise,
                "total_collected_rupees": round(total_collected_paise / 100.0, 2),
                "total_outstanding_paise": outstanding_paise,
                "total_outstanding_rupees": round(outstanding_paise / 100.0, 2),
                "total_overdue_paise": overdue_paise,
                "total_overdue_rupees": round(overdue_paise / 100.0, 2),
                "invoice_counts_by_status": {
                    "Paid": paid_invoices,
                    "Partially Paid": partially_paid,
                    "Overdue": overdue_count,
                    "Cancelled": cancelled_count
                },
                "pending_adjustments_count": pending_adjustments,
                "active_installments_count": active_installments
            }
        finally:
            conn.close()

    # =========================================================================
    # 13. 18 STANDARD OPERATIONAL REPORTS (JSON & CSV)
    # =========================================================================

    @classmethod
    def get_report(cls, report_type: str, export_format: str = "json") -> Any:
        conn = get_db_connection()
        try:
            c = conn.cursor()
            records = []

            if report_type == "fee_structure_master":
                rows = c.execute("SELECT id, code, name, fee_category, amount_paise, payment_frequency, academic_year, version, approval_status FROM fee_structures").fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "student_fee_assignment":
                rows = c.execute("""
                    SELECT sfa.assignment_code, s.student_id, s.first_name || ' ' || s.last_name as student_name,
                           fs.name as fee_structure_name, sfa.academic_year, sfa.status
                    FROM student_fee_assignments sfa
                    JOIN students s ON sfa.student_id = s.id
                    JOIN fee_structures fs ON sfa.fee_structure_id = fs.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "billing_run":
                rows = c.execute("SELECT run_code, billing_period_id, total_eligible, total_generated, total_skipped, total_billed_paise, status, created_at FROM billing_runs").fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "student_invoice_register":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, s.first_name || ' ' || s.last_name as student_name,
                           inv.issue_date, inv.due_date, inv.total_amount_paise, inv.paid_amount_paise, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "outstanding_dues":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, s.first_name || ' ' || s.last_name as student_name,
                           (inv.total_amount_paise + inv.fine_amount_paise - inv.discount_amount_paise - inv.paid_amount_paise) as balance_paise,
                           inv.due_date, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    WHERE inv.status IN ('Issued', 'Partially Paid', 'Overdue')
                """).fetchall()
                records = [dict(r) for r in rows if r["balance_paise"] > 0]

            elif report_type == "overdue_invoice":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, s.first_name || ' ' || s.last_name as student_name,
                           inv.due_date, inv.fine_amount_paise, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    WHERE inv.status = 'Overdue'
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "installment_schedule":
                rows = c.execute("""
                    SELECT ins.installment_reference, inv.invoice_number, s.student_id,
                           ins.installment_number, ins.due_date, ins.amount_due_paise, ins.amount_paid_paise, ins.status
                    FROM invoice_installments ins
                    JOIN invoices inv ON ins.invoice_id = inv.id
                    JOIN students s ON ins.student_id = s.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "partial_payment":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, inv.total_amount_paise, inv.paid_amount_paise,
                           (inv.total_amount_paise - inv.paid_amount_paise) as remaining_paise
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    WHERE inv.status = 'Partially Paid'
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "late_fee_assessment":
                rows = c.execute("""
                    SELECT lfa.assessment_code, inv.invoice_number, s.student_id, lfa.assessed_date,
                           lfa.days_overdue, lfa.amount_paise, lfa.status
                    FROM late_fee_assessments lfa
                    JOIN invoices inv ON lfa.invoice_id = inv.id
                    JOIN students s ON lfa.student_id = s.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "discount_and_adjustment":
                rows = c.execute("""
                    SELECT adj.adjustment_code, inv.invoice_number, s.student_id, adj.adjustment_type,
                           adj.amount_paise, adj.reason, adj.approval_status
                    FROM fee_adjustments adj
                    JOIN invoices inv ON adj.invoice_id = inv.id
                    JOIN students s ON adj.student_id = s.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "payment_allocation":
                rows = c.execute("""
                    SELECT pa.id, p.payment_reference, inv.invoice_number, pa.allocated_amount_paise, pa.allocation_date
                    FROM payment_allocations pa
                    JOIN payments p ON pa.payment_id = p.id
                    JOIN invoices inv ON pa.invoice_id = inv.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "student_fee_statement":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, inv.issue_date, inv.due_date,
                           inv.total_amount_paise, inv.paid_amount_paise, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "hostel_billing":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, fs.name as fee_structure_name,
                           inv.total_amount_paise, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    JOIN fee_structures fs ON inv.fee_structure_id = fs.id
                    WHERE fs.fee_category LIKE '%Hostel%'
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "mess_billing":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, fs.name as fee_structure_name,
                           inv.total_amount_paise, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    JOIN fee_structures fs ON inv.fee_structure_id = fs.id
                    WHERE fs.fee_category LIKE '%Mess%'
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "admission_fee":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, fs.name as fee_structure_name,
                           inv.total_amount_paise, inv.status
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    JOIN fee_structures fs ON inv.fee_structure_id = fs.id
                    WHERE fs.fee_category LIKE '%Admission%'
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "financial_clearance":
                rows = c.execute("""
                    SELECT s.student_id, s.first_name || ' ' || s.last_name as student_name,
                           COUNT(inv.id) as pending_invoice_count,
                           COALESCE(SUM(inv.total_amount_paise + inv.fine_amount_paise - inv.discount_amount_paise - inv.paid_amount_paise), 0) as total_dues_paise
                    FROM students s
                    LEFT JOIN invoices inv ON s.id = inv.student_id AND inv.status IN ('Issued', 'Partially Paid', 'Overdue')
                    WHERE s.status = 'Active'
                    GROUP BY s.id
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "cancelled_invoice":
                rows = c.execute("""
                    SELECT inv.invoice_number, s.student_id, inv.total_amount_paise, inv.cancellation_reason, inv.updated_at
                    FROM invoices inv
                    JOIN students s ON inv.student_id = s.id
                    WHERE inv.status = 'Cancelled'
                """).fetchall()
                records = [dict(r) for r in rows]

            elif report_type == "collection_summary":
                rows = c.execute("""
                    SELECT payment_method, COUNT(*) as transaction_count,
                           COALESCE(SUM(amount_paise), 0) as total_collected_paise
                    FROM payments
                    WHERE status = 'Verified'
                    GROUP BY payment_method
                """).fetchall()
                records = [dict(r) for r in rows]

            else:
                raise HTTPException(status_code=400, detail=f"Unknown report type '{report_type}'.")

            if export_format.lower() == "csv":
                output = io.StringIO()
                if records:
                    fieldnames = list(records[0].keys())
                    writer = csv.DictWriter(output, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(records)
                else:
                    output.write("No data available\n")
                return output.getvalue()

            return {
                "report_type": report_type,
                "generated_at": datetime.now().isoformat(),
                "total_records": len(records),
                "records": records
            }
        finally:
            conn.close()
