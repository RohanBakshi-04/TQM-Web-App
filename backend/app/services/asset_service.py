"""
Fixed Asset, Equipment & Institutional Asset Lifecycle Management Service
Module 4.5
"""

import json
import logging
import uuid
from datetime import datetime, date, timezone
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.asset_dto import (
    AssetCategoryCreate, AssetCategoryUpdate,
    FixedAssetCreate, FixedAssetUpdate, AssetCapitalizationDecision,
    AssetAssignmentCreate, AssetAssignmentReturn,
    AssetTransferRequest, AssetTransferReview, AssetTransferDispatch, AssetTransferReceive,
    AssetWarrantyCreate, AssetInsuranceCreate, AssetInsuranceClaim,
    AssetMaintenanceRecordCreate,
    AssetVerificationSessionCreate, AssetVerificationRecordItem,
    AssetDepreciationProfileCreate, AssetDepreciationRunRequest,
    AssetDisposalRequest, AssetDisposalDecision,
    AssetIncidentReport, AssetIncidentUpdate,
    AssetReservationRequest, AssetReservationCheckOut, AssetReservationCheckIn
)
from backend.app.models.accounting_dto import JournalEntryCreateDTO, JournalEntryLineItemDTO
from backend.app.services.accounting_service import AccountingService

logger = logging.getLogger(__name__)


