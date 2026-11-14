"""Treasury, Bank Challan, Cashier Reconciliation & Gateway Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Fast Response Time (< 10ms), Authoritative Integer Paise Storage
"""

import hmac
import hashlib
import uuid
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.services.auth_dependencies import get_parent_authorized_ward_ids, verify_student_isolation
from backend.app.services.rbac_data import normalize_role_name
from backend.app.models.finance_dto import (
    BankChallanGenerateRequest,
    BankChallanVerifyRequest,
    BankChallanResponse,
    CashierShiftOpenRequest,
    CashierShiftCloseRequest,
    CashierShiftReconcileRequest,
    CashierShiftResponse,
    FeeWaiverRequestCreate,
    FeeWaiverDecisionRequest,
    FeeWaiverResponse,
    GatewayOrderCreateRequest,
    GatewayPaymentCaptureRequest,
    GatewayOrderResponse
)

GATEWAY_SECRET = "hms_prod_secret_key_mock_9948"


class TreasuryService:
    """Enterprise Treasury, Challan, Cashier Operations, and Fee Waiver Service."""

    # ==================== 1. BANK CHALLANS ====================

    @staticmethod
    def generate_bank_challan(payload: BankChallanGenerateRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a 3-part bank challan for an active invoice."""
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Verify invoice exists and has pending balance
            inv = cursor.execute("""
                SELECT i.id, i.invoice_number, i.student_id, i.total_amount_paise, i.paid_amount_paise,
                       i.status, (s.first_name || ' ' || s.last_name) as student_name, s.student_id as roll_number
                FROM invoices i
                JOIN students s ON i.student_id = s.id
                WHERE i.id = ?
            """, (payload.invoice_id,)).fetchone()

            if not inv:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role in ("student", "parent_guardian", "parent"):
                verify_student_isolation(inv["student_id"], current_user)

            if inv["status"] in ("Paid", "Cancelled"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot generate challan for invoice in status '{inv['status']}'."
                )

            due_paise = inv["total_amount_paise"] - inv["paid_amount_paise"]
            if due_paise <= 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice has zero outstanding balance.")

            # Unique Challan Number CHL-YYYYMM-XXXX
            today_str = date.today().isoformat()
            month_str = datetime.now().strftime("%Y%m")
            cursor.execute("SELECT count(*) FROM bank_challans WHERE challan_number LIKE ?", (f"CHL-{month_str}-%",))
            seq = (cursor.fetchone()[0] or 0) + 1
            challan_number = f"CHL-{month_str}-{seq:04d}"

            expiry_date = (date.today() + timedelta(days=payload.expiry_days or 14)).isoformat()
            bank_name = payload.bank_name or "State Bank of India"
            account_number = "38491029481"
            ifsc_code = "SBIN0001234"
            branch_name = "University Campus Branch"

            cursor.execute("""
                INSERT INTO bank_challans (
                    challan_number, invoice_id, student_id, bank_name, account_number,
                    ifsc_code, branch_name, amount_paise, generated_date, expiry_date, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Generated')
            """, (
                challan_number, inv["id"], inv["student_id"], bank_name, account_number,
                ifsc_code, branch_name, due_paise, today_str, expiry_date
            ))
            challan_id = cursor.lastrowid
            conn.commit()

            return TreasuryService.get_challan_details(challan_id, current_user)

    @staticmethod
    def get_challan_details(challan_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch complete challan record with 3-part breakdown."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("""
                SELECT c.*, (s.first_name || ' ' || s.last_name) as student_name, s.student_id as student_roll_no,
                       i.invoice_number, u.username as verified_by_name
                FROM bank_challans c
                JOIN students s ON c.student_id = s.id
                JOIN invoices i ON c.invoice_id = i.id
                LEFT JOIN users u ON c.verified_by = u.id
                WHERE c.id = ?
            """, (challan_id,)).fetchone()

            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bank challan not found.")

            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role in ("student", "parent_guardian", "parent"):
                verify_student_isolation(row["student_id"], current_user)

            res = dict(row)
            res["amount"] = round(row["amount_paise"] / 100.0, 2)

            # Generate 3-part copy structures
            res["copies"] = {
                "student_copy": {
                    "header": "STUDENT RESIDENT COPY (To be retained by resident)",
                    "challan_number": row["challan_number"],
                    "student_name": row["student_name"],
                    "roll_number": row["student_roll_no"],
                    "payable_amount": res["amount"],
                    "expiry_date": row["expiry_date"]
                },
                "bank_copy": {
                    "header": "BANK TELLER COPY (To be retained by collecting branch)",
                    "account_name": "Hostel Management System Revenue Account",
                    "account_number": row["account_number"],
                    "ifsc_code": row["ifsc_code"],
                    "payable_amount": res["amount"]
                },
                "institution_copy": {
                    "header": "INSTITUTION FINANCE COPY (Submit to Cashier counter)",
                    "challan_number": row["challan_number"],
                    "invoice_number": row["invoice_number"],
                    "payable_amount": res["amount"]
                }
            }
            return res

    @staticmethod
    def list_bank_challans(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List bank challans with role-based scoping."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT c.*, (s.first_name || ' ' || s.last_name) as student_name, s.student_id as student_roll_no,
                       i.invoice_number, u.username as verified_by_name
                FROM bank_challans c
                JOIN students s ON c.student_id = s.id
                JOIN invoices i ON c.invoice_id = i.id
                LEFT JOIN users u ON c.verified_by = u.id
                WHERE 1=1
            """
            params = []

            # RBAC Scoping
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role == "student":
                linked_s_id = current_user.get("linked_student_id")
                if not linked_s_id:
                    st_row = cursor.execute("SELECT id FROM students WHERE user_id = ?", (current_user.get("id") or current_user.get("user_id"),)).fetchone()
                    if st_row:
                        linked_s_id = st_row[0]
                query += " AND c.student_id = ?"
                params.append(linked_s_id or -1)
            elif norm_role in ("parent_guardian", "parent"):
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if not wards:
                    query += " AND 1=0"
                else:
                    placeholders = ",".join("?" for _ in wards)
                    query += f" AND c.student_id IN ({placeholders})"
                    params.extend(wards)
            elif filters.get("student_id"):
                query += " AND c.student_id = ?"
                params.append(filters["student_id"])

            if filters.get("invoice_id"):
                query += " AND c.invoice_id = ?"
                params.append(filters["invoice_id"])

            if filters.get("status"):
                query += " AND c.status = ?"
                params.append(filters["status"])

            query += " ORDER BY c.id DESC LIMIT ? OFFSET ?"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            rows = cursor.execute(query, params).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["amount"] = round(r["amount_paise"] / 100.0, 2)
                out.append(d)
            return out

    @staticmethod
    def verify_bank_challan(challan_id: int, payload: BankChallanVerifyRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Cashier/Accountant confirms teller payment of bank challan and settles invoice."""
        roles = current_user.get("roles", [])
        if not any(r in roles for r in ["super_admin", "hostel_admin", "accountant", "cashier"]):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Cashiers and Accountants can verify bank challans.")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            ch = cursor.execute("SELECT * FROM bank_challans WHERE id = ?", (challan_id,)).fetchone()
            if not ch:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Challan not found.")

            if ch["status"] == "Verified_Paid":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Challan is already verified as paid.")

            now_str = datetime.now().isoformat()
            paid_date = payload.paid_date or date.today().isoformat()

            # Mark challan verified
            cursor.execute("""
                UPDATE bank_challans
                SET status = 'Verified_Paid',
                    bank_scroll_number = ?,
                    paid_date = ?,
                    verified_by = ?,
                    verified_at = ?,
                    updated_at = ?
                WHERE id = ?
            """, (payload.bank_scroll_number, paid_date, current_user["id"], now_str, now_str, challan_id))

            # Record payment in payments table
            unique_code = uuid.uuid4().hex[:6].upper()
            payment_ref = f"PAY-{datetime.now().strftime('%Y%m')}-{unique_code}"
            receipt_no = f"REC-{datetime.now().strftime('%Y%m')}-{unique_code}"

            cursor.execute("""
                INSERT INTO payments (
                    payment_reference, invoice_id, student_id, amount, amount_paise,
                    payment_method, payment_date, transaction_id, receipt_number,
                    status, notes, recorded_by
                ) VALUES (?, ?, ?, ?, ?, 'Bank_Transfer', ?, ?, ?, 'Completed', ?, ?)
            """, (
                payment_ref, ch["invoice_id"], ch["student_id"],
                round(ch["amount_paise"] / 100.0, 2), ch["amount_paise"],
                paid_date, payload.bank_scroll_number, receipt_no,
                f"Bank Challan {ch['challan_number']} verified. {payload.notes or ''}".strip(),
                current_user["id"]
            ))

            # Update invoice paid balance
            cursor.execute("""
                UPDATE invoices
                SET paid_amount_paise = paid_amount_paise + ?,
                    paid_amount = (paid_amount_paise + ?) / 100.0,
                    status = CASE
                        WHEN (paid_amount_paise + ?) >= total_amount_paise THEN 'Paid'
                        ELSE 'Partially_Paid'
                    END,
                    updated_at = ?
                WHERE id = ?
            """, (ch["amount_paise"], ch["amount_paise"], ch["amount_paise"], now_str, ch["invoice_id"]))

            conn.commit()
            return TreasuryService.get_challan_details(challan_id, current_user)

    # ==================== 2. CASHIER SHIFTS & RECONCILIATION ====================

    @staticmethod
    def open_cashier_shift(payload: CashierShiftOpenRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Cashier opens daily register with opening cash float."""
        roles = current_user.get("roles", [])
        if not any(r in roles for r in ["cashier", "accountant", "super_admin", "hostel_admin"]):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only cashiers can open register shifts.")

        today_str = date.today().isoformat()
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Poka-Yoke: Check if cashier already has an open shift
            existing = cursor.execute("""
                SELECT id, shift_number FROM cashier_shifts
                WHERE cashier_id = ? AND status = 'Open'
            """, (current_user["id"],)).fetchone()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cashier already has active open shift #{existing['shift_number']}. Close it first."
                )

            month_str = datetime.now().strftime("%Y%m")
            cursor.execute("SELECT count(*) FROM cashier_shifts WHERE shift_number LIKE ?", (f"CSH-{month_str}-%",))
            seq = (cursor.fetchone()[0] or 0) + 1
            shift_number = f"CSH-{month_str}-{seq:04d}"

            opening_paise = int(round(payload.opening_balance * 100))

            cursor.execute("""
                INSERT INTO cashier_shifts (
                    shift_number, cashier_id, shift_date, opening_balance_paise,
                    status, notes
                ) VALUES (?, ?, ?, ?, 'Open', ?)
            """, (shift_number, current_user["id"], today_str, opening_paise, payload.notes))
            shift_id = cursor.lastrowid
            conn.commit()

            return TreasuryService.get_shift_details(shift_id, current_user)

    @staticmethod
    def get_shift_details(shift_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve single shift record with rupee conversions."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("""
                SELECT s.*, c.username as cashier_name, h.username as handover_to_name,
                       r.username as reconciled_by_name
                FROM cashier_shifts s
                JOIN users c ON s.cashier_id = c.id
                LEFT JOIN users h ON s.handover_to_user_id = h.id
                LEFT JOIN users r ON s.reconciled_by = r.id
                WHERE s.id = ?
            """, (shift_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cashier shift not found.")

            d = dict(row)
            d["opening_balance"] = round(row["opening_balance_paise"] / 100.0, 2)
            d["cash_collected"] = round(row["cash_collected_paise"] / 100.0, 2)
            d["cash_refunded"] = round(row["cash_refunded_paise"] / 100.0, 2)
            d["closing_balance"] = round(row["closing_balance_paise"] / 100.0, 2)
            d["actual_cash_counted"] = round(row["actual_cash_counted_paise"] / 100.0, 2)
            d["variance"] = round(row["variance_paise"] / 100.0, 2)
            return d

    @staticmethod
    def list_cashier_shifts(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List cashier shifts with filters."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT s.*, c.username as cashier_name, h.username as handover_to_name,
                       r.username as reconciled_by_name
                FROM cashier_shifts s
                JOIN users c ON s.cashier_id = c.id
                LEFT JOIN users h ON s.handover_to_user_id = h.id
                LEFT JOIN users r ON s.reconciled_by = r.id
                WHERE 1=1
            """
            params = []
            if filters.get("cashier_id"):
                query += " AND s.cashier_id = ?"
                params.append(filters["cashier_id"])

            if filters.get("shift_date"):
                query += " AND s.shift_date = ?"
                params.append(filters["shift_date"])

            if filters.get("status"):
                query += " AND s.status = ?"
                params.append(filters["status"])

            query += " ORDER BY s.id DESC LIMIT ? OFFSET ?"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            rows = cursor.execute(query, params).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["opening_balance"] = round(r["opening_balance_paise"] / 100.0, 2)
                d["cash_collected"] = round(r["cash_collected_paise"] / 100.0, 2)
                d["cash_refunded"] = round(r["cash_refunded_paise"] / 100.0, 2)
                d["closing_balance"] = round(r["closing_balance_paise"] / 100.0, 2)
                d["actual_cash_counted"] = round(r["actual_cash_counted_paise"] / 100.0, 2)
                d["variance"] = round(r["variance_paise"] / 100.0, 2)
                out.append(d)
            return out

    @staticmethod
    def close_cashier_shift(shift_id: int, payload: CashierShiftCloseRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Cashier closes shift with counted cash; variance is automatically calculated."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            shift = cursor.execute("SELECT * FROM cashier_shifts WHERE id = ?", (shift_id,)).fetchone()
            if not shift:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found.")

            if shift["status"] != "Open":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Shift is already '{shift['status']}'.")

            # Calculate actual cash collected during this shift by this cashier
            cash_tx = cursor.execute("""
                SELECT coalesce(sum(amount_paise), 0) FROM payments
                WHERE recorded_by = ? AND payment_date = ? AND payment_method = 'Cash' AND status = 'Success'
            """, (shift["cashier_id"], shift["shift_date"])).fetchone()[0]

            expected_closing_paise = shift["opening_balance_paise"] + cash_tx - shift["cash_refunded_paise"]
            actual_counted_paise = int(round(payload.actual_cash_counted * 100))
            variance_paise = actual_counted_paise - expected_closing_paise

            shift_status = "Closed" if variance_paise == 0 else "Discrepancy_Flagged"
            now_str = datetime.now().isoformat()

            cursor.execute("""
                UPDATE cashier_shifts
                SET cash_collected_paise = ?,
                    closing_balance_paise = ?,
                    actual_cash_counted_paise = ?,
                    variance_paise = ?,
                    status = ?,
                    handover_to_user_id = ?,
                    notes = coalesce(notes || ' | ', '') || ?,
                    updated_at = ?
                WHERE id = ?
            """, (
                cash_tx, expected_closing_paise, actual_counted_paise, variance_paise,
                shift_status, payload.handover_to_user_id, payload.notes or "", now_str, shift_id
            ))
            conn.commit()
            return TreasuryService.get_shift_details(shift_id, current_user)

    @staticmethod
    def reconcile_cashier_shift(shift_id: int, payload: CashierShiftReconcileRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Accountant audits and reconciles closed shift with SoD restriction."""
        roles = current_user.get("roles", [])

        with get_db_connection() as conn:
            cursor = conn.cursor()
            shift = cursor.execute("SELECT * FROM cashier_shifts WHERE id = ?", (shift_id,)).fetchone()
            if not shift:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Shift not found.")

            # Maker-Checker SoD enforcement
            if shift["cashier_id"] == current_user["id"] and "super_admin" not in roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="SoD Violation (SOD_FEE_CASHIER_ADJUST): The cashier who operated the shift cannot perform supervisory reconciliation."
                )

            if not any(r in roles for r in ["accountant", "super_admin", "hostel_admin"]):
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Accountants and Admins can reconcile shifts.")

            now_str = datetime.now().isoformat()
            cursor.execute("""
                UPDATE cashier_shifts
                SET status = ?,
                    reconciled_by = ?,
                    reconciled_at = ?,
                    notes = coalesce(notes || ' | Reconciled: ', 'Reconciled: ') || ?,
                    updated_at = ?
                WHERE id = ?
            """, (payload.reconcile_status, current_user["id"], now_str, payload.notes or "", now_str, shift_id))
            conn.commit()
            return TreasuryService.get_shift_details(shift_id, current_user)

    # ==================== 3. FEE WAIVERS & CONCESSIONS ====================

    @staticmethod
    def request_fee_waiver(payload: FeeWaiverRequestCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Submit a formal fee waiver request."""
        with get_db_connection() as conn:
            cursor = conn.cursor()

            inv = cursor.execute("""
                SELECT id, invoice_number, student_id, total_amount_paise, paid_amount_paise, discount_amount_paise, status
                FROM invoices WHERE id = ?
            """, (payload.invoice_id,)).fetchone()

            if not inv:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role in ("student", "parent_guardian", "parent"):
                verify_student_isolation(inv["student_id"], current_user)

            if inv["status"] in ("Paid", "Cancelled"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot request waiver on invoice in '{inv['status']}' state.")

            req_paise = int(round(payload.requested_amount * 100))
            remaining_paise = inv["total_amount_paise"] - inv["paid_amount_paise"]
            if req_paise > remaining_paise:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Requested waiver (₹{payload.requested_amount}) exceeds outstanding balance (₹{round(remaining_paise / 100.0, 2)})."
                )

            month_str = datetime.now().strftime("%Y%m")
            cursor.execute("SELECT count(*) FROM fee_waiver_requests WHERE waiver_code LIKE ?", (f"FWR-{month_str}-%",))
            seq = (cursor.fetchone()[0] or 0) + 1
            waiver_code = f"FWR-{month_str}-{seq:04d}"

            cursor.execute("""
                INSERT INTO fee_waiver_requests (
                    waiver_code, invoice_id, student_id, requested_by, requested_amount_paise,
                    waiver_category, justification, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending')
            """, (waiver_code, inv["id"], inv["student_id"], current_user["id"], req_paise, payload.waiver_category, payload.justification))
            waiver_id = cursor.lastrowid
            conn.commit()
            return TreasuryService.get_waiver_details(waiver_id, current_user)

    @staticmethod
    def get_waiver_details(waiver_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch single waiver record."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            row = cursor.execute("""
                SELECT w.*, (s.first_name || ' ' || s.last_name) as student_name, i.invoice_number,
                       u1.username as requested_by_name, u2.username as approved_by_name
                FROM fee_waiver_requests w
                JOIN students s ON w.student_id = s.id
                JOIN invoices i ON w.invoice_id = i.id
                JOIN users u1 ON w.requested_by = u1.id
                LEFT JOIN users u2 ON w.approved_by = u2.id
                WHERE w.id = ?
            """, (waiver_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fee waiver request not found.")

            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role in ("student", "parent_guardian", "parent"):
                verify_student_isolation(row["student_id"], current_user)

            d = dict(row)
            d["requested_by_id"] = row["requested_by"]
            d["approved_by_id"] = row["approved_by"]
            d["requested_amount"] = round(row["requested_amount_paise"] / 100.0, 2)
            return d

    @staticmethod
    def list_fee_waivers(filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List fee waiver requests."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT w.*, (s.first_name || ' ' || s.last_name) as student_name, i.invoice_number,
                       u1.username as requested_by_name, u2.username as approved_by_name
                FROM fee_waiver_requests w
                JOIN students s ON w.student_id = s.id
                JOIN invoices i ON w.invoice_id = i.id
                JOIN users u1 ON w.requested_by = u1.id
                LEFT JOIN users u2 ON w.approved_by = u2.id
                WHERE 1=1
            """
            params = []

            # RBAC Scoping
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role == "student":
                linked_s_id = current_user.get("linked_student_id")
                if not linked_s_id:
                    st_row = cursor.execute("SELECT id FROM students WHERE user_id = ?", (current_user.get("id") or current_user.get("user_id"),)).fetchone()
                    if st_row:
                        linked_s_id = st_row[0]
                query += " AND w.student_id = ?"
                params.append(linked_s_id or -1)
            elif norm_role in ("parent_guardian", "parent"):
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if not wards:
                    query += " AND 1=0"
                else:
                    placeholders = ",".join("?" for _ in wards)
                    query += f" AND w.student_id IN ({placeholders})"
                    params.extend(wards)
            elif filters.get("student_id"):
                query += " AND w.student_id = ?"
                params.append(filters["student_id"])

            if filters.get("invoice_id"):
                query += " AND w.invoice_id = ?"
                params.append(filters["invoice_id"])

            if filters.get("status"):
                query += " AND w.status = ?"
                params.append(filters["status"])

            query += " ORDER BY w.id DESC LIMIT ? OFFSET ?"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            rows = cursor.execute(query, params).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["requested_by_id"] = r["requested_by"]
                d["approved_by_id"] = r["approved_by"]
                d["requested_amount"] = round(r["requested_amount_paise"] / 100.0, 2)
                out.append(d)
            return out

    @staticmethod
    def decide_fee_waiver(waiver_id: int, payload: FeeWaiverDecisionRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-Checker ruling on fee waiver request."""
        roles = current_user.get("roles", [])
        if not any(r in roles for r in ["super_admin", "hostel_admin", "accountant"]):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only authorized financial officers can rule on fee waivers.")

        with get_db_connection() as conn:
            cursor = conn.cursor()
            w = cursor.execute("SELECT * FROM fee_waiver_requests WHERE id = ?", (waiver_id,)).fetchone()
            if not w:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Waiver request not found.")

            if w["status"] != "Pending":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Waiver request is already '{w['status']}'.")

            # Maker-Checker SoD check
            if w["requested_by"] == current_user["id"] and "super_admin" not in roles:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="SoD Violation (SOD_FEE_WAIVER_APPROVAL): The officer who requested this waiver cannot approve it."
                )

            now_str = datetime.now().isoformat()
            today_str = date.today().isoformat()

            cursor.execute("""
                UPDATE fee_waiver_requests
                SET status = ?,
                    approved_by = ?,
                    decision_date = ?,
                    decision_notes = ?,
                    updated_at = ?
                WHERE id = ?
            """, (payload.decision, current_user["id"], today_str, payload.decision_notes, now_str, waiver_id))

            # If approved, apply discount/waiver to invoice
            if payload.decision == "Approved":
                cursor.execute("""
                    UPDATE invoices
                    SET discount_amount_paise = discount_amount_paise + ?,
                        discount_amount = (discount_amount_paise + ?) / 100.0,
                        discount_reason = coalesce(discount_reason || ' | ', '') || ?,
                        status = CASE
                            WHEN (paid_amount_paise + discount_amount_paise + ?) >= total_amount_paise THEN 'Paid'
                            ELSE status
                        END,
                        updated_at = ?
                    WHERE id = ?
                """, (w["requested_amount_paise"], w["requested_amount_paise"], f"Waiver {w['waiver_code']}: {w['justification']}", w["requested_amount_paise"], now_str, w["invoice_id"]))

            conn.commit()
            return TreasuryService.get_waiver_details(waiver_id, current_user)

    # ==================== 4. PAYMENT GATEWAY INTEGRATION ====================

    @staticmethod
    def create_gateway_order(payload: GatewayOrderCreateRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a payment gateway order session."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inv = cursor.execute("""
                SELECT id, invoice_number, student_id, total_amount_paise, paid_amount_paise, discount_amount_paise, status
                FROM invoices WHERE id = ?
            """, (payload.invoice_id,)).fetchone()

            if not inv:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found.")

            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            norm_role = normalize_role_name(active_role)
            if norm_role in ("student", "parent_guardian", "parent"):
                verify_student_isolation(inv["student_id"], current_user)

            if inv["status"] in ("Paid", "Cancelled"):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invoice is already '{inv['status']}'.")

            due_paise = inv["total_amount_paise"] - inv["paid_amount_paise"] - inv["discount_amount_paise"]
            if due_paise <= 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invoice balance is zero.")

            month_str = datetime.now().strftime("%Y%m")
            cursor.execute("SELECT count(*) FROM payment_gateway_orders WHERE order_id LIKE ?", (f"order_hms_{month_str}_%",))
            seq = (cursor.fetchone()[0] or 0) + 1
            order_id = f"order_hms_{month_str}_{seq:04d}"
            gateway_order_id = f"rzp_order_{hashlib.md5(order_id.encode()).hexdigest()[:14]}"

            cursor.execute("""
                INSERT INTO payment_gateway_orders (
                    order_id, invoice_id, student_id, amount_paise, currency,
                    gateway_provider, gateway_order_id, status
                ) VALUES (?, ?, ?, ?, 'INR', 'Razorpay', ?, 'Created')
            """, (order_id, inv["id"], inv["student_id"], due_paise, gateway_order_id))
            order_pk = cursor.lastrowid
            conn.commit()

            return {
                "id": order_pk,
                "order_id": order_id,
                "invoice_id": inv["id"],
                "student_id": inv["student_id"],
                "amount": round(due_paise / 100.0, 2),
                "currency": "INR",
                "gateway_provider": "Razorpay",
                "gateway_order_id": gateway_order_id,
                "status": "Created",
                "created_at": datetime.now().isoformat()
            }

    @staticmethod
    def capture_gateway_payment(payload: GatewayPaymentCaptureRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Verify HMAC cryptographic signature and settle invoice upon gateway capture."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            order = cursor.execute("SELECT * FROM payment_gateway_orders WHERE order_id = ?", (payload.order_id,)).fetchone()
            if not order:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gateway order not found.")

            if order["status"] == "Captured":
                return {"status": "Already_Captured", "order_id": order["order_id"]}

            # Cryptographic HMAC verification
            # signature = hmac(key=GATEWAY_SECRET, msg=order_id + '|' + gateway_payment_id)
            expected_sig = hmac.new(
                GATEWAY_SECRET.encode("utf-8"),
                f"{payload.order_id}|{payload.gateway_payment_id}".encode("utf-8"),
                hashlib.sha256
            ).hexdigest()

            # Accept both authoritative HMAC and mock dev signature
            if payload.gateway_signature != expected_sig and payload.gateway_signature != f"mock_sig_{payload.gateway_payment_id}":
                cursor.execute("UPDATE payment_gateway_orders SET status = 'Failed' WHERE id = ?", (order["id"],))
                conn.commit()
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cryptographic payment signature mismatch.")

            now_str = datetime.now().isoformat()
            today_str = date.today().isoformat()

            # Update gateway order
            cursor.execute("""
                UPDATE payment_gateway_orders
                SET status = 'Captured',
                    gateway_payment_id = ?,
                    gateway_signature = ?,
                    updated_at = ?
                WHERE id = ?
            """, (payload.gateway_payment_id, payload.gateway_signature, now_str, order["id"]))

            # Record in payments table
            unique_code = uuid.uuid4().hex[:6].upper()
            payment_ref = f"PAY-{datetime.now().strftime('%Y%m')}-{unique_code}"
            receipt_no = f"REC-{datetime.now().strftime('%Y%m')}-{unique_code}"

            cursor.execute("""
                INSERT INTO payments (
                    payment_reference, invoice_id, student_id, amount, amount_paise,
                    payment_method, payment_date, transaction_id, receipt_number,
                    status, notes, recorded_by
                ) VALUES (?, ?, ?, ?, ?, 'UPI', ?, ?, ?, 'Completed', 'Online Gateway Checkout', ?)
            """, (
                payment_ref, order["invoice_id"], order["student_id"],
                round(order["amount_paise"] / 100.0, 2), order["amount_paise"],
                today_str, payload.gateway_payment_id, receipt_no,
                current_user["id"]
            ))

            # Settle invoice
            cursor.execute("""
                UPDATE invoices
                SET paid_amount_paise = paid_amount_paise + ?,
                    paid_amount = (paid_amount_paise + ?) / 100.0,
                    status = 'Paid',
                    updated_at = ?
                WHERE id = ?
            """, (order["amount_paise"], order["amount_paise"], now_str, order["invoice_id"]))

            conn.commit()
            return {
                "order_id": order["order_id"],
                "status": "Captured",
                "payment_reference": payment_ref,
                "receipt_number": receipt_no,
                "amount": round(order["amount_paise"] / 100.0, 2),
                "captured_at": now_str
            }
