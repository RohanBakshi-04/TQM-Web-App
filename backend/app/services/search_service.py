"""Q05 Fast Search Service with B-Tree and SQLite FTS5 Acceleration.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.25 — Global Search, Advanced Filtering & Discovery Engine (Phase 40)
Quality Goal: Q05 - Reduce Response Time (<10ms SLA)
"""

import re
import sqlite3
import time
import json
from typing import Any, Dict, List, Optional
from fastapi import HTTPException, status

from backend.app.models.search_dto import (
    SearchResponse,
    SearchResultItem,
    SearchSuggestionItem,
    SearchSuggestionResponse,
    SavedSearchCreateDTO,
    SavedSearchResponseDTO,
    SearchFilterPresetCreateDTO,
    SearchFilterPresetResponseDTO,
    SearchableEntityDTO,
    AdvancedSearchRequestDTO,
    SearchAnalyticsDashboardDTO
)
from backend.app.utils.logger import logger

_FTS5_INITIALIZED = False


class SearchService:
    """Unified, sub-10ms server-side search engine with multi-domain indexing."""

    @staticmethod
    def ensure_fts5_schema(conn: sqlite3.Connection) -> None:
        """Create and ensure the unified FTS5 full-text index table exists."""
        global _FTS5_INITIALIZED
        if _FTS5_INITIALIZED:
            return
        if getattr(conn, "_fts5_verified", False):
            _FTS5_INITIALIZED = True
            return
        cursor = conn.cursor()
        tbl = cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='search_index_fts'").fetchone()
        if tbl:
            _FTS5_INITIALIZED = True
            try:
                conn._fts5_verified = True
            except AttributeError:
                pass
            return
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS search_index_fts USING fts5(
                entity_type UNINDEXED,
                entity_id UNINDEXED,
                title,
                subtitle,
                content,
                tags,
                hostel_id UNINDEXED,
                tokenize = 'porter unicode61'
            );
        """)
        conn.commit()
        _FTS5_INITIALIZED = True
        try:
            conn._fts5_verified = True
        except AttributeError:
            pass

    @staticmethod
    def rebuild_fts5_index(conn: sqlite3.Connection) -> int:
        """Synchronize FTS5 virtual catalog with active relational records across all 36+ modules."""
        cursor = conn.cursor()
        SearchService.ensure_fts5_schema(conn)

        cursor.execute("DELETE FROM search_index_fts;")
        count = 0

        # 1. Students
        students = cursor.execute("""
            SELECT id, student_id, first_name, last_name, email, phone, branch, academic_year, status
            FROM students;
        """).fetchall()
        for s in students:
            title = f"{s['first_name']} {s['last_name']}"
            subtitle = f"Enrollment: {s['student_id']} • {s['branch']} ({s['academic_year']})"
            content = f"{s['first_name']} {s['last_name']} {s['student_id']} {s['email']} {s['phone']} {s['branch']} {s['academic_year']}"
            tags = f"student {s['branch']} {s['status']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('students', ?, ?, ?, ?, ?, NULL);
            """, (s["id"], title, subtitle, content, tags))
            count += 1

        # 2. Hostels
        hostels = cursor.execute("""
            SELECT id, name, code, hostel_type, address, contact_phone, contact_email, is_active
            FROM hostels;
        """).fetchall()
        for h in hostels:
            title = f"{h['name']} ({h['code']})"
            subtitle = f"Type: {h['hostel_type']} • {h['address']}"
            content = f"{h['name']} {h['code']} {h['hostel_type']} {h['address']} {h['contact_phone']} {h['contact_email']}"
            tags = f"hostel {h['hostel_type']} {'active' if h['is_active'] else 'inactive'}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('hostels', ?, ?, ?, ?, ?, ?);
            """, (h["id"], title, subtitle, content, tags, h["id"]))
            count += 1

        # 3. Rooms & Beds
        rooms = cursor.execute("""
            SELECT r.id AS room_id, r.room_number, r.room_type, r.capacity, r.status AS room_status,
                   f.floor_name, b.name AS building_name, h.id AS hostel_id, h.name AS hostel_name, h.code AS hostel_code
            FROM rooms r
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings b ON f.building_id = b.id
            JOIN hostels h ON b.hostel_id = h.id;
        """).fetchall()
        for r in rooms:
            title = f"Room {r['room_number']} ({r['room_type']})"
            subtitle = f"{r['hostel_name']} • {r['building_name']} ({r['floor_name']})"
            content = f"Room {r['room_number']} {r['room_type']} {r['hostel_name']} {r['hostel_code']} {r['building_name']} {r['room_status']}"
            tags = f"room {r['room_type']} {r['room_status']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('rooms', ?, ?, ?, ?, ?, ?);
            """, (r["room_id"], title, subtitle, content, tags, r["hostel_id"]))
            count += 1

        # 4. Room Allocations
        allocs = cursor.execute("""
            SELECT ra.id AS alloc_id, ra.allocation_status, ra.start_date, ra.fee_status,
                   s.student_id AS student_enrollment, s.first_name || ' ' || s.last_name AS student_name,
                   bd.bed_number, r.room_number, h.id AS hostel_id, h.name AS hostel_name
            FROM room_allocations ra
            JOIN students s ON ra.student_id = s.id
            JOIN beds bd ON ra.bed_id = bd.id
            JOIN rooms r ON ra.room_id = r.id
            JOIN floors f ON r.floor_id = f.id
            JOIN buildings b ON f.building_id = b.id
            JOIN hostels h ON b.hostel_id = h.id;
        """).fetchall()
        for a in allocs:
            title = f"Allocation #{a['alloc_id']:04d}: {a['student_name']}"
            subtitle = f"{a['hostel_name']} • Rm {a['room_number']} (Bed {a['bed_number']})"
            content = f"Allocation {a['alloc_id']} {a['student_name']} {a['student_enrollment']} Bed {a['bed_number']} Room {a['room_number']} {a['hostel_name']} {a['allocation_status']}"
            tags = f"allocation {a['allocation_status']} {a['fee_status']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('allocations', ?, ?, ?, ?, ?, ?);
            """, (a["alloc_id"], title, subtitle, content, tags, a["hostel_id"]))
            count += 1

        # 5. Complaints
        complaints = cursor.execute("""
            SELECT c.id, c.complaint_id, c.title, c.description, c.category, c.status, c.severity,
                   s.first_name || ' ' || s.last_name AS student_name, r.room_number
            FROM complaints c
            JOIN students s ON c.student_id = s.id
            JOIN rooms r ON c.room_id = r.id;
        """).fetchall()
        for c in complaints:
            title = f"Complaint {c['complaint_id']}: {c['title']}"
            subtitle = f"Category: {c['category']} • Room {c['room_number']} • Status: {c['status']}"
            content = f"{c['complaint_id']} {c['title']} {c['description']} {c['category']} {c['student_name']} Room {c['room_number']} {c['status']} {c['severity']}"
            tags = f"complaint {c['category']} {c['status']} {c['severity']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('complaints', ?, ?, ?, ?, ?, NULL);
            """, (c["id"], title, subtitle, content, tags))
            count += 1

        # 6. Payments
        payments = cursor.execute("""
            SELECT p.id, p.payment_reference, p.amount, p.payment_method, p.status, p.payment_date,
                   s.first_name || ' ' || s.last_name AS student_name, s.student_id AS enrollment
            FROM payments p
            JOIN invoices inv ON p.invoice_id = inv.id
            JOIN students s ON inv.student_id = s.id;
        """).fetchall()
        for p in payments:
            title = f"Payment {p['payment_reference']}: ₹{p['amount']:.2f}"
            subtitle = f"Student: {p['student_name']} ({p['enrollment']}) • Date: {p['payment_date']}"
            content = f"{p['payment_reference']} {p['amount']} {p['student_name']} {p['enrollment']} {p['payment_method']} {p['status']}"
            tags = f"payment {p['status']} {p['payment_method']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('payments', ?, ?, ?, ?, ?, NULL);
            """, (p["id"], title, subtitle, content, tags))
            count += 1

        # 7. Tasks (Phase 38)
        tasks = cursor.execute("""
            SELECT id, task_number, title, description, status, priority, source_module, source_reference
            FROM task_records;
        """).fetchall()
        for t in tasks:
            title = f"{t['task_number']}: {t['title']}"
            subtitle = f"Status: {t['status']} • Priority: {t['priority']}"
            content = f"{t['task_number']} {t['title']} {t['description']} {t['status']} {t['priority']} {t['source_module']} {t['source_reference']}"
            tags = f"task {t['status']} {t['priority']} {t['source_module']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('tasks', ?, ?, ?, ?, ?, NULL);
            """, (t["id"], title, subtitle, content, tags))
            count += 1

        # 8. Security Incidents (Phase 34)
        incidents = cursor.execute("""
            SELECT id, incident_number, title, description, severity, status, specific_location, location_hostel_id
            FROM security_incidents;
        """).fetchall()
        for inc in incidents:
            loc = inc['specific_location'] or ''
            title = f"Incident {inc['incident_number']}: {inc['title']}"
            subtitle = f"Severity: {inc['severity']} • Location: {loc}"
            content = f"{inc['incident_number']} {inc['title']} {inc['description']} {inc['severity']} {inc['status']} {loc}"
            tags = f"incident {inc['severity']} {inc['status']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('incidents', ?, ?, ?, ?, ?, ?);
            """, (inc["id"], title, subtitle, content, tags, inc["location_hostel_id"]))
            count += 1

        # 9. Fixed Assets (Phase 20)
        assets = cursor.execute("""
            SELECT id, asset_tag, name, subcategory, floor, operational_status, hostel_id
            FROM fixed_assets;
        """).fetchall()
        for ast in assets:
            title = f"Asset {ast['asset_tag']}: {ast['name']}"
            subtitle = f"Subcategory: {ast['subcategory']} • Status: {ast['operational_status']}"
            content = f"{ast['asset_tag']} {ast['name']} {ast['subcategory']} {ast['operational_status']} floor {ast['floor']}"
            tags = f"asset {ast['subcategory']} {ast['operational_status']}"
            cursor.execute("""
                INSERT INTO search_index_fts (entity_type, entity_id, title, subtitle, content, tags, hostel_id)
                VALUES ('assets', ?, ?, ?, ?, ?, ?);
            """, (ast["id"], title, subtitle, content, tags, ast["hostel_id"]))
            count += 1

        conn.commit()
        logger.info(f"FTS5 Search Index successfully indexed {count} entities across modules.")
        return count

    @staticmethod
    def search(
        conn: sqlite3.Connection,
        q: str,
        category: Optional[str] = "all",
        user_roles: Optional[List[str]] = None,
        linked_hostel_id: Optional[int] = None,
        linked_student_id: Optional[int] = None,
        user_id: Optional[int] = None,
        limit: int = 20,
        offset: int = 0
    ) -> SearchResponse:
        """Execute high-speed parameterized search combining FTS5, ranking, and RBAC authorization."""
        t0 = time.perf_counter()

        cleaned_q = q.strip()
        if not cleaned_q:
            return SearchResponse(
                query="",
                category=category or "all",
                total_matches=0,
                execution_time_ms=round((time.perf_counter() - t0) * 1000, 3),
                results=[],
                page=1,
                limit=limit,
                total_pages=1
            )

        if len(cleaned_q) > 100:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Search query exceeds maximum limit of 100 characters.")

        cursor = conn.cursor()
        SearchService.ensure_fts5_schema(conn)

        roles = set(user_roles or [])
        is_student = "student" in roles and not roles.intersection({"super_admin", "hostel_admin", "warden", "assistant_warden", "accountant", "auditor"})

        # Sanitize query tokens for FTS5 prefix match
        clean_tokens = re.findall(r"[a-zA-Z0-9_-]+", cleaned_q)
        if clean_tokens:
            fts_query = " ".join([f"{tok}*" for tok in clean_tokens])
        else:
            fts_query = f'"{cleaned_q}"'

        results: List[SearchResultItem] = []

        try:
            # Base query
            sql = """
                SELECT entity_type, entity_id, title, subtitle, content, tags, hostel_id, rank
                FROM search_index_fts
                WHERE search_index_fts MATCH ?
            """
            params: List[Any] = [fts_query]

            if category and category != "all":
                sql += " AND entity_type = ?"
                params.append(category)

            # Security: Linked hostel isolation
            if linked_hostel_id and not roles.intersection({"super_admin", "auditor", "accountant"}):
                sql += " AND (hostel_id = ? OR hostel_id IS NULL)"
                params.append(linked_hostel_id)

            # Security: Student privacy isolation
            if is_student:
                sql += " AND entity_type NOT IN ('payments', 'incidents', 'medical')"

            # Count total matches
            count_sql = f"SELECT COUNT(*) FROM ({sql})"
            total_matches = cursor.execute(count_sql, params).fetchone()[0]

            sql += " ORDER BY rank LIMIT ? OFFSET ?;"
            params.extend([limit, offset])

            rows = cursor.execute(sql, params).fetchall()

            for r in rows:
                tag_list = [t for t in (r["tags"] or "").split() if t]
                results.append(SearchResultItem(
                    category=r["entity_type"],
                    entity_id=r["entity_id"],
                    title=r["title"],
                    subtitle=r["subtitle"],
                    details=r["content"][:160] + "..." if len(r["content"]) > 160 else r["content"],
                    tags=tag_list,
                    relevance_score=round(float(abs(r["rank"])), 2) if r["rank"] is not None else 1.0,
                    navigation_url=f"/#/{r['entity_type']}/{r['entity_id']}"
                ))

            exec_time = round((time.perf_counter() - t0) * 1000, 3)

            # Record in analytics and user history
            try:
                cursor.execute("""
                    INSERT INTO search_analytics_logs (user_id, query_text, search_category, results_count, execution_time_ms, is_zero_result)
                    VALUES (?, ?, ?, ?, ?, ?);
                """, (user_id, cleaned_q, category or "all", total_matches, exec_time, 1 if total_matches == 0 else 0))

                if user_id:
                    cursor.execute("""
                        INSERT INTO user_search_history (user_id, query_text, search_category, results_count, execution_time_ms)
                        VALUES (?, ?, ?, ?, ?);
                    """, (user_id, cleaned_q, category or "all", total_matches, exec_time))
                conn.commit()
            except Exception as e:
                logger.warning(f"Failed to record search analytics: {e}")

            page = (offset // limit) + 1 if limit > 0 else 1
            total_pages = max(1, (total_matches + limit - 1) // limit) if limit > 0 else 1

            return SearchResponse(
                query=cleaned_q,
                category=category or "all",
                total_matches=total_matches,
                execution_time_ms=exec_time,
                results=results,
                page=page,
                limit=limit,
                total_pages=total_pages
            )
        except Exception as e:
            logger.error(f"FTS5 Search query error: {e}")
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Search failed: {e}")

    @staticmethod
    def get_suggestions(
        conn: sqlite3.Connection,
        query: str,
        current_user: Dict[str, Any],
        limit: int = 5
    ) -> SearchSuggestionResponse:
        """Provide debounced autocomplete suggestions based on entity titles and query history."""
        t0 = time.perf_counter()
        q = query.strip()
        if not q or len(q) < 2:
            return SearchSuggestionResponse(query=q, suggestions=[], execution_time_ms=0.0)

        cursor = conn.cursor()
        SearchService.ensure_fts5_schema(conn)

        roles = set(current_user.get("roles", []))
        is_student = "student" in roles and not roles.intersection({"super_admin", "hostel_admin", "warden"})

        clean_toks = re.findall(r"[a-zA-Z0-9_-]+", q)
        fts_q = " ".join([f"{tok}*" for tok in clean_toks])

        sql = """
            SELECT entity_type, entity_id, title, subtitle
            FROM search_index_fts
            WHERE search_index_fts MATCH ?
        """
        params = [fts_q]
        if is_student:
            sql += " AND entity_type NOT IN ('payments', 'incidents', 'medical')"
        sql += " ORDER BY rank LIMIT ?;"
        params.append(limit)

        suggestions: List[SearchSuggestionItem] = []
        try:
            rows = cursor.execute(sql, params).fetchall()
            for r in rows:
                suggestions.append(SearchSuggestionItem(
                    title=r["title"],
                    category=r["entity_type"],
                    reference_id=str(r["entity_id"]),
                    suggestion_type="entity"
                ))
        except Exception as e:
            logger.warning(f"Suggestion query error: {e}")

        exec_time = round((time.perf_counter() - t0) * 1000, 3)
        return SearchSuggestionResponse(
            query=q,
            suggestions=suggestions,
            execution_time_ms=exec_time
        )

    # =========================================================================
    # SAVED SEARCHES & HISTORY
    # =========================================================================

    @staticmethod
    def save_user_search(conn: sqlite3.Connection, user_id: int, payload: SavedSearchCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO user_saved_searches (user_id, search_name, query_text, search_category, filters_json)
            VALUES (?, ?, ?, ?, ?);
        """, (user_id, payload.search_name, payload.query_text, payload.search_category, json.dumps(payload.filters_json or {})))
        s_id = cursor.lastrowid
        conn.commit()
        return {"id": s_id, "search_name": payload.search_name, "status": "Saved"}

    @staticmethod
    def list_saved_searches(conn: sqlite3.Connection, user_id: int) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, user_id, search_name, query_text, search_category, filters_json, last_executed_at, created_at
            FROM user_saved_searches
            WHERE user_id = ?
            ORDER BY id DESC;
        """, (user_id,))
        rows = cursor.fetchall()
        res = []
        for r in rows:
            item = dict(r)
            try:
                item["filters_json"] = json.loads(item["filters_json"])
            except Exception:
                pass
            res.append(item)
        return res

    @staticmethod
    def delete_saved_search(conn: sqlite3.Connection, user_id: int, search_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_saved_searches WHERE id = ? AND user_id = ?;", (search_id, user_id))
        conn.commit()
        return {"id": search_id, "status": "Deleted"}

    @staticmethod
    def get_user_search_history(conn: sqlite3.Connection, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, query_text, search_category, results_count, execution_time_ms, created_at
            FROM user_search_history
            WHERE user_id = ?
            ORDER BY id DESC LIMIT ?;
        """, (user_id, limit))
        return [dict(r) for r in cursor.fetchall()]

    @staticmethod
    def clear_user_search_history(conn: sqlite3.Connection, user_id: int) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_search_history WHERE user_id = ?;", (user_id,))
        conn.commit()
        return {"status": "History_Cleared"}

    # =========================================================================
    # FILTER PRESETS & ENTITY REGISTRY
    # =========================================================================

    @staticmethod
    def list_filter_presets(conn: sqlite3.Connection, user_role: str = "*") -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        if user_role in ("*", "super_admin", "admin"):
            cursor.execute("SELECT * FROM search_filter_presets WHERE is_active = 1;")
        else:
            cursor.execute("""
                SELECT * FROM search_filter_presets
                WHERE is_active = 1 AND (target_role = '*' OR target_role = ?);
            """, (user_role,))
        rows = cursor.fetchall()
        res = []
        for r in rows:
            item = dict(r)
            try:
                item["filters_json"] = json.loads(item["filters_json"])
            except Exception:
                pass
            res.append(item)
        return res

    @staticmethod
    def create_filter_preset(conn: sqlite3.Connection, payload: SearchFilterPresetCreateDTO) -> Dict[str, Any]:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO search_filter_presets (preset_code, preset_name, description, target_category, filters_json, target_role, is_active)
            VALUES (?, ?, ?, ?, ?, ?, 1);
        """, (payload.preset_code.upper().strip(), payload.preset_name, payload.description or "",
              payload.target_category, json.dumps(payload.filters_json), payload.target_role))
        p_id = cursor.lastrowid
        conn.commit()
        return {"id": p_id, "preset_code": payload.preset_code, "status": "Created"}

    @staticmethod
    def list_searchable_entities(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM searchable_entity_registry WHERE is_active = 1 ORDER BY id ASC;")
        rows = cursor.fetchall()
        res = []
        for r in rows:
            item = dict(r)
            item["searchable_columns"] = [c.strip() for c in item["searchable_columns"].split(",")]
            res.append(item)
        return res

    @staticmethod
    def get_analytics_dashboard(conn: sqlite3.Connection) -> Dict[str, Any]:
        cursor = conn.cursor()
        total_searches = cursor.execute("SELECT COUNT(*) FROM search_analytics_logs;").fetchone()[0]
        avg_lat_row = cursor.execute("SELECT AVG(execution_time_ms) FROM search_analytics_logs;").fetchone()
        avg_latency = round(avg_lat_row[0] or 0.0, 2)
        zero_results = cursor.execute("SELECT COUNT(*) FROM search_analytics_logs WHERE is_zero_result = 1;").fetchone()[0]
        
        # Searches by category
        cat_rows = cursor.execute("SELECT search_category, COUNT(*) FROM search_analytics_logs GROUP BY search_category;").fetchall()
        cat_counts = {r[0]: r[1] for r in cat_rows}

        # Top queries
        top_rows = cursor.execute("""
            SELECT query_text, COUNT(*) as query_count, AVG(execution_time_ms) as avg_time
            FROM search_analytics_logs
            GROUP BY query_text
            ORDER BY query_count DESC LIMIT 5;
        """).fetchall()
        top_queries = [{"query": r[0], "count": r[1], "avg_latency_ms": round(r[2] or 0.0, 2)} for r in top_rows]

        # FTS5 count
        fts_count = cursor.execute("SELECT COUNT(*) FROM search_index_fts;").fetchone()[0]

        return {
            "total_searches": total_searches,
            "avg_latency_ms": avg_latency,
            "zero_result_searches": zero_results,
            "searches_by_category": cat_counts,
            "top_queries": top_queries,
            "fts5_indexed_entities": fts_count
        }
