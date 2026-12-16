"""Pydantic DTOs for Master Data Management & Institutional Configuration Engine (M1.3).

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Quality Goal: Q05 - Zero Defect Relational Architecture & Standardized Configuration
"""

from datetime import date, datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


# =============================================================
# Academic Master DTOs
# =============================================================

class AcademicYearBase(BaseModel):
    year_code: str = Field(..., description="Unique academic year code, e.g. '2026-27'")
    name: str = Field(..., description="Full descriptive name, e.g. 'Academic Year 2026-27'")
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    is_current: int = Field(0, description="1 if active academic year, 0 otherwise")
    status: str = Field("Upcoming", description="Upcoming, Active, or Closed")


class AcademicYearCreate(AcademicYearBase):
    pass


class AcademicYearUpdate(BaseModel):
    name: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: Optional[int] = None
    status: Optional[str] = None


class AcademicYearResponse(AcademicYearBase):
    id: int
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class AcademicSemesterBase(BaseModel):
    academic_year_id: int
    semester_code: str = Field(..., description="Unique code e.g. 'SEM-2026-AUTUMN'")
    name: str = Field(..., description="Name e.g. 'Autumn 2026 (Odd Semester)'")
    semester_number: int = Field(..., ge=1, le=12)
    term_type: str = Field("Autumn", description="Autumn, Spring, Summer, Winter")
    start_date: str
    end_date: str
    is_current: int = 0
    status: str = "Upcoming"


class AcademicSemesterCreate(AcademicSemesterBase):
    pass


class AcademicSemesterResponse(AcademicSemesterBase):
    id: int
    academic_year_code: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class AcademicProgrammeBase(BaseModel):
    code: str = Field(..., description="Programme code e.g. 'BTECH-CSE'")
    name: str = Field(..., description="Full programme name")
    department_id: int
    degree_level: str = Field("Undergraduate", description="Undergraduate, Postgraduate, Doctorate, Diploma")
    duration_years: int = Field(4, ge=1, le=6)
    total_semesters: int = Field(8, ge=1, le=12)
    is_active: int = 1


class AcademicProgrammeCreate(AcademicProgrammeBase):
    pass


class AcademicProgrammeResponse(AcademicProgrammeBase):
    id: int
    department_name: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================
# Designation & Staff Master DTOs
# =============================================================

class DesignationBase(BaseModel):
    code: str = Field(..., description="Unique designation code e.g. 'CHIEF_WARDEN'")
    name: str = Field(..., description="Designation title")
    department_id: int
    category: str = Field("Support", description="Executive, Academic, Residential_Administration, Technical, Support, Security, Medical, Culinary")
    hierarchy_level: int = Field(5, ge=1, le=10)
    responsibility_summary: Optional[str] = ""
    is_active: int = 1


class DesignationCreate(DesignationBase):
    pass


class DesignationResponse(DesignationBase):
    id: int
    department_name: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================
# Service Catalog DTOs
# =============================================================

class ServiceCatalogBase(BaseModel):
    service_code: str = Field(..., description="Service code e.g. 'SRV-PLUMB-LEAK'")
    name: str = Field(..., description="Service title")
    category: str = Field(..., description="Plumbing, Electrical, Carpentry, Housekeeping, Laundry, Medical, Transport, Pest_Control, General_Maintenance")
    department_id: int
    standard_sla_hours: int = Field(24, ge=1)
    unit_rate_paise: int = Field(0, ge=0)
    description: Optional[str] = ""
    is_active: int = 1


class ServiceCatalogCreate(ServiceCatalogBase):
    pass


class ServiceCatalogResponse(ServiceCatalogBase):
    id: int
    department_name: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


# =============================================================
# Duplicate Detection & Search DTOs
# =============================================================

class DuplicateCheckRequest(BaseModel):
    entity_type: str = Field(..., description="Institution, Campus, Hostel, Department, Academic_Year, Programme, Designation, Service, Vendor, Student, Room")
    code: Optional[str] = None
    name: Optional[str] = None
    exclude_id: Optional[int] = None


class DuplicateCheckResponse(BaseModel):
    entity_type: str
    is_duplicate: bool
    matching_records: List[Dict[str, Any]] = []
    message: str


class MDMSearchResponse(BaseModel):
    query: str
    total_results: int
    results: List[Dict[str, Any]] = []


# =============================================================
# Institutional Hierarchy & Overview DTOs
# =============================================================

class HierarchyNode(BaseModel):
    id: int
    type: str
    name: str
    code: Optional[str] = None
    status: str = "Active"
    capacity: Optional[int] = None
    children: List[Any] = []


class MDMOverviewResponse(BaseModel):
    institution: Dict[str, Any]
    campuses_count: int
    hostels_count: int
    buildings_count: int
    floors_count: int
    rooms_count: int
    beds_count: int
    departments_count: int
    academic_years_count: int
    programmes_count: int
    designations_count: int
    services_count: int
    vendors_count: int
    active_academic_year: Optional[str] = None
    active_semester: Optional[str] = None