class AssetService:

    @classmethod
    def _gen_ref(cls, prefix: str, conn, table: str, col: str) -> str:
        cur_year_month = date.today().strftime("%Y%m")
        cursor = conn.cursor()
        row = cursor.execute(f"SELECT COUNT(*) FROM {table} WHERE {col} LIKE 'HMS-{prefix}-{cur_year_month}-%'").fetchone()
        count = (row[0] if row else 0) + 1
        return f"HMS-{prefix}-{cur_year_month}-{count:04d}"

    # =========================================================================
    # 1. Asset Categories Master
    # =========================================================================
    @classmethod
    def list_asset_categories(cls, is_active: Optional[bool] = None) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT ac.*, 
                       a.account_name AS gl_asset_account_name, a.account_code AS gl_asset_account_code,
                       d.account_name AS gl_depreciation_account_name, d.account_code AS gl_depreciation_account_code,
                       ad.account_name AS gl_accumulated_depreciation_account_name, ad.account_code AS gl_accumulated_depreciation_account_code
                FROM asset_categories ac
                LEFT JOIN chart_of_accounts a ON ac.gl_asset_account_id = a.id
                LEFT JOIN chart_of_accounts d ON ac.gl_depreciation_account_id = d.id
                LEFT JOIN chart_of_accounts ad ON ac.gl_accumulated_depreciation_account_id = ad.id
                WHERE 1=1
            """
            params = []
            if is_active is not None:
                query += " AND ac.is_active = ?"
                params.append(1 if is_active else 0)
            query += " ORDER BY ac.id ASC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_asset_category(cls, category_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("SELECT * FROM asset_categories WHERE id = ?", (category_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Asset category not found.")
            return dict(row)

    @classmethod
    def create_asset_category(cls, payload: AssetCategoryCreate) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            existing = cursor.execute("SELECT id FROM asset_categories WHERE code = ?", (payload.code.strip().upper(),)).fetchone()
            if existing:
                raise HTTPException(status_code=400, detail=f"Asset category code '{payload.code}' already exists.")

            cursor.execute("""
                INSERT INTO asset_categories (
                    code, name, classification, depreciation_method, default_useful_life_years,
                    default_salvage_value_pct, gl_asset_account_id, gl_depreciation_account_id,
                    gl_accumulated_depreciation_account_id, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.code.strip().upper(), payload.name.strip(), payload.classification,
                payload.depreciation_method, payload.default_useful_life_years,
                payload.default_salvage_value_pct, payload.gl_asset_account_id,
                payload.gl_depreciation_account_id, payload.gl_accumulated_depreciation_account_id
            ))
            cat_id = cursor.lastrowid
            conn.commit()
            return cls.get_asset_category(cat_id)

    # =========================================================================
    # 2. Centralized Fixed Asset Register
    # =========================================================================
    @classmethod
    def list_fixed_assets(
        cls,
        category_id: Optional[int] = None,
        classification: Optional[str] = None,
        operational_status: Optional[str] = None,
        asset_condition: Optional[str] = None,
        hostel_id: Optional[int] = None,
        room_id: Optional[int] = None,
        assigned_user_id: Optional[int] = None,
        capitalization_status: Optional[str] = None,
        is_reservable: Optional[bool] = None,
        search: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        with get_db_connection() as conn:
            query = """
                SELECT fa.*, ac.name AS category_name, ac.code AS category_code,
                       h.name AS hostel_name, r.room_number, d.name AS department_name,
                       u.username AS assigned_username, (u.first_name || ' ' || u.last_name) AS assigned_user_fullname,
                       s.name AS supplier_name
                FROM fixed_assets fa
                JOIN asset_categories ac ON fa.category_id = ac.id
                LEFT JOIN hostels h ON fa.hostel_id = h.id
                LEFT JOIN rooms r ON fa.room_id = r.id
                LEFT JOIN departments d ON fa.department_id = d.id
                LEFT JOIN users u ON fa.assigned_to_user_id = u.id
                LEFT JOIN suppliers s ON fa.supplier_id = s.id
                WHERE 1=1
            """
            params = []
            if category_id:
                query += " AND fa.category_id = ?"
                params.append(category_id)
            if classification:
                query += " AND fa.classification = ?"
                params.append(classification)
            if operational_status:
                query += " AND fa.operational_status = ?"
                params.append(operational_status)
            if asset_condition:
                query += " AND fa.asset_condition = ?"
                params.append(asset_condition)
            if hostel_id:
                query += " AND fa.hostel_id = ?"
                params.append(hostel_id)
            if room_id:
                query += " AND fa.room_id = ?"
                params.append(room_id)
            if assigned_user_id:
                query += " AND fa.assigned_to_user_id = ?"
                params.append(assigned_user_id)
            if capitalization_status:
                query += " AND fa.capitalization_status = ?"
                params.append(capitalization_status)
            if is_reservable is not None:
                query += " AND fa.is_reservable = ?"
                params.append(1 if is_reservable else 0)
            if search:
                query += " AND (fa.name LIKE ? OR fa.asset_tag LIKE ? OR fa.serial_number LIKE ? OR fa.barcode LIKE ?)"
                params.extend([f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"])

            query += " ORDER BY fa.id DESC"
            return [dict(r) for r in conn.execute(query, params).fetchall()]

    @classmethod
    def get_fixed_asset(cls, asset_id: int) -> Dict[str, Any]:
        with get_db_connection() as conn:
            row = conn.execute("""
                SELECT fa.*, ac.name AS category_name, ac.code AS category_code,
                       h.name AS hostel_name, r.room_number, b.name AS building_name,
                       d.name AS department_name, u.username AS assigned_username,
                       s.name AS supplier_name, po.po_number, grn.grn_number
                FROM fixed_assets fa
                JOIN asset_categories ac ON fa.category_id = ac.id
                LEFT JOIN hostels h ON fa.hostel_id = h.id
                LEFT JOIN rooms r ON fa.room_id = r.id
                LEFT JOIN buildings b ON fa.building_id = b.id
                LEFT JOIN departments d ON fa.department_id = d.id
                LEFT JOIN users u ON fa.assigned_to_user_id = u.id
                LEFT JOIN suppliers s ON fa.supplier_id = s.id
                LEFT JOIN purchase_orders po ON fa.po_id = po.id
                LEFT JOIN goods_receipt_notes grn ON fa.grn_id = grn.id
                WHERE fa.id = ?
            """, (asset_id,)).fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Fixed asset not found.")

            res = dict(row)
            res["assignments"] = [dict(r) for r in conn.execute("SELECT * FROM asset_assignments WHERE asset_id = ? ORDER BY id DESC", (asset_id,)).fetchall()]
            res["warranties"] = [dict(r) for r in conn.execute("SELECT * FROM asset_warranties WHERE asset_id = ? ORDER BY id DESC", (asset_id,)).fetchall()]
            res["insurances"] = [dict(r) for r in conn.execute("SELECT * FROM asset_insurances WHERE asset_id = ? ORDER BY id DESC", (asset_id,)).fetchall()]
            res["maintenance_records"] = [dict(r) for r in conn.execute("SELECT * FROM asset_maintenance_records WHERE asset_id = ? ORDER BY id DESC", (asset_id,)).fetchall()]
            res["depreciation_profile"] = (dict(conn.execute("SELECT * FROM asset_depreciation_profiles WHERE asset_id = ?", (asset_id,)).fetchone())
                                           if conn.execute("SELECT * FROM asset_depreciation_profiles WHERE asset_id = ?", (asset_id,)).fetchone() else None)
            res["depreciation_entries"] = [dict(r) for r in conn.execute("SELECT * FROM asset_depreciation_entries WHERE asset_id = ? ORDER BY calculation_date DESC", (asset_id,)).fetchall()]
            res["transfers"] = [dict(r) for r in conn.execute("SELECT * FROM asset_transfers WHERE asset_id = ? ORDER BY id DESC", (asset_id,)).fetchall()]
            res["incidents"] = [dict(r) for r in conn.execute("SELECT * FROM asset_incidents WHERE asset_id = ? ORDER BY id DESC", (asset_id,)).fetchall()]
            return res

    @classmethod
    def create_fixed_asset(cls, payload: FixedAssetCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Generate tag if not given
            tag = payload.asset_tag or cls._gen_ref("AST", conn, "fixed_assets", "asset_tag")

            # Check duplicate asset tag
            dup_tag = cursor.execute("SELECT id FROM fixed_assets WHERE asset_tag = ?", (tag,)).fetchone()
            if dup_tag:
                raise HTTPException(status_code=400, detail=f"Asset tag '{tag}' already exists.")

            # Check duplicate serial number where provided
            if payload.serial_number and payload.serial_number.strip():
                dup_serial = cursor.execute("SELECT id FROM fixed_assets WHERE serial_number = ?", (payload.serial_number.strip(),)).fetchone()
                if dup_serial:
                    raise HTTPException(status_code=400, detail=f"Asset serial number '{payload.serial_number}' already registered under asset #{dup_serial[0]}.")

            total_cost = payload.acquisition_cost_paise + payload.installation_cost_paise
            book_value = total_cost

            # Generate secure QR code data string
            qr_data = f"HMS:ASSET:{tag}:{uuid.uuid4().hex[:8]}"

            cursor.execute("""
                INSERT INTO fixed_assets (
                    asset_tag, name, description, category_id, subcategory, classification,
                    manufacturer, model_number, serial_number, barcode, qr_code_data,
                    acquisition_date, acquisition_cost_paise, installation_cost_paise,
                    total_capitalized_cost_paise, current_book_value_paise, accumulated_depreciation_paise,
                    asset_condition, operational_status, ownership_status, institution_id,
                    campus_id, hostel_id, building_id, floor, room_id, department_id,
                    assigned_to_user_id, supplier_id, po_id, invoice_id, grn_id,
                    is_reservable, capitalization_status, created_by_user_id
                ) VALUES (
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, 0,
                    ?, ?, ?, ?,
                    ?, ?, ?, ?, ?, ?,
                    ?, ?, ?, ?, ?,
                    ?, 'Draft', ?
                )
            """, (
                tag, payload.name.strip(), payload.description, payload.category_id, payload.subcategory,
                payload.classification, payload.manufacturer, payload.model_number,
                payload.serial_number.strip() if payload.serial_number else "",
                payload.barcode.strip() if payload.barcode else tag, qr_data,
                payload.acquisition_date, payload.acquisition_cost_paise, payload.installation_cost_paise,
                total_cost, book_value,
                payload.asset_condition, payload.operational_status, payload.ownership_status,
                payload.institution_id or 1, payload.campus_id, payload.hostel_id, payload.building_id,
                payload.floor, payload.room_id, payload.department_id, payload.assigned_to_user_id,
                payload.supplier_id, payload.po_id, payload.invoice_id, payload.grn_id,
                1 if payload.is_reservable else 0, payload.created_by_user_id
            ))
            asset_id = cursor.lastrowid

            # Create Acquisition Record
            acq_ref = cls._gen_ref("ACQ", conn, "asset_acquisitions", "acquisition_reference")
            cursor.execute("""
                INSERT INTO asset_acquisitions (
                    acquisition_reference, asset_id, acquisition_method, vendor_donor_name,
                    supplier_id, po_id, invoice_id, grn_id, purchase_date, receipt_date,
                    acquisition_cost_paise, installation_cost_paise, total_acquisition_cost_paise,
                    funding_source, approved_by_user_id, approval_date
                ) VALUES (?, ?, 'Direct_Purchase', '', ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Capital Budget', ?, ?)
            """, (
                acq_ref, asset_id, payload.supplier_id, payload.po_id, payload.invoice_id,
                payload.grn_id, payload.acquisition_date, payload.acquisition_date,
                payload.acquisition_cost_paise, payload.installation_cost_paise, total_cost,
                payload.created_by_user_id, payload.acquisition_date
            ))

            # Initial Location/Custodian assignment if specified
            if payload.room_id or payload.hostel_id or payload.department_id or payload.assigned_to_user_id:
                asgn_type = "Employee" if payload.assigned_to_user_id else ("Room" if payload.room_id else "Location")
                cursor.execute("""
                    INSERT INTO asset_assignments (
                        asset_id, assignment_type, new_campus_id, new_hostel_id, new_building_id,
                        new_floor, new_room_id, new_department_id, new_user_id,
                        assigned_by_user_id, assigned_date, status, assignment_reason
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Active', 'Initial Asset Registration Assignment')
                """, (
                    asset_id, asgn_type, payload.campus_id, payload.hostel_id, payload.building_id,
                    payload.floor, payload.room_id, payload.department_id, payload.assigned_to_user_id,
                    payload.created_by_user_id, payload.acquisition_date
                ))

            conn.commit()
            return cls.get_fixed_asset(asset_id)

    # =========================================================================
    # 3. Procurement-Linked Asset Acquisition
    # =========================================================================
    @classmethod
    def register_asset_from_procurement(
        cls,
        po_id: int,
        grn_id: int,
        item_name: str,
        category_id: int,
        classification: str,
        serial_number: Optional[str],
        current_user: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Registers a fixed asset originating from a Prompt 19 PO and GRN, preventing duplicates."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            po = conn.execute("SELECT * FROM purchase_orders WHERE id = ?", (po_id,)).fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")
            grn = conn.execute("SELECT * FROM goods_receipt_notes WHERE id = ?", (grn_id,)).fetchone()
            if not grn:
                raise HTTPException(status_code=404, detail="Goods receipt note not found.")

            # Check if this GRN item has already been registered to avoid duplicate asset entries
            existing = cursor.execute("""
                SELECT id, asset_tag FROM fixed_assets 
                WHERE po_id = ? AND grn_id = ? AND serial_number = ?
            """, (po_id, grn_id, serial_number or "")).fetchone()
            if existing and serial_number:
                raise HTTPException(status_code=400, detail=f"Asset already registered from PO #{po_id}/GRN #{grn_id} with tag '{existing[1]}'.")

            # Look up PO item price
            po_item = cursor.execute("""
                SELECT unit_price_paise FROM purchase_order_items WHERE po_id = ? LIMIT 1
            """, (po_id,)).fetchone()
            cost_paise = po_item[0] if po_item else (po["total_amount_paise"] if "total_amount_paise" in po.keys() else 100000)

            tag = cls._gen_ref("AST", conn, "fixed_assets", "asset_tag")
            qr_data = f"HMS:ASSET:{tag}:{uuid.uuid4().hex[:8]}"

            cursor.execute("""
                INSERT INTO fixed_assets (
                    asset_tag, name, description, category_id, classification,
                    serial_number, barcode, qr_code_data, acquisition_date,
                    acquisition_cost_paise, installation_cost_paise, total_capitalized_cost_paise,
                    current_book_value_paise, asset_condition, operational_status,
                    ownership_status, hostel_id, supplier_id, po_id, grn_id,
                    capitalization_status, created_by_user_id
                ) VALUES (
                    ?, ?, ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, 0, ?,
                    ?, 'New', 'Available',
                    'Owned', ?, ?, ?, ?,
                    'Draft', ?
                )
            """, (
                tag, item_name, f"Acquired via PO {po['po_number']} and GRN {grn['grn_number']}",
                category_id, classification, serial_number or "", tag, qr_data,
                grn["receipt_date"], cost_paise, cost_paise, cost_paise,
                grn["hostel_id"], po["supplier_id"], po_id, grn_id, current_user.get("id", 1)
            ))
            asset_id = cursor.lastrowid

            acq_ref = cls._gen_ref("ACQ", conn, "asset_acquisitions", "acquisition_reference")
            cursor.execute("""
                INSERT INTO asset_acquisitions (
                    acquisition_reference, asset_id, acquisition_method, vendor_donor_name,
                    supplier_id, po_id, grn_id, purchase_date, receipt_date,
                    acquisition_cost_paise, installation_cost_paise, total_acquisition_cost_paise,
                    funding_source, approved_by_user_id, approval_date
                ) VALUES (?, ?, 'Purchase_Order', ?, ?, ?, ?, ?, ?, ?, 0, ?, 'Procurement Budget', ?, ?)
            """, (
                acq_ref, asset_id, po["supplier_id"], po["supplier_id"], po_id, grn_id,
                po["order_date"], grn["receipt_date"], cost_paise, cost_paise,
                current_user.get("id", 1), grn["receipt_date"]
            ))

            conn.commit()
            return cls.get_fixed_asset(asset_id)

    # =========================================================================
    # 4. Asset Capitalization & Accounting Integration (Prompt 14)
    # =========================================================================
    @classmethod
    def decide_capitalization(cls, payload: AssetCapitalizationDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-checker capitalization review: marks asset as Capitalized and creates double-entry GL voucher."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asset = cls.get_fixed_asset(payload.asset_id)
            if asset["capitalization_status"] == "Capitalized":
                raise HTTPException(status_code=400, detail="Asset is already capitalized.")

            cap_date = payload.capitalization_date or date.today().isoformat()

            if payload.decision == "Rejected":
                cursor.execute("""
                    UPDATE fixed_assets
                    SET capitalization_status = 'Draft', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.asset_id,))
                conn.commit()
                return cls.get_fixed_asset(payload.asset_id)

            # Get Category Default GL Accounts
            cat = conn.execute("SELECT * FROM asset_categories WHERE id = ?", (asset["category_id"],)).fetchone()
            gl_asset_acct = payload.gl_asset_account_id or (cat["gl_asset_account_id"] if cat else None)

            # Fallback to standard Furniture & Fixtures 1510 if unassigned
            if not gl_asset_acct:
                def_acct = conn.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1510'").fetchone()
                gl_asset_acct = def_acct[0] if def_acct else 6

            journal_id = None
            if payload.post_journal_voucher:
                # Credit Accounts Payable 2010 (or Clearing Account)
                cr_acct = conn.execute("SELECT id FROM chart_of_accounts WHERE account_code = '2010'").fetchone()
                gl_credit_acct = cr_acct[0] if cr_acct else 11

                total_cost = asset["total_capitalized_cost_paise"]

                # Double-entry voucher: Debit Fixed Asset, Credit Accounts Payable/Bank
                jv_dto = JournalEntryCreateDTO(
                    entry_date=cap_date,
                    voucher_type="Adjustment_Voucher",
                    narration=f"Capitalization of fixed asset {asset['asset_tag']} - {asset['name']}",
                    source_module="FIXED_ASSETS",
                    source_reference_id=f"CAP-{asset['asset_tag']}",
                    lines=[
                        JournalEntryLineItemDTO(
                            account_id=gl_asset_acct,
                            entry_type="Debit",
                            amount_paise=total_cost,
                            narration=f"Capitalization Debit - {asset['name']}"
                        ),
                        JournalEntryLineItemDTO(
                            account_id=gl_credit_acct,
                            entry_type="Credit",
                            amount_paise=total_cost,
                            narration=f"Capitalization Credit against Payable/Clearing"
                        )
                    ]
                )
                jv_res = AccountingService.create_journal_entry(jv_dto, current_user, auto_post=True)
                journal_id = jv_res.get("id")

            # Update asset record
            cursor.execute("""
                UPDATE fixed_assets
                SET capitalization_status = 'Capitalized',
                    capitalization_date = ?,
                    operational_status = CASE WHEN operational_status = 'Draft' THEN 'Available' ELSE operational_status END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (cap_date, payload.asset_id))

            # Initialize Depreciation Profile if none exists
            existing_prof = cursor.execute("SELECT id FROM asset_depreciation_profiles WHERE asset_id = ?", (payload.asset_id,)).fetchone()
            if not existing_prof:
                useful_years = payload.useful_life_years or (cat["default_useful_life_years"] if cat else 5.0)
                salvage = payload.salvage_value_paise if payload.salvage_value_paise is not None else int(round(asset["total_capitalized_cost_paise"] * 0.05))
                dep_method = cat["depreciation_method"] if cat else "Straight_Line"
                start_dt = payload.depreciation_start_date or cap_date

                cursor.execute("""
                    INSERT INTO asset_depreciation_profiles (
                        asset_id, depreciation_method, useful_life_years, salvage_value_paise,
                        depreciable_cost_paise, annual_depreciation_rate_pct, depreciation_frequency,
                        depreciation_start_date, gl_depreciation_expense_account_id,
                        gl_accumulated_depreciation_account_id
                    ) VALUES (?, ?, ?, ?, ?, ?, 'Monthly', ?, ?, ?)
                """, (
                    payload.asset_id, dep_method, useful_years, salvage,
                    max(0, asset["total_capitalized_cost_paise"] - salvage),
                    round(100.0 / useful_years, 2) if useful_years > 0 else 20.0,
                    start_dt, cat["gl_depreciation_account_id"] if cat else None,
                    cat["gl_accumulated_depreciation_account_id"] if cat else None
                ))

            if journal_id:
                cursor.execute("UPDATE asset_acquisitions SET accounting_journal_id = ? WHERE asset_id = ?", (journal_id, payload.asset_id))

            conn.commit()
            return cls.get_fixed_asset(payload.asset_id)

    # =========================================================================
    # 5. Asset Assignment & Custody History
    # =========================================================================
    @classmethod
    def assign_fixed_asset(cls, payload: AssetAssignmentCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asset = cls.get_fixed_asset(payload.asset_id)

            # Terminate active assignments
            cursor.execute("""
                UPDATE asset_assignments
                SET status = 'Transferred'
                WHERE asset_id = ? AND status = 'Active'
            """, (payload.asset_id,))

            asgn_dt = payload.assigned_date or date.today().isoformat()

            # Record new assignment
            cursor.execute("""
                INSERT INTO asset_assignments (
                    asset_id, assignment_type,
                    previous_campus_id, previous_hostel_id, previous_building_id,
                    previous_floor, previous_room_id, previous_department_id, previous_user_id,
                    new_campus_id, new_hostel_id, new_building_id,
                    new_floor, new_room_id, new_department_id, new_user_id,
                    assigned_by_user_id, assigned_date, expected_return_date,
                    status, assignment_reason
                ) VALUES (
                    ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    ?, ?, ?, ?,
                    ?, ?, ?,
                    'Active', ?
                )
            """, (
                payload.asset_id, payload.assignment_type,
                asset["campus_id"], asset["hostel_id"], asset["building_id"],
                asset["floor"], asset["room_id"], asset["department_id"], asset["assigned_to_user_id"],
                payload.new_campus_id or asset["campus_id"],
                payload.new_hostel_id or asset["hostel_id"],
                payload.new_building_id, payload.new_floor,
                payload.new_room_id, payload.new_department_id, payload.new_user_id,
                payload.assigned_by_user_id, asgn_dt, payload.expected_return_date,
                payload.assignment_reason
            ))

            # Update asset location & custodian
            cursor.execute("""
                UPDATE fixed_assets
                SET campus_id = coalesce(?, campus_id),
                    hostel_id = coalesce(?, hostel_id),
                    building_id = ?,
                    floor = ?,
                    room_id = ?,
                    department_id = ?,
                    assigned_to_user_id = ?,
                    operational_status = 'Assigned',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                payload.new_campus_id, payload.new_hostel_id, payload.new_building_id,
                payload.new_floor, payload.new_room_id, payload.new_department_id,
                payload.new_user_id, payload.asset_id
            ))

            conn.commit()
            return cls.get_fixed_asset(payload.asset_id)

    @classmethod
    def return_assigned_asset(cls, payload: AssetAssignmentReturn, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asgn = conn.execute("SELECT * FROM asset_assignments WHERE id = ?", (payload.assignment_id,)).fetchone()
            if not asgn:
                raise HTTPException(status_code=404, detail="Assignment record not found.")

            ret_dt = payload.return_date or date.today().isoformat()

            cursor.execute("""
                UPDATE asset_assignments
                SET status = 'Returned', actual_return_date = ?
                WHERE id = ?
            """, (ret_dt, payload.assignment_id))

            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = 'Available',
                    asset_condition = ?,
                    assigned_to_user_id = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.asset_condition, asgn["asset_id"]))

            conn.commit()
            return cls.get_fixed_asset(asgn["asset_id"])

    # =========================================================================
    # 6. Controlled Asset Transfers (Multi-Step Lifecycle)
    # =========================================================================
    @classmethod
    def request_asset_transfer(cls, payload: AssetTransferRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asset = cls.get_fixed_asset(payload.asset_id)

            trf_num = cls._gen_ref("TRF", conn, "asset_transfers", "transfer_number")
            req_dt = date.today().isoformat()

            cursor.execute("""
                INSERT INTO asset_transfers (
                    transfer_number, asset_id, source_hostel_id, source_room_id, source_custodian_id,
                    destination_hostel_id, destination_room_id, destination_custodian_id,
                    transfer_reason, condition_before_dispatch, status,
                    requested_by_user_id, request_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?, ?)
            """, (
                trf_num, payload.asset_id, asset["hostel_id"], asset["room_id"], asset["assigned_to_user_id"],
                payload.destination_hostel_id, payload.destination_room_id, payload.destination_custodian_id,
                payload.transfer_reason, payload.condition_before_dispatch, payload.requested_by_user_id, req_dt
            ))
            trf_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (trf_id,)).fetchone())

    @classmethod
    def review_asset_transfer(cls, payload: AssetTransferReview, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            trf = conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (payload.transfer_id,)).fetchone()
            if not trf:
                raise HTTPException(status_code=404, detail="Asset transfer not found.")

            app_dt = date.today().isoformat()
            new_status = "Approved" if payload.action == "Approved" else "Rejected"

            cursor.execute("""
                UPDATE asset_transfers
                SET status = ?, approved_by_user_id = ?, approval_date = ?, approval_notes = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_status, payload.approver_user_id, app_dt, payload.approval_notes, payload.transfer_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (payload.transfer_id,)).fetchone())

    @classmethod
    def dispatch_asset_transfer(cls, payload: AssetTransferDispatch, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            trf = conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (payload.transfer_id,)).fetchone()
            if not trf:
                raise HTTPException(status_code=404, detail="Asset transfer not found.")
            if trf["status"] != "Approved":
                raise HTTPException(status_code=400, detail="Transfer must be in 'Approved' status to dispatch.")

            disp_dt = payload.dispatch_date or date.today().isoformat()

            cursor.execute("""
                UPDATE asset_transfers
                SET status = 'Dispatched', dispatched_by_user_id = ?, dispatch_date = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.dispatched_by_user_id, disp_dt, payload.transfer_id))

            # Mark asset in transit / unavailable
            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = 'Temporarily_Unavailable', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (trf["asset_id"],))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (payload.transfer_id,)).fetchone())

    @classmethod
    def receive_asset_transfer(cls, payload: AssetTransferReceive, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Receiving confirmation: Strictly here, and only here, is the asset location and custodian finalized!"""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            trf = conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (payload.transfer_id,)).fetchone()
            if not trf:
                raise HTTPException(status_code=404, detail="Asset transfer not found.")
            if trf["status"] != "Dispatched":
                raise HTTPException(status_code=400, detail="Transfer must be in 'Dispatched' status to receive.")

            rec_dt = payload.receiving_date or date.today().isoformat()

            cursor.execute("""
                UPDATE asset_transfers
                SET status = 'Completed', received_by_user_id = ?, receiving_date = ?,
                    condition_on_receipt = ?, receiving_remarks = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.received_by_user_id, rec_dt, payload.condition_on_receipt, payload.receiving_remarks, payload.transfer_id))

            # Update asset location, custodian, and condition
            cursor.execute("""
                UPDATE fixed_assets
                SET hostel_id = coalesce(?, hostel_id),
                    room_id = ?,
                    assigned_to_user_id = ?,
                    asset_condition = ?,
                    operational_status = CASE WHEN ? IS NOT NULL THEN 'Assigned' ELSE 'Available' END,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                trf["destination_hostel_id"], trf["destination_room_id"], trf["destination_custodian_id"],
                payload.condition_on_receipt, trf["destination_custodian_id"], trf["asset_id"]
            ))

            # Log in assignment history
            cursor.execute("""
                INSERT INTO asset_assignments (
                    asset_id, assignment_type, previous_hostel_id, previous_room_id, previous_user_id,
                    new_hostel_id, new_room_id, new_user_id, assigned_by_user_id, assigned_date,
                    status, assignment_reason
                ) VALUES (?, 'Location', ?, ?, ?, ?, ?, ?, ?, ?, 'Active', ?)
            """, (
                trf["asset_id"], trf["source_hostel_id"], trf["source_room_id"], trf["source_custodian_id"],
                trf["destination_hostel_id"], trf["destination_room_id"], trf["destination_custodian_id"],
                payload.received_by_user_id, rec_dt, f"Completed Transfer #{trf['transfer_number']}"
            ))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_transfers WHERE id = ?", (payload.transfer_id,)).fetchone())

    # =========================================================================
    # 7. Warranty & Insurance Management
    # =========================================================================
    @classmethod
    def add_asset_warranty(cls, payload: AssetWarrantyCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO asset_warranties (
                    asset_id, provider_name, contract_reference, warranty_type,
                    start_date, expiry_date, terms_description, service_contact_name,
                    service_contact_phone, service_contact_email, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.asset_id, payload.provider_name, payload.contract_reference,
                payload.warranty_type, payload.start_date, payload.expiry_date,
                payload.terms_description, payload.service_contact_name,
                payload.service_contact_phone, payload.service_contact_email
            ))
            w_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_warranties WHERE id = ?", (w_id,)).fetchone())

    @classmethod
    def add_asset_insurance(cls, payload: AssetInsuranceCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO asset_insurances (
                    asset_id, policy_number, insurer_name, coverage_type,
                    insured_value_paise, annual_premium_paise, start_date, expiry_date, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """, (
                payload.asset_id, payload.policy_number, payload.insurer_name,
                payload.coverage_type, payload.insured_value_paise, payload.annual_premium_paise,
                payload.start_date, payload.expiry_date
            ))
            ins_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_insurances WHERE id = ?", (ins_id,)).fetchone())

    # =========================================================================
    # 8. Maintenance & Repairs Integration
    # =========================================================================
    @classmethod
    def record_asset_maintenance(cls, payload: AssetMaintenanceRecordCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            mnt_ref = cls._gen_ref("MNT", conn, "asset_maintenance_records", "maintenance_reference")
            perf_dt = payload.performed_date or date.today().isoformat()
            tot_cost = payload.labor_cost_paise + payload.parts_cost_paise

            cursor.execute("""
                INSERT INTO asset_maintenance_records (
                    maintenance_reference, asset_id, maintenance_task_id, maintenance_type,
                    performed_date, service_provider_vendor_id, technician_name,
                    work_performed, parts_replaced_notes, labor_cost_paise, parts_cost_paise,
                    total_cost_paise, downtime_hours, operational_status_after,
                    next_maintenance_due_date, logged_by_user_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                mnt_ref, payload.asset_id, payload.maintenance_task_id, payload.maintenance_type,
                perf_dt, payload.service_provider_vendor_id, payload.technician_name,
                payload.work_performed, payload.parts_replaced_notes, payload.labor_cost_paise,
                payload.parts_cost_paise, tot_cost, payload.downtime_hours,
                payload.operational_status_after, payload.next_maintenance_due_date,
                payload.logged_by_user_id
            ))
            mnt_id = cursor.lastrowid

            # Update asset operational status
            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.operational_status_after, payload.asset_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_maintenance_records WHERE id = ?", (mnt_id,)).fetchone())

    # =========================================================================
    # 9. Asset Inspection & Physical Verification
    # =========================================================================
    @classmethod
    def create_verification_session(cls, payload: AssetVerificationSessionCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            code = cls._gen_ref("AVS", conn, "asset_verification_sessions", "session_code")

            # Determine assets in scope
            scope_query = "SELECT COUNT(*) FROM fixed_assets WHERE operational_status != 'Disposed'"
            params = []
            if payload.hostel_id:
                scope_query += " AND hostel_id = ?"
                params.append(payload.hostel_id)
            if payload.department_id:
                scope_query += " AND department_id = ?"
                params.append(payload.department_id)

            scoped = cursor.execute(scope_query, params).fetchone()[0]

            cursor.execute("""
                INSERT INTO asset_verification_sessions (
                    session_code, title, verification_type, campus_id, hostel_id,
                    department_id, scheduled_start_date, scheduled_end_date,
                    lead_verifier_user_id, status, total_assets_scoped
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Scheduled', ?)
            """, (
                code, payload.title, payload.verification_type, payload.campus_id,
                payload.hostel_id, payload.department_id, payload.scheduled_start_date,
                payload.scheduled_end_date, payload.lead_verifier_user_id, scoped
            ))
            sess_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_verification_sessions WHERE id = ?", (sess_id,)).fetchone())

    @classmethod
    def record_verification_audit_item(cls, payload: AssetVerificationRecordItem, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Records an audit scan observation. Never deletes an asset upon missing/damaged outcome."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asset = cls.get_fixed_asset(payload.asset_id)

            exp_loc = f"Hostel: {asset.get('hostel_name', 'N/A')}, Room: {asset.get('room_number', 'N/A')}"

            cursor.execute("""
                INSERT INTO asset_verification_records (
                    session_id, asset_id, scanned_tag, expected_location_str,
                    found_location_str, expected_custodian_id, found_custodian_id,
                    condition_found, verification_outcome, verified_by_user_id, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                payload.session_id, payload.asset_id, payload.scanned_tag or asset["asset_tag"],
                exp_loc, payload.found_location_str or exp_loc, asset["assigned_to_user_id"],
                payload.found_custodian_id or asset["assigned_to_user_id"],
                payload.condition_found, payload.verification_outcome,
                payload.verified_by_user_id, payload.notes
            ))
            rec_id = cursor.lastrowid

            # Update session counts
            is_disc = 1 if payload.verification_outcome not in ("Verified",) else 0
            cursor.execute("""
                UPDATE asset_verification_sessions
                SET total_assets_verified = total_assets_verified + 1,
                    total_discrepancies = total_discrepancies + ?,
                    status = 'In_Progress'
                WHERE id = ?
            """, (is_disc, payload.session_id))

            # If condition mismatch or damaged found, update condition
            if payload.condition_found in ('Damaged', 'Under_Repair'):
                cursor.execute("""
                    UPDATE fixed_assets
                    SET asset_condition = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.condition_found, payload.asset_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_verification_records WHERE id = ?", (rec_id,)).fetchone())

    # =========================================================================
    # 10. Depreciation & Valuation Engine (Straight-Line & WDV)
    # =========================================================================
    @classmethod
    def calculate_depreciation_for_period(cls, payload: AssetDepreciationRunRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates periodic depreciation for all capitalized assets, generates schedules, and optionally posts GL journals."""
        calc_dt = payload.calculation_date or date.today().isoformat()
        results = []

        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Find active depreciation profiles for capitalized assets
            profiles = cursor.execute("""
                SELECT adp.*, fa.asset_tag, fa.name AS asset_name, fa.total_capitalized_cost_paise,
                       fa.current_book_value_paise, fa.accumulated_depreciation_paise,
                       ac.gl_depreciation_account_id, ac.gl_accumulated_depreciation_account_id
                FROM asset_depreciation_profiles adp
                JOIN fixed_assets fa ON adp.asset_id = fa.id
                JOIN asset_categories ac ON fa.category_id = ac.id
                WHERE adp.is_active = 1 
                  AND fa.capitalization_status = 'Capitalized'
                  AND fa.operational_status != 'Disposed'
                  AND fa.current_book_value_paise > adp.salvage_value_paise
            """).fetchall()

            for prof in profiles:
                asset_id = prof["asset_id"]
                book_val = prof["current_book_value_paise"]
                salvage = prof["salvage_value_paise"]
                dep_method = prof["depreciation_method"]
                useful_years = prof["useful_life_years"]

                dep_amount = 0
                if dep_method == "Straight_Line":
                    # Annual = (Cost - Salvage) / Useful_Life; Monthly = Annual / 12
                    annual_dep = int(round((prof["total_capitalized_cost_paise"] - salvage) / useful_years))
                    monthly_dep = int(round(annual_dep / 12.0))
                    dep_amount = min(monthly_dep, book_val - salvage)
                elif dep_method == "Written_Down_Value":
                    # Period rate = (Annual Rate / 12)
                    rate = (prof["annual_depreciation_rate_pct"] or (100.0 / useful_years)) / 100.0
                    monthly_dep = int(round(book_val * (rate / 12.0)))
                    dep_amount = min(monthly_dep, book_val - salvage)

                if dep_amount <= 0:
                    continue

                acc_before = prof["accumulated_depreciation_paise"]
                acc_after = acc_before + dep_amount
                new_book_val = book_val - dep_amount

                entry_ref = cls._gen_ref("DEP", conn, "asset_depreciation_entries", "entry_reference")

                # Optional GL Journal Posting (performed before local writes to prevent SQLite lock contention)
                journal_id = None
                if payload.post_to_gl:
                    # Accounts: Debit 5080 (Depreciation Expense), Credit 1590 (Accumulated Depreciation)
                    exp_acct = prof["gl_depreciation_account_id"]
                    if not exp_acct:
                        exp_row = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '5080'").fetchone()
                        exp_acct = exp_row[0] if exp_row else 25

                    acc_acct = prof["gl_accumulated_depreciation_account_id"]
                    if not acc_acct:
                        acc_row = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1590'").fetchone()
                        acc_acct = acc_row[0] if acc_row else 10

                    jv_dto = JournalEntryCreateDTO(
                        entry_date=calc_dt,
                        voucher_type="Depreciation_Voucher",
                        narration=f"Periodic depreciation for {prof['asset_tag']} - {payload.period_name}",
                        source_module="FIXED_ASSETS",
                        source_reference_id=f"DEP-{entry_ref}",
                        lines=[
                            JournalEntryLineItemDTO(
                                account_id=exp_acct,
                                entry_type="Debit",
                                amount_paise=dep_amount,
                                narration=f"Depreciation Expense - {prof['asset_tag']}"
                            ),
                            JournalEntryLineItemDTO(
                                account_id=acc_acct,
                                entry_type="Credit",
                                amount_paise=dep_amount,
                                narration=f"Accumulated Depreciation Credit - {prof['asset_tag']}"
                            )
                        ]
                    )
                    jv_res = AccountingService.create_journal_entry(jv_dto, current_user, auto_post=True)
                    journal_id = jv_res.get("id")

                cursor.execute("""
                    INSERT INTO asset_depreciation_entries (
                        entry_reference, asset_id, fiscal_year, period_sequence, period_name,
                        calculation_date, depreciation_amount_paise, accumulated_depreciation_before_paise,
                        accumulated_depreciation_after_paise, net_book_value_paise, is_posted,
                        accounting_journal_id, approved_by_user_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry_ref, asset_id, payload.fiscal_year, payload.period_sequence,
                    payload.period_name, calc_dt, dep_amount, acc_before, acc_after,
                    new_book_val, 1 if journal_id else 0, journal_id, payload.approved_by_user_id
                ))
                entry_id = cursor.lastrowid

                # Update fixed_assets table
                cursor.execute("""
                    UPDATE fixed_assets
                    SET accumulated_depreciation_paise = ?,
                        current_book_value_paise = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (acc_after, new_book_val, asset_id))

                conn.commit()

                results.append({
                    "entry_id": entry_id,
                    "entry_reference": entry_ref,
                    "asset_id": asset_id,
                    "asset_tag": prof["asset_tag"],
                    "depreciation_amount_paise": dep_amount,
                    "net_book_value_paise": new_book_val,
                    "journal_id": journal_id
                })

            conn.commit()

        return {
            "period_name": payload.period_name,
            "fiscal_year": payload.fiscal_year,
            "calculation_date": calc_dt,
            "total_assets_processed": len(results),
            "total_depreciation_amount_paise": sum(r["depreciation_amount_paise"] for r in results),
            "entries": results
        }

    # =========================================================================
    # 11. Asset Disposal & Retirement
    # =========================================================================
    @classmethod
    def request_asset_disposal(cls, payload: AssetDisposalRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asset = cls.get_fixed_asset(payload.asset_id)
            if asset["operational_status"] == "Disposed":
                raise HTTPException(status_code=400, detail="Asset is already disposed.")

            dsp_ref = cls._gen_ref("DSP", conn, "asset_disposals", "disposal_reference")
            req_dt = date.today().isoformat()

            orig_cost = asset["total_capitalized_cost_paise"]
            acc_dep = asset["accumulated_depreciation_paise"]
            book_val = asset["current_book_value_paise"]
            proceeds = payload.disposal_proceeds_paise

            # Gain (positive) or Loss (negative) = Proceeds - Net Book Value
            gain_loss = proceeds - book_val

            cursor.execute("""
                INSERT INTO asset_disposals (
                    disposal_reference, asset_id, disposal_reason, disposal_method,
                    asset_condition_at_disposal, original_cost_paise, accumulated_depreciation_paise,
                    net_book_value_paise, disposal_proceeds_paise, gain_loss_paise,
                    buyer_recipient_name, status, requested_by_user_id, request_date
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Requested', ?, ?)
            """, (
                dsp_ref, payload.asset_id, payload.disposal_reason, payload.disposal_method,
                asset["asset_condition"], orig_cost, acc_dep, book_val, proceeds,
                gain_loss, payload.buyer_recipient_name, payload.requested_by_user_id, req_dt
            ))
            dsp_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_disposals WHERE id = ?", (dsp_id,)).fetchone())

    @classmethod
    def decide_asset_disposal(cls, payload: AssetDisposalDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        """Maker-checker disposal approval: finalizes disposal, posts GL voucher, marks asset Disposed (never deletes)."""
        with get_db_connection() as conn:
            cursor = conn.cursor()
            dsp = conn.execute("SELECT * FROM asset_disposals WHERE id = ?", (payload.disposal_id,)).fetchone()
            if not dsp:
                raise HTTPException(status_code=404, detail="Disposal request not found.")
            if dsp["status"] == "Closed":
                raise HTTPException(status_code=400, detail="Disposal is already finalized and closed.")

            dsp_dt = date.today().isoformat()

            if payload.action == "Rejected":
                cursor.execute("""
                    UPDATE asset_disposals
                    SET status = 'Rejected', approval_remarks = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (payload.approval_remarks, payload.disposal_id))
                conn.commit()
                return dict(conn.execute("SELECT * FROM asset_disposals WHERE id = ?", (payload.disposal_id,)).fetchone())

            # Approve & Execute Disposal
            asset = cls.get_fixed_asset(dsp["asset_id"])

            journal_id = None
            if payload.post_to_gl:
                # Post Disposal GL Journal:
                # 1. Dr. Bank 1020 for proceeds (if > 0)
                # 2. Dr. Accumulated Depreciation 1590 for acc_dep
                # 3. Cr. Asset Account 1510 for orig_cost
                # 4. Dr. Loss on Disposal 5090 (if gain_loss < 0) OR Cr. Gain on Disposal 4090 (if gain_loss > 0)

                cat = conn.execute("SELECT * FROM asset_categories WHERE id = ?", (asset["category_id"],)).fetchone()
                gl_asset = cat["gl_asset_account_id"] or 6
                gl_acc_dep = cat["gl_accumulated_depreciation_account_id"]
                if not gl_acc_dep:
                    acc_r = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1590'").fetchone()
                    gl_acc_dep = acc_r[0] if acc_r else 10

                bank_r = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '1020'").fetchone()
                gl_bank = bank_r[0] if bank_r else 2

                lines = []
                orig_cost = dsp["original_cost_paise"]
                acc_dep = dsp["accumulated_depreciation_paise"]
                proceeds = dsp["disposal_proceeds_paise"]
                gain_loss = dsp["gain_loss_paise"]

                if proceeds > 0:
                    lines.append(JournalEntryLineItemDTO(
                        account_id=gl_bank, entry_type="Debit", amount_paise=proceeds,
                        narration=f"Disposal proceeds for {asset['asset_tag']}"
                    ))
                if acc_dep > 0:
                    lines.append(JournalEntryLineItemDTO(
                        account_id=gl_acc_dep, entry_type="Debit", amount_paise=acc_dep,
                        narration=f"Accumulated depreciation write-off"
                    ))

                lines.append(JournalEntryLineItemDTO(
                    account_id=gl_asset, entry_type="Credit", amount_paise=orig_cost,
                    narration=f"Asset original cost derecognition"
                ))

                if gain_loss < 0:
                    # Loss on Disposal
                    loss_r = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '5090'").fetchone()
                    gl_loss = loss_r[0] if loss_r else 26
                    lines.append(JournalEntryLineItemDTO(
                        account_id=gl_loss, entry_type="Debit", amount_paise=abs(gain_loss),
                        narration=f"Loss on disposal of {asset['asset_tag']}"
                    ))
                elif gain_loss > 0:
                    # Gain on Disposal
                    gain_r = cursor.execute("SELECT id FROM chart_of_accounts WHERE account_code = '4090'").fetchone()
                    gl_gain = gain_r[0] if gain_r else 24
                    lines.append(JournalEntryLineItemDTO(
                        account_id=gl_gain, entry_type="Credit", amount_paise=gain_loss,
                        narration=f"Gain on disposal of {asset['asset_tag']}"
                    ))

                # Verify balance
                tot_dr = sum(l.amount_paise for l in lines if l.entry_type == "Debit")
                tot_cr = sum(l.amount_paise for l in lines if l.entry_type == "Credit")

                if tot_dr == tot_cr and tot_dr > 0:
                    jv_dto = JournalEntryCreateDTO(
                        entry_date=dsp_dt,
                        voucher_type="Adjustment_Voucher",
                        narration=f"Derecognition and disposal voucher for {asset['asset_tag']} via {dsp['disposal_method']}",
                        source_module="FIXED_ASSETS",
                        source_reference_id=f"DSP-{dsp['disposal_reference']}",
                        lines=lines
                    )
                    jv_res = AccountingService.create_journal_entry(jv_dto, current_user, auto_post=True)
                    journal_id = jv_res.get("id")

            # Update disposal status to Closed
            cursor.execute("""
                UPDATE asset_disposals
                SET status = 'Closed', approved_by_user_id = ?, approval_date = ?,
                    disposal_date = ?, approval_remarks = ?, accounting_journal_id = ?
                WHERE id = ?
            """, (payload.approver_user_id, dsp_dt, dsp_dt, payload.approval_remarks, journal_id, payload.disposal_id))

            # Mark fixed asset as Disposed (Preserves row completely!)
            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = 'Disposed',
                    asset_condition = 'Disposed',
                    current_book_value_paise = 0,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (dsp["asset_id"],))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_disposals WHERE id = ?", (payload.disposal_id,)).fetchone())

    # =========================================================================
    # 12. Lost, Stolen & Damaged Incidents
    # =========================================================================
    @classmethod
    def report_asset_incident(cls, payload: AssetIncidentReport, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            inc_ref = cls._gen_ref("INC", conn, "asset_incidents", "incident_number")

            cursor.execute("""
                INSERT INTO asset_incidents (
                    incident_number, asset_id, incident_type, incident_date,
                    last_known_location, assigned_custodian_id, reported_by_user_id,
                    description, police_complaint_number, insurance_policy_id, investigation_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Reported')
            """, (
                inc_ref, payload.asset_id, payload.incident_type, payload.incident_date,
                payload.last_known_location, payload.assigned_custodian_id,
                payload.reported_by_user_id, payload.description,
                payload.police_complaint_number, payload.insurance_policy_id
            ))
            inc_id = cursor.lastrowid

            # Update asset status
            new_status = "Lost" if payload.incident_type == "Lost" else ("Stolen" if payload.incident_type == "Stolen" else "Under_Maintenance")
            new_cond = "Damaged" if "Damage" in payload.incident_type else "Fair"

            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = ?, asset_condition = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_status, new_cond, payload.asset_id))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_incidents WHERE id = ?", (inc_id,)).fetchone())

    @classmethod
    def update_asset_incident(cls, payload: AssetIncidentUpdate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE asset_incidents
                SET investigation_status = ?, investigator_notes = ?, final_decision = ?
                WHERE id = ?
            """, (payload.investigation_status, payload.investigator_notes, payload.final_decision, payload.incident_id))

            # If recovered, restore operational status
            inc = conn.execute("SELECT * FROM asset_incidents WHERE id = ?", (payload.incident_id,)).fetchone()
            if payload.investigation_status == "Recovered" and inc:
                cursor.execute("""
                    UPDATE fixed_assets
                    SET operational_status = 'Available', updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (inc["asset_id"],))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_incidents WHERE id = ?", (payload.incident_id,)).fetchone())

    # =========================================================================
    # 13. Asset Reservations (Shared Movable Equipment)
    # =========================================================================
    @classmethod
    def request_asset_reservation(cls, payload: AssetReservationRequest, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            asset = cls.get_fixed_asset(payload.asset_id)
            if not asset.get("is_reservable"):
                raise HTTPException(status_code=400, detail="This asset is not marked as reservable.")

            # Double-booking check: Cannot overlap with existing Active or Checked_Out reservation
            overlap = cursor.execute("""
                SELECT id FROM asset_reservations
                WHERE asset_id = ?
                  AND status IN ('Requested', 'Approved', 'Checked_Out')
                  AND (start_time < ? AND end_time > ?)
            """, (payload.asset_id, payload.end_time, payload.start_time)).fetchone()
            if overlap:
                raise HTTPException(status_code=400, detail="Asset is already reserved for the requested time interval (double booking prevented).")

            rsv_ref = cls._gen_ref("RSV", conn, "asset_reservations", "reservation_number")

            cursor.execute("""
                INSERT INTO asset_reservations (
                    reservation_number, asset_id, reserved_by_user_id, purpose,
                    start_time, end_time, status, condition_before_checkout
                ) VALUES (?, ?, ?, ?, ?, ?, 'Approved', ?)
            """, (
                rsv_ref, payload.asset_id, payload.reserved_by_user_id, payload.purpose,
                payload.start_time, payload.end_time, asset["asset_condition"]
            ))
            rsv_id = cursor.lastrowid
            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_reservations WHERE id = ?", (rsv_id,)).fetchone())

    @classmethod
    def checkout_asset_reservation(cls, payload: AssetReservationCheckOut, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            rsv = conn.execute("SELECT * FROM asset_reservations WHERE id = ?", (payload.reservation_id,)).fetchone()
            if not rsv:
                raise HTTPException(status_code=404, detail="Reservation not found.")

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE asset_reservations
                SET status = 'Checked_Out', checked_out_by_user_id = ?, checked_out_at = ?, condition_before_checkout = ?
                WHERE id = ?
            """, (payload.checked_out_by_user_id, now_iso, payload.condition_before_checkout, payload.reservation_id))

            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = 'In_Use', updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (rsv["asset_id"],))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_reservations WHERE id = ?", (payload.reservation_id,)).fetchone())

    @classmethod
    def checkin_asset_reservation(cls, payload: AssetReservationCheckIn, current_user: Dict[str, Any]) -> Dict[str, Any]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            rsv = conn.execute("SELECT * FROM asset_reservations WHERE id = ?", (payload.reservation_id,)).fetchone()
            if not rsv:
                raise HTTPException(status_code=404, detail="Reservation not found.")

            now_iso = datetime.now(timezone.utc).isoformat()
            cursor.execute("""
                UPDATE asset_reservations
                SET status = 'Returned', checked_in_by_user_id = ?, checked_in_at = ?, condition_on_return = ?, notes = ?
                WHERE id = ?
            """, (payload.checked_in_by_user_id, now_iso, payload.condition_on_return, payload.notes, payload.reservation_id))

            cursor.execute("""
                UPDATE fixed_assets
                SET operational_status = 'Available', asset_condition = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (payload.condition_on_return, rsv["asset_id"]))

            conn.commit()
            return dict(conn.execute("SELECT * FROM asset_reservations WHERE id = ?", (payload.reservation_id,)).fetchone())

    # =========================================================================
    # 14. Asset Dashboard & Analytics
    # =========================================================================
    @classmethod
    def get_asset_dashboard(cls) -> Dict[str, Any]:
        with get_db_connection() as conn:
            total_assets = conn.execute("SELECT COUNT(*) FROM fixed_assets WHERE operational_status != 'Disposed'").fetchone()[0]
            capitalized_assets = conn.execute("SELECT COUNT(*) FROM fixed_assets WHERE capitalization_status = 'Capitalized'").fetchone()[0]
            draft_assets = conn.execute("SELECT COUNT(*) FROM fixed_assets WHERE capitalization_status = 'Draft'").fetchone()[0]

            gross_val_row = conn.execute("SELECT coalesce(SUM(total_capitalized_cost_paise), 0) FROM fixed_assets WHERE capitalization_status = 'Capitalized' AND operational_status != 'Disposed'").fetchone()
            gross_val_paise = gross_val_row[0] if gross_val_row else 0

            net_book_row = conn.execute("SELECT coalesce(SUM(current_book_value_paise), 0) FROM fixed_assets WHERE capitalization_status = 'Capitalized' AND operational_status != 'Disposed'").fetchone()
            net_book_paise = net_book_row[0] if net_book_row else 0

            acc_dep_row = conn.execute("SELECT coalesce(SUM(accumulated_depreciation_paise), 0) FROM fixed_assets WHERE capitalization_status = 'Capitalized' AND operational_status != 'Disposed'").fetchone()
            acc_dep_paise = acc_dep_row[0] if acc_dep_row else 0

            pending_transfers = conn.execute("SELECT COUNT(*) FROM asset_transfers WHERE status IN ('Requested', 'Approved', 'Dispatched')").fetchone()[0]
            damaged_assets = conn.execute("SELECT COUNT(*) FROM fixed_assets WHERE asset_condition IN ('Damaged', 'Under_Repair', 'Beyond_Repair')").fetchone()[0]
            active_reservations = conn.execute("SELECT COUNT(*) FROM asset_reservations WHERE status IN ('Approved', 'Checked_Out')").fetchone()[0]

            by_classification = [dict(r) for r in conn.execute("""
                SELECT classification, COUNT(*) AS count, coalesce(SUM(total_capitalized_cost_paise), 0) AS total_cost_paise
                FROM fixed_assets
                WHERE operational_status != 'Disposed'
                GROUP BY classification
            """).fetchall()]

            by_status = [dict(r) for r in conn.execute("""
                SELECT operational_status, COUNT(*) AS count
                FROM fixed_assets
                GROUP BY operational_status
            """).fetchall()]

            return {
                "total_assets": total_assets,
                "capitalized_assets": capitalized_assets,
                "draft_assets": draft_assets,
                "gross_capitalized_value_paise": gross_val_paise,
                "net_book_value_paise": net_book_paise,
                "accumulated_depreciation_paise": acc_dep_paise,
                "pending_transfers": pending_transfers,
                "damaged_assets": damaged_assets,
                "active_reservations": active_reservations,
                "assets_by_classification": by_classification,
                "assets_by_status": by_status
            }
