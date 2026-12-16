"""
Procurement, Vendor & Purchase Order Management Service
Module 4.4
"""

import json
import logging
import uuid
from datetime import datetime, date, timezone
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.procurement_dto import (
    VendorCreate, VendorUpdate, VendorDocumentCreate, VendorVerificationAction,
    ProcurementCategoryCreate,
    PurchaseRequisitionCreate, PurchaseRequisitionReview,
    RFQCreate, RFQVendorInvite,
    VendorQuotationCreate, QuotationEvaluationCreate,
    PurchaseOrderCreateFromRequisition, PurchaseOrderDecision, PurchaseOrderAmendmentCreate,
    GoodsReceiptCreate, QualityInspectionCreate,
    PurchaseReturnCreate, PurchaseReturnCreditNote,
    VendorContractCreate,
    VendorPerformanceReviewCreate
)

logger = logging.getLogger("hms_app")


class ProcurementService:

    @classmethod
    def _gen_ref(cls, prefix: str, conn, table: str, col: str) -> str:
        cur_year_month = date.today().strftime("%Y%m")
        cursor = conn.cursor()
        row = cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE 'HMS-{prefix}-{cur_year_month}-%'").fetchone()
        count = (row[0] if row else 0) + 1
        return f"HMS-{prefix}-{cur_year_month}-{count:04d}"

    # =========================================================================
    # 1. Centralized Vendor Master & Documents
    # =========================================================================
    @classmethod
    def list_vendors(cls, status: Optional[str] = None, search: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            query = "SELECT * FROM suppliers WHERE 1=1"
            params = []
            if status:
                query += " AND onboarding_status = ?"
                params.append(status)
            if search:
                query += " AND (name LIKE ? OR vendor_code LIKE ? OR category LIKE ?)"
                params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])
            query += " ORDER BY id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_vendor(cls, supplier_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            v = conn.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
            if not v:
                raise HTTPException(status_code=404, detail="Vendor not found.")
            docs = conn.execute("SELECT * FROM vendor_documents WHERE supplier_id = ?", (supplier_id,)).fetchall()
            contracts = conn.execute("SELECT * FROM vendor_contracts WHERE supplier_id = ?", (supplier_id,)).fetchall()
            reviews = conn.execute("SELECT * FROM vendor_performance_reviews WHERE supplier_id = ? ORDER BY id DESC", (supplier_id,)).fetchall()
            res = dict(v)
            res["documents"] = docs
            res["contracts"] = contracts
            res["performance_reviews"] = reviews
            return res

    @classmethod
    def create_vendor(cls, payload: VendorCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            # Duplicate check
            dup = cursor.execute(
                "SELECT id, name FROM suppliers WHERE (pan_number = ? AND pan_number IS NOT NULL AND pan_number != '') "
                "OR (gstin = ? AND gstin IS NOT NULL AND gstin != '') "
                "OR (name = ? AND phone = ?)",
                (payload.pan_number, payload.gstin, payload.name, payload.phone)
            ).fetchone()
            if dup:
                raise HTTPException(status_code=400, detail=f"Vendor already registered under existing ID {dup[0]} ({dup[1]}).")

            code = cls._gen_ref("VND", conn, "suppliers", "vendor_code")

            cursor.execute("""
                INSERT INTO suppliers (
                    name, contact_person, phone, email, address, category,
                    vendor_code, business_type, pan_number, gstin, tax_classification,
                    registration_number, bank_name, bank_account_holder, bank_account_number,
                    bank_ifsc, bank_branch, payment_terms, credit_period_days,
                    onboarding_status, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.name, payload.contact_person, payload.phone, payload.email, payload.address, payload.category,
                code, payload.business_type, payload.pan_number, payload.gstin, payload.tax_classification,
                payload.registration_number, payload.bank_name, payload.bank_account_holder, payload.bank_account_number,
                payload.bank_ifsc, payload.bank_branch, payload.payment_terms, payload.credit_period_days,
                payload.onboarding_status
            ))
            vid = cursor.lastrowid
            conn.commit()
            return cls.get_vendor(vid)

    @classmethod
    def update_vendor(cls, supplier_id: int, payload: VendorUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = conn.execute("SELECT id FROM suppliers WHERE id = ?", (supplier_id,)).fetchone()
            if not existing:
                raise HTTPException(status_code=404, detail="Vendor not found.")

            fields = []
            params = []
            update_data = payload.model_dump(exclude_unset=True)
            for k, val in update_data.items():
                fields.append(f"{k} = ?")
                params.append(val if not isinstance(val, bool) else (1 if val else 0))

            if fields:
                fields.append("updated_at = CURRENT_TIMESTAMP")
                params.append(supplier_id)
                cursor.execute(f"UPDATE suppliers SET {', '.join(fields)} WHERE id = ?", params)
                conn.commit()

            return cls.get_vendor(supplier_id)

    @classmethod
    def upload_vendor_document(cls, payload: VendorDocumentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO vendor_documents (
                    supplier_id, document_type, document_name, document_url, verification_status
                ) VALUES (?, ?, ?, ?, 'Pending')
            """, (payload.supplier_id, payload.document_type, payload.document_name, payload.document_url))
            doc_id = cursor.lastrowid
            conn.commit()
            row = conn.execute("SELECT * FROM vendor_documents WHERE id = ?", (doc_id,)).fetchone()
            return dict(row)

    @classmethod
    def verify_vendor(cls, payload: VendorVerificationAction, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now_iso = datetime.now(timezone.utc).isoformat()

            # Record verification log
            cursor.execute("""
                INSERT INTO vendor_verification_logs (
                    supplier_id, verification_type, verified_by_user_id, status,
                    verification_method, remarks
                ) VALUES (?, ?, ?, ?, ?, ?)
            """, (
                payload.supplier_id, payload.verification_type, payload.verified_by_user_id,
                payload.status, payload.verification_method, payload.remarks
            ))

            new_status = "Active" if payload.status == "Approved" else "Suspended"
            cursor.execute("""
                UPDATE suppliers
                SET onboarding_status = ?, bank_verification_status = ?,
                    verified_by_user_id = ?, verified_at = ?,
                    verification_method = ?, rejection_remarks = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                new_status, "Verified" if payload.status == "Approved" else "Rejected",
                payload.verified_by_user_id, now_iso, payload.verification_method,
                payload.remarks if payload.status == "Rejected" else None,
                payload.supplier_id
            ))
            conn.commit()
            return cls.get_vendor(payload.supplier_id)

    # =========================================================================
    # 2. Procurement Categories
    # =========================================================================
    @classmethod
    def list_procurement_categories(cls) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            return [dict(r) for r in conn.execute("SELECT * FROM procurement_categories WHERE is_active = 1 ORDER BY id ASC").fetchall()]

    @classmethod
    def create_procurement_category(cls, payload: ProcurementCategoryCreate) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO procurement_categories (code, name, description, inventory_category_id, gl_expense_account_id)
                VALUES (?, ?, ?, ?, ?)
            """, (payload.code, payload.name, payload.description, payload.inventory_category_id, payload.gl_expense_account_id))
            cat_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM procurement_categories WHERE id = ?", (cat_id,)).fetchone())

    # =========================================================================
    # 3. Purchase Requisitions
    # =========================================================================
    @classmethod
    def list_purchase_requisitions(cls, status: Optional[str] = None, department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            query = """
                SELECT pr.*, d.name AS department_name, u.username AS requested_by_username
                FROM purchase_requisitions pr
                LEFT JOIN departments d ON pr.requesting_department_id = d.id
                LEFT JOIN users u ON pr.requesting_user_id = u.id
                WHERE 1=1
            """
            params = []
            if status:
                query += " AND pr.status = ?"
                params.append(status)
            if department_id:
                query += " AND pr.requesting_department_id = ?"
                params.append(department_id)
            query += " ORDER BY pr.id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_purchase_requisition(cls, requisition_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            pr = conn.execute("""
                SELECT pr.*, d.name AS department_name, u.username AS requested_by_username
                FROM purchase_requisitions pr
                LEFT JOIN departments d ON pr.requesting_department_id = d.id
                LEFT JOIN users u ON pr.requesting_user_id = u.id
                WHERE pr.id = ?
            """, (requisition_id,)).fetchone()
            if not pr:
                raise HTTPException(status_code=404, detail="Purchase requisition not found.")
            items = conn.execute("SELECT * FROM purchase_requisition_items WHERE requisition_id = ?", (requisition_id,)).fetchall()
            approvals = conn.execute("SELECT * FROM procurement_approvals WHERE entity_type = 'REQUISITION' AND entity_id = ?", (requisition_id,)).fetchall()
            res = dict(pr)
            res["items"] = items
            res["approvals"] = approvals
            return res

    @classmethod
    def create_purchase_requisition(cls, payload: PurchaseRequisitionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ref = cls._gen_ref("REQ", conn, "purchase_requisitions", "requisition_number")

            total_est = sum(int(round(i.quantity_requested * i.estimated_unit_price_paise)) for i in payload.items)

            cursor.execute("""
                INSERT INTO purchase_requisitions (
                    requisition_number, title, description, requisition_type, priority,
                    requesting_department_id, requesting_user_id, hostel_id, campus_id,
                    budget_category_id, cost_centre_id, estimated_total_paise,
                    required_by_date, justification, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
            """, (
                ref, payload.title, payload.description, payload.requisition_type, payload.priority,
                payload.requesting_department_id, payload.requesting_user_id, payload.hostel_id, payload.campus_id,
                payload.budget_category_id, payload.cost_centre_id, total_est,
                payload.required_by_date, payload.justification
            ))
            pr_id = cursor.lastrowid

            for item in payload.items:
                line_total = int(round(item.quantity_requested * item.estimated_unit_price_paise))
                cursor.execute("""
                    INSERT INTO purchase_requisition_items (
                        requisition_id, item_id, item_name, specifications,
                        quantity_requested, unit_of_measure, estimated_unit_price_paise, estimated_total_paise
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    pr_id, item.item_id, item.item_name, item.specifications,
                    item.quantity_requested, item.unit_of_measure, item.estimated_unit_price_paise, line_total
                ))

            # Audit record
            cursor.execute("""
                INSERT INTO procurement_approvals (
                    entity_type, entity_id, approval_stage, approver_user_id, action, comments
                ) VALUES ('REQUISITION', ?, 'Submitted', ?, 'Submitted', 'Requisition created and submitted')
            """, (pr_id, payload.requesting_user_id))

            conn.commit()
            return cls.get_purchase_requisition(pr_id)

    @classmethod
    def review_purchase_requisition(cls, payload: PurchaseRequisitionReview, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            pr = conn.execute("SELECT * FROM purchase_requisitions WHERE id = ?", (payload.requisition_id,)).fetchone()
            if not pr:
                raise HTTPException(status_code=404, detail="Purchase requisition not found.")

            # Maker-checker separation: requesting user cannot approve their own requisition
            if pr["requesting_user_id"] == payload.reviewer_user_id and payload.action == "Approved":
                raise HTTPException(status_code=400, detail="Maker-Checker violation: Requesting user cannot approve their own requisition.")

            new_status = "Approved" if payload.action == "Approved" else "Rejected"
            if payload.action == "Approved":
                if payload.stage == "Department_Review":
                    new_status = "Dept_Approved"
                elif payload.stage == "Finance_Budget_Review":
                    new_status = "Finance_Approved"
                elif payload.stage == "Procurement_Review":
                    new_status = "Procurement_Approved"

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE purchase_requisitions
                SET status = ?, approved_by_user_id = ?, approved_at = ?,
                    rejection_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                new_status, payload.reviewer_user_id, now_iso,
                payload.comments if payload.action == "Rejected" else None,
                payload.requisition_id
            ))

            cursor.execute("""
                INSERT INTO procurement_approvals (
                    entity_type, entity_id, approval_stage, approver_user_id, action, comments
                ) VALUES ('REQUISITION', ?, ?, ?, ?, ?)
            """, (payload.requisition_id, payload.stage, payload.reviewer_user_id, payload.action, payload.comments))

            conn.commit()
            return cls.get_purchase_requisition(payload.requisition_id)

    # =========================================================================
    # 4. Request for Quotations (RFQ) & Multi-Vendor Ingestion
    # =========================================================================
    @classmethod
    def list_rfqs(cls, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            query = "SELECT * FROM request_for_quotations WHERE 1=1"
            params = []
            if status:
                query += " AND status = ?"
                params.append(status)
            query += " ORDER BY id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_rfq(cls, rfq_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            rfq = conn.execute("SELECT * FROM request_for_quotations WHERE id = ?", (rfq_id,)).fetchone()
            if not rfq:
                raise HTTPException(status_code=404, detail="RFQ not found.")
            invitations = conn.execute("""
                SELECT i.*, s.name AS supplier_name, s.email, s.phone
                FROM rfq_vendor_invitations i
                JOIN suppliers s ON i.supplier_id = s.id
                WHERE i.rfq_id = ?
            """, (rfq_id,)).fetchall()
            quotations = conn.execute("""
                SELECT q.*, s.name AS supplier_name, s.vendor_code
                FROM vendor_quotations q
                JOIN suppliers s ON q.supplier_id = s.id
                WHERE q.rfq_id = ?
            """, (rfq_id,)).fetchall()
            evaluation = conn.execute("SELECT * FROM quotation_evaluations WHERE rfq_id = ?", (rfq_id,)).fetchone()

            res = dict(rfq)
            res["invited_vendors"] = invitations
            res["quotations"] = quotations
            res["evaluation"] = dict(evaluation) if evaluation else None
            return res

    @classmethod
    def create_rfq(cls, payload: RFQCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            rfq_num = cls._gen_ref("RFQ", conn, "request_for_quotations", "rfq_number")
            issue_dt = date.today().isoformat()

            cursor.execute("""
                INSERT INTO request_for_quotations (
                    rfq_number, title, description, requisition_id, procurement_category_id,
                    rfq_type, delivery_location, issue_date, submission_deadline, status, created_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Published', ?)
            """, (
                rfq_num, payload.title, payload.description, payload.requisition_id,
                payload.procurement_category_id, payload.rfq_type, payload.delivery_location,
                issue_dt, payload.submission_deadline, payload.created_by_user_id
            ))
            rfq_id = cursor.lastrowid

            for sid in payload.invited_supplier_ids:
                cursor.execute("""
                    INSERT OR IGNORE INTO rfq_vendor_invitations (rfq_id, supplier_id, invitation_status)
                    VALUES (?, ?, 'Invited')
                """, (rfq_id, sid))

            conn.commit()
            return cls.get_rfq(rfq_id)

    @classmethod
    def invite_vendors_to_rfq(cls, payload: RFQVendorInvite, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            for sid in payload.supplier_ids:
                cursor.execute("""
                    INSERT OR IGNORE INTO rfq_vendor_invitations (rfq_id, supplier_id, invitation_status)
                    VALUES (?, ?, 'Invited')
                """, (payload.rfq_id, sid))
            conn.commit()
            return cls.get_rfq(payload.rfq_id)

    # =========================================================================
    # 5. Vendor Quotations & Comparison Workspace
    # =========================================================================
    @classmethod
    def submit_vendor_quotation(cls, payload: VendorQuotationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            q_num = cls._gen_ref("QOT", conn, "vendor_quotations", "quotation_number")
            sub_dt = payload.submission_date or date.today().isoformat()

            subtotal = sum(int(round(i.quantity * i.unit_price_paise)) for i in payload.items)
            tax_total = sum(int(round(i.quantity * i.unit_price_paise * (i.tax_pct / 100.0))) for i in payload.items)
            total = max(0, subtotal + tax_total + payload.delivery_charges_paise - payload.discount_paise)

            cursor.execute("""
                INSERT INTO vendor_quotations (
                    quotation_number, rfq_id, supplier_id, submission_date, validity_date,
                    subtotal_paise, tax_paise, discount_paise, delivery_charges_paise, total_amount_paise,
                    delivery_timeline_days, payment_terms, warranty_terms, document_url, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Submitted')
            """, (
                q_num, payload.rfq_id, payload.supplier_id, sub_dt, payload.validity_date,
                subtotal, tax_total, payload.discount_paise, payload.delivery_charges_paise, total,
                payload.delivery_timeline_days, payload.payment_terms, payload.warranty_terms,
                payload.document_url
            ))
            q_id = cursor.lastrowid

            for item in payload.items:
                line_total = int(round(item.quantity * item.unit_price_paise * (1.0 + (item.tax_pct / 100.0))))
                cursor.execute("""
                    INSERT INTO vendor_quotation_items (
                        quotation_id, requisition_item_id, item_id, item_name, quantity,
                        unit_price_paise, tax_pct, total_paise
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    q_id, item.requisition_item_id, item.item_id, item.item_name, item.quantity,
                    item.unit_price_paise, item.tax_pct, line_total
                ))

            # Mark vendor invitation status as Quoted
            cursor.execute("""
                UPDATE rfq_vendor_invitations SET invitation_status = 'Quoted', acknowledged_at = ?
                WHERE rfq_id = ? AND supplier_id = ?
            """, (sub_dt, payload.rfq_id, payload.supplier_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM vendor_quotations WHERE id = ?", (q_id,)).fetchone())

    @classmethod
    def get_quotation_comparison(cls, rfq_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            rfq = conn.execute("SELECT * FROM request_for_quotations WHERE id = ?", (rfq_id,)).fetchone()
            if not rfq:
                raise HTTPException(status_code=404, detail="RFQ not found.")

            quotations = conn.execute("""
                SELECT q.*, s.name AS supplier_name, s.vendor_code, s.vendor_rating
                FROM vendor_quotations q
                JOIN suppliers s ON q.supplier_id = s.id
                WHERE q.rfq_id = ?
                ORDER BY q.total_amount_paise ASC
            """, (rfq_id,)).fetchall()

            quot_list = []
            for q in quotations:
                qd = dict(q)
                items = conn.execute("SELECT * FROM vendor_quotation_items WHERE quotation_id = ?", (q["id"],)).fetchall()
                qd["items"] = items
                quot_list.append(qd)

            return {
                "rfq_id": rfq_id,
                "rfq_number": rfq["rfq_number"],
                "rfq_title": rfq["title"],
                "total_bids": len(quot_list),
                "lowest_bid_paise": quot_list[0]["total_amount_paise"] if quot_list else 0,
                "quotations": quot_list
            }

    @classmethod
    def evaluate_quotations(cls, payload: QuotationEvaluationCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            composite = round((0.4 * payload.commercial_score) + (0.6 * payload.technical_score), 2)

            cursor.execute("""
                INSERT INTO quotation_evaluations (
                    rfq_id, evaluator_user_id, selected_quotation_id, technical_score,
                    commercial_score, composite_score, selection_justification, committee_notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload.rfq_id, payload.evaluator_user_id, payload.selected_quotation_id,
                payload.technical_score, payload.commercial_score, composite,
                payload.selection_justification, payload.committee_notes
            ))
            eval_id = cursor.lastrowid

            # Mark selected quotation
            cursor.execute("UPDATE vendor_quotations SET status = 'Selected' WHERE id = ?", (payload.selected_quotation_id,))
            cursor.execute("UPDATE vendor_quotations SET status = 'Rejected' WHERE rfq_id = ? AND id != ?", (payload.rfq_id, payload.selected_quotation_id))

            # Update RFQ status
            cursor.execute("""
                UPDATE request_for_quotations
                SET status = 'Awarded', awarded_quotation_id = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.selected_quotation_id, payload.rfq_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM quotation_evaluations WHERE id = ?", (eval_id,)).fetchone())

    # =========================================================================
    # 6. Purchase Orders (POs) & Amendments
    # =========================================================================
    @classmethod
    def list_purchase_orders(cls, status: Optional[str] = None, supplier_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            query = """
                SELECT po.*, s.name AS supplier_name, s.vendor_code
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                WHERE 1=1
            """
            params = []
            if status:
                query += " AND po.status = ?"
                params.append(status)
            if supplier_id:
                query += " AND po.supplier_id = ?"
                params.append(supplier_id)
            query += " ORDER BY po.id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_purchase_order(cls, po_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            po = conn.execute("""
                SELECT po.*, s.name AS supplier_name, s.vendor_code, s.pan_number, s.gstin, s.email, s.phone
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                WHERE po.id = ?
            """, (po_id,)).fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")
            items = conn.execute("""
                SELECT poi.*, ii.name AS item_name 
                FROM purchase_order_items poi 
                LEFT JOIN inventory_items ii ON poi.item_id = ii.id 
                WHERE poi.po_id = ?
            """, (po_id,)).fetchall()
            amendments = conn.execute("SELECT * FROM purchase_order_amendments WHERE po_id = ?", (po_id,)).fetchall()
            grns = conn.execute("SELECT * FROM goods_receipt_notes WHERE po_id = ?", (po_id,)).fetchall()

            res = dict(po)
            res["items"] = [dict(r) for r in items]
            res["amendments"] = [dict(r) for r in amendments]
            res["goods_receipts"] = [dict(r) for r in grns]
            return res

    @classmethod
    def create_purchase_order_from_requisition(cls, payload: PurchaseOrderCreateFromRequisition, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            pr = conn.execute("SELECT * FROM purchase_requisitions WHERE id = ?", (payload.requisition_id,)).fetchone()
            if not pr:
                raise HTTPException(status_code=404, detail="Purchase requisition not found.")

            po_num = cls._gen_ref("PO", conn, "purchase_orders", "po_number")
            order_dt = date.today().isoformat()
            items = conn.execute("SELECT * FROM purchase_requisition_items WHERE requisition_id = ?", (payload.requisition_id,)).fetchall()

            subtotal = sum(i["estimated_total_paise"] for i in items)
            tax_amount = int(round(subtotal * 0.18))  # Standard 18% GST estimate
            total_amount = subtotal + tax_amount

            # Budget commitment reference
            commit_ref = f"CMT-{po_num}"

            cursor.execute("""
                INSERT INTO purchase_orders (
                    po_number, supplier_id, hostel_id, order_date, expected_delivery_date,
                    total_amount_paise, tax_amount_paise, status, created_by,
                    delivery_address, terms_and_conditions, requisition_id, quotation_id,
                    subtotal_paise, payment_terms, warranty_terms, budget_category_id,
                    cost_centre_id, commitment_reference, fulfillment_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Unfulfilled')
            """, (
                po_num, payload.supplier_id, payload.hostel_id, order_dt, payload.expected_delivery_date,
                total_amount, tax_amount, payload.created_by_user_id,
                payload.delivery_address, payload.terms_and_conditions, payload.requisition_id, payload.quotation_id,
                subtotal, payload.payment_terms, payload.warranty_terms, pr["budget_category_id"],
                pr["cost_centre_id"], commit_ref
            ))
            po_id = cursor.lastrowid

            for item in items:
                item_id = item["item_id"]
                if not item_id:
                    # Look up or create inventory item master record
                    existing_inv = conn.execute("SELECT id FROM inventory_items WHERE name = ?", (item["item_name"],)).fetchone()
                    if existing_inv:
                        item_id = existing_inv["id"] if isinstance(existing_inv, dict) else existing_inv[0]
                    else:
                        unit_p = float(item["estimated_unit_price_paise"]) / 100.0 if item["estimated_unit_price_paise"] else 0.0
                        item_code = f"PROC-{uuid.uuid4().hex[:6].upper()}"
                        
                        inv_cat_id = None
                        if pr and "procurement_category_id" in pr.keys() and pr["procurement_category_id"]:
                            pcat = conn.execute("SELECT inventory_category_id FROM procurement_categories WHERE id = ?", (pr["procurement_category_id"],)).fetchone()
                            if pcat and (pcat["inventory_category_id"] if isinstance(pcat, dict) else pcat[0]):
                                inv_cat_id = pcat["inventory_category_id"] if isinstance(pcat, dict) else pcat[0]
                        if not inv_cat_id:
                            first_cat = conn.execute("SELECT id FROM inventory_categories ORDER BY id ASC LIMIT 1").fetchone()
                            inv_cat_id = (first_cat["id"] if isinstance(first_cat, dict) else first_cat[0]) if first_cat else 1

                        cursor.execute("""
                            INSERT INTO inventory_items (
                                item_code, name, category_id, supplier_id, hostel_id, unit, quantity_in_stock, unit_price, status, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, 'Active', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                        """, (item_code, item["item_name"], inv_cat_id, payload.supplier_id, payload.hostel_id, item["unit_of_measure"] or "Unit", unit_p))
                        item_id = cursor.lastrowid
                    cursor.execute("UPDATE purchase_requisition_items SET item_id = ? WHERE id = ?", (item_id, item["id"]))

                cursor.execute("""
                    INSERT INTO purchase_order_items (
                        po_id, item_id, ordered_quantity, unit_price_paise, total_paise, received_quantity, unit
                    ) VALUES (?, ?, ?, ?, ?, 0.0, ?)
                """, (
                    po_id, item_id, item["quantity_requested"], item["estimated_unit_price_paise"],
                    item["estimated_total_paise"], item["unit_of_measure"]
                ))

            # Update requisition status to PO_Created
            cursor.execute("UPDATE purchase_requisitions SET status = 'PO_Created', updated_at = CURRENT_TIMESTAMP WHERE id = ?", (payload.requisition_id,))

            conn.commit()
            return cls.get_purchase_order(po_id)

    @classmethod
    def decide_purchase_order(cls, payload: PurchaseOrderDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            po = conn.execute("SELECT * FROM purchase_orders WHERE id = ?", (payload.po_id,)).fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")

            now_iso = datetime.now(timezone.utc).isoformat()
            new_status = "Approved" if payload.action == "Approved" else "Cancelled"

            cursor.execute("""
                UPDATE purchase_orders
                SET status = ?, approved_by = ?, approved_at = ?,
                    cancellation_reason = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                new_status, payload.approved_by_user_id, now_iso,
                payload.remarks if payload.action == "Cancelled" else None,
                payload.po_id
            ))

            # Prompt 15 Budget Commitment Integration
            b_cat_id = po["budget_category_id"] or 4
            b_row = conn.execute("""
                SELECT id, committed_paise FROM institutional_budgets
                WHERE budget_category_id = ? AND status IN ('Active', 'Approved')
                ORDER BY id ASC LIMIT 1
            """, (b_cat_id,)).fetchone()

            if b_row:
                if payload.action == "Approved":
                    # Record commitment
                    new_cmt = b_row["committed_paise"] + po["total_amount_paise"]
                    cursor.execute("UPDATE institutional_budgets SET committed_paise = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_cmt, b_row["id"]))
                elif payload.action == "Cancelled" and po["status"] == "Approved":
                    # Release commitment
                    new_cmt = max(0, b_row["committed_paise"] - po["total_amount_paise"])
                    cursor.execute("UPDATE institutional_budgets SET committed_paise = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (new_cmt, b_row["id"]))

            conn.commit()
            return cls.get_purchase_order(payload.po_id)

    @classmethod
    def create_po_amendment(cls, payload: PurchaseOrderAmendmentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            po = conn.execute("SELECT * FROM purchase_orders WHERE id = ?", (payload.po_id,)).fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")

            next_rev = po["revision_number"] + 1
            amd_num = f"AMD-{po['po_number']}-R{next_rev}"

            cursor.execute("""
                INSERT INTO purchase_order_amendments (
                    amendment_number, po_id, revision_number, change_reason, changes_json,
                    old_total_paise, new_total_paise, requested_by_user_id, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Approved')
            """, (
                amd_num, payload.po_id, next_rev, payload.change_reason, payload.changes_json,
                po["total_amount_paise"], payload.new_total_paise, payload.requested_by_user_id
            ))
            amd_id = cursor.lastrowid

            # Update PO revision number and total amount
            cursor.execute("""
                UPDATE purchase_orders
                SET revision_number = ?, total_amount_paise = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (next_rev, payload.new_total_paise, payload.po_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM purchase_order_amendments WHERE id = ?", (amd_id,)).fetchone())

    # =========================================================================
    # 7. Goods Receipt Note (GRN) & Quality Inspection
    # =========================================================================
    @classmethod
    def create_goods_receipt(cls, payload: GoodsReceiptCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            po = conn.execute("SELECT * FROM purchase_orders WHERE id = ?", (payload.po_id,)).fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")
            if po["status"] not in ("Approved", "Partially_Fulfilled"):
                raise HTTPException(status_code=400, detail=f"Cannot receive goods for PO in {po['status']} status. PO must be Approved.")

            grn_num = cls._gen_ref("GRN", conn, "goods_receipt_notes", "grn_number")
            rec_dt = payload.receipt_date or date.today().isoformat()

            cursor.execute("""
                INSERT INTO goods_receipt_notes (
                    grn_number, po_id, supplier_id, receipt_date, delivery_challan_number,
                    delivery_challan_date, received_by_user_id, hostel_id, total_received_items,
                    inspection_status, status, general_remarks
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', 'Received', ?)
            """, (
                grn_num, payload.po_id, po["supplier_id"], rec_dt, payload.delivery_challan_number,
                payload.delivery_challan_date, payload.received_by_user_id, payload.hostel_id,
                len(payload.items), payload.general_remarks
            ))
            grn_id = cursor.lastrowid

            total_delivered = 0
            for item in payload.items:
                item_id = item.item_id
                ordered_qty = 0.0
                if item.po_item_id:
                    poi = conn.execute("SELECT item_id, ordered_quantity FROM purchase_order_items WHERE id = ?", (item.po_item_id,)).fetchone()
                    if poi:
                        if not item_id:
                            item_id = poi["item_id"] if isinstance(poi, dict) else poi[0]
                        ordered_qty = poi["ordered_quantity"] if isinstance(poi, dict) else poi[1]

                cursor.execute("""
                    INSERT INTO goods_receipt_items (
                        grn_id, po_item_id, item_id, item_name, ordered_quantity,
                        delivered_quantity, accepted_quantity, rejected_quantity, unit_price_paise,
                        accepted_amount_paise, rejection_reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    grn_id, item.po_item_id, item_id, item.item_name, ordered_qty,
                    item.delivered_quantity, item.accepted_quantity, item.rejected_quantity,
                    item.unit_price_paise, int(round(item.accepted_quantity * item.unit_price_paise)),
                    item.rejection_reason
                ))
                total_delivered += item.delivered_quantity

                # Update PO item received quantity
                cursor.execute("""
                    UPDATE purchase_order_items
                    SET received_quantity = received_quantity + ?
                    WHERE id = ?
                """, (item.delivered_quantity, item.po_item_id))

            # Update PO fulfillment status
            cursor.execute("""
                UPDATE purchase_orders
                SET fulfillment_status = 'Partially_Fulfilled', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.po_id,))

            conn.commit()
            return dict(conn.execute("SELECT * FROM goods_receipt_notes WHERE id = ?", (grn_id,)).fetchone())

    @classmethod
    def execute_quality_inspection(cls, payload: QualityInspectionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            grn = conn.execute("SELECT * FROM goods_receipt_notes WHERE id = ?", (payload.grn_id,)).fetchone()
            if not grn:
                raise HTTPException(status_code=404, detail="Goods receipt note not found.")

            insp_ref = cls._gen_ref("QIN", conn, "quality_inspections", "inspection_reference")
            insp_dt = date.today().isoformat()

            cursor.execute("""
                INSERT INTO quality_inspections (
                    inspection_reference, grn_id, inspector_user_id, inspection_date,
                    defect_classification, action_taken, checklist_results_json,
                    inspector_notes, vendor_notified
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                insp_ref, payload.grn_id, payload.inspector_user_id, insp_dt,
                payload.defect_classification, payload.action_taken, payload.checklist_results_json,
                payload.inspector_notes, 1 if payload.vendor_notified else 0
            ))
            insp_id = cursor.lastrowid

            # Update GRN status
            grn_status = "Accepted" if payload.action_taken == "Accepted" else "Partially_Accepted"
            cursor.execute("""
                UPDATE goods_receipt_notes
                SET inspection_status = ?, status = 'Stock_Updated', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (grn_status, payload.grn_id))

            # Inventory Stock Update: Increment inventory_items stock ONLY for accepted goods!
            items = conn.execute("SELECT * FROM goods_receipt_items WHERE grn_id = ?", (payload.grn_id,)).fetchall()
            for itm in items:
                acc_qty = itm["accepted_quantity"]
                if acc_qty > 0 and itm["item_id"]:
                    # Update inventory_items
                    cursor.execute("""
                        UPDATE inventory_items
                        SET quantity_in_stock = quantity_in_stock + ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (acc_qty, itm["item_id"]))

                    # Log in inventory_transactions
                    tx_ref = f"TX-GRN-{grn['grn_number']}-{itm['id']}"
                    cursor.execute("""
                        INSERT INTO inventory_transactions (
                            transaction_reference, item_id, transaction_type, quantity,
                            unit_price, total_amount, supplier_id, invoice_reference,
                            purchase_date, purpose, approval_status, notes
                        ) VALUES (?, ?, 'Stock_In', ?, ?, ?, ?, ?, ?, 'Procurement Stock Inward', 'Approved', ?)
                    """, (
                        tx_ref, itm["item_id"], acc_qty, itm["unit_price_paise"] / 100.0,
                        (acc_qty * itm["unit_price_paise"]) / 100.0, grn["supplier_id"],
                        grn["grn_number"], insp_dt, f"Stock received via GRN {grn['grn_number']}"
                    ))
                    tx_id = cursor.lastrowid

                    cursor.execute("UPDATE goods_receipt_items SET stock_transaction_id = ? WHERE id = ?", (tx_id, itm["id"]))

            conn.commit()
            return dict(conn.execute("SELECT * FROM quality_inspections WHERE id = ?", (insp_id,)).fetchone())

    # =========================================================================
    # 8. Purchase Returns & Claims
    # =========================================================================
    @classmethod
    def create_purchase_return(cls, payload: PurchaseReturnCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ret_num = cls._gen_ref("PRN", conn, "purchase_returns", "return_number")
            ret_dt = date.today().isoformat()

            total_paise = sum(int(round(i.quantity_returned * i.unit_price_paise)) for i in payload.items)

            cursor.execute("""
                INSERT INTO purchase_returns (
                    return_number, po_id, grn_id, supplier_id, return_date,
                    return_reason, total_return_amount_paise, action_status, processed_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Requested', ?)
            """, (
                ret_num, payload.po_id, payload.grn_id, payload.supplier_id, ret_dt,
                payload.return_reason, total_paise, payload.processed_by_user_id
            ))
            ret_id = cursor.lastrowid

            for item in payload.items:
                line_total = int(round(item.quantity_returned * item.unit_price_paise))
                cursor.execute("""
                    INSERT INTO purchase_return_items (
                        return_id, grn_item_id, item_id, item_name, quantity_returned,
                        unit_price_paise, total_paise, condition_notes
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ret_id, item.grn_item_id, item.item_id, item.item_name, item.quantity_returned,
                    item.unit_price_paise, line_total, item.condition_notes
                ))

                # If item exists in inventory, deduct return quantity
                if item.item_id:
                    cursor.execute("""
                        UPDATE inventory_items
                        SET quantity_in_stock = max(0, quantity_in_stock - ?), updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (item.quantity_returned, item.item_id))

                    tx_ref = f"TX-RET-{ret_num}-{item.item_id}"
                    cursor.execute("""
                        INSERT INTO inventory_transactions (
                            transaction_reference, item_id, transaction_type, quantity,
                            unit_price, total_amount, supplier_id, purchase_date,
                            purpose, approval_status, notes
                        ) VALUES (?, ?, 'Stock_Out', ?, ?, ?, ?, ?, 'Vendor Return', 'Approved', ?)
                    """, (
                        tx_ref, item.item_id, item.quantity_returned, item.unit_price_paise / 100.0,
                        line_total / 100.0, payload.supplier_id, ret_dt, f"Return to vendor: {payload.return_reason}"
                    ))

            conn.commit()
            return dict(conn.execute("SELECT * FROM purchase_returns WHERE id = ?", (ret_id,)).fetchone())

    @classmethod
    def settle_purchase_return_credit_note(cls, payload: PurchaseReturnCreditNote, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ret = conn.execute("SELECT * FROM purchase_returns WHERE id = ?", (payload.return_id,)).fetchone()
            if not ret:
                raise HTTPException(status_code=404, detail="Purchase return not found.")

            cursor.execute("""
                UPDATE purchase_returns
                SET credit_note_reference = ?, credit_note_amount_paise = ?,
                    action_status = ?, approved_by_user_id = ?
                WHERE id = ?
            """, (
                payload.credit_note_reference, payload.credit_note_amount_paise,
                payload.action_status, payload.approved_by_user_id, payload.return_id
            ))
            conn.commit()
            return dict(conn.execute("SELECT * FROM purchase_returns WHERE id = ?", (payload.return_id,)).fetchone())

    # =========================================================================
    # 9. Vendor Contracts & Rate Agreements
    # =========================================================================
    @classmethod
    def create_vendor_contract(cls, payload: VendorContractCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            ctr_ref = cls._gen_ref("CTR", conn, "vendor_contracts", "contract_reference")

            cursor.execute("""
                INSERT INTO vendor_contracts (
                    contract_reference, supplier_id, title, contract_type, start_date, end_date,
                    total_contract_value_paise, payment_terms, sla_terms, renewal_conditions,
                    document_url, status, approved_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?)
            """, (
                ctr_ref, payload.supplier_id, payload.title, payload.contract_type,
                payload.start_date, payload.end_date, payload.total_contract_value_paise,
                payload.payment_terms, payload.sla_terms, payload.renewal_conditions,
                payload.document_url, payload.approved_by_user_id
            ))
            ctr_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM vendor_contracts WHERE id = ?", (ctr_id,)).fetchone())

    @classmethod
    def list_vendor_contracts(cls, supplier_id: Optional[int] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            query = """
                SELECT vc.*, s.name AS supplier_name, s.vendor_code
                FROM vendor_contracts vc
                JOIN suppliers s ON vc.supplier_id = s.id
                WHERE 1=1
            """
            params = []
            if supplier_id:
                query += " AND vc.supplier_id = ?"
                params.append(supplier_id)
            if status:
                query += " AND vc.status = ?"
                params.append(status)
            query += " ORDER BY vc.id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    # =========================================================================
    # 10. Vendor Performance Reviews
    # =========================================================================
    @classmethod
    def create_vendor_performance_review(cls, payload: VendorPerformanceReviewCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            rev_ref = cls._gen_ref("VPR", conn, "vendor_performance_reviews", "review_reference")

            # Weighted composite score out of 100
            composite = round(
                (0.35 * payload.timeliness_score) +
                (0.35 * payload.quality_score) +
                (0.15 * payload.quantity_accuracy_score) +
                (0.15 * payload.pricing_score),
                2
            )

            cursor.execute("""
                INSERT INTO vendor_performance_reviews (
                    review_reference, supplier_id, evaluation_period, timeliness_score,
                    quality_score, quantity_accuracy_score, pricing_score, composite_score,
                    reviewer_user_id, remarks, recommendation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                rev_ref, payload.supplier_id, payload.evaluation_period,
                payload.timeliness_score, payload.quality_score, payload.quantity_accuracy_score,
                payload.pricing_score, composite, payload.reviewer_user_id,
                payload.remarks, payload.recommendation
            ))
            rev_id = cursor.lastrowid

            # Update vendor rating out of 5 stars
            star_rating = round(composite / 20.0, 1)
            cursor.execute("UPDATE suppliers SET vendor_rating = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (star_rating, payload.supplier_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM vendor_performance_reviews WHERE id = ?", (rev_id,)).fetchone())

    @classmethod
    def list_vendor_performance_reviews(cls, supplier_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            query = """
                SELECT vpr.*, s.name AS supplier_name, s.vendor_code
                FROM vendor_performance_reviews vpr
                JOIN suppliers s ON vpr.supplier_id = s.id
                WHERE 1=1
            """
            params = []
            if supplier_id:
                query += " AND vpr.supplier_id = ?"
                params.append(supplier_id)
            query += " ORDER BY vpr.id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    # =========================================================================
    # 11. Procurement Dashboard & Reports
    # =========================================================================
    @classmethod
    def get_procurement_dashboard(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            conn.row_factory = cls._dict_row_factory
            total_vendors = conn.execute("SELECT COUNT(*) AS c FROM suppliers WHERE is_active = 1").fetchone()["c"]
            verified_vendors = conn.execute("SELECT COUNT(*) AS c FROM suppliers WHERE onboarding_status = 'Active'").fetchone()["c"]
            pending_pr = conn.execute("SELECT COUNT(*) AS c FROM purchase_requisitions WHERE status IN ('Submitted', 'Dept_Approved', 'Finance_Approved')").fetchone()["c"]
            active_rfqs = conn.execute("SELECT COUNT(*) AS c FROM request_for_quotations WHERE status = 'Published'").fetchone()["c"]
            open_pos = conn.execute("SELECT COUNT(*) AS c FROM purchase_orders WHERE status IN ('Submitted', 'Approved')").fetchone()["c"]
            pending_grns = conn.execute("SELECT COUNT(*) AS c FROM goods_receipt_notes WHERE inspection_status = 'Pending'").fetchone()["c"]

            po_spend_row = conn.execute("SELECT coalesce(SUM(total_amount_paise), 0) AS s FROM purchase_orders WHERE status = 'Approved'").fetchone()
            total_spend_paise = po_spend_row["s"] if po_spend_row else 0

            return {
                "total_vendors": total_vendors,
                "verified_vendors": verified_vendors,
                "pending_requisitions": pending_pr,
                "active_rfqs": active_rfqs,
                "open_purchase_orders": open_pos,
                "pending_goods_receipts": pending_grns,
                "approved_po_spend_paise": total_spend_paise
            }

    @staticmethod
    def _dict_row_factory(cursor, row):
        return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}
