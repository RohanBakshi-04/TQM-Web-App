"""Q05 Fast Search REST API Router.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.25 — Global Search, Advanced Filtering & Discovery Engine (Phase 40)
Quality Goal: Q05 - Reduce Response Time (<10ms SLA)
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status
from backend.app.database.connection import get_db_connection
from backend.app.models.search_dto import (
    SearchResponse,
    SearchSuggestionResponse,
    SavedSearchCreateDTO,
    SearchFilterPresetCreateDTO,
    SearchAnalyticsDashboardDTO
)
from backend.app.services.auth_dependencies import get_current_user, require_roles
from backend.app.services.search_service import SearchService

router = APIRouter(prefix="/api/v1/search", tags=["Q05 Fast Search"])


@router.get("", response_model=SearchResponse)
def execute_fast_search(
    q: str = Query(..., min_length=1, max_length=100, description="Search keyword or token"),
    category: Optional[str] = Query("all", description="Entity filter: students, hostels, rooms, allocations, complaints, maintenance, payments, tasks, incidents, assets, all"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> SearchResponse:
    """Execute sub-10ms parameterized full-text and indexed B-tree search across all operational entities."""
    conn = get_db_connection()
    try:
        return SearchService.search(
            conn=conn,
            q=q,
            category=category,
            user_roles=current_user.get("roles", []),
            linked_hostel_id=current_user.get("linked_hostel_id"),
            linked_student_id=current_user.get("linked_student_id"),
            user_id=current_user.get("id") or current_user.get("user_id"),
            limit=limit,
            offset=offset
        )
    finally:
        conn.close()


@router.get("/suggestions", response_model=SearchSuggestionResponse)
def get_search_suggestions(
    q: str = Query(..., min_length=2, max_length=100, description="Debounced prefix query"),
    limit: int = Query(5, ge=1, le=20),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> SearchSuggestionResponse:
    """Get fast debounced autocomplete suggestions based on indexed entities."""
    conn = get_db_connection()
    try:
        return SearchService.get_suggestions(
            conn=conn,
            query=q,
            current_user=current_user,
            limit=limit
        )
    finally:
        conn.close()


@router.post("/saved", status_code=status.HTTP_201_CREATED)
def save_user_search(
    payload: SavedSearchCreateDTO,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Save a search query and filter set to the user's saved searches."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        return SearchService.save_user_search(conn, user_id=user_id, payload=payload)
    finally:
        conn.close()


@router.get("/saved")
def list_user_saved_searches(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List all saved searches for the authenticated user."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        return SearchService.list_saved_searches(conn, user_id=user_id)
    finally:
        conn.close()


@router.delete("/saved/{search_id}")
def delete_saved_search(
    search_id: int,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Delete a saved search belonging to the authenticated user."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        return SearchService.delete_saved_search(conn, user_id=user_id, search_id=search_id)
    finally:
        conn.close()


@router.get("/history")
def get_user_search_history(
    limit: int = Query(20, ge=1, le=100),
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Get the recent search history for the authenticated user."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        return SearchService.get_user_search_history(conn, user_id=user_id, limit=limit)
    finally:
        conn.close()


@router.delete("/history")
def clear_user_search_history(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """Clear all search history for the authenticated user."""
    conn = get_db_connection()
    try:
        user_id = current_user.get("id") or current_user.get("user_id") or 1
        return SearchService.clear_user_search_history(conn, user_id=user_id)
    finally:
        conn.close()


@router.get("/presets")
def list_search_filter_presets(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List active search filter presets available to the current user's role."""
    conn = get_db_connection()
    try:
        roles = current_user.get("roles", ["*"])
        user_role = roles[0] if roles else "*"
        return SearchService.list_filter_presets(conn, user_role=user_role)
    finally:
        conn.close()


@router.post("/presets", status_code=status.HTTP_201_CREATED)
def create_search_filter_preset(
    payload: SearchFilterPresetCreateDTO,
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin"))
) -> Dict[str, Any]:
    """Create a new search filter preset (Admin only)."""
    conn = get_db_connection()
    try:
        return SearchService.create_filter_preset(conn, payload=payload)
    finally:
        conn.close()


@router.get("/entities")
def list_searchable_entities(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """List all registered searchable entities in the HMS discovery catalog."""
    conn = get_db_connection()
    try:
        return SearchService.list_searchable_entities(conn)
    finally:
        conn.close()


@router.get("/analytics/dashboard", response_model=SearchAnalyticsDashboardDTO)
def get_search_analytics_dashboard(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> SearchAnalyticsDashboardDTO:
    """Get enterprise search analytics: latencies, throughput, top queries, and zero-match telemetry."""
    conn = get_db_connection()
    try:
        data = SearchService.get_analytics_dashboard(conn)
        return SearchAnalyticsDashboardDTO(**data)
    finally:
        conn.close()


@router.post("/rebuild-index", status_code=status.HTTP_200_OK)
def rebuild_search_index(
    current_user: Dict[str, Any] = Depends(require_roles("super_admin", "hostel_admin", "auditor"))
) -> Dict[str, Any]:
    """Rebuild and synchronize the unified SQLite FTS5 full-text search index."""
    conn = get_db_connection()
    try:
        count = SearchService.rebuild_fts5_index(conn)
        return {
            "status": "success",
            "indexed_entities": count,
            "message": f"Successfully indexed {count} entities into SQLite FTS5 virtual table."
        }
    finally:
        conn.close()
