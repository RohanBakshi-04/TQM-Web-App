"""Pydantic Data Transfer Objects for Global Search, Advanced Filtering & Discovery Engine.

Course: BBAT104 - Fundamentals of Total Quality Management (TQM)
Milestone: Module 4.25 — Global Search, Advanced Filtering & Discovery Engine (Phase 40)
Quality Goal: Q05 - Fast Response Time (<10ms SLA) & Unified Multi-Domain Discovery
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SearchResultItem(BaseModel):
    category: str = Field(..., description="Entity category: students, hostels, rooms, allocations, complaints, payments, tasks, incidents, etc.")
    entity_id: Any = Field(..., description="Primary key or identifier of the entity")
    title: str = Field(..., description="Primary title or identifier")
    subtitle: str = Field(..., description="Secondary descriptive line")
    details: Optional[str] = Field("", description="Supplementary context or status details")
    tags: List[str] = Field(default_factory=list, description="Categorical or status tags")
    relevance_score: float = Field(1.0, description="Search relevance ranking score")
    navigation_url: Optional[str] = Field(None, description="Direct deep link to module record")


class SearchResponse(BaseModel):
    query: str
    category: str
    total_matches: int
    execution_time_ms: float
    results: List[SearchResultItem]
    page: int = Field(1, description="Current page number")
    limit: int = Field(20, description="Results per page")
    total_pages: int = Field(1, description="Total pages available")


class SearchSuggestionItem(BaseModel):
    title: str
    category: str
    reference_id: Optional[str] = None
    suggestion_type: str = Field("entity", description="entity, query, category")


class SearchSuggestionResponse(BaseModel):
    query: str
    suggestions: List[SearchSuggestionItem]
    execution_time_ms: float


class SavedSearchCreateDTO(BaseModel):
    search_name: str = Field(..., description="Human name for saved search")
    query_text: str = Field(..., description="Search query string")
    search_category: str = Field("all", description="Entity category filter")
    filters_json: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Active filters dictionary")


class SavedSearchResponseDTO(BaseModel):
    id: int
    user_id: int
    search_name: str
    query_text: str
    search_category: str
    filters_json: Dict[str, Any]
    last_executed_at: Optional[str]
    created_at: str


class SearchFilterPresetCreateDTO(BaseModel):
    preset_code: str = Field(..., description="Unique preset code e.g. PRESET_ACTIVE_STUDENTS")
    preset_name: str = Field(..., description="Human-readable preset name")
    description: Optional[str] = Field(None, description="Description of filter preset")
    target_category: str = Field(..., description="Target category")
    filters_json: Dict[str, Any] = Field(..., description="Configured filter key-value pairs")
    target_role: str = Field("*", description="Role visibility or '*' for all")


class SearchFilterPresetResponseDTO(BaseModel):
    id: int
    preset_code: str
    preset_name: str
    description: Optional[str]
    target_category: str
    filters_json: Dict[str, Any]
    target_role: str
    is_active: bool
    created_at: str


class SearchableEntityDTO(BaseModel):
    entity_type: str
    entity_name: str
    source_table: str
    category: str
    searchable_columns: List[str]
    default_weight: float
    is_active: bool


class AdvancedSearchRequestDTO(BaseModel):
    query: Optional[str] = Field("", description="Optional search keyword")
    category: Optional[str] = Field("all", description="Entity category filter")
    hostel_id: Optional[int] = Field(None, description="Hostel boundary")
    status: Optional[str] = Field(None, description="Status filter")
    priority: Optional[str] = Field(None, description="Priority filter")
    date_from: Optional[str] = Field(None, description="ISO date from")
    date_to: Optional[str] = Field(None, description="ISO date to")
    filters: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Custom filter dictionary")
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)


class SearchAnalyticsDashboardDTO(BaseModel):
    total_searches: int
    avg_latency_ms: float
    zero_result_searches: int
    searches_by_category: Dict[str, int]
    top_queries: List[Dict[str, Any]]
    fts5_indexed_entities: int
