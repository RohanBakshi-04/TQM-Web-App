"""REST API Router for Master Data Management & Institutional Configuration Engine (M1.3).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Defect Relational Architecture & Standardized Configuration
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, Query, status

from backend.app.database.connection import get_db_connection
from backend.app.models.master_data_dto import (
    AcademicProgrammeCreate,
    AcademicProgrammeResponse,
    AcademicSemesterCreate,
    AcademicSemesterResponse,
    AcademicYearCreate,
    AcademicYearResponse,
    DesignationCreate,
    DesignationResponse,
    DuplicateCheckRequest,
    DuplicateCheckResponse,
    MDMOverviewResponse,
    MDMSearchResponse,
    ServiceCatalogCreate,
    ServiceCatalogResponse,
)
from backend.app.services.auth_dependencies import get_current_user, require_permissions
from backend.app.services.master_data_service import MasterDataService

router = APIRouter(prefix="/api/v1/mdm", tags=["Master Data Management & Institutional Configuration"])


@router.get("/overview", summary="Get Master Data Management High-Level System Overview")
def get_mdm_overview(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read", "infrastructure:read")),
):
    try:
        return MasterDataService.get_mdm_overview(conn)
    finally:
        conn.close()


@router.get("/hierarchy", summary="Get 6-Tier Institutional Facility Hierarchy")
def get_institutional_hierarchy(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read", "infrastructure:read")),
):
    try:
        return MasterDataService.get_institutional_hierarchy(conn)
    finally:
        conn.close()


# =============================================================
# Academic Master Endpoints
# =============================================================

@router.get("/academic-years", response_model=List[AcademicYearResponse], summary="List Academic Years")
def list_academic_years(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read")),
):
    try:
        return MasterDataService.list_academic_years(conn)
    finally:
        conn.close()


@router.post("/academic-years", response_model=AcademicYearResponse, status_code=status.HTTP_201_CREATED, summary="Create Academic Year")
def create_academic_year(
    payload: AcademicYearCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions.config.update", "infrastructure:manage")),
):
    try:
        return MasterDataService.create_academic_year(conn, payload, user_id=current_user.get("id"))
    finally:
        conn.close()


@router.put("/academic-years/{year_id}/activate", response_model=AcademicYearResponse, summary="Activate Current Academic Year")
def activate_academic_year(
    year_id: int,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions.config.update", "infrastructure:manage")),
):
    try:
        return MasterDataService.activate_academic_year(conn, year_id, user_id=current_user.get("id"))
    finally:
        conn.close()


@router.get("/semesters", response_model=List[AcademicSemesterResponse], summary="List Academic Semesters")
def list_semesters(
    academic_year_id: Optional[int] = Query(None, description="Filter by Academic Year ID"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read")),
):
    try:
        return MasterDataService.list_semesters(conn, academic_year_id=academic_year_id)
    finally:
        conn.close()


@router.post("/semesters", response_model=AcademicSemesterResponse, status_code=status.HTTP_201_CREATED, summary="Create Academic Semester")
def create_semester(
    payload: AcademicSemesterCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions.config.update", "infrastructure:manage")),
):
    try:
        return MasterDataService.create_semester(conn, payload, user_id=current_user.get("id"))
    finally:
        conn.close()


# =============================================================
# Programmes & Designations Endpoints
# =============================================================

@router.get("/programmes", response_model=List[AcademicProgrammeResponse], summary="List Academic Programmes")
def list_programmes(
    department_id: Optional[int] = Query(None, description="Filter by Academic Department ID"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read")),
):
    try:
        return MasterDataService.list_programmes(conn, department_id=department_id)
    finally:
        conn.close()


@router.post("/programmes", response_model=AcademicProgrammeResponse, status_code=status.HTTP_201_CREATED, summary="Create Academic Programme")
def create_programme(
    payload: AcademicProgrammeCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions.config.update", "infrastructure:manage")),
):
    try:
        return MasterDataService.create_programme(conn, payload, user_id=current_user.get("id"))
    finally:
        conn.close()


@router.get("/designations", response_model=List[DesignationResponse], summary="List Staff Designations")
def list_designations(
    department_id: Optional[int] = Query(None, description="Filter by Department ID"),
    category: Optional[str] = Query(None, description="Filter by category"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        return MasterDataService.list_designations(conn, department_id=department_id, category=category)
    finally:
        conn.close()


@router.post("/designations", response_model=DesignationResponse, status_code=status.HTTP_201_CREATED, summary="Create Staff Designation")
def create_designation(
    payload: DesignationCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:write", "infrastructure:manage")),
):
    try:
        return MasterDataService.create_designation(conn, payload, user_id=current_user.get("id"))
    finally:
        conn.close()


# =============================================================
# Service Catalog & Central Config Endpoints
# =============================================================

@router.get("/services", response_model=List[ServiceCatalogResponse], summary="List Service Catalog Items")
def list_services(
    category: Optional[str] = Query(None, description="Filter by maintenance trade category"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:read")),
):
    try:
        return MasterDataService.list_services(conn, category=category)
    finally:
        conn.close()


@router.post("/services", response_model=ServiceCatalogResponse, status_code=status.HTTP_201_CREATED, summary="Create Service Catalog Entry")
def create_service(
    payload: ServiceCatalogCreate,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("departments:write", "infrastructure:manage")),
):
    try:
        return MasterDataService.create_service(conn, payload, user_id=current_user.get("id"))
    finally:
        conn.close()


@router.get("/config", summary="Get Categorized Central Institutional Configuration")
def get_central_config(
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions.config.update", "infrastructure:manage")),
):
    try:
        return MasterDataService.get_central_config(conn)
    finally:
        conn.close()


# =============================================================
# Duplicate Detection & Cross-Cutting Search
# =============================================================

@router.post("/duplicate-check", response_model=DuplicateCheckResponse, summary="Automated Duplicate Identifier Detection")
def check_duplicate(
    payload: DuplicateCheckRequest,
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read")),
):
    try:
        return MasterDataService.check_duplicate(
            conn,
            entity_type=payload.entity_type,
            code=payload.code,
            name=payload.name,
            exclude_id=payload.exclude_id
        )
    finally:
        conn.close()


@router.get("/search", response_model=MDMSearchResponse, summary="Cross-Cutting Master Data Search")
def search_master_data(
    q: str = Query(..., min_length=2, description="Search query across master entities"),
    conn=Depends(get_db_connection),
    current_user: Dict[str, Any] = Depends(require_permissions("institutions:read")),
):
    try:
        return MasterDataService.search_master_data(conn, query=q)
    finally:
        conn.close()
