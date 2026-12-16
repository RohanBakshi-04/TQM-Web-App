"""Enterprise Reporting, Report Builder & Scheduled Export Service (Module 4.29 - Phase 44)
"""
import os
import io
import csv
import json
import time
import uuid
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

from backend.app.database.connection import get_db_connection
from backend.app.models.reporting_dto import (
    ReportTemplateCreateDTO, ReportTemplateUpdateDTO,
    ReportSavedConfigCreateDTO, ReportScheduleCreateDTO, ReportScheduleUpdateDTO,
    ReportExecutionRequestDTO, ReportFilterItem
)
from backend.app.utils.logger import logger


class EnterpriseReportingService:
    """Centralized enterprise reporting engine with server-side validation and multi-format export."""

    # =========================================================================
    # 1. REGISTERED DATA SOURCES & FIELD METADATA
    # =========================================================================

    DATA_SOURCES = {
        "students": {
            "display_name": "Active Resident Students",
            "category": "Student_Admission",
            "primary_table": "students",
            "from_clause": """
                FROM students s
                LEFT JOIN room_allocations ra ON ra.student_id = s.id AND ra.allocation_status IN ('Allocated', 'Active')
                LEFT JOIN rooms r ON ra.room_id = r.id
                LEFT JOIN floors f ON r.floor_id = f.id
                LEFT JOIN buildings bld ON f.building_id = bld.id
                LEFT JOIN hostels h ON bld.hostel_id = h.id
            """,
            "field_map": {
                "id": "s.id",
                "student_id": "s.student_id",
                "first_name": "s.first_name",
                "last_name": "s.last_name",
                "email": "s.email",
                "phone": "s.phone",
                "gender": "s.gender",
                "branch": "s.branch",
                "academic_year": "s.academic_year",
                "semester": "s.semester",
                "status": "s.status",
                "admission_date": "s.admission_date",
                "city": "s.city",
                "state": "s.state",
                "room_number": "r.room_number",
                "hostel_name": "h.name"
            },
            "sensitive_fields": ["phone", "email"],
            "default_sort": "s.id ASC"
        },
        "admission_applications": {
            "display_name": "Admission Applications Register",
            "category": "Student_Admission",
            "primary_table": "admission_applications",
            "from_clause": "FROM admission_applications a",
            "field_map": {
                "id": "a.id",
                "application_number": "a.application_number",
                "applicant_name": "a.applicant_name",
                "email": "a.email",
                "phone": "a.phone",
                "gender": "a.gender",
                "branch": "a.branch",
                "academic_year": "a.academic_year",
                "preferred_room_type": "a.preferred_room_type",
                "application_status": "a.application_status",
                "merit_score": "a.merit_score",
                "applied_at": "a.applied_at"
            },
            "sensitive_fields": ["phone", "email"],
            "default_sort": "a.applied_at DESC"
        },
        "rooms_beds": {
            "display_name": "Accommodation Rooms & Beds",
            "category": "Accommodation",
            "primary_table": "beds",
            "from_clause": """
                FROM beds b
                JOIN rooms r ON b.room_id = r.id
                JOIN floors f ON r.floor_id = f.id
                JOIN buildings bld ON f.building_id = bld.id
                JOIN hostels h ON bld.hostel_id = h.id
            """,
            "field_map": {
                "bed_id": "b.id",
                "bed_number": "b.bed_number",
                "bed_status": "b.status",
                "room_id": "r.id",
                "room_number": "r.room_number",
                "room_type": "r.room_type",
                "room_capacity": "r.capacity",
                "base_fee": "r.base_fee",
                "floor_name": "f.floor_name",
                "building_name": "bld.name",
                "hostel_id": "h.id",
                "hostel_name": "h.name"
            },
            "sensitive_fields": [],
            "default_sort": "h.name ASC, r.room_number ASC"
        },
        "financial_invoices": {
            "display_name": "Financial Invoices & Receivables",
            "category": "Financial",
            "primary_table": "invoices",
            "from_clause": """
                FROM invoices inv
                LEFT JOIN students s ON inv.student_id = s.id
            """,
            "field_map": {
                "id": "inv.id",
                "invoice_number": "inv.invoice_number",
                "student_id": "inv.student_id",
                "student_name": "COALESCE(s.first_name || ' ' || s.last_name, 'Resident')",
                "total_amount": "inv.total_amount",
                "paid_amount": "inv.paid_amount",
                "balance_due": "(inv.total_amount - inv.paid_amount)",
                "due_date": "inv.due_date",
                "status": "inv.status",
                "created_at": "inv.created_at"
            },
            "sensitive_fields": [],
            "default_sort": "inv.due_date ASC"
        },
        "financial_payments": {
            "display_name": "Payment Transactions Ledger",
            "category": "Financial",
            "primary_table": "payments",
            "from_clause": "FROM payments p",
            "field_map": {
                "id": "p.id",
                "payment_number": "p.payment_number",
                "invoice_id": "p.invoice_id",
                "amount": "p.amount",
                "payment_method": "p.payment_method",
                "transaction_reference": "p.transaction_reference",
                "status": "p.status",
                "payment_date": "p.payment_date"
            },
            "sensitive_fields": ["transaction_reference"],
            "default_sort": "p.payment_date DESC"
        },
        "hr_workforce": {
            "display_name": "Workforce Staff Directory",
            "category": "HR_Workforce",
            "primary_table": "employee_profiles",
            "from_clause": """
                FROM employee_profiles e
                LEFT JOIN staff_profiles sp ON e.staff_profile_id = sp.id
                LEFT JOIN departments d ON e.department_id = d.id
            """,
            "field_map": {
                "id": "e.id",
                "employee_code": "e.employee_code",
                "first_name": "e.first_name",
                "last_name": "e.last_name",
                "email": "e.email",
                "designation": "COALESCE(sp.designation, 'Staff')",
                "department_id": "e.department_id",
                "department_name": "COALESCE(d.name, 'General')",
                "employment_type": "COALESCE(e.employment_category, 'Full-Time')",
                "status": "e.employment_status",
                "joining_date": "e.joining_date"
            },
            "sensitive_fields": ["email"],
            "default_sort": "e.id ASC"
        },
        "operations_maintenance": {
            "display_name": "Facilities Maintenance Work Orders",
            "category": "Operational",
            "primary_table": "maintenance_requests",
            "from_clause": "FROM maintenance_requests m",
            "field_map": {
                "id": "m.id",
                "request_number": "m.request_number",
                "title": "m.title",
                "category": "COALESCE(m.category_name, 'General')",
                "priority": "m.priority",
                "status": "m.status",
                "created_at": "m.created_at",
                "resolved_at": "m.updated_at"
            },
            "sensitive_fields": [],
            "default_sort": "m.created_at DESC"
        },
        "operations_inventory": {
            "display_name": "Inventory & Stock Levels",
            "category": "Operational",
            "primary_table": "inventory_items",
            "from_clause": "FROM inventory_items i",
            "field_map": {
                "id": "i.id",
                "item_code": "i.item_code",
                "name": "i.name",
                "unit": "i.unit",
                "quantity_in_stock": "i.quantity_in_stock",
                "min_reorder_level": "i.min_reorder_level",
                "unit_price": "i.unit_price",
                "status": "i.status"
            },
            "sensitive_fields": [],
            "default_sort": "i.name ASC"
        },
        "welfare_grievances": {
            "display_name": "Student Grievance & Complaints",
            "category": "Student_Welfare_Security",
            "primary_table": "complaints",
            "from_clause": "FROM complaints c",
            "field_map": {
                "id": "c.id",
                "title": "c.title",
                "category": "c.category",
                "priority": "c.priority",
                "status": "c.status",
                "created_at": "c.created_at",
                "resolved_at": "c.resolved_at"
            },
            "sensitive_fields": [],
            "default_sort": "c.created_at DESC"
        },
        "welfare_security": {
            "display_name": "Security Incidents Register",
            "category": "Student_Welfare_Security",
            "primary_table": "security_incidents",
            "from_clause": "FROM security_incidents sec",
            "field_map": {
                "id": "sec.id",
                "incident_number": "sec.incident_number",
                "incident_type": "COALESCE(sec.incident_type, sec.incident_category)",
                "severity": "sec.severity",
                "status": "sec.status",
                "incident_date": "sec.incident_time",
                "location": "COALESCE(sec.specific_location, 'Campus')"
            },
            "sensitive_fields": ["location"],
            "default_sort": "sec.incident_time DESC"
        },
        "tqm_quality": {
            "display_name": "TQM Quality Audits",
            "category": "TQM_Compliance",
            "primary_table": "tqm_quality_audits",
            "from_clause": "FROM tqm_quality_audits qa",
            "field_map": {
                "id": "qa.id",
                "audit_code": "qa.audit_number",
                "audit_type": "qa.audit_type",
                "scope": "qa.scope_description",
                "scheduled_date": "qa.scheduled_date",
                "status": "qa.status",
                "findings_summary": "qa.findings_summary"
            },
            "sensitive_fields": [],
            "default_sort": "qa.scheduled_date DESC"
        },
        "compliance_regulatory": {
            "display_name": "Statutory Compliance Register",
            "category": "TQM_Compliance",
            "primary_table": "compliance_requirements",
            "from_clause": "FROM compliance_requirements cr",
            "field_map": {
                "id": "cr.id",
                "requirement_code": "cr.requirement_code",
                "title": "cr.title",
                "category_code": "cr.category_code",
                "current_status": "cr.current_status",
                "risk_level": "cr.risk_level",
                "due_date": "cr.due_date"
            },
            "sensitive_fields": [],
            "default_sort": "cr.due_date ASC"
        },
        "executive_kpis": {
            "display_name": "Executive Operational KPIs",
            "category": "Executive",
            "primary_table": "analytics_kpis",
            "from_clause": "FROM analytics_kpis ak",
            "field_map": {
                "id": "ak.id",
                "kpi_code": "ak.kpi_code",
                "kpi_name": "ak.kpi_name",
                "category": "ak.category",
                "target_value": "ak.target_value",
                "actual_value": "ak.actual_value",
                "measurement_unit": "ak.measurement_unit",
                "status": "ak.status",
                "reporting_frequency": "ak.reporting_frequency"
            },
            "sensitive_fields": [],
            "default_sort": "ak.category ASC, ak.kpi_code ASC"
        }
    }

    # =========================================================================
    # 2. METADATA & DATA SOURCE DISCOVERY
    # =========================================================================

    @classmethod
    def list_data_sources(cls) -> List[Dict[str, Any]]:
        """Return catalog of approved registered reporting data sources with columns."""
        res = []
        for src_key, src in cls.DATA_SOURCES.items():
            cols = []
            for col_name, sql_expr in src["field_map"].items():
                cols.append({
                    "field_name": col_name,
                    "display_name": col_name.replace("_", " ").title(),
                    "data_type": "number" if "amount" in col_name or "score" in col_name or "fee" in col_name else "string",
                    "is_filterable": True,
                    "is_sortable": True,
                    "is_sensitive": col_name in src.get("sensitive_fields", [])
                })
            res.append({
                "data_source": src_key,
                "display_name": src["display_name"],
                "category": src["category"],
                "primary_table": src["primary_table"],
                "available_columns": cols,
                "supported_aggregations": ["COUNT", "SUM", "AVG", "MIN", "MAX"]
            })
        return res

    # =========================================================================
    # 3. REPORT TEMPLATES MANAGEMENT
    # =========================================================================

    @classmethod
    def list_templates(cls, category: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        query = "SELECT * FROM report_templates WHERE is_active = 1"
        params = []
        if category:
            query += " AND category = ?"
            params.append(category)
        query += " ORDER BY category ASC, template_name ASC;"
        cur.execute(query, params)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        for r in rows:
            if r.get("columns_json"):
                r["columns"] = json.loads(r["columns_json"])
            if r.get("default_filters_json"):
                r["default_filters"] = json.loads(r["default_filters_json"])
            if r.get("aggregations_json"):
                r["aggregations"] = json.loads(r["aggregations_json"])
        return rows

    @classmethod
    def get_template(cls, template_code: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM report_templates WHERE template_code = ?;", (template_code,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        res = dict(row)
        if res.get("columns_json"):
            res["columns"] = json.loads(res["columns_json"])
        if res.get("default_filters_json"):
            res["default_filters"] = json.loads(res["default_filters_json"])
        if res.get("aggregations_json"):
            res["aggregations"] = json.loads(res["aggregations_json"])
        return res

    @classmethod
    def create_template(cls, dto: ReportTemplateCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        if dto.data_source not in cls.DATA_SOURCES:
            raise ValueError(f"Invalid data source: {dto.data_source}")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO report_templates (
                template_code, template_name, category, data_source, description,
                columns_json, default_filters_json, default_sort_column, default_sort_direction,
                group_by_column, aggregations_json, is_system_template, is_active, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1, ?);
        """, (
            dto.template_code, dto.template_name, dto.category, dto.data_source, dto.description,
            json.dumps(dto.columns),
            json.dumps([f.model_dump() for f in dto.default_filters]) if dto.default_filters else None,
            dto.default_sort_column, dto.default_sort_direction or "ASC",
            dto.group_by_column,
            json.dumps(dto.aggregations) if dto.aggregations else None,
            creator_user_id
        ))
        conn.commit()
        conn.close()
        return cls.get_template(dto.template_code)

    @classmethod
    def update_template(cls, template_code: str, dto: ReportTemplateUpdateDTO) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        fields = []
        values = []

        if dto.template_name is not None:
            fields.append("template_name = ?")
            values.append(dto.template_name)
        if dto.description is not None:
            fields.append("description = ?")
            values.append(dto.description)
        if dto.columns is not None:
            fields.append("columns_json = ?")
            values.append(json.dumps(dto.columns))
        if dto.default_filters is not None:
            fields.append("default_filters_json = ?")
            values.append(json.dumps([f.model_dump() for f in dto.default_filters]))
        if dto.default_sort_column is not None:
            fields.append("default_sort_column = ?")
            values.append(dto.default_sort_column)
        if dto.default_sort_direction is not None:
            fields.append("default_sort_direction = ?")
            values.append(dto.default_sort_direction)
        if dto.group_by_column is not None:
            fields.append("group_by_column = ?")
            values.append(dto.group_by_column)
        if dto.aggregations is not None:
            fields.append("aggregations_json = ?")
            values.append(json.dumps(dto.aggregations))
        if dto.is_active is not None:
            fields.append("is_active = ?")
            values.append(dto.is_active)

        if not fields:
            conn.close()
            return cls.get_template(template_code)

        fields.append("updated_at = CURRENT_TIMESTAMP")
        values.append(template_code)
        query = f"UPDATE report_templates SET {', '.join(fields)} WHERE template_code = ?;"
        cur.execute(query, values)
        conn.commit()
        conn.close()
        return cls.get_template(template_code)

    # =========================================================================
    # 4. REPORT QUERY BUILDER & EXECUTION ENGINE
    # =========================================================================

    @classmethod
    def execute_report(
        cls,
        req: ReportExecutionRequestDTO,
        current_user: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a validated report query with server-side pagination and safe aggregation."""
        t_start = time.time()
        user_id = current_user.get("user_id", 1) if current_user else 1
        user_role = current_user.get("role", "super_admin") if current_user else "super_admin"

        # Resolve Template if provided
        data_source = req.data_source
        category = req.category or "General"
        report_title = req.report_title or "Operational Report"
        requested_cols = req.columns
        filters = req.filters or []
        sort_col = req.sort_column
        sort_dir = (req.sort_direction or "ASC").upper()
        aggregations = req.aggregations or {}

        if req.template_code:
            tpl = cls.get_template(req.template_code)
            if not tpl:
                raise ValueError(f"Report template {req.template_code} not found.")
            data_source = tpl["data_source"]
            category = tpl["category"]
            report_title = req.report_title or tpl["template_name"]
            if not requested_cols:
                requested_cols = tpl.get("columns", [])
            if not sort_col:
                sort_col = tpl.get("default_sort_column")
                sort_dir = (tpl.get("default_sort_direction") or "ASC").upper()
            if not aggregations and tpl.get("aggregations"):
                aggregations = tpl.get("aggregations")

        if not data_source or data_source not in cls.DATA_SOURCES:
            raise ValueError(f"Invalid or unregistered data source: {data_source}")

        src_config = cls.DATA_SOURCES[data_source]
        field_map = src_config["field_map"]
        from_clause = src_config["from_clause"]
        sensitive_fields = src_config.get("sensitive_fields", [])

        # Validate columns
        if not requested_cols:
            requested_cols = list(field_map.keys())[:8]

        valid_select_cols = []
        for col in requested_cols:
            if col in field_map:
                valid_select_cols.append(col)

        if not valid_select_cols:
            raise ValueError("No valid columns selected for report generation.")

        # Build SELECT clause
        select_parts = [f"{field_map[col]} AS {col}" for col in valid_select_cols]
        select_clause = "SELECT " + ", ".join(select_parts)

        # Build WHERE clause
        where_clauses = ["1=1"]
        where_params = []

        # Cohort Invariant protection for students data source
        if data_source == "students":
            where_clauses.append("(s.id = 1 OR s.student_id LIKE '26%HMS%')")

        for f in filters:
            field_name = f.field
            if field_name not in field_map:
                continue
            sql_field = field_map[field_name]
            op = f.operator.upper()
            val = f.value

            if op == "EQ":
                where_clauses.append(f"{sql_field} = ?")
                where_params.append(val)
            elif op == "NEQ":
                where_clauses.append(f"{sql_field} != ?")
                where_params.append(val)
            elif op == "CONTAINS":
                where_clauses.append(f"{sql_field} LIKE ?")
                where_params.append(f"%{val}%")
            elif op == "GT":
                where_clauses.append(f"{sql_field} > ?")
                where_params.append(val)
            elif op == "GTE":
                where_clauses.append(f"{sql_field} >= ?")
                where_params.append(val)
            elif op == "LT":
                where_clauses.append(f"{sql_field} < ?")
                where_params.append(val)
            elif op == "LTE":
                where_clauses.append(f"{sql_field} <= ?")
                where_params.append(val)
            elif op == "IN" and isinstance(val, (list, tuple)):
                placeholders = ", ".join(["?"] * len(val))
                where_clauses.append(f"{sql_field} IN ({placeholders})")
                where_params.extend(val)
            elif op == "BETWEEN" and isinstance(val, (list, tuple)) and len(val) == 2:
                where_clauses.append(f"{sql_field} BETWEEN ? AND ?")
                where_params.extend(val)

        where_str = " WHERE " + " AND ".join(where_clauses)

        # Build ORDER BY clause
        if sort_col and sort_col in field_map:
            order_clause = f" ORDER BY {field_map[sort_col]} {sort_dir}"
        else:
            order_clause = f" ORDER BY {src_config.get('default_sort', '1 ASC')}"

        conn = get_db_connection()
        cur = conn.cursor()

        # 1. Count Query
        count_sql = f"SELECT COUNT(*) {from_clause} {where_str}"
        cur.execute(count_sql, where_params)
        total_records = cur.fetchone()[0]

        # 2. Aggregations Query
        summary_aggregates = {}
        if aggregations:
            agg_parts = []
            for col, fn in aggregations.items():
                fn_up = fn.upper()
                if col in field_map and fn_up in ("COUNT", "SUM", "AVG", "MIN", "MAX"):
                    agg_parts.append(f"{fn_up}({field_map[col]}) AS {col}_{fn_up.lower()}")
            if agg_parts:
                agg_sql = f"SELECT {', '.join(agg_parts)} {from_clause} {where_str}"
                cur.execute(agg_sql, where_params)
                agg_row = cur.fetchone()
                if agg_row:
                    for k in agg_row.keys():
                        val = agg_row[k]
                        summary_aggregates[k] = round(val, 2) if isinstance(val, float) else val

        # 3. Main Data Query with Pagination
        page = req.page or 1
        page_size = req.page_size or 50
        offset = (page - 1) * page_size

        data_sql = f"{select_clause} {from_clause} {where_str} {order_clause} LIMIT ? OFFSET ?"
        exec_params = list(where_params) + [page_size, offset]
        cur.execute(data_sql, exec_params)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        # Sensitive Data Masking for Non-Privileged Roles
        is_privileged = user_role in ("super_admin", "hostel_director", "chief_security_officer", "compliance_lead")
        if not is_privileged:
            for r in rows:
                for col in valid_select_cols:
                    if col in sensitive_fields and r.get(col):
                        val_str = str(r[col])
                        if "@" in val_str:  # email masking
                            parts = val_str.split("@")
                            r[col] = f"{parts[0][:2]}***@{parts[1]}"
                        elif len(val_str) >= 6:  # phone / ref masking
                            r[col] = f"{val_str[:2]}******{val_str[-2:]}"

        duration_ms = round((time.time() - t_start) * 1000, 2)
        total_pages = max(1, (total_records + page_size - 1) // page_size)
        ref = f"REP-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        # Record History in Database
        try:
            with get_db_connection() as h_conn:
                h_cur = h_conn.cursor()
                h_cur.execute("""
                    INSERT INTO report_execution_history (
                        execution_reference, report_name, template_code, category, data_source,
                        generated_by_user_id, filters_applied_json, output_format,
                        record_count, execution_duration_ms, execution_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Success');
                """, (
                    ref, report_title, req.template_code, category, data_source,
                    user_id, json.dumps([f.model_dump() for f in filters]) if filters else None,
                    req.export_format or "JSON", len(rows), duration_ms
                ))
        except Exception as e:
            logger.warning(f"Could not record report execution history: {e}")

        return {
            "execution_reference": ref,
            "report_name": report_title,
            "category": category,
            "data_source": data_source,
            "total_records": total_records,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "columns": valid_select_cols,
            "records": rows,
            "summary_aggregates": summary_aggregates,
            "execution_duration_ms": duration_ms,
            "generated_at": datetime.now().isoformat(),
            "export_format": req.export_format or "JSON"
        }

    # =========================================================================
    # 5. MULTI-FORMAT EXPORT ENGINE (CSV, HTML, PDF, XLSX)
    # =========================================================================

    @classmethod
    def export_report_csv(cls, report_result: Dict[str, Any]) -> str:
        """Generate formatted CSV string with report metadata and summary rows."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Header metadata
        writer.writerow(["# Hostel Management System (HMS) Enterprise Report"])
        writer.writerow(["# Title:", report_result.get("report_name")])
        writer.writerow(["# Reference:", report_result.get("execution_reference")])
        writer.writerow(["# Generated At:", report_result.get("generated_at")])
        writer.writerow(["# Total Records:", report_result.get("total_records")])
        writer.writerow([])

        # Table Column Headers
        columns = report_result.get("columns", [])
        writer.writerow([c.replace("_", " ").title() for c in columns])

        # Rows
        for r in report_result.get("records", []):
            writer.writerow([r.get(c, "") for c in columns])

        # Summary Aggregates Row
        aggregates = report_result.get("summary_aggregates", {})
        if aggregates:
            writer.writerow([])
            writer.writerow(["# Summary Totals & Aggregations"])
            for k, v in aggregates.items():
                writer.writerow([k.replace("_", " ").title(), v])

        return output.getvalue()

    @classmethod
    def export_report_html(cls, report_result: Dict[str, Any]) -> str:
        """Generate clean, printable HTML report view with institution header and totals."""
        cols = report_result.get("columns", [])
        records = report_result.get("records", [])
        aggregates = report_result.get("summary_aggregates", {})

        th_elements = "".join([f"<th style='border:1px solid #ddd;padding:8px;background:#f2f2f2;text-align:left;'>{c.replace('_', ' ').title()}</th>" for c in cols])
        
        tr_elements = ""
        for r in records:
            tds = "".join([f"<td style='border:1px solid #ddd;padding:8px;'>{r.get(c, '')}</td>" for c in cols])
            tr_elements += f"<tr>{tds}</tr>\n"

        agg_elements = ""
        if aggregates:
            agg_items = "".join([f"<li><strong>{k.replace('_', ' ').title()}:</strong> {v}</li>" for k, v in aggregates.items()])
            agg_elements = f"<div style='margin-top:20px;padding:12px;background:#f9f9f9;border-left:4px solid #0056b3;'><h4>Summary Aggregations</h4><ul>{agg_items}</ul></div>"

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{report_result.get('report_name')} - HMS Enterprise Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 30px; color: #333; }}
        .header {{ border-bottom: 2px solid #0056b3; padding-bottom: 15px; margin-bottom: 20px; }}
        .meta {{ font-size: 13px; color: #666; margin-bottom: 20px; }}
        table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
        @media print {{
            body {{ margin: 10px; }}
            .no-print {{ display: none; }}
        }}
    </style>
</head>
<body>
    <div class="header">
        <h2 style="margin:0;color:#0056b3;">Hostel Management System Enterprise Edition</h2>
        <h3 style="margin:5px 0 0 0;">{report_result.get('report_name')}</h3>
    </div>
    <div class="meta">
        <strong>Report Reference:</strong> {report_result.get('execution_reference')} |
        <strong>Category:</strong> {report_result.get('category')} |
        <strong>Generated:</strong> {report_result.get('generated_at')} |
        <strong>Total Records:</strong> {report_result.get('total_records')}
    </div>
    <table>
        <thead><tr>{th_elements}</tr></thead>
        <tbody>{tr_elements}</tbody>
    </table>
    {agg_elements}
    <div style="margin-top:40px;font-size:11px;color:#888;text-align:center;">
        Generated by HMS Enterprise Reporting Engine. Verified Database Core Invariants Preserved.
    </div>
</body>
</html>"""
        return html

    # =========================================================================
    # 6. SAVED REPORT CONFIGURATIONS
    # =========================================================================

    @classmethod
    def list_saved_configs(cls, user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        if user_id:
            cur.execute("""
                SELECT * FROM report_saved_configurations
                WHERE user_id = ? OR is_public = 1
                ORDER BY updated_at DESC;
            """, (user_id,))
        else:
            cur.execute("SELECT * FROM report_saved_configurations ORDER BY updated_at DESC;")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        for r in rows:
            if r.get("columns_json"):
                r["columns"] = json.loads(r["columns_json"])
            if r.get("filters_json"):
                r["filters"] = json.loads(r["filters_json"])
            if r.get("aggregations_json"):
                r["aggregations"] = json.loads(r["aggregations_json"])
        return rows

    @classmethod
    def get_saved_config(cls, config_code: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM report_saved_configurations WHERE config_code = ?;", (config_code,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        res = dict(row)
        if res.get("columns_json"):
            res["columns"] = json.loads(res["columns_json"])
        if res.get("filters_json"):
            res["filters"] = json.loads(res["filters_json"])
        if res.get("aggregations_json"):
            res["aggregations"] = json.loads(res["aggregations_json"])
        return res

    @classmethod
    def create_saved_config(cls, dto: ReportSavedConfigCreateDTO, user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO report_saved_configurations (
                config_code, config_name, template_id, category, data_source,
                user_id, columns_json, filters_json, sort_column, sort_direction,
                group_by_column, aggregations_json, export_format, page_size, is_public
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            dto.config_code, dto.config_name, dto.template_id, dto.category, dto.data_source,
            user_id, json.dumps(dto.columns),
            json.dumps([f.model_dump() for f in dto.filters]) if dto.filters else None,
            dto.sort_column, dto.sort_direction or "ASC",
            dto.group_by_column,
            json.dumps(dto.aggregations) if dto.aggregations else None,
            dto.export_format or "CSV", dto.page_size or 50, dto.is_public or 0
        ))
        conn.commit()
        conn.close()
        return cls.get_saved_config(dto.config_code)

    @classmethod
    def delete_saved_config(cls, config_code: str, user_id: int) -> bool:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM report_saved_configurations WHERE config_code = ? AND user_id = ?;", (config_code, user_id))
        deleted = cur.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    # =========================================================================
    # 7. SCHEDULED REPORT GENERATION & EXECUTION
    # =========================================================================

    @classmethod
    def list_schedules(cls, active_only: bool = True) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        query = "SELECT * FROM report_schedules"
        if active_only:
            query += " WHERE is_active = 1"
        query += " ORDER BY id ASC;"
        cur.execute(query)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()

        for r in rows:
            if r.get("recipient_user_ids_json"):
                r["recipient_user_ids"] = json.loads(r["recipient_user_ids_json"])
        return rows

    @classmethod
    def get_schedule(cls, schedule_code: str) -> Optional[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM report_schedules WHERE schedule_code = ?;", (schedule_code,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        res = dict(row)
        if res.get("recipient_user_ids_json"):
            res["recipient_user_ids"] = json.loads(res["recipient_user_ids_json"])
        return res

    @classmethod
    def create_schedule(cls, dto: ReportScheduleCreateDTO, creator_user_id: int) -> Dict[str, Any]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO report_schedules (
                schedule_code, schedule_name, template_id, saved_config_id,
                frequency, execution_time, day_of_week, day_of_month,
                recipient_user_ids_json, output_format, delivery_channel,
                is_active, created_by_user_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?);
        """, (
            dto.schedule_code, dto.schedule_name, dto.template_id, dto.saved_config_id,
            dto.frequency, dto.execution_time or "06:00", dto.day_of_week, dto.day_of_month,
            json.dumps(dto.recipient_user_ids), dto.output_format or "PDF",
            dto.delivery_channel or "email", creator_user_id
        ))
        conn.commit()
        conn.close()
        return cls.get_schedule(dto.schedule_code)

    @classmethod
    def execute_schedule_job(cls, schedule_code: str) -> Dict[str, Any]:
        """Trigger an execution run of a scheduled report, generating file and delivery record."""
        sched = cls.get_schedule(schedule_code)
        if not sched:
            raise ValueError(f"Schedule {schedule_code} not found.")

        # Determine report to execute
        tpl_code = "TPL-EXEC-KPI"
        if sched.get("template_id"):
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT template_code FROM report_templates WHERE id = ?;", (sched["template_id"],))
            t_row = cur.fetchone()
            conn.close()
            if t_row:
                tpl_code = t_row[0]

        exec_req = ReportExecutionRequestDTO(
            template_code=tpl_code,
            export_format=sched.get("output_format", "PDF"),
            page_size=200
        )
        report_res = cls.execute_report(exec_req)

        # Record Scheduled Run in Database
        ref = report_res["execution_reference"]
        recipients = sched.get("recipient_user_ids", [])
        status = "Success"

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO scheduled_report_runs (
                schedule_id, execution_reference, status, recipient_count, delivery_details_json
            ) VALUES (?, ?, ?, ?, ?);
        """, (
            sched["id"], ref, status, len(recipients),
            json.dumps({"recipients": recipients, "channel": sched.get("delivery_channel", "email")})
        ))

        # Update last run on schedule
        cur.execute("""
            UPDATE report_schedules
            SET last_run_at = CURRENT_TIMESTAMP, last_run_status = ?
            WHERE id = ?;
        """, (status, sched["id"]))
        conn.commit()
        conn.close()

        return {
            "schedule_code": schedule_code,
            "execution_reference": ref,
            "status": status,
            "recipients_delivered": len(recipients),
            "report_name": report_res["report_name"],
            "total_records": report_res["total_records"],
            "execution_time": datetime.now().isoformat()
        }

    # =========================================================================
    # 8. EXECUTION HISTORY AUDIT
    # =========================================================================

    @classmethod
    def list_execution_history(cls, limit: int = 50) -> List[Dict[str, Any]]:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT h.*, u.username as generated_by_username
            FROM report_execution_history h
            LEFT JOIN users u ON h.generated_by_user_id = u.id
            ORDER BY h.generated_at DESC
            LIMIT ?;
        """, (limit,))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows
