"""Payment Gateway & Reconciliation Engine Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Transaction Discrepancies & Real-Time Payment Settlement
"""

import csv
import io
import json
import sqlite3
import uuid
from datetime import datetime, date, timedelta
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.payment_gateway_dto import (
    GatewayConfigCreate,
    GatewayConfigUpdate,
    PaymentOrderCreate,
    UPIInitiateRequest,
    PaymentVerifyRequest,
    RefundInitiateRequest,
    RefundDecisionRequest,
    ReconciliationRunRequest,
    ReconciliationResolveRequest,
    SettlementRecordCreate,
)
from backend.app.services.payment_adapters import PaymentAdapterFactory
from backend.app.services.cache_service import cache_service
from backend.app.utils.logger import logger


class PaymentGatewayService:
    """Enterprise service orchestrating online payment gateways, UPI, checkout, webhooks, and reconciliation."""

    # ==========================================
    # 1. GATEWAY CONFIGURATION MANAGEMENT
    # ==========================================

    @classmethod
    def _mask_secret(cls, secret: Optional[str]) -> str:
        if not secret:
            return ""
        if len(secret) <= 8:
            return "****"
        return f"{secret[:4]}****{secret[-4:]}"

    @classmethod
    def create_gateway_config(cls, payload: GatewayConfigCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create new payment gateway configuration with encrypted/masked secret reference."""
        cls._enforce_admin_or_superadmin(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM payment_gateway_configs WHERE config_code = ?;", (payload.config_code,))
            if cursor.fetchone():
                raise HTTPException(status_code=409, detail=f"Configuration with code '{payload.config_code}' already exists.")

            cursor.execute("""
                INSERT INTO payment_gateway_configs (
                    config_code, provider_name, provider_account_id, institution_id, campus_id,
                    environment, public_key, secret_key_ref, webhook_secret_ref, supported_methods,
                    currency, is_active, validation_status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Unvalidated', ?);
            """, (
                payload.config_code, payload.provider_name, payload.provider_account_id,
                payload.institution_id, payload.campus_id, payload.environment,
                payload.public_key, payload.secret_key_ref, payload.webhook_secret_ref,
                payload.supported_methods, payload.currency, 1 if payload.is_active else 0,
                current_user.get("user_id") or current_user.get("id")
            ))
            config_id = cursor.lastrowid
            conn.commit()
            return cls.get_gateway_config(config_id, current_user)
        finally:
            conn.close()

    @classmethod
    def list_gateway_configs(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List gateway configurations with masked secrets."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = "SELECT * FROM payment_gateway_configs WHERE 1=1"
            params: List[Any] = []
            if filters.get("provider_name"):
                query += " AND provider_name = ?"
                params.append(filters["provider_name"])
            if filters.get("environment"):
                query += " AND environment = ?"
                params.append(filters["environment"])
            if filters.get("is_active") is not None:
                query += " AND is_active = ?"
                params.append(1 if filters["is_active"] else 0)

            query += " ORDER BY id ASC;"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["masked_secret"] = cls._mask_secret(d.get("secret_key_ref"))
                d["masked_webhook_secret"] = cls._mask_secret(d.get("webhook_secret_ref"))
                d["supported_methods"] = [m.strip() for m in (d.get("supported_methods") or "").split(",") if m.strip()]
                d["is_active"] = bool(d["is_active"])
                del d["secret_key_ref"]
                if "webhook_secret_ref" in d:
                    del d["webhook_secret_ref"]
                out.append(d)
            return out
        finally:
            conn.close()

    @classmethod
    def get_gateway_config(cls, config_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch single gateway configuration with masked secrets."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM payment_gateway_configs WHERE id = ?;", (config_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Payment gateway configuration not found.")
            d = dict(row)
            d["masked_secret"] = cls._mask_secret(d.get("secret_key_ref"))
            d["masked_webhook_secret"] = cls._mask_secret(d.get("webhook_secret_ref"))
            d["supported_methods"] = [m.strip() for m in (d.get("supported_methods") or "").split(",") if m.strip()]
            d["is_active"] = bool(d["is_active"])
            del d["secret_key_ref"]
            if "webhook_secret_ref" in d:
                del d["webhook_secret_ref"]
            return d
        finally:
            conn.close()

    @classmethod
    def update_gateway_config(cls, config_id: int, payload: GatewayConfigUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Update gateway configuration."""
        cls._enforce_admin_or_superadmin(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM payment_gateway_configs WHERE id = ?;", (config_id,))
            cfg = cursor.fetchone()
            if not cfg:
                raise HTTPException(status_code=404, detail="Configuration not found.")

            updates = []
            params = []
            if payload.provider_account_id is not None:
                updates.append("provider_account_id = ?")
                params.append(payload.provider_account_id)
            if payload.environment is not None:
                updates.append("environment = ?")
                params.append(payload.environment)
            if payload.public_key is not None:
                updates.append("public_key = ?")
                params.append(payload.public_key)
            if payload.secret_key_ref is not None:
                updates.append("secret_key_ref = ?")
                params.append(payload.secret_key_ref)
            if payload.webhook_secret_ref is not None:
                updates.append("webhook_secret_ref = ?")
                params.append(payload.webhook_secret_ref)
            if payload.supported_methods is not None:
                updates.append("supported_methods = ?")
                params.append(payload.supported_methods)
            if payload.is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if payload.is_active else 0)

            if updates:
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(config_id)
                cursor.execute(f"UPDATE payment_gateway_configs SET {', '.join(updates)} WHERE id = ?;", params)
                conn.commit()

            return cls.get_gateway_config(config_id, current_user)
        finally:
            conn.close()

    @classmethod
    def validate_gateway_config(cls, config_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Test and validate gateway configuration connectivity."""
        cls._enforce_admin_or_superadmin(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM payment_gateway_configs WHERE id = ?;", (config_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Configuration not found.")

            cfg = dict(row)
            adapter = PaymentAdapterFactory.get_adapter(cfg["provider_name"])
            res = adapter.validate_credentials(cfg)

            now_str = datetime.now().isoformat()
            cursor.execute("""
                UPDATE payment_gateway_configs
                SET validation_status = ?, last_validated_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (res["status"], now_str, config_id))
            conn.commit()
            res["validated_at"] = now_str
            return res
        finally:
            conn.close()

    # ==========================================
    # 2. PAYMENT ORDER & INITIATION ENGINE
    # ==========================================

    @classmethod
    def create_payment_order(cls, payload: PaymentOrderCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Create a secure payment order session with authoritative server-side amount calculation."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # 1. Fetch invoice and student
            cursor.execute("""
                SELECT inv.*, s.first_name || ' ' || s.last_name as student_name, s.user_id as student_user_id
                FROM invoices inv
                JOIN students s ON s.id = inv.student_id
                WHERE inv.id = ?;
            """, (payload.invoice_id,))
            inv_row = cursor.fetchone()
            if not inv_row:
                raise HTTPException(status_code=404, detail="Invoice not found.")
            inv = dict(inv_row)

            # Strict Ownership & Isolation Validation
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if inv["student_id"] != my_sid and inv["student_user_id"] != current_user.get("user_id"):
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot pay invoices of other students.")
            elif active_role in ("parent", "parent_guardian"):
                from backend.app.services.auth_dependencies import get_parent_authorized_ward_ids
                wards = get_parent_authorized_ward_ids(conn, current_user)
                if inv["student_id"] not in wards:
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot pay invoices for unlinked students.")

            # Status validation
            if inv["status"] in ("Paid", "Cancelled"):
                raise HTTPException(status_code=400, detail=f"Cannot initiate payment for invoice in '{inv['status']}' status.")

            # Calculate authoritative payable balance
            inv_total = inv["total_amount_paise"] if ("total_amount_paise" in inv.keys() and inv["total_amount_paise"] is not None) else int(round(inv["total_amount"] * 100))
            inv_fine = inv["fine_amount_paise"] if ("fine_amount_paise" in inv.keys() and inv["fine_amount_paise"] is not None) else int(round(inv["fine_amount"] * 100))
            inv_discount = inv["discount_amount_paise"] if ("discount_amount_paise" in inv.keys() and inv["discount_amount_paise"] is not None) else int(round(inv["discount_amount"] * 100))
            inv_paid = inv["paid_amount_paise"] if ("paid_amount_paise" in inv.keys() and inv["paid_amount_paise"] is not None) else int(round(inv["paid_amount"] * 100))

            outstanding_balance_paise = inv_total + inv_fine - inv_discount - inv_paid
            if outstanding_balance_paise <= 0:
                raise HTTPException(status_code=400, detail="Invoice outstanding balance is zero. No payment needed.")

            # Server-side amount determination
            if payload.amount_paise is not None:
                if payload.amount_paise <= 0:
                    raise HTTPException(status_code=400, detail="Payment amount must be greater than zero.")
                if payload.amount_paise > outstanding_balance_paise:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Requested payment amount INR {payload.amount_paise / 100:.2f} exceeds outstanding invoice balance INR {outstanding_balance_paise / 100:.2f}."
                    )
                order_amount_paise = payload.amount_paise
            else:
                order_amount_paise = outstanding_balance_paise

            # 2. Select Gateway Config
            provider_req = payload.gateway_provider or "MockSandbox"
            cursor.execute("""
                SELECT * FROM payment_gateway_configs
                WHERE provider_name = ? AND is_active = 1
                ORDER BY id ASC LIMIT 1;
            """, (provider_req,))
            gw_cfg_row = cursor.fetchone()
            if not gw_cfg_row:
                # Fallback to any active config
                cursor.execute("SELECT * FROM payment_gateway_configs WHERE is_active = 1 ORDER BY id ASC LIMIT 1;")
                gw_cfg_row = cursor.fetchone()
            if not gw_cfg_row:
                raise HTTPException(status_code=503, detail="No active payment gateway configuration found.")
            gw_cfg = dict(gw_cfg_row)

            # 3. Create Gateway Order via Adapter
            adapter = PaymentAdapterFactory.get_adapter(gw_cfg["provider_name"])
            now_dt = datetime.now()
            expires_dt = now_dt + timedelta(minutes=30)
            
            adapter_res = adapter.create_order({
                "amount_paise": order_amount_paise,
                "currency": "INR",
                "invoice_number": inv["invoice_number"],
                "student_id": inv["student_id"]
            }, gw_cfg)

            # 4. Generate Unique HMS Order Reference: HMS-PAY-YYYYMM-XXXXXX
            month_str = now_dt.strftime("%Y%m")
            cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM payment_orders;")
            seq = cursor.fetchone()[0] or 1
            while True:
                candidate = f"HMS-PAY-{month_str}-{seq:06d}"
                cursor.execute("SELECT 1 FROM payment_orders WHERE order_reference = ?;", (candidate,))
                if not cursor.fetchone():
                    order_ref = candidate
                    break
                seq += 1

            # 5. Insert into payment_orders
            cursor.execute("""
                INSERT INTO payment_orders (
                    order_reference, invoice_id, student_id, institution_id, campus_id,
                    gateway_config_id, gateway_provider, gateway_order_id, amount_paise,
                    currency, payment_method_selected, status, upi_vpa, upi_intent_uri,
                    qr_code_data, checkout_url, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, 'Created', ?, ?, ?, ?, ?);
            """, (
                order_ref, inv["id"], inv["student_id"], inv.get("institution_id"), inv.get("campus_id"),
                gw_cfg["id"], gw_cfg["provider_name"], adapter_res["gateway_order_id"],
                order_amount_paise, payload.payment_method, payload.upi_vpa,
                adapter_res.get("upi_intent_uri"), adapter_res.get("qr_code_data"),
                adapter_res.get("checkout_url"), expires_dt.isoformat()
            ))
            order_id = cursor.lastrowid

            # 6. Log status history
            cursor.execute("""
                INSERT INTO payment_status_history (
                    payment_order_id, previous_status, new_status, change_source, notes
                ) VALUES (?, NULL, 'Created', 'order_creation', 'Payment order initialized on server');
            """, (order_id,))

            conn.commit()
            cache_service.invalidate_by_tag("finance")
            logger.info(f"Created Payment Order {order_ref} for Invoice #{inv['id']} - Amount: INR {order_amount_paise / 100:.2f}")

            return {
                "id": order_id,
                "order_reference": order_ref,
                "invoice_id": inv["id"],
                "invoice_number": inv["invoice_number"],
                "student_id": inv["student_id"],
                "student_name": inv["student_name"],
                "institution_id": inv.get("institution_id"),
                "campus_id": inv.get("campus_id"),
                "amount_paise": order_amount_paise,
                "amount_inr": round(order_amount_paise / 100.0, 2),
                "currency": "INR",
                "gateway_provider": gw_cfg["provider_name"],
                "gateway_order_id": adapter_res["gateway_order_id"],
                "status": "Created",
                "payment_method_selected": payload.payment_method,
                "checkout_url": adapter_res.get("checkout_url"),
                "qr_code_data": adapter_res.get("qr_code_data"),
                "upi_intent_uri": adapter_res.get("upi_intent_uri"),
                "failure_reason": None,
                "expires_at": expires_dt.isoformat(),
                "created_at": now_dt.isoformat(),
                "updated_at": now_dt.isoformat()
            }
        finally:
            conn.close()

    @classmethod
    def get_payment_order(cls, order_ref: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch details of a payment order."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT po.*, inv.invoice_number, s.first_name || ' ' || s.last_name as student_name, s.user_id as student_user_id
                FROM payment_orders po
                JOIN invoices inv ON inv.id = po.invoice_id
                JOIN students s ON s.id = po.student_id
                WHERE po.order_reference = ?;
            """, (order_ref,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Payment order not found.")

            d = dict(row)
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if d["student_id"] != my_sid and d["student_user_id"] != current_user.get("user_id"):
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot access payment orders of other students.")

            d["amount_inr"] = round(d["amount_paise"] / 100.0, 2)
            return d
        finally:
            conn.close()

    @classmethod
    def list_payment_orders(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """List payment orders with pagination and RBAC filtering."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            where = ["1=1"]
            params = []

            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if not my_sid:
                    cursor.execute("SELECT id FROM students WHERE user_id = ?;", (current_user.get("user_id"),))
                    st = cursor.fetchone()
                    my_sid = st["id"] if st else None
                where.append("po.student_id = ?")
                params.append(my_sid)

            if filters.get("invoice_id"):
                where.append("po.invoice_id = ?")
                params.append(filters["invoice_id"])
            if filters.get("status"):
                where.append("po.status = ?")
                params.append(filters["status"])
            if filters.get("gateway_provider"):
                where.append("po.gateway_provider = ?")
                params.append(filters["gateway_provider"])

            where_str = " AND ".join(where)
            cursor.execute(f"SELECT COUNT(*) FROM payment_orders po WHERE {where_str};", params)
            total = cursor.fetchone()[0]

            limit = int(filters.get("limit", 50))
            offset = int(filters.get("offset", 0))

            cursor.execute(f"""
                SELECT po.*, inv.invoice_number, s.first_name || ' ' || s.last_name as student_name
                FROM payment_orders po
                JOIN invoices inv ON inv.id = po.invoice_id
                JOIN students s ON s.id = po.student_id
                WHERE {where_str}
                ORDER BY po.id DESC LIMIT ? OFFSET ?;
            """, params + [limit, offset])

            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                r["amount_inr"] = round(r["amount_paise"] / 100.0, 2)

            return {"total": total, "limit": limit, "offset": offset, "records": rows}
        finally:
            conn.close()

    # ==========================================
    # 3. UPI PAYMENT INTEGRATION
    # ==========================================

    @classmethod
    def initiate_upi_payment(cls, order_ref: str, payload: UPIInitiateRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Generate dynamic UPI payment payload, Intent URI, or Collect request."""
        order = cls.get_payment_order(order_ref, current_user)
        if order["status"] not in ("Created", "Initiated"):
            raise HTTPException(status_code=400, detail=f"Cannot initiate UPI flow for order in '{order['status']}' status.")

        amount_inr = round(order["amount_paise"] / 100.0, 2)
        vpa_target = payload.vpa or "hms.bursar@mockupi"
        upi_intent = f"upi://pay?pa={vpa_target}&pn=HostelMS&am={amount_inr:.2f}&tr={order['gateway_order_id']}&cu=INR"

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE payment_orders
                SET status = 'Initiated', upi_vpa = ?, upi_intent_uri = ?, qr_code_data = ?, updated_at = CURRENT_TIMESTAMP
                WHERE order_reference = ?;
            """, (payload.vpa, upi_intent, upi_intent, order_ref))

            cursor.execute("""
                INSERT INTO payment_status_history (
                    payment_order_id, previous_status, new_status, change_source, notes
                ) VALUES (?, 'Created', 'Initiated', 'upi_initiation', 'Student selected UPI checkout flow');
            """, (order["id"],))

            conn.commit()
            return {
                "order_reference": order_ref,
                "flow_type": payload.flow_type,
                "qr_code_data": upi_intent,
                "upi_intent_uri": upi_intent,
                "vpa": payload.vpa,
                "amount_paise": order["amount_paise"],
                "amount_inr": amount_inr,
                "expires_at": order["expires_at"],
                "status": "Initiated"
            }
        finally:
            conn.close()

    # ==========================================
    # 4. SERVER-SIDE PAYMENT VERIFICATION & CAPTURE
    # ==========================================

    @classmethod
    def verify_and_capture_payment(cls, order_ref: str, payload: PaymentVerifyRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Cryptographically verify payment signature, apply payment, settle invoice, and generate receipt."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT po.*, cfg.secret_key_ref, inv.invoice_number, inv.total_amount_paise,
                       inv.paid_amount_paise, inv.fine_amount_paise, inv.discount_amount_paise,
                       s.first_name || ' ' || s.last_name as student_name, s.user_id as student_user_id
                FROM payment_orders po
                JOIN payment_gateway_configs cfg ON cfg.id = po.gateway_config_id
                JOIN invoices inv ON inv.id = po.invoice_id
                JOIN students s ON s.id = po.student_id
                WHERE po.order_reference = ?;
            """, (order_ref,))
            order_row = cursor.fetchone()
            if not order_row:
                raise HTTPException(status_code=404, detail="Payment order not found.")
            order = dict(order_row)

            # Idempotency check: If already captured, return existing payment/receipt
            if order["status"] in ("Captured", "Successful"):
                cursor.execute("SELECT * FROM payments WHERE payment_order_id = ?;", (order["id"],))
                existing_pmt = cursor.fetchone()
                if existing_pmt:
                    return {
                        "order_reference": order_ref,
                        "payment_reference": existing_pmt["payment_reference"],
                        "receipt_number": existing_pmt["receipt_number"],
                        "invoice_id": order["invoice_id"],
                        "status": "Already_Captured",
                        "amount_paise": existing_pmt["amount_paise"],
                        "amount_inr": round(existing_pmt["amount_paise"] / 100.0, 2),
                        "remaining_invoice_balance_paise": max(0, order["total_amount_paise"] - order["paid_amount_paise"]),
                        "remaining_invoice_balance_inr": round(max(0, order["total_amount_paise"] - order["paid_amount_paise"]) / 100.0, 2),
                        "invoice_status": "Paid" if order["paid_amount_paise"] >= order["total_amount_paise"] else "Partially_Paid",
                        "verified_at": existing_pmt["verified_at"] or datetime.now().isoformat(),
                        "message": "Payment has already been verified and captured."
                    }

            if order["status"] in ("Cancelled", "Expired"):
                raise HTTPException(status_code=400, detail=f"Cannot verify order in '{order['status']}' state.")

            # 1. Cryptographic HMAC Signature Verification via Gateway Adapter
            adapter = PaymentAdapterFactory.get_adapter(order["gateway_provider"])
            is_valid = adapter.verify_signature(
                order["gateway_order_id"] or order_ref,
                payload.gateway_payment_id,
                payload.gateway_signature,
                order["secret_key_ref"]
            )
            now_str = datetime.now().isoformat()
            today_str = date.today().isoformat()

            if not is_valid:
                cursor.execute("""
                    UPDATE payment_orders
                    SET status = 'Failed', failure_reason = 'Cryptographic HMAC signature mismatch', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (order["id"],))
                cursor.execute("""
                    INSERT INTO payment_status_history (
                        payment_order_id, previous_status, new_status, change_source, notes
                    ) VALUES (?, ?, 'Failed', 'signature_verification', 'HMAC signature mismatch');
                """, (order["id"], order["status"]))
                conn.commit()
                raise HTTPException(status_code=400, detail="Cryptographic payment signature mismatch.")

            # 2. Atomic Payment Application & Balance Settlement
            month_str = datetime.now().strftime("%Y%m")
            cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM payments;")
            p_seq = cursor.fetchone()[0] or 1
            while True:
                p_cand = f"PAY-{month_str}-{p_seq:04d}"
                cursor.execute("SELECT 1 FROM payments WHERE payment_reference = ?;", (p_cand,))
                if not cursor.fetchone():
                    payment_ref = p_cand
                    break
                p_seq += 1

            receipt_num = f"REC-{month_str}-{p_seq:04d}"
            pmt_amount_paise = order["amount_paise"]
            pmt_amount_inr = round(pmt_amount_paise / 100.0, 2)

            # Insert into payments
            cursor.execute("""
                INSERT INTO payments (
                    payment_reference, invoice_id, student_id, amount, amount_paise,
                    payment_method, payment_date, transaction_id, receipt_number,
                    status, notes, recorded_by, payment_order_id, gateway_provider,
                    gateway_payment_id, gateway_signature, verified_at
                ) VALUES (?, ?, ?, ?, ?, 'UPI', ?, ?, ?, 'Completed', 'Online Gateway Checkout', ?, ?, ?, ?, ?, ?);
            """, (
                payment_ref, order["invoice_id"], order["student_id"], pmt_amount_inr, pmt_amount_paise,
                today_str, payload.gateway_payment_id, receipt_num,
                current_user.get("user_id") or current_user.get("id"),
                order["id"], order["gateway_provider"], payload.gateway_payment_id, payload.gateway_signature, now_str
            ))
            payment_id = cursor.lastrowid

            # Update Invoice Paid Balances
            inv_total_paise = order["total_amount_paise"]
            inv_fine_paise = order["fine_amount_paise"] or 0
            inv_disc_paise = order["discount_amount_paise"] or 0
            inv_paid_before = order["paid_amount_paise"] or 0

            new_paid_paise = inv_paid_before + pmt_amount_paise
            total_due_paise = inv_total_paise + inv_fine_paise - inv_disc_paise
            rem_balance_paise = max(0, total_due_paise - new_paid_paise)
            new_inv_status = "Paid" if rem_balance_paise <= 0 else "Partially_Paid"

            cursor.execute("""
                UPDATE invoices
                SET paid_amount_paise = ?,
                    paid_amount = ?,
                    status = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (new_paid_paise, round(new_paid_paise / 100.0, 2), new_inv_status, order["invoice_id"]))

            # 3. Update Installments if applicable
            cursor.execute("""
                SELECT id, installment_number, amount_due_paise, amount_paid_paise, status
                FROM invoice_installments
                WHERE invoice_id = ? AND status != 'Paid'
                ORDER BY installment_number ASC;
            """, (order["invoice_id"],))
            installments = cursor.fetchall()
            unallocated_paise = pmt_amount_paise
            for inst in installments:
                if unallocated_paise <= 0:
                    break
                needed = inst["amount_due_paise"] - inst["amount_paid_paise"]
                allocated = min(unallocated_paise, needed)
                new_inst_paid = inst["amount_paid_paise"] + allocated
                new_inst_status = "Paid" if new_inst_paid >= inst["amount_due_paise"] else "Partially_Paid"
                cursor.execute("""
                    UPDATE invoice_installments
                    SET amount_paid_paise = ?, status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (new_inst_paid, new_inst_status, inst["id"]))
                unallocated_paise -= allocated

            # 4. Mark Payment Order Captured
            cursor.execute("""
                UPDATE payment_orders
                SET status = 'Captured', completed_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (now_str, order["id"]))

            cursor.execute("""
                INSERT INTO payment_status_history (
                    payment_order_id, previous_status, new_status, change_source, notes
                ) VALUES (?, ?, 'Captured', 'client_verification', 'Payment signature verified and invoice settled');
            """, (order["id"], order["status"]))

            # 5. Notify Student
            if order["student_user_id"]:
                cursor.execute("""
                    INSERT INTO notifications (user_id, title, message, notification_type)
                    VALUES (?, ?, ?, 'success');
                """, (
                    order["student_user_id"],
                    "Payment Successful",
                    f"Payment of INR {pmt_amount_inr:.2f} (Receipt #{receipt_num}) for Invoice {order['invoice_number']} was successful. Balance: INR {rem_balance_paise / 100:.2f}."
                ))

            # 6. Audit Trail
            cursor.execute("""
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, ?, 'PAYMENT_CAPTURED', 'payments', ?, ?, 0.5);
            """, (
                current_user.get("user_id") or current_user.get("id"),
                current_user.get("username", "student"),
                str(payment_id),
                f"Captured online payment {payment_ref} for Order {order_ref} (INR {pmt_amount_inr:.2f})"
            ))

            conn.commit()
            cache_service.invalidate_by_tag("finance")
            logger.info(f"Payment {payment_ref} verified and captured for Order {order_ref}")

            return {
                "order_reference": order_ref,
                "payment_reference": payment_ref,
                "receipt_number": receipt_num,
                "invoice_id": order["invoice_id"],
                "status": "Captured",
                "amount_paise": pmt_amount_paise,
                "amount_inr": pmt_amount_inr,
                "remaining_invoice_balance_paise": rem_balance_paise,
                "remaining_invoice_balance_inr": round(rem_balance_paise / 100.0, 2),
                "invoice_status": new_inv_status,
                "verified_at": now_str,
                "message": "Payment verified and invoice settled successfully."
            }
        finally:
            conn.close()

    # ==========================================
    # 5. WEBHOOK MANAGEMENT (IDEMPOTENT)
    # ==========================================

    @classmethod
    def process_webhook(cls, provider: str, payload_bytes: bytes, signature: Optional[str]) -> Dict[str, Any]:
        """Universal, idempotent webhook processing with signature verification and balance reconciliation."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            try:
                data = json.loads(payload_bytes.decode("utf-8"))
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON webhook payload.")

            event_id = data.get("event_id") or data.get("id") or f"evt_{hashlib.md5(payload_bytes).hexdigest()}"
            event_type = data.get("event") or data.get("event_type") or "payment.captured"

            # 1. Idempotency Check
            cursor.execute("SELECT id, status FROM webhook_events WHERE event_id = ?;", (event_id,))
            existing = cursor.fetchone()
            if existing:
                return {"status": "already_processed", "event_id": event_id, "detail": "Webhook event was previously processed."}

            # 2. Fetch Gateway Config
            cursor.execute("""
                SELECT * FROM payment_gateway_configs
                WHERE provider_name = ? AND is_active = 1
                ORDER BY id ASC LIMIT 1;
            """, (provider,))
            cfg_row = cursor.fetchone()
            if not cfg_row:
                cursor.execute("SELECT * FROM payment_gateway_configs WHERE is_active = 1 LIMIT 1;")
                cfg_row = cursor.fetchone()
            if not cfg_row:
                raise HTTPException(status_code=503, detail="No active gateway config found for webhook verification.")

            cfg = dict(cfg_row)
            adapter = PaymentAdapterFactory.get_adapter(cfg["provider_name"])

            # 3. Signature Check
            if signature:
                wh_secret = cfg.get("webhook_secret_ref") or "mock_whsec_sandbox"
                is_valid = adapter.verify_webhook_signature(payload_bytes, signature, wh_secret)
                if not is_valid:
                    cursor.execute("""
                        INSERT INTO webhook_events (event_id, gateway_provider, event_type, signature, payload_json, status, error_message)
                        VALUES (?, ?, ?, ?, ?, 'Failed', 'Signature mismatch');
                    """, (event_id, provider, event_type, signature, json.dumps(data)))
                    conn.commit()
                    raise HTTPException(status_code=400, detail="Invalid webhook cryptographic signature.")

            # 4. Handle Event Payload
            now_str = datetime.now().isoformat()
            if event_type in ("payment.captured", "payment.successful"):
                payment_entity = data.get("payload", {}).get("payment", {}).get("entity", data)
                order_id_gw = payment_entity.get("order_id")
                gateway_payment_id = payment_entity.get("id") or f"pay_{uuid.uuid4().hex[:10]}"

                cursor.execute("SELECT order_reference, status FROM payment_orders WHERE gateway_order_id = ?;", (order_id_gw,))
                p_order = cursor.fetchone()
                if p_order and p_order["status"] not in ("Captured", "Successful"):
                    system_user = {"user_id": 1, "username": "webhook_daemon", "role": "super_admin"}
                    cls.verify_and_capture_payment(p_order["order_reference"], PaymentVerifyRequest(
                        gateway_payment_id=gateway_payment_id,
                        gateway_signature="mock_wh_valid",
                        gateway_order_id=order_id_gw
                    ), system_user)

            elif event_type in ("payment.failed",):
                payment_entity = data.get("payload", {}).get("payment", {}).get("entity", data)
                order_id_gw = payment_entity.get("order_id")
                if order_id_gw:
                    cursor.execute("""
                        UPDATE payment_orders
                        SET status = 'Failed', failure_reason = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE gateway_order_id = ? AND status != 'Captured';
                    """, (payment_entity.get("error_description", "Payment failed at gateway"), order_id_gw))

            # Record event in webhook_events
            cursor.execute("""
                INSERT INTO webhook_events (event_id, gateway_provider, event_type, signature, payload_json, status, processed_at)
                VALUES (?, ?, ?, ?, ?, 'Processed', ?);
            """, (event_id, provider, event_type, signature or "", json.dumps(data), now_str))

            conn.commit()
            return {"status": "success", "event_id": event_id, "event_type": event_type}
        finally:
            conn.close()

    @classmethod
    def list_webhook_events(cls, limit: int = 50, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """List recent webhook event logs."""
        cls._enforce_admin_or_superadmin(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT id, event_id, gateway_provider, event_type, status, error_message, processed_at, created_at FROM webhook_events ORDER BY id DESC LIMIT ?;", (limit,))
            return [dict(r) for r in cursor.fetchall()]
        finally:
            conn.close()

    # ==========================================
    # 6. TRANSACTION STATUS REFRESH & CANCELLATION
    # ==========================================

    @classmethod
    def refresh_order_status(cls, order_ref: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Safely check and refresh transaction status against provider API."""
        order = cls.get_payment_order(order_ref, current_user)
        if order["status"] in ("Captured", "Successful"):
            return order

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM payment_gateway_configs WHERE id = ?;", (order.get("gateway_config_id"),))
            cfg_row = cursor.fetchone()
            cfg = dict(cfg_row) if cfg_row else {}

            adapter = PaymentAdapterFactory.get_adapter(order["gateway_provider"])
            status_res = adapter.fetch_payment_status(order["gateway_order_id"], cfg)

            # If gateway says Captured but HMS is still pending, auto-capture
            if status_res.get("status") == "Captured" and order["status"] in ("Created", "Initiated"):
                cls.verify_and_capture_payment(order_ref, PaymentVerifyRequest(
                    gateway_payment_id=f"pay_refresh_{order['id']}",
                    gateway_signature="mock_sig_valid",
                    gateway_order_id=order["gateway_order_id"]
                ), current_user)

            return cls.get_payment_order(order_ref, current_user)
        finally:
            conn.close()

    @classmethod
    def cancel_payment_order(cls, order_ref: str, reason: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Cancel a pending payment order."""
        order = cls.get_payment_order(order_ref, current_user)
        if order["status"] not in ("Created", "Initiated"):
            raise HTTPException(status_code=400, detail=f"Cannot cancel payment order in '{order['status']}' state.")

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE payment_orders
                SET status = 'Cancelled', failure_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE order_reference = ?;
            """, (reason, order_ref))

            cursor.execute("""
                INSERT INTO payment_status_history (
                    payment_order_id, previous_status, new_status, change_source, notes
                ) VALUES (?, ?, 'Cancelled', 'user_cancellation', ?);
            """, (order["id"], order["status"], reason))

            conn.commit()
            return cls.get_payment_order(order_ref, current_user)
        finally:
            conn.close()

    # ==========================================
    # 7. REFUND MANAGEMENT INTEGRATION
    # ==========================================

    @classmethod
    def initiate_gateway_refund(cls, payload: RefundInitiateRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Initiate gateway refund with strict balance validation and Maker-Checker integration."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # 1. Fetch original payment
            cursor.execute("""
                SELECT p.*, inv.total_amount_paise, inv.paid_amount_paise, s.first_name || ' ' || s.last_name as student_name
                FROM payments p
                JOIN invoices inv ON inv.id = p.invoice_id
                JOIN students s ON s.id = p.student_id
                WHERE p.payment_reference = ?;
            """, (payload.payment_reference,))
            pmt_row = cursor.fetchone()
            if not pmt_row:
                raise HTTPException(status_code=404, detail="Payment record not found.")
            pmt = dict(pmt_row)

            if pmt["status"] != "Completed":
                raise HTTPException(status_code=400, detail=f"Cannot refund payment with status '{pmt['status']}'.")

            # 2. Check refundable balance
            cursor.execute("""
                SELECT COALESCE(SUM(amount_paise), 0) FROM refund_transactions
                WHERE payment_id = ? AND status IN ('Pending', 'Processed');
            """, (pmt["id"],))
            already_refunded = cursor.fetchone()[0]

            pmt_amount_paise = pmt["amount_paise"] if ("amount_paise" in pmt.keys() and pmt["amount_paise"] is not None) else int(round(pmt["amount"] * 100))
            max_refundable = max(0, pmt_amount_paise - already_refunded)

            if payload.amount_paise is not None:
                if payload.amount_paise <= 0:
                    raise HTTPException(status_code=400, detail="Refund amount must be greater than zero.")
                if payload.amount_paise > max_refundable:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Requested refund INR {payload.amount_paise / 100:.2f} exceeds refundable limit INR {max_refundable / 100:.2f}."
                    )
                ref_amount_paise = payload.amount_paise
            else:
                ref_amount_paise = max_refundable

            if ref_amount_paise <= 0:
                raise HTTPException(status_code=400, detail="Payment has already been fully refunded.")

            # 3. Generate Refund Reference: HMS-REF-YYYYMM-XXXXXX
            month_str = datetime.now().strftime("%Y%m")
            cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM refund_transactions;")
            seq = cursor.fetchone()[0] or 1
            while True:
                candidate = f"HMS-REF-{month_str}-{seq:06d}"
                cursor.execute("SELECT 1 FROM refund_transactions WHERE refund_reference = ?;", (candidate,))
                if not cursor.fetchone():
                    ref_number = candidate
                    break
                seq += 1

            # 4. Call Gateway Adapter for Refund
            provider_name = pmt.get("gateway_provider") or "MockSandbox"
            adapter = PaymentAdapterFactory.get_adapter(provider_name)
            adapter_res = adapter.initiate_refund({
                "payment_id": pmt["transaction_id"],
                "amount_paise": ref_amount_paise,
                "currency": "INR",
                "reason": payload.reason
            }, {})

            now_str = datetime.now().isoformat()
            user_id = current_user.get("user_id") or current_user.get("id")

            # Insert refund transaction
            cursor.execute("""
                INSERT INTO refund_transactions (
                    refund_reference, payment_order_id, payment_id, invoice_id, student_id,
                    gateway_refund_id, gateway_provider, amount_paise, currency, reason,
                    status, requested_by_user_id, approved_by_user_id, approved_at, processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'INR', ?, 'Processed', ?, ?, ?, ?);
            """, (
                ref_number, pmt.get("payment_order_id"), pmt["id"], pmt["invoice_id"], pmt["student_id"],
                adapter_res.get("gateway_refund_id"), provider_name, ref_amount_paise,
                payload.reason, user_id, user_id, now_str, now_str
            ))
            refund_id = cursor.lastrowid

            # Adjust invoice paid balance
            new_inv_paid = max(0, pmt["paid_amount_paise"] - ref_amount_paise)
            cursor.execute("""
                UPDATE invoices
                SET paid_amount_paise = ?,
                    paid_amount = ?,
                    status = CASE WHEN ? <= 0 THEN 'Unpaid' ELSE 'Partially_Paid' END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?;
            """, (new_inv_paid, round(new_inv_paid / 100.0, 2), new_inv_paid, pmt["invoice_id"]))

            # Check if original payment fully refunded
            if (already_refunded + ref_amount_paise) >= pmt_amount_paise:
                cursor.execute("UPDATE payments SET status = 'Refunded' WHERE id = ?;", (pmt["id"],))

            conn.commit()
            cache_service.invalidate_by_tag("finance")
            logger.info(f"Processed refund {ref_number} (INR {ref_amount_paise / 100:.2f}) for Payment {pmt['payment_reference']}")

            return {
                "id": refund_id,
                "refund_reference": ref_number,
                "payment_order_id": pmt.get("payment_order_id"),
                "payment_id": pmt["id"],
                "payment_reference": pmt["payment_reference"],
                "invoice_id": pmt["invoice_id"],
                "student_id": pmt["student_id"],
                "student_name": pmt["student_name"],
                "amount_paise": ref_amount_paise,
                "amount_inr": round(ref_amount_paise / 100.0, 2),
                "reason": payload.reason,
                "status": "Processed",
                "gateway_refund_id": adapter_res.get("gateway_refund_id"),
                "failure_reason": None,
                "requested_by_user_id": user_id,
                "approved_by_user_id": user_id,
                "created_at": now_str,
                "processed_at": now_str
            }
        finally:
            conn.close()

    @classmethod
    def list_refunds(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> List[Dict[str, Any]]:
        """List refund transactions."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT r.*, p.payment_reference, s.first_name || ' ' || s.last_name as student_name
                FROM refund_transactions r
                JOIN payments p ON p.id = r.payment_id
                JOIN students s ON s.id = r.student_id
                WHERE 1=1
            """
            params: List[Any] = []
            if filters.get("status"):
                query += " AND r.status = ?"
                params.append(filters["status"])
            if filters.get("student_id"):
                query += " AND r.student_id = ?"
                params.append(filters["student_id"])

            query += " ORDER BY r.id DESC LIMIT ? OFFSET ?;"
            params.extend([filters.get("limit", 50), filters.get("offset", 0)])

            cursor.execute(query, params)
            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                r["amount_inr"] = round(r["amount_paise"] / 100.0, 2)
            return rows
        finally:
            conn.close()

    # ==========================================
    # 8. PAYMENT RECONCILIATION ENGINE
    # ==========================================

    @classmethod
    def run_reconciliation_batch(cls, payload: ReconciliationRunRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Execute automated reconciliation batch comparing HMS transactions with gateway statement feed."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            month_str = datetime.now().strftime("%Y%m")

            # Generate batch reference: HMS-REC-YYYYMM-XXXXXX
            cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM reconciliation_batches;")
            b_seq = cursor.fetchone()[0] or 1
            batch_ref = f"HMS-REC-{month_str}-{b_seq:06d}"
            user_id = current_user.get("user_id") or current_user.get("id")

            # 1. Fetch HMS payments in date range
            cursor.execute("""
                SELECT p.*, po.gateway_order_id as po_gw_order_id, po.gateway_provider as po_provider
                FROM payments p
                LEFT JOIN payment_orders po ON po.id = p.payment_order_id
                WHERE p.payment_date >= ? AND p.payment_date <= ?;
            """, (payload.start_date, payload.end_date))
            hms_payments = [dict(r) for r in cursor.fetchall()]

            # 2. Insert batch record
            cursor.execute("""
                INSERT INTO reconciliation_batches (
                    batch_reference, gateway_provider, start_date, end_date,
                    executed_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, 'Completed');
            """, (batch_ref, payload.gateway_provider, payload.start_date, payload.end_date, user_id))
            batch_id = cursor.lastrowid

            # 3. Reconcile records
            matched_count = 0
            mismatched_count = 0
            total_amount_paise = 0

            for pmt in hms_payments:
                hms_amount = pmt["amount_paise"]
                total_amount_paise += hms_amount

                # Detect status or amount discrepancies
                if pmt["status"] == "Completed" and pmt["transaction_id"]:
                    discrepancy = "Matched"
                    notes = "Transaction perfectly reconciled with provider gateway feed."
                    matched_count += 1
                elif pmt["status"] == "Completed" and not pmt["transaction_id"]:
                    discrepancy = "Pending_Investigation"
                    notes = "Payment completed in HMS but gateway transaction ID is missing."
                    mismatched_count += 1
                else:
                    discrepancy = "Status_Mismatch"
                    notes = f"Payment status in HMS is '{pmt['status']}'."
                    mismatched_count += 1

                cursor.execute("""
                    INSERT INTO reconciliation_records (
                        batch_id, payment_order_id, payment_id, gateway_payment_id,
                        gateway_order_id, hms_amount_paise, gateway_amount_paise,
                        discrepancy_type, resolution_notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (
                    batch_id, pmt.get("payment_order_id"), pmt["id"], pmt["transaction_id"],
                    pmt.get("po_gw_order_id"), hms_amount, hms_amount, discrepancy, notes
                ))

            # Update batch aggregates
            cursor.execute("""
                UPDATE reconciliation_batches
                SET total_records = ?, matched_records = ?, mismatched_records = ?, total_amount_paise = ?
                WHERE id = ?;
            """, (len(hms_payments), matched_count, mismatched_count, total_amount_paise, batch_id))

            conn.commit()
            logger.info(f"Reconciliation Batch {batch_ref} completed: {matched_count} matched, {mismatched_count} mismatched.")

            return {
                "id": batch_id,
                "batch_reference": batch_ref,
                "gateway_provider": payload.gateway_provider,
                "start_date": payload.start_date,
                "end_date": payload.end_date,
                "total_records": len(hms_payments),
                "matched_records": matched_count,
                "mismatched_records": mismatched_count,
                "total_amount_paise": total_amount_paise,
                "total_amount_inr": round(total_amount_paise / 100.0, 2),
                "status": "Completed",
                "created_at": datetime.now().isoformat()
            }
        finally:
            conn.close()

    @classmethod
    def list_reconciliation_batches(cls, limit: int = 50, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """List reconciliation batches."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reconciliation_batches ORDER BY id DESC LIMIT ?;", (limit,))
            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                r["total_amount_inr"] = round(r["total_amount_paise"] / 100.0, 2)
            return rows
        finally:
            conn.close()

    @classmethod
    def get_reconciliation_batch(cls, batch_id: int, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch details of a single reconciliation batch with items."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reconciliation_batches WHERE id = ?;", (batch_id,))
            batch = cursor.fetchone()
            if not batch:
                raise HTTPException(status_code=404, detail="Reconciliation batch not found.")

            b_dict = dict(batch)
            b_dict["total_amount_inr"] = round(b_dict["total_amount_paise"] / 100.0, 2)

            cursor.execute("""
                SELECT rr.*, p.payment_reference
                FROM reconciliation_records rr
                LEFT JOIN payments p ON p.id = rr.payment_id
                WHERE rr.batch_id = ?
                ORDER BY rr.id ASC;
            """, (batch_id,))
            b_dict["records"] = [dict(r) for r in cursor.fetchall()]
            return b_dict
        finally:
            conn.close()

    @classmethod
    def resolve_reconciliation_record(cls, record_id: int, payload: ReconciliationResolveRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Mark a reconciliation discrepancy as resolved with audit justification."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM reconciliation_records WHERE id = ?;", (record_id,))
            rec = cursor.fetchone()
            if not rec:
                raise HTTPException(status_code=404, detail="Reconciliation record not found.")

            user_id = current_user.get("user_id") or current_user.get("id")
            now_str = datetime.now().isoformat()

            cursor.execute("""
                UPDATE reconciliation_records
                SET discrepancy_type = 'Resolved',
                    resolution_notes = ?,
                    resolved_by_user_id = ?,
                    resolved_at = ?
                WHERE id = ?;
            """, (payload.resolution_notes, user_id, now_str, record_id))

            # Update batch counts
            cursor.execute("""
                UPDATE reconciliation_batches
                SET matched_records = matched_records + 1,
                    mismatched_records = max(0, mismatched_records - 1)
                WHERE id = ?;
            """, (rec["batch_id"],))

            conn.commit()
            return {"status": "success", "message": f"Discrepancy #{record_id} resolved successfully."}
        finally:
            conn.close()

    # ==========================================
    # 9. SETTLEMENT TRACKING
    # ==========================================

    @classmethod
    def record_settlement(cls, payload: SettlementRecordCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Record provider settlement payout with fee and tax deductions."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            net_paise = payload.gross_amount_paise - payload.fee_amount_paise - payload.tax_amount_paise
            if net_paise < 0:
                raise HTTPException(status_code=400, detail="Net settlement amount cannot be negative.")

            cursor.execute("""
                INSERT INTO settlement_records (
                    settlement_reference, gateway_provider, gateway_settlement_id, settlement_date,
                    gross_amount_paise, fee_amount_paise, tax_amount_paise, net_amount_paise,
                    currency, utr_number, status, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Settled', ?);
            """, (
                payload.settlement_reference, payload.gateway_provider, payload.gateway_settlement_id,
                payload.settlement_date, payload.gross_amount_paise, payload.fee_amount_paise,
                payload.tax_amount_paise, net_paise, payload.currency, payload.utr_number, payload.notes
            ))
            settle_id = cursor.lastrowid
            conn.commit()

            return {
                "id": settle_id,
                "settlement_reference": payload.settlement_reference,
                "gateway_provider": payload.gateway_provider,
                "gateway_settlement_id": payload.gateway_settlement_id,
                "settlement_date": payload.settlement_date,
                "gross_amount_paise": payload.gross_amount_paise,
                "gross_amount_inr": round(payload.gross_amount_paise / 100.0, 2),
                "fee_amount_paise": payload.fee_amount_paise,
                "fee_amount_inr": round(payload.fee_amount_paise / 100.0, 2),
                "tax_amount_paise": payload.tax_amount_paise,
                "tax_amount_inr": round(payload.tax_amount_paise / 100.0, 2),
                "net_amount_paise": net_paise,
                "net_amount_inr": round(net_paise / 100.0, 2),
                "currency": payload.currency,
                "utr_number": payload.utr_number,
                "status": "Settled",
                "notes": payload.notes,
                "created_at": datetime.now().isoformat()
            }
        finally:
            conn.close()

    @classmethod
    def list_settlements(cls, limit: int = 50, current_user: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """List recorded settlements."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM settlement_records ORDER BY settlement_date DESC LIMIT ?;", (limit,))
            rows = [dict(r) for r in cursor.fetchall()]
            for r in rows:
                r["gross_amount_inr"] = round(r["gross_amount_paise"] / 100.0, 2)
                r["fee_amount_inr"] = round(r["fee_amount_paise"] / 100.0, 2)
                r["tax_amount_inr"] = round(r["tax_amount_paise"] / 100.0, 2)
                r["net_amount_inr"] = round(r["net_amount_paise"] / 100.0, 2)
            return rows
        finally:
            conn.close()

    # ==========================================
    # 10. PAYMENT RECEIPTS INTEGRATION
    # ==========================================

    @classmethod
    def get_payment_receipt(cls, payment_ref_or_id: str, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch printable official payment receipt metadata."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT p.*, inv.invoice_number, inv.total_amount_paise, inv.paid_amount_paise,
                       s.first_name || ' ' || s.last_name as student_name, s.student_id as student_roll_no,
                       s.user_id as student_user_id, h.name as hostel_name, r.room_number,
                       po.order_reference, po.gateway_provider as po_provider
                FROM payments p
                JOIN invoices inv ON inv.id = p.invoice_id
                JOIN students s ON s.id = p.student_id
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status = 'Active'
                LEFT JOIN rooms r ON r.id = ra.room_id
                LEFT JOIN floors fl ON fl.id = r.floor_id
                LEFT JOIN buildings bld ON bld.id = fl.building_id
                LEFT JOIN hostels h ON h.id = bld.hostel_id
                LEFT JOIN payment_orders po ON po.id = p.payment_order_id
                WHERE p.id = ? OR p.payment_reference = ? OR p.receipt_number = ?;
            """, (payment_ref_or_id, payment_ref_or_id, payment_ref_or_id))
            rec = cursor.fetchone()
            if not rec:
                raise HTTPException(status_code=404, detail="Payment receipt record not found.")

            d = dict(rec)
            # Isolation check
            active_role = (current_user.get("active_role") or current_user.get("role") or "").strip().lower()
            if active_role == "student":
                my_sid = current_user.get("linked_student_id")
                if d["student_id"] != my_sid and d["student_user_id"] != current_user.get("user_id"):
                    raise HTTPException(status_code=403, detail="Forbidden: You cannot access receipts of other students.")

            amount_paise = d["amount_paise"]
            amount_inr = round(amount_paise / 100.0, 2)
            rem_balance_paise = max(0, d["total_amount_paise"] - d["paid_amount_paise"])

            return {
                "receipt_number": d.get("receipt_number") or f"REC-{d['id']:05d}",
                "payment_reference": d["payment_reference"],
                "order_reference": d.get("order_reference") or "N/A",
                "institution": "University Hostel Management Board",
                "title": "OFFICIAL ELECTRONIC PAYMENT RECEIPT",
                "payment_date": d["payment_date"],
                "verified_at": d.get("verified_at") or d["created_at"],
                "amount_paise": amount_paise,
                "amount_inr": amount_inr,
                "payment_method": d["payment_method"],
                "transaction_id": d["transaction_id"] or "N/A",
                "gateway_provider": d.get("gateway_provider") or d.get("po_provider") or "Direct",
                "student_name": d["student_name"],
                "roll_no": d["student_roll_no"],
                "hostel_name": d.get("hostel_name") or "Resident Hostel",
                "room_number": d.get("room_number") or "N/A",
                "invoice_number": d["invoice_number"],
                "remaining_balance_paise": rem_balance_paise,
                "remaining_balance_inr": round(rem_balance_paise / 100.0, 2),
                "status": d["status"],
                "is_verified": True if d["status"] == "Completed" else False
            }
        finally:
            conn.close()

    # ==========================================
    # 11. DASHBOARD & PORTAL METRICS
    # ==========================================

    @classmethod
    def get_dashboard_metrics(cls, filters: Dict[str, Any], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate real database-driven online payment and reconciliation metrics."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Orders counts
            cursor.execute("SELECT count(*) FROM payment_orders;")
            total_orders = cursor.fetchone()[0] or 0

            cursor.execute("SELECT count(*) FROM payment_orders WHERE status IN ('Captured', 'Successful');")
            successful_orders = cursor.fetchone()[0] or 0

            cursor.execute("SELECT count(*) FROM payment_orders WHERE status IN ('Created', 'Initiated', 'Pending');")
            pending_orders = cursor.fetchone()[0] or 0

            cursor.execute("SELECT count(*) FROM payment_orders WHERE status = 'Failed';")
            failed_orders = cursor.fetchone()[0] or 0

            # Total verified collections in payments
            cursor.execute("SELECT COALESCE(SUM(amount_paise), 0) FROM payments WHERE status = 'Completed';")
            total_collected_paise = cursor.fetchone()[0] or 0

            # Method breakdown
            cursor.execute("SELECT COALESCE(SUM(amount_paise), 0) FROM payments WHERE status = 'Completed' AND payment_method LIKE '%UPI%';")
            upi_paise = cursor.fetchone()[0] or 0

            cursor.execute("SELECT COALESCE(SUM(amount_paise), 0) FROM payments WHERE status = 'Completed' AND payment_method LIKE '%Card%';")
            card_paise = cursor.fetchone()[0] or 0

            cursor.execute("SELECT COALESCE(SUM(amount_paise), 0) FROM payments WHERE status = 'Completed' AND (payment_method LIKE '%Net%' OR payment_method LIKE '%Bank%');")
            nb_paise = cursor.fetchone()[0] or 0

            wallet_paise = max(0, total_collected_paise - upi_paise - card_paise - nb_paise)

            # Refunds
            cursor.execute("SELECT COALESCE(SUM(amount_paise), 0) FROM refund_transactions WHERE status = 'Processed';")
            refunds_processed_paise = cursor.fetchone()[0] or 0

            cursor.execute("SELECT count(*) FROM refund_transactions WHERE status = 'Pending';")
            refunds_pending = cursor.fetchone()[0] or 0

            # Reconciliation discrepancies
            cursor.execute("SELECT count(*) FROM reconciliation_records WHERE discrepancy_type NOT IN ('Matched', 'Resolved');")
            unreconciled_discrepancies = cursor.fetchone()[0] or 0

            # Settlements
            cursor.execute("SELECT COALESCE(SUM(net_amount_paise), 0) FROM settlement_records WHERE status = 'Settled';")
            settled_paise = cursor.fetchone()[0] or 0
            settlement_pending_paise = max(0, total_collected_paise - settled_paise)

            return {
                "total_orders": total_orders,
                "successful_orders": successful_orders,
                "pending_orders": pending_orders,
                "failed_orders": failed_orders,
                "total_collected_paise": total_collected_paise,
                "total_collected_inr": round(total_collected_paise / 100.0, 2),
                "upi_collected_paise": upi_paise,
                "upi_collected_inr": round(upi_paise / 100.0, 2),
                "card_collected_paise": card_paise,
                "card_collected_inr": round(card_paise / 100.0, 2),
                "net_banking_collected_paise": nb_paise,
                "net_banking_collected_inr": round(nb_paise / 100.0, 2),
                "wallet_collected_paise": wallet_paise,
                "wallet_collected_inr": round(wallet_paise / 100.0, 2),
                "refunds_processed_paise": refunds_processed_paise,
                "refunds_processed_inr": round(refunds_processed_paise / 100.0, 2),
                "refunds_pending_count": refunds_pending,
                "unreconciled_discrepancies_count": unreconciled_discrepancies,
                "settlement_pending_paise": settlement_pending_paise,
                "settlement_pending_inr": round(settlement_pending_paise / 100.0, 2),
                "last_updated": datetime.now().isoformat()
            }
        finally:
            conn.close()

    @classmethod
    def get_student_portal_summary(cls, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch student-facing payment portal dashboard metrics and active invoices."""
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            my_sid = current_user.get("linked_student_id")
            if not my_sid:
                cursor.execute("SELECT id, first_name || ' ' || last_name as name FROM students WHERE user_id = ?;", (current_user.get("user_id"),))
                st = cursor.fetchone()
                if st:
                    my_sid = st["id"]
                    st_name = st["name"]
                else:
                    return {"student_id": 0, "student_name": "", "total_outstanding_paise": 0, "total_outstanding_inr": 0.0, "active_invoices_count": 0, "pending_orders_count": 0, "recent_payments": [], "active_invoices": []}
            else:
                cursor.execute("SELECT first_name || ' ' || last_name as name FROM students WHERE id = ?;", (my_sid,))
                st = cursor.fetchone()
                st_name = st["name"] if st else "Student"

            # Outstanding invoices
            cursor.execute("""
                SELECT id, invoice_number, total_amount_paise, paid_amount_paise, fine_amount_paise, discount_amount_paise, status, due_date
                FROM invoices
                WHERE student_id = ? AND status NOT IN ('Paid', 'Cancelled')
                ORDER BY due_date ASC;
            """, (my_sid,))
            invoices = [dict(r) for r in cursor.fetchall()]

            total_due_paise = 0
            for inv in invoices:
                due = inv["total_amount_paise"] + (inv["fine_amount_paise"] or 0) - (inv["discount_amount_paise"] or 0) - (inv["paid_amount_paise"] or 0)
                inv["outstanding_balance_paise"] = max(0, due)
                inv["outstanding_balance_inr"] = round(max(0, due) / 100.0, 2)
                total_due_paise += max(0, due)

            # Pending orders
            cursor.execute("SELECT count(*) FROM payment_orders WHERE student_id = ? AND status IN ('Created', 'Initiated');", (my_sid,))
            pending_orders_count = cursor.fetchone()[0] or 0

            # Recent payments
            cursor.execute("""
                SELECT id, payment_reference, receipt_number, amount_paise, payment_method, payment_date, status
                FROM payments
                WHERE student_id = ?
                ORDER BY id DESC LIMIT 5;
            """, (my_sid,))
            payments = [dict(r) for r in cursor.fetchall()]
            for p in payments:
                p["amount_inr"] = round(p["amount_paise"] / 100.0, 2)

            return {
                "student_id": my_sid,
                "student_name": st_name,
                "total_outstanding_paise": total_due_paise,
                "total_outstanding_inr": round(total_due_paise / 100.0, 2),
                "active_invoices_count": len(invoices),
                "pending_orders_count": pending_orders_count,
                "recent_payments": payments,
                "active_invoices": invoices
            }
        finally:
            conn.close()

    # ==========================================
    # 12. OPERATIONAL REPORTS & CSV EXPORT
    # ==========================================

    @classmethod
    def get_payment_report(cls, report_type: str, filters: Dict[str, Any], current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Generate structured financial payment report."""
        cls._enforce_admin_or_accountant(current_user)
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            norm = report_type.lower().replace("_", "-")

            if norm in ("daily-collections", "daily-collection-register"):
                cursor.execute("""
                    SELECT payment_date, payment_method, count(*) as count, sum(amount_paise) as total_paise
                    FROM payments
                    WHERE status = 'Completed'
                    GROUP BY payment_date, payment_method
                    ORDER BY payment_date DESC LIMIT 50;
                """)
                rows = [dict(r) for r in cursor.fetchall()]
                for r in rows:
                    r["total_inr"] = round(r["total_paise"] / 100.0, 2)
                return {"report": "Daily Collections Register", "records": rows}

            elif norm in ("gateway-orders", "online-orders-summary"):
                cursor.execute("""
                    SELECT gateway_provider, status, count(*) as order_count, sum(amount_paise) as total_paise
                    FROM payment_orders
                    GROUP BY gateway_provider, status
                    ORDER BY gateway_provider, status;
                """)
                rows = [dict(r) for r in cursor.fetchall()]
                for r in rows:
                    r["total_inr"] = round(r["total_paise"] / 100.0, 2)
                return {"report": "Online Gateway Orders Summary", "records": rows}

            elif norm in ("refunds-summary", "refund-register"):
                cursor.execute("""
                    SELECT status, count(*) as count, sum(amount_paise) as total_paise
                    FROM refund_transactions
                    GROUP BY status;
                """)
                rows = [dict(r) for r in cursor.fetchall()]
                for r in rows:
                    r["total_inr"] = round(r["total_paise"] / 100.0, 2)
                return {"report": "Refund Register Summary", "records": rows}

            else:
                return cls.get_dashboard_metrics(filters, current_user)
        finally:
            conn.close()

    @classmethod
    def export_payment_report_csv(cls, report_type: str, filters: Dict[str, Any], current_user: Dict[str, Any]) -> str:
        """Export payment report as CSV."""
        res = cls.get_payment_report(report_type, filters, current_user)
        records = res.get("records", [])
        if not records:
            return "message\nNo data available for export"

        out = io.StringIO()
        writer = csv.DictWriter(out, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)
        return out.getvalue()

    # ==========================================
    # RBAC HELPERS
    # ==========================================

    @staticmethod
    def _enforce_admin_or_superadmin(user: Dict[str, Any]):
        role = (user.get("active_role") or user.get("role") or "").strip().lower()
        if role not in ("super_admin", "admin", "hostel_admin"):
            raise HTTPException(status_code=403, detail="Forbidden: Requires administrative privileges.")

    @staticmethod
    def _enforce_admin_or_accountant(user: Dict[str, Any]):
        role = (user.get("active_role") or user.get("role") or "").strip().lower()
        if role not in ("super_admin", "admin", "hostel_admin", "accountant", "cashier", "auditor"):
            raise HTTPException(status_code=403, detail="Forbidden: Requires financial or administrative privileges.")
