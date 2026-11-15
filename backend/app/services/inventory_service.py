"""
Inventory, Stock, and Supplier Management Service
Course: BBAT104 Fundamentals of TQM
Quality Goal: Q05 - Response Time < 10ms SLA
"""

import uuid
import logging
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any
from fastapi import HTTPException, status

from backend.app.database.connection import get_db_connection
from backend.app.models.inventory_dto import (
    SupplierCreate, SupplierUpdate, SupplierResponse,
    InventoryCategoryCreate, InventoryCategoryResponse,
    InventoryItemCreate, InventoryItemUpdate, InventoryItemResponse,
    StockInwardCreate, StockOutwardCreate, StockAdjustmentCreate,
    StockTransactionResponse, InventoryDashboardResponse,
    PurchaseOrderCreate, PurchaseOrderItemDTO, PurchaseOrderDecision,
    PurchaseOrderGoodsReceipt, PurchaseOrderResponse
)

logger = logging.getLogger("hms_app")


class InventoryService:

    @staticmethod
    def _log_audit(cursor, user_id: int, action: str, entity_name: str, entity_id: int, details: str):
        try:
            cursor.execute(
                """
                INSERT INTO audit_logs (user_id, username, action, entity_name, entity_id, details, latency_ms)
                VALUES (?, 'inventory_manager', ?, ?, ?, ?, 0.5)
                """,
                (user_id, action, entity_name, str(entity_id), details)
            )
        except Exception as e:
            logger.warning(f"Failed to record audit log: {e}")

    # ==================== CATEGORIES ====================
    @staticmethod
    def list_categories() -> List[InventoryCategoryResponse]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, name, code, description, is_active, created_at "
                "FROM inventory_categories ORDER BY name ASC"
            )
            rows = cursor.fetchall()
            return [InventoryCategoryResponse(**dict(r)) for r in rows]

    @staticmethod
    def create_category(payload: InventoryCategoryCreate) -> InventoryCategoryResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO inventory_categories (name, code, description, is_active) "
                "VALUES (?, ?, ?, ?)",
                (payload.name, payload.code, payload.description or "", 1 if payload.is_active else 0)
            )
            cat_id = cursor.lastrowid
            conn.commit()
            return InventoryCategoryResponse(
                id=cat_id,
                name=payload.name,
                code=payload.code,
                description=payload.description,
                is_active=payload.is_active,
                created_at=datetime.now().isoformat()
            )

    # ==================== SUPPLIERS ====================
    @staticmethod
    def list_suppliers(active_only: bool = False) -> List[SupplierResponse]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = "SELECT * FROM suppliers"
            params = []
            if active_only:
                query += " WHERE is_active = 1"
            query += " ORDER BY name ASC"
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [SupplierResponse(**dict(r)) for r in rows]

    @staticmethod
    def get_supplier(supplier_id: int) -> SupplierResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,))
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Supplier not found.")
            return SupplierResponse(**dict(row))

    @staticmethod
    def create_supplier(payload: SupplierCreate, user_id: int) -> SupplierResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            now = datetime.now().isoformat()
            cursor.execute(
                "INSERT INTO suppliers (name, contact_person, phone, email, address, category, is_active, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    payload.name, payload.contact_person or "", payload.phone or "",
                    payload.email or "", payload.address or "", payload.category or "General",
                    1 if payload.is_active else 0, now, now
                )
            )
            supplier_id = cursor.lastrowid
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="CREATE_SUPPLIER",
                entity_name="suppliers",
                entity_id=supplier_id,
                details=f"Created supplier {payload.name}"
            )
            conn.commit()

            return SupplierResponse(
                id=supplier_id,
                name=payload.name,
                contact_person=payload.contact_person,
                phone=payload.phone,
                email=payload.email,
                address=payload.address,
                category=payload.category,
                is_active=payload.is_active,
                created_at=now,
                updated_at=now
            )

    @staticmethod
    def update_supplier(supplier_id: int, payload: SupplierUpdate, user_id: int) -> SupplierResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,))
            current = cursor.fetchone()
            if not current:
                raise HTTPException(status_code=404, detail="Supplier not found.")

            update_data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
            if not update_data:
                return SupplierResponse(**dict(current))

            now = datetime.now().isoformat()
            fields = []
            values = []
            for k, v in update_data.items():
                if k == "is_active":
                    fields.append(f"{k} = ?")
                    values.append(1 if v else 0)
                else:
                    fields.append(f"{k} = ?")
                    values.append(v)
            fields.append("updated_at = ?")
            values.append(now)
            values.append(supplier_id)

            cursor.execute(f"UPDATE suppliers SET {', '.join(fields)} WHERE id = ?", values)
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="UPDATE_SUPPLIER",
                entity_name="suppliers",
                entity_id=supplier_id,
                details=f"Updated supplier fields: {list(update_data.keys())}"
            )
            conn.commit()

            cursor.execute("SELECT * FROM suppliers WHERE id = ?", (supplier_id,))
            return SupplierResponse(**dict(cursor.fetchone()))

    # ==================== ROLE-BASED SCOPING ====================
    @staticmethod
    def _get_role_filter(current_user: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not current_user:
            return {"scope": "all"}
        role = current_user.get("active_role") or current_user.get("role") or ""
        if not role and isinstance(current_user.get("roles"), list) and len(current_user["roles"]) > 0:
            role = current_user["roles"][0]
        role = str(role).lower()

        # Leadership / warehouse roles see complete inventory
        if role in ("super_admin", "hostel_admin", "institutional_admin", "inventory_manager", "store_keeper", "auditor"):
            return {"scope": "all"}

        if role == "plumber":
            return {
                "scope": "trade",
                "categories": ["Plumbing Supplies", "Maintenance Materials"],
                "codes": ["PLUMB-%"]
            }
        if role == "electrician":
            return {
                "scope": "trade",
                "categories": ["Electrical Supplies"],
                "codes": ["ELE-%", "SP-ELE-%"]
            }
        if role == "carpenter":
            return {
                "scope": "trade",
                "categories": ["Carpentry & Hardware", "Furniture"],
                "codes": ["CARP-%", "SP-CRP-%"]
            }
        if role in ("maintenance_staff", "maintenance_manager"):
            return {
                "scope": "trade",
                "categories": ["Plumbing Supplies", "Electrical Supplies", "Carpentry & Hardware", "Maintenance Materials", "Furniture"],
                "codes": ["PLUMB-%", "ELE-%", "CARP-%", "SP-%"]
            }
        if role in ("housekeeping_staff", "housekeeping_supervisor"):
            return {
                "scope": "trade",
                "categories": ["Cleaning Supplies"],
                "codes": ["HK-%", "SOAP-%"]
            }
        if role in ("mess_manager", "head_chef", "head_cook", "mess_secretary", "mess_committee_member"):
            return {
                "scope": "trade",
                "categories": ["Food Grains", "Provisions & Groceries", "Vegetables", "Fruits", "Dairy Products", "Cooking Oil and Spices", "Kitchen Equipment"],
                "codes": ["GRO-%", "FG-%", "FR-%", "OIL-%", "DAL-%", "SP-TEA-%"]
            }

        return {"scope": "all"}

    # ==================== INVENTORY ITEMS ====================
    @staticmethod
    def list_items(
        category_id: Optional[int] = None,
        supplier_id: Optional[int] = None,
        status: Optional[str] = None,
        low_stock_only: bool = False,
        expiring_soon_only: bool = False,
        search: Optional[str] = None,
        current_user: Optional[Dict[str, Any]] = None
    ) -> List[InventoryItemResponse]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT i.*, 
                       c.name AS category_name,
                       s.name AS supplier_name
                FROM inventory_items i
                LEFT JOIN inventory_categories c ON i.category_id = c.id
                LEFT JOIN suppliers s ON i.supplier_id = s.id
                WHERE 1=1
            """
            params: List[Any] = []

            role_filter = InventoryService._get_role_filter(current_user)
            if role_filter.get("scope") == "trade":
                cat_names = role_filter.get("categories", [])
                codes = role_filter.get("codes", [])
                clause_parts = []
                if cat_names:
                    clause_parts.append(f"c.name IN ({','.join(['?' for _ in cat_names])})")
                    params.extend(cat_names)
                if codes:
                    code_conditions = " OR ".join(["i.item_code LIKE ?" for _ in codes])
                    clause_parts.append(f"({code_conditions})")
                    params.extend(codes)
                if clause_parts:
                    query += f" AND ({' OR '.join(clause_parts)})"

            if category_id:
                query += " AND i.category_id = ?"
                params.append(category_id)
            if supplier_id:
                query += " AND i.supplier_id = ?"
                params.append(supplier_id)
            if status:
                query += " AND i.status = ?"
                params.append(status)
            if search and search.strip():
                query += " AND (i.name LIKE ? OR i.item_code LIKE ?)"
                term = f"%{search.strip()}%"
                params.extend([term, term])

            query += " ORDER BY i.name ASC"
            cursor.execute(query, params)
            rows = cursor.fetchall()

            today = date.today()
            thirty_days = today + timedelta(days=30)
            items = []

            for r in rows:
                item_dict = dict(r)
                stock = float(item_dict.get("quantity_in_stock") or 0.0)
                min_reorder = float(item_dict.get("min_reorder_level") or 0.0)
                price = float(item_dict.get("unit_price") or 0.0)
                exp_str = item_dict.get("expiry_date")

                is_low = stock <= min_reorder
                is_exp = False
                if exp_str:
                    try:
                        exp_date = datetime.strptime(exp_str[:10], "%Y-%m-%d").date()
                        is_exp = exp_date <= thirty_days
                    except Exception:
                        pass

                if low_stock_only and not is_low:
                    continue
                if expiring_soon_only and not is_exp:
                    continue

                item_dict["total_valuation"] = round(stock * price, 2)
                item_dict["is_low_stock"] = is_low
                item_dict["is_expiring_soon"] = is_exp
                items.append(InventoryItemResponse(**item_dict))

            return items

    @staticmethod
    def get_item(item_id: int) -> InventoryItemResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT i.*, 
                       c.name AS category_name,
                       s.name AS supplier_name
                FROM inventory_items i
                LEFT JOIN inventory_categories c ON i.category_id = c.id
                LEFT JOIN suppliers s ON i.supplier_id = s.id
                WHERE i.id = ?
                """,
                (item_id,)
            )
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Inventory item not found.")

            item_dict = dict(row)
            stock = float(item_dict.get("quantity_in_stock") or 0.0)
            min_reorder = float(item_dict.get("min_reorder_level") or 0.0)
            price = float(item_dict.get("unit_price") or 0.0)
            exp_str = item_dict.get("expiry_date")

            is_low = stock <= min_reorder
            is_exp = False
            if exp_str:
                try:
                    exp_date = datetime.strptime(exp_str[:10], "%Y-%m-%d").date()
                    is_exp = exp_date <= (date.today() + timedelta(days=30))
                except Exception:
                    pass

            item_dict["total_valuation"] = round(stock * price, 2)
            item_dict["is_low_stock"] = is_low
            item_dict["is_expiring_soon"] = is_exp
            return InventoryItemResponse(**item_dict)

    @staticmethod
    def create_item(payload: InventoryItemCreate, user_id: int) -> InventoryItemResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()

            # Check item code uniqueness
            cursor.execute("SELECT id FROM inventory_items WHERE item_code = ?", (payload.item_code,))
            if cursor.fetchone():
                raise HTTPException(status_code=400, detail=f"Item code '{payload.item_code}' already exists.")

            # Validate category
            cursor.execute("SELECT id FROM inventory_categories WHERE id = ?", (payload.category_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=400, detail=f"Category ID {payload.category_id} does not exist.")

            now = datetime.now().isoformat()
            cursor.execute(
                """
                INSERT INTO inventory_items (
                    item_code, name, category_id, supplier_id, description, unit, quantity_in_stock,
                    min_reorder_level, max_stock_threshold, unit_price, storage_location,
                    expiry_date, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload.item_code, payload.name, payload.category_id, payload.supplier_id,
                    payload.description or "", payload.unit, payload.quantity_in_stock,
                    payload.min_reorder_level, payload.max_stock_threshold, payload.unit_price,
                    payload.storage_location or "Main Store", payload.expiry_date,
                    payload.status, now, now
                )
            )
            item_id = cursor.lastrowid
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="CREATE_INVENTORY_ITEM",
                entity_name="inventory_items",
                entity_id=item_id,
                details=f"Created item {payload.name} [{payload.item_code}] with initial stock {payload.quantity_in_stock} {payload.unit}"
            )
            conn.commit()

            return InventoryService.get_item(item_id)

    @staticmethod
    def update_item(item_id: int, payload: InventoryItemUpdate, user_id: int) -> InventoryItemResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM inventory_items WHERE id = ?", (item_id,))
            if not cursor.fetchone():
                raise HTTPException(status_code=404, detail="Inventory item not found.")

            update_data = payload.model_dump(exclude_unset=True) if hasattr(payload, "model_dump") else payload.dict(exclude_unset=True)
            if not update_data:
                return InventoryService.get_item(item_id)

            now = datetime.now().isoformat()
            fields = []
            values = []
            for k, v in update_data.items():
                fields.append(f"{k} = ?")
                values.append(v)
            fields.append("updated_at = ?")
            values.append(now)
            values.append(item_id)

            cursor.execute(f"UPDATE inventory_items SET {', '.join(fields)} WHERE id = ?", values)
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="UPDATE_INVENTORY_ITEM",
                entity_name="inventory_items",
                entity_id=item_id,
                details=f"Updated item fields: {list(update_data.keys())}"
            )
            conn.commit()

            return InventoryService.get_item(item_id)

    # ==================== STOCK TRANSACTIONS (POKA-YOKE) ====================
    @staticmethod
    def record_stock_inward(payload: StockInwardCreate, user_id: int) -> StockTransactionResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM inventory_items WHERE id = ?", (payload.item_id,))
            item = cursor.fetchone()
            if not item:
                raise HTTPException(status_code=404, detail="Inventory item not found.")

            current_qty = float(item["quantity_in_stock"] or 0.0)
            new_qty = current_qty + payload.quantity
            now = datetime.now().isoformat()

            # Determine unit price
            effective_unit_price = payload.unit_price if payload.unit_price is not None else float(item["unit_price"] or 0.0)
            total_amt = round(payload.quantity * effective_unit_price, 2)

            # Determine new status
            min_reorder = float(item["min_reorder_level"] or 0.0)
            new_status = "Active"
            if new_qty <= 0:
                new_status = "Out_of_Stock"
            elif new_qty <= min_reorder:
                new_status = "Low_Stock"

            # 1. Update item quantity and price
            cursor.execute(
                """
                UPDATE inventory_items 
                SET quantity_in_stock = ?,
                    unit_price = ?,
                    status = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (new_qty, effective_unit_price, new_status, now, payload.item_id)
            )

            # 2. Record transaction
            ref = "TX-IN-" + uuid.uuid4().hex[:8].upper()
            cursor.execute(
                """
                INSERT INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                    supplier_id, invoice_reference, target_location, approval_status,
                    approved_by, performed_by, created_at, notes
                ) VALUES (?, ?, 'Stock_In', ?, ?, ?, ?, ?, ?, 'Approved', ?, ?, ?, ?)
                """,
                (
                    ref, payload.item_id, payload.quantity, effective_unit_price, total_amt,
                    payload.supplier_id or item["supplier_id"], payload.invoice_reference or "",
                    payload.storage_location or item["storage_location"], user_id, user_id, now,
                    payload.remarks or "Stock procurement receipt"
                )
            )
            tx_id = cursor.lastrowid
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="STOCK_INWARD",
                entity_name="inventory_transactions",
                entity_id=tx_id,
                details=f"Received {payload.quantity} {item['unit']} of {item['name']} [Total: INR {total_amt}]"
            )
            conn.commit()

            return InventoryService.get_transaction(tx_id)

    @staticmethod
    def record_stock_outward(payload: StockOutwardCreate, user_id: int) -> StockTransactionResponse:
        """
        Stock Outward with Poka-Yoke Zero-Negative-Inventory Enforcement:
        Rejects immediately if requested quantity exceeds quantity currently in stock.
        """
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM inventory_items WHERE id = ?", (payload.item_id,))
            item = cursor.fetchone()
            if not item:
                raise HTTPException(status_code=404, detail="Inventory item not found.")

            current_qty = float(item["quantity_in_stock"] or 0.0)

            # POKA-YOKE ENFORCEMENT: Never permit issuing more stock than available
            if current_qty < payload.quantity:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Poka-Yoke Violation: Cannot issue {payload.quantity} {item['unit']} of "
                        f"'{item['name']}'. Only {current_qty} {item['unit']} available in stock."
                    )
                )

            new_qty = current_qty - payload.quantity
            now = datetime.now().isoformat()
            unit_price = float(item["unit_price"] or 0.0)
            total_amt = round(payload.quantity * unit_price, 2)

            min_reorder = float(item["min_reorder_level"] or 0.0)
            new_status = "Active"
            if new_qty <= 0:
                new_status = "Out_of_Stock"
            elif new_qty <= min_reorder:
                new_status = "Low_Stock"

            # 1. Update item quantity atomically
            cursor.execute(
                """
                UPDATE inventory_items 
                SET quantity_in_stock = ?,
                    status = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (new_qty, new_status, now, payload.item_id)
            )

            # 2. Record transaction
            ref = "TX-OUT-" + uuid.uuid4().hex[:8].upper()
            dept = payload.department_destination or payload.department or "Mess Kitchen"
            cursor.execute(
                """
                INSERT INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                    department_destination, purpose, approval_status, approved_by,
                    performed_by, created_at, notes
                ) VALUES (?, ?, 'Stock_Out', ?, ?, ?, ?, ?, 'Approved', ?, ?, ?, ?)
                """,
                (
                    ref, payload.item_id, payload.quantity, unit_price, total_amt,
                    dept, payload.purpose or f"Issued to {dept}", user_id, user_id, now,
                    payload.remarks or f"Issued to {dept}"
                )
            )
            tx_id = cursor.lastrowid
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="STOCK_OUTWARD",
                entity_name="inventory_transactions",
                entity_id=tx_id,
                details=f"Issued {payload.quantity} {item['unit']} of {item['name']} to {dept}"
            )
            conn.commit()

            return InventoryService.get_transaction(tx_id)

    @staticmethod
    def record_stock_adjustment(payload: StockAdjustmentCreate, user_id: int) -> StockTransactionResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM inventory_items WHERE id = ?", (payload.item_id,))
            item = cursor.fetchone()
            if not item:
                raise HTTPException(status_code=404, detail="Inventory item not found.")

            current_qty = float(item["quantity_in_stock"] or 0.0)
            
            # Determine quantity change
            if payload.quantity_change is not None:
                qty_change = payload.quantity_change
            elif payload.quantity is not None:
                qty_change = -abs(payload.quantity)
            else:
                qty_change = 0.0

            new_qty = current_qty + qty_change

            # Prevent negative inventory from adjustment
            if new_qty < 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Adjustment would result in negative stock ({new_qty} {item['unit']}). Current: {current_qty}"
                )

            now = datetime.now().isoformat()
            unit_price = float(item["unit_price"] or 0.0)
            pos_qty = abs(qty_change)
            total_amt = round(pos_qty * unit_price, 2)

            min_reorder = float(item["min_reorder_level"] or 0.0)
            new_status = "Active"
            if new_qty <= 0:
                new_status = "Out_of_Stock"
            elif new_qty <= min_reorder:
                new_status = "Low_Stock"

            cursor.execute(
                """
                UPDATE inventory_items 
                SET quantity_in_stock = ?,
                    status = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (new_qty, new_status, now, payload.item_id)
            )

            ref = "TX-ADJ-" + uuid.uuid4().hex[:8].upper()
            adj_type = "Adjustment"
            if payload.adjustment_type in ['Damaged', 'Damage']:
                adj_type = "Damaged"
            elif payload.adjustment_type == 'Wastage':
                adj_type = "Wastage"
            elif payload.adjustment_type == 'Expired':
                adj_type = "Expired"
            elif payload.adjustment_type == 'Transfer':
                adj_type = "Transfer"

            reason = payload.adjustment_reason or payload.reason or "Stock level adjustment"
            cursor.execute(
                """
                INSERT INTO inventory_transactions (
                    transaction_reference, item_id, transaction_type, quantity, unit_price, total_amount,
                    source_location, target_location, adjustment_reason, approval_status,
                    approved_by, performed_by, created_at, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Approved', ?, ?, ?, ?)
                """,
                (
                    ref, payload.item_id, adj_type, pos_qty, unit_price, total_amt,
                    payload.from_location or item["storage_location"], payload.to_location or "",
                    reason, user_id, user_id, now, reason
                )
            )
            tx_id = cursor.lastrowid
            InventoryService._log_audit(
                cursor=cursor,
                user_id=user_id,
                action="STOCK_ADJUSTMENT",
                entity_name="inventory_transactions",
                entity_id=tx_id,
                details=f"Stock adjustment {qty_change:+} {item['unit']} for {item['name']} ({adj_type})"
            )
            conn.commit()

            return InventoryService.get_transaction(tx_id)

    @staticmethod
    def get_transaction(tx_id: int) -> StockTransactionResponse:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT t.*,
                       i.item_code,
                       i.name AS item_name,
                       s.name AS supplier_name,
                       (u.first_name || ' ' || u.last_name) AS approved_by_name
                FROM inventory_transactions t
                JOIN inventory_items i ON t.item_id = i.id
                LEFT JOIN suppliers s ON t.supplier_id = s.id
                LEFT JOIN users u ON t.approved_by = u.id
                WHERE t.id = ?
                """,
                (tx_id,)
            )
            row = cursor.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Transaction not found.")
            return StockTransactionResponse(**dict(row))

    @staticmethod
    def list_transactions(
        item_id: Optional[int] = None,
        transaction_type: Optional[str] = None,
        limit: int = 50,
        current_user: Optional[Dict[str, Any]] = None
    ) -> List[StockTransactionResponse]:
        with get_db_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT t.*,
                       i.item_code,
                       i.name AS item_name,
                       s.name AS supplier_name,
                       (u.first_name || ' ' || u.last_name) AS approved_by_name
                FROM inventory_transactions t
                JOIN inventory_items i ON t.item_id = i.id
                LEFT JOIN suppliers s ON t.supplier_id = s.id
                LEFT JOIN users u ON t.approved_by = u.id
                WHERE 1=1
            """
            params: List[Any] = []

            role_filter = InventoryService._get_role_filter(current_user)
            if role_filter.get("scope") == "trade":
                cat_names = role_filter.get("categories", [])
                codes = role_filter.get("codes", [])
                clause_parts = []
                if cat_names:
                    clause_parts.append(f"i.category_id IN (SELECT id FROM inventory_categories WHERE name IN ({','.join(['?' for _ in cat_names])}))")
                    params.extend(cat_names)
                if codes:
                    code_conditions = " OR ".join(["i.item_code LIKE ?" for _ in codes])
                    clause_parts.append(f"({code_conditions})")
                    params.extend(codes)
                if clause_parts:
                    query += f" AND ({' OR '.join(clause_parts)})"

            if item_id:
                query += " AND t.item_id = ?"
                params.append(item_id)
            if transaction_type:
                query += " AND t.transaction_type = ?"
                params.append(transaction_type)

            query += " ORDER BY t.created_at DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [StockTransactionResponse(**dict(r)) for r in rows]

    # ==================== INVENTORY DASHBOARD & ALERTS ====================
    @staticmethod
    def get_dashboard(current_user: Optional[Dict[str, Any]] = None) -> InventoryDashboardResponse:
        items = InventoryService.list_items(current_user=current_user)
        suppliers = InventoryService.list_suppliers(active_only=True)
        transactions = InventoryService.list_transactions(limit=10, current_user=current_user)

        total_valuation = sum(item.total_valuation for item in items)
        low_stock_count = sum(1 for item in items if item.is_low_stock and item.quantity_in_stock > 0)
        out_of_stock_count = sum(1 for item in items if item.quantity_in_stock <= 0)
        expiring_soon_count = sum(1 for item in items if item.is_expiring_soon)

        return InventoryDashboardResponse(
            total_items=len(items),
            total_valuation=round(total_valuation, 2),
            low_stock_count=low_stock_count,
            out_of_stock_count=out_of_stock_count,
            expiring_soon_count=expiring_soon_count,
            total_suppliers=len(suppliers),
            recent_transactions=transactions
        )

    # ==================== M3.2: PURCHASE ORDER WORKFLOWS ====================
    @staticmethod
    def _extract_user_id(current_user: Dict[str, Any]) -> int:
        return current_user.get("user_id") or current_user.get("id") or 1

    @staticmethod
    def _extract_role(current_user: Dict[str, Any]) -> Optional[str]:
        if "role" in current_user and current_user["role"]:
            return current_user["role"]
        roles = current_user.get("roles")
        if roles and isinstance(roles, list) and len(roles) > 0:
            return roles[0]
        return None

    @classmethod
    def create_purchase_order(cls, payload: PurchaseOrderCreate, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "procurement_manager", "inventory_manager"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Authority required to create purchase orders."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()

            # Verify supplier exists
            cursor.execute("SELECT id, name FROM suppliers WHERE id = ?;", (payload.supplier_id,))
            supplier = cursor.fetchone()
            if not supplier:
                raise HTTPException(status_code=404, detail="Supplier not found.")

            po_num = f"PO-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

            # Calculate total amount
            subtotal_paise = sum(int(round(it.ordered_quantity * it.unit_price_paise)) for it in payload.items)
            tax_paise = payload.tax_amount_paise or 0
            total_paise = subtotal_paise + tax_paise

            cursor.execute("""
                INSERT INTO purchase_orders (
                    po_number, supplier_id, hostel_id, order_date, expected_delivery_date,
                    total_amount_paise, tax_amount_paise, status, created_by,
                    delivery_address, terms_and_conditions
                ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?, ?);
            """, (
                po_num, payload.supplier_id, payload.hostel_id, payload.order_date,
                payload.expected_delivery_date, total_paise, tax_paise, user_id,
                payload.delivery_address or "", payload.terms_and_conditions or ""
            ))
            po_id = cursor.lastrowid

            for it in payload.items:
                line_total = int(round(it.ordered_quantity * it.unit_price_paise))
                cursor.execute("""
                    INSERT INTO purchase_order_items (
                        po_id, item_id, ordered_quantity, unit_price_paise, total_paise, unit
                    ) VALUES (?, ?, ?, ?, ?, ?);
                """, (po_id, it.item_id, it.ordered_quantity, it.unit_price_paise, line_total, it.unit))

            conn.commit()
            return cls.get_purchase_order(po_id)
        finally:
            conn.close()

    @classmethod
    def list_purchase_orders(cls, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        filters = filters or {}
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            query = """
                SELECT po.*, po.po_number as po_reference, s.name as supplier_name,
                       (u.first_name || ' ' || u.last_name) as created_by_name,
                       (ua.first_name || ' ' || ua.last_name) as approved_by_name
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                LEFT JOIN users u ON po.created_by = u.id
                LEFT JOIN users ua ON po.approved_by = ua.id
                WHERE 1=1
            """
            params: List[Any] = []

            if filters.get("status"):
                query += " AND po.status = ?"
                params.append(filters["status"])
            if filters.get("supplier_id"):
                query += " AND po.supplier_id = ?"
                params.append(filters["supplier_id"])
            if filters.get("order_date"):
                query += " AND po.order_date = ?"
                params.append(filters["order_date"])

            query += " ORDER BY po.order_date DESC, po.id DESC;"
            cursor.execute(query, params)
            pos = [dict(r) for r in cursor.fetchall()]

            for po in pos:
                cursor.execute("""
                    SELECT poi.*, ii.name as item_name, ii.item_code
                    FROM purchase_order_items poi
                    JOIN inventory_items ii ON poi.item_id = ii.id
                    WHERE poi.po_id = ?;
                """, (po["id"],))
                po["items"] = [dict(it) for it in cursor.fetchall()]

            return pos
        finally:
            conn.close()

    @classmethod
    def get_purchase_order(cls, po_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT po.*, po.po_number as po_reference, s.name as supplier_name,
                       (u.first_name || ' ' || u.last_name) as created_by_name,
                       (ua.first_name || ' ' || ua.last_name) as approved_by_name
                FROM purchase_orders po
                JOIN suppliers s ON po.supplier_id = s.id
                LEFT JOIN users u ON po.created_by = u.id
                LEFT JOIN users ua ON po.approved_by = ua.id
                WHERE po.id = ?;
            """, (po_id,))
            po = cursor.fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")

            res = dict(po)
            cursor.execute("""
                SELECT poi.*, ii.name as item_name, ii.item_code
                FROM purchase_order_items poi
                JOIN inventory_items ii ON poi.item_id = ii.id
                WHERE poi.po_id = ?;
            """, (po_id,))
            res["items"] = [dict(it) for it in cursor.fetchall()]
            return res
        finally:
            conn.close()

    @classmethod
    def decide_purchase_order(cls, po_id: int, decision: PurchaseOrderDecision, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "procurement_manager", "inventory_manager"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Authority required to approve or cancel purchase orders."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM purchase_orders WHERE id = ?;", (po_id,))
            po = cursor.fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")

            if po["status"] not in ["Draft", "Submitted"]:
                raise HTTPException(status_code=400, detail=f"Cannot decide purchase order with status '{po['status']}'.")

            # SOD_PURCHASE_ORDER_APPROVAL: Maker-Checker constraint
            if po["created_by"] == user_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Separation of Duties Violation (SOD_PURCHASE_ORDER_APPROVAL): The procurement officer who drafted or submitted a purchase order cannot approve that purchase order."
                )

            now_iso = datetime.now().isoformat()
            if decision.action == "Approve":
                cursor.execute("""
                    UPDATE purchase_orders
                    SET status = 'Approved', approved_by = ?, approved_at = ?, updated_at = ?
                    WHERE id = ?;
                """, (user_id, now_iso, now_iso, po_id))
            else:
                cursor.execute("""
                    UPDATE purchase_orders
                    SET status = 'Cancelled', cancellation_reason = ?, updated_at = ?
                    WHERE id = ?;
                """, (decision.notes or "Cancelled by administrator", now_iso, po_id))

            conn.commit()
            return cls.get_purchase_order(po_id)
        finally:
            conn.close()

    @classmethod
    def receive_goods(cls, po_id: int, grn: PurchaseOrderGoodsReceipt, current_user: Dict[str, Any]) -> Dict[str, Any]:
        user_id = cls._extract_user_id(current_user)
        user_role = cls._extract_role(current_user)

        if user_role not in ["super_admin", "hostel_admin", "inventory_manager", "procurement_manager", "storekeeper"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Unauthorized: Authority required to receive goods against purchase orders."
            )

        conn = get_db_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM purchase_orders WHERE id = ?;", (po_id,))
            po = cursor.fetchone()
            if not po:
                raise HTTPException(status_code=404, detail="Purchase order not found.")

            if po["status"] not in ["Approved", "Ordered", "Partially_Received"]:
                raise HTTPException(status_code=400, detail=f"Cannot receive goods for purchase order with status '{po['status']}'. Must be Approved or Ordered.")

            for it in grn.received_items:
                cursor.execute("SELECT * FROM purchase_order_items WHERE po_id = ? AND item_id = ?;", (po_id, it.item_id))
                po_item = cursor.fetchone()
                if not po_item:
                    raise HTTPException(status_code=404, detail=f"Item ID {it.item_id} not found on this purchase order.")

                qty_to_receive = it.received_quantity if it.received_quantity is not None and it.received_quantity > 0 else it.ordered_quantity
                if qty_to_receive <= 0:
                    continue

                # Update purchase order item received quantity
                cursor.execute("""
                    UPDATE purchase_order_items
                    SET received_quantity = received_quantity + ?
                    WHERE po_id = ? AND item_id = ?;
                """, (qty_to_receive, po_id, it.item_id))

                # Increment stock in inventory_items
                cursor.execute("""
                    UPDATE inventory_items
                    SET quantity_in_stock = quantity_in_stock + ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?;
                """, (qty_to_receive, it.item_id))

                po_num_str = po["po_number"] if "po_number" in po.keys() else po["po_reference"]

                # Log Inward Transaction
                cursor.execute("""
                    INSERT INTO inventory_transactions (
                        transaction_reference, item_id, transaction_type, quantity,
                        unit_price, total_amount, supplier_id, invoice_reference,
                        approval_status, approved_by, purpose, notes
                    ) VALUES (?, ?, 'Stock_In', ?, ?, ?, ?, ?, 'Approved', ?, ?, ?);
                """, (
                    f"IN-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
                    it.item_id, qty_to_receive,
                    po_item["unit_price_paise"] / 100.0,
                    (qty_to_receive * po_item["unit_price_paise"]) / 100.0,
                    po["supplier_id"], grn.invoice_reference or po_num_str,
                    user_id, f"Goods Receipt against PO #{po_num_str}",
                    grn.notes or "Goods inward verified"
                ))

            # Check if all items are fully received
            cursor.execute("SELECT ordered_quantity, received_quantity FROM purchase_order_items WHERE po_id = ?;", (po_id,))
            items = cursor.fetchall()
            all_received = all(r["received_quantity"] >= r["ordered_quantity"] for r in items)
            new_status = "Completed" if all_received else "Partially_Received"

            now_iso = datetime.now().isoformat()
            cursor.execute("UPDATE purchase_orders SET status = ?, updated_at = ? WHERE id = ?;", (new_status, now_iso, po_id))

            conn.commit()
            return cls.get_purchase_order(po_id)
        finally:
            conn.close()
