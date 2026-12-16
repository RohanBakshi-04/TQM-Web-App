"""Master Data Management & Institutional Configuration Business Logic Service.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Defect Relational Architecture & Standardized Configuration
"""

import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status
from backend.app.models.master_data_dto import (
    AcademicYearCreate,
    AcademicYearUpdate,
    AcademicSemesterCreate,
    AcademicProgrammeCreate,
    DesignationCreate,
    ServiceCatalogCreate,
)
from backend.app.utils.logger import logger


class MasterDataService:
    """Centralized Enterprise Master Data Management & Institutional Governance Service."""

    @staticmethod
    def get_mdm_overview(conn: sqlite3.Connection) -> Dict[str, Any]:
        """Aggregate high-level master data metrics across all 15 operational domains."""
        cur = conn.cursor()

        # 1. Institution
        inst = cur.execute("SELECT id, name, code, legal_name, established_year, affiliation FROM institutions LIMIT 1;").fetchone()
        inst_dict = dict(inst) if inst else {"id": 1, "name": "Apex University System", "code": "APEX-UNIV"}

        # 2. Hierarchy Counts
        campuses_cnt = cur.execute("SELECT COUNT(*) FROM campuses;").fetchone()[0]
        hostels_cnt = cur.execute("SELECT COUNT(*) FROM hostels;").fetchone()[0]
        buildings_cnt = cur.execute("SELECT COUNT(*) FROM buildings;").fetchone()[0]
        floors_cnt = cur.execute("SELECT COUNT(*) FROM floors;").fetchone()[0]
        rooms_cnt = cur.execute("SELECT COUNT(*) FROM rooms;").fetchone()[0]
        beds_cnt = cur.execute("SELECT COUNT(*) FROM beds;").fetchone()[0]

        # 3. Organizational & Academic Counts
        depts_cnt = cur.execute("SELECT COUNT(*) FROM departments;").fetchone()[0]
        ay_cnt = cur.execute("SELECT COUNT(*) FROM academic_years;").fetchone()[0]
        prog_cnt = cur.execute("SELECT COUNT(*) FROM academic_programmes;").fetchone()[0]
        desig_cnt = cur.execute("SELECT COUNT(*) FROM designations;").fetchone()[0]
        srv_cnt = cur.execute("SELECT COUNT(*) FROM service_catalog;").fetchone()[0]
        vendors_cnt = cur.execute("SELECT COUNT(*) FROM suppliers;").fetchone()[0]

        # 4. Current Academic Year & Semester
        cur_ay = cur.execute("SELECT year_code, name FROM academic_years WHERE is_current = 1 LIMIT 1;").fetchone()
        cur_sem = cur.execute("SELECT semester_code, name FROM academic_semesters WHERE is_current = 1 LIMIT 1;").fetchone()

        return {
            "institution": inst_dict,
            "campuses_count": campuses_cnt,
            "hostels_count": hostels_cnt,
            "buildings_count": buildings_cnt,
            "floors_count": floors_cnt,
            "rooms_count": rooms_cnt,
            "beds_count": beds_cnt,
            "departments_count": depts_cnt,
            "academic_years_count": ay_cnt,
            "programmes_count": prog_cnt,
            "designations_count": desig_cnt,
            "services_count": srv_cnt,
            "vendors_count": vendors_cnt,
            "active_academic_year": cur_ay["year_code"] if cur_ay else "2026-27",
            "active_semester": cur_sem["name"] if cur_sem else "Autumn 2026 (Odd Semester)",
        }

    @staticmethod
    def get_institutional_hierarchy(conn: sqlite3.Connection) -> Dict[str, Any]:
        """Return the authoritative 6-tier institutional hierarchy tree."""
        cur = conn.cursor()

        inst = cur.execute("SELECT id, name, code FROM institutions LIMIT 1;").fetchone()
        if not inst:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution master record not found.")

        hierarchy = {
            "id": inst["id"],
            "type": "Institution",
            "name": inst["name"],
            "code": inst["code"],
            "campuses": []
        }

        campuses = cur.execute("SELECT id, name, code, city FROM campuses ORDER BY id;").fetchall()
        for c in campuses:
            c_node = {
                "id": c["id"],
                "type": "Campus",
                "name": c["name"],
                "code": c["code"],
                "city": c["city"],
                "hostels": []
            }
            hostels = cur.execute("SELECT id, name, code, hostel_type FROM hostels WHERE campus_id = ? ORDER BY id;", (c["id"],)).fetchall()
            for h in hostels:
                h_node = {
                    "id": h["id"],
                    "type": "Hostel",
                    "name": h["name"],
                    "code": h["code"],
                    "hostel_type": h["hostel_type"],
                    "buildings": []
                }
                buildings = cur.execute("SELECT id, name, code, total_floors FROM buildings WHERE hostel_id = ? ORDER BY id;", (h["id"],)).fetchall()
                for b in buildings:
                    b_node = {
                        "id": b["id"],
                        "type": "Building",
                        "name": b["name"],
                        "code": b["code"],
                        "total_floors": b["total_floors"],
                        "floors_count": cur.execute("SELECT COUNT(*) FROM floors WHERE building_id = ?;", (b["id"],)).fetchone()[0],
                        "rooms_count": cur.execute("""
                            SELECT COUNT(r.id) FROM rooms r
                            JOIN floors f ON r.floor_id = f.id
                            WHERE f.building_id = ?;
                        """, (b["id"],)).fetchone()[0]
                    }
                    h_node["buildings"].append(b_node)
                c_node["hostels"].append(h_node)
            hierarchy["campuses"].append(c_node)

        return hierarchy

    # =============================================================
    # Academic Master Methods
    # =============================================================

    @staticmethod
    def list_academic_years(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
        cur = conn.cursor()
        rows = cur.execute("SELECT * FROM academic_years ORDER BY start_date DESC;").fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_academic_year(conn: sqlite3.Connection, data: AcademicYearCreate, user_id: Optional[int] = None) -> Dict[str, Any]:
        cur = conn.cursor()

        # Check duplicate
        dup = cur.execute("SELECT id FROM academic_years WHERE UPPER(year_code) = UPPER(?);", (data.year_code.strip(),)).fetchone()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Academic year code '{data.year_code}' already exists.")

        if data.is_current == 1:
            cur.execute("UPDATE academic_years SET is_current = 0;")

        cur.execute("""
            INSERT INTO academic_years (year_code, name, start_date, end_date, is_current, status)
            VALUES (?, ?, ?, ?, ?, ?);
        """, (data.year_code.strip(), data.name.strip(), data.start_date, data.end_date, data.is_current, data.status))

        new_id = cur.lastrowid

        # Log change
        cur.execute("""
            INSERT INTO master_data_change_logs (entity_type, entity_id, action, new_values_json, changed_by_user_id)
            VALUES ('Academic_Year', ?, 'CREATE', ?, ?);
        """, (new_id, json.dumps(data.dict()), user_id))

        conn.commit()
        return dict(cur.execute("SELECT * FROM academic_years WHERE id = ?;", (new_id,)).fetchone())

    @staticmethod
    def activate_academic_year(conn: sqlite3.Connection, year_id: int, user_id: Optional[int] = None) -> Dict[str, Any]:
        cur = conn.cursor()
        ay = cur.execute("SELECT * FROM academic_years WHERE id = ?;", (year_id,)).fetchone()
        if not ay:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Academic year ID {year_id} not found.")

        cur.execute("UPDATE academic_years SET is_current = 0;")
        cur.execute("UPDATE academic_years SET is_current = 1, status = 'Active', updated_at = CURRENT_TIMESTAMP WHERE id = ?;", (year_id,))

        cur.execute("""
            INSERT INTO master_data_change_logs (entity_type, entity_id, action, new_values_json, changed_by_user_id, change_reason)
            VALUES ('Academic_Year', ?, 'ACTIVATE', ?, ?, 'Activated as current institutional academic year');
        """, (year_id, json.dumps({"is_current": 1, "status": "Active"}), user_id))

        conn.commit()
        return dict(cur.execute("SELECT * FROM academic_years WHERE id = ?;", (year_id,)).fetchone())

    @staticmethod
    def list_semesters(conn: sqlite3.Connection, academic_year_id: Optional[int] = None) -> List[Dict[str, Any]]:
        cur = conn.cursor()
        if academic_year_id:
            rows = cur.execute("""
                SELECT s.*, ay.year_code as academic_year_code 
                FROM academic_semesters s
                JOIN academic_years ay ON s.academic_year_id = ay.id
                WHERE s.academic_year_id = ?
                ORDER BY s.semester_number ASC;
            """, (academic_year_id,)).fetchall()
        else:
            rows = cur.execute("""
                SELECT s.*, ay.year_code as academic_year_code 
                FROM academic_semesters s
                JOIN academic_years ay ON s.academic_year_id = ay.id
                ORDER BY s.academic_year_id DESC, s.semester_number ASC;
            """, ()).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_semester(conn: sqlite3.Connection, data: AcademicSemesterCreate, user_id: Optional[int] = None) -> Dict[str, Any]:
        cur = conn.cursor()

        # Verify academic year
        ay = cur.execute("SELECT id FROM academic_years WHERE id = ?;", (data.academic_year_id,)).fetchone()
        if not ay:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Academic year ID {data.academic_year_id} not found.")

        # Check duplicate code
        dup = cur.execute("SELECT id FROM academic_semesters WHERE UPPER(semester_code) = UPPER(?);", (data.semester_code.strip(),)).fetchone()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Semester code '{data.semester_code}' already exists.")

        if data.is_current == 1:
            cur.execute("UPDATE academic_semesters SET is_current = 0 WHERE academic_year_id = ?;", (data.academic_year_id,))

        cur.execute("""
            INSERT INTO academic_semesters (academic_year_id, semester_code, name, semester_number, term_type, start_date, end_date, is_current, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (data.academic_year_id, data.semester_code.strip(), data.name.strip(), data.semester_number, data.term_type, data.start_date, data.end_date, data.is_current, data.status))

        new_id = cur.lastrowid
        conn.commit()
        return dict(cur.execute("SELECT * FROM academic_semesters WHERE id = ?;", (new_id,)).fetchone())

    # =============================================================
    # Programmes & Designations Methods
    # =============================================================

    @staticmethod
    def list_programmes(conn: sqlite3.Connection, department_id: Optional[int] = None) -> List[Dict[str, Any]]:
        cur = conn.cursor()
        if department_id:
            rows = cur.execute("""
                SELECT p.*, d.name as department_name 
                FROM academic_programmes p
                JOIN departments d ON p.department_id = d.id
                WHERE p.department_id = ?
                ORDER BY p.name ASC;
            """, (department_id,)).fetchall()
        else:
            rows = cur.execute("""
                SELECT p.*, d.name as department_name 
                FROM academic_programmes p
                JOIN departments d ON p.department_id = d.id
                ORDER BY p.name ASC;
            """, ()).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_programme(conn: sqlite3.Connection, data: AcademicProgrammeCreate, user_id: Optional[int] = None) -> Dict[str, Any]:
        cur = conn.cursor()
        dup = cur.execute("SELECT id FROM academic_programmes WHERE UPPER(code) = UPPER(?);", (data.code.strip(),)).fetchone()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Programme code '{data.code}' already exists.")

        cur.execute("""
            INSERT INTO academic_programmes (code, name, department_id, degree_level, duration_years, total_semesters, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (data.code.strip(), data.name.strip(), data.department_id, data.degree_level, data.duration_years, data.total_semesters, data.is_active))
        new_id = cur.lastrowid
        conn.commit()
        return dict(cur.execute("SELECT * FROM academic_programmes WHERE id = ?;", (new_id,)).fetchone())

    @staticmethod
    def list_designations(conn: sqlite3.Connection, department_id: Optional[int] = None, category: Optional[str] = None) -> List[Dict[str, Any]]:
        cur = conn.cursor()
        query = """
            SELECT des.*, d.name as department_name
            FROM designations des
            JOIN departments d ON des.department_id = d.id
            WHERE 1=1
        """
        params = []
        if department_id:
            query += " AND des.department_id = ?"
            params.append(department_id)
        if category:
            query += " AND des.category = ?"
            params.append(category)

        query += " ORDER BY des.hierarchy_level ASC, des.name ASC;"
        rows = cur.execute(query, tuple(params)).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_designation(conn: sqlite3.Connection, data: DesignationCreate, user_id: Optional[int] = None) -> Dict[str, Any]:
        cur = conn.cursor()
        dup = cur.execute("SELECT id FROM designations WHERE UPPER(code) = UPPER(?);", (data.code.strip(),)).fetchone()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Designation code '{data.code}' already exists.")

        cur.execute("""
            INSERT INTO designations (code, name, department_id, category, hierarchy_level, responsibility_summary, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?);
        """, (data.code.strip(), data.name.strip(), data.department_id, data.category, data.hierarchy_level, data.responsibility_summary, data.is_active))
        new_id = cur.lastrowid
        conn.commit()
        return dict(cur.execute("SELECT * FROM designations WHERE id = ?;", (new_id,)).fetchone())

    # =============================================================
    # Service Catalog & Central Config Methods
    # =============================================================

    @staticmethod
    def list_services(conn: sqlite3.Connection, category: Optional[str] = None) -> List[Dict[str, Any]]:
        cur = conn.cursor()
        if category:
            rows = cur.execute("""
                SELECT s.*, d.name as department_name 
                FROM service_catalog s
                JOIN departments d ON s.department_id = d.id
                WHERE s.category = ?
                ORDER BY s.name ASC;
            """, (category,)).fetchall()
        else:
            rows = cur.execute("""
                SELECT s.*, d.name as department_name 
                FROM service_catalog s
                JOIN departments d ON s.department_id = d.id
                ORDER BY s.category ASC, s.name ASC;
            """, ()).fetchall()
        return [dict(r) for r in rows]

    @staticmethod
    def create_service(conn: sqlite3.Connection, data: ServiceCatalogCreate, user_id: Optional[int] = None) -> Dict[str, Any]:
        cur = conn.cursor()
        dup = cur.execute("SELECT id FROM service_catalog WHERE UPPER(service_code) = UPPER(?);", (data.service_code.strip(),)).fetchone()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Service code '{data.service_code}' already exists.")

        cur.execute("""
            INSERT INTO service_catalog (service_code, name, category, department_id, standard_sla_hours, unit_rate_paise, description, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
        """, (data.service_code.strip(), data.name.strip(), data.category, data.department_id, data.standard_sla_hours, data.unit_rate_paise, data.description, data.is_active))
        new_id = cur.lastrowid
        conn.commit()
        return dict(cur.execute("SELECT * FROM service_catalog WHERE id = ?;", (new_id,)).fetchone())

    @staticmethod
    def get_central_config(conn: sqlite3.Connection) -> Dict[str, Any]:
        """Retrieve all non-secret system and institutional settings grouped by category."""
        cur = conn.cursor()
        rows = cur.execute("SELECT setting_key, setting_value, category, description FROM system_settings ORDER BY category, setting_key;").fetchall()
        
        configs: Dict[str, Any] = {}
        for r in rows:
            cat = r["category"] or "General"
            if cat not in configs:
                configs[cat] = {}
            configs[cat][r["setting_key"]] = {
                "value": r["setting_value"],
                "description": r["description"]
            }
        return configs

    # =============================================================
    # Duplicate Detection & Universal Search Methods
    # =============================================================

    @staticmethod
    def check_duplicate(conn: sqlite3.Connection, entity_type: str, code: Optional[str] = None, name: Optional[str] = None, exclude_id: Optional[int] = None) -> Dict[str, Any]:
        """Perform automated duplicate checking for codes or names across any master entity."""
        cur = conn.cursor()
        matches = []

        table_map = {
            "Institution": ("institutions", "code", "name"),
            "Campus": ("campuses", "code", "name"),
            "Hostel": ("hostels", "code", "name"),
            "Department": ("departments", "code", "name"),
            "Academic_Year": ("academic_years", "year_code", "name"),
            "Programme": ("academic_programmes", "code", "name"),
            "Designation": ("designations", "code", "name"),
            "Service": ("service_catalog", "service_code", "name"),
            "Vendor": ("suppliers", "id", "name"),
            "Student": ("students", "student_id", "email"),
            "Room": ("rooms", "room_number", "id")
        }

        if entity_type not in table_map:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported entity type '{entity_type}' for duplicate checking.")

        tbl, code_col, name_col = table_map[entity_type]

        if code:
            q = f"SELECT id, {code_col} as code, {name_col} as name FROM {tbl} WHERE UPPER(TRIM({code_col})) = UPPER(TRIM(?))"
            params = [code]
            if exclude_id:
                q += " AND id != ?"
                params.append(exclude_id)
            for r in cur.execute(q, tuple(params)).fetchall():
                matches.append(dict(r))

        if name and not matches:
            q = f"SELECT id, {code_col} as code, {name_col} as name FROM {tbl} WHERE UPPER(TRIM({name_col})) = UPPER(TRIM(?))"
            params = [name]
            if exclude_id:
                q += " AND id != ?"
                params.append(exclude_id)
            for r in cur.execute(q, tuple(params)).fetchall():
                matches.append(dict(r))

        is_dup = len(matches) > 0
        msg = f"Duplicate record detected for {entity_type} with given code/name." if is_dup else f"No duplicate detected. {entity_type} identifier is unique."

        return {
            "entity_type": entity_type,
            "is_duplicate": is_dup,
            "matching_records": matches,
            "message": msg
        }

    @staticmethod
    def search_master_data(conn: sqlite3.Connection, query: str) -> Dict[str, Any]:
        """Cross-cutting master data search across campuses, hostels, departments, programmes, and services."""
        cur = conn.cursor()
        q = f"%{query.strip()}%"
        results = []

        # Campuses
        for r in cur.execute("SELECT id, name, code, 'Campus' as entity_type FROM campuses WHERE name LIKE ? OR code LIKE ? LIMIT 5;", (q, q)).fetchall():
            results.append(dict(r))

        # Hostels
        for r in cur.execute("SELECT id, name, code, 'Hostel' as entity_type FROM hostels WHERE name LIKE ? OR code LIKE ? LIMIT 5;", (q, q)).fetchall():
            results.append(dict(r))

        # Departments
        for r in cur.execute("SELECT id, name, code, 'Department' as entity_type FROM departments WHERE name LIKE ? OR code LIKE ? LIMIT 5;", (q, q)).fetchall():
            results.append(dict(r))

        # Academic Programmes
        for r in cur.execute("SELECT id, name, code, 'Programme' as entity_type FROM academic_programmes WHERE name LIKE ? OR code LIKE ? LIMIT 5;", (q, q)).fetchall():
            results.append(dict(r))

        # Services
        for r in cur.execute("SELECT id, name, service_code as code, 'Service' as entity_type FROM service_catalog WHERE name LIKE ? OR service_code LIKE ? LIMIT 5;", (q, q)).fetchall():
            results.append(dict(r))

        return {
            "query": query,
            "total_results": len(results),
            "results": results
        }
