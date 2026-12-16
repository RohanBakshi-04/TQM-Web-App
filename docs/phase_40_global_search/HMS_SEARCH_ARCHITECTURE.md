# HMS Search Engine Architecture & Design

## 1. Architectural Blueprint
```mermaid
flowchart TD
    User([User Client / Frontend]) -->|Query + Filters| Gateway[FastAPI Search Router]
    Gateway -->|Auth Context| RBAC[Role & Hostel Scoping Enforcer]
    RBAC --> Service[SearchService Engine]
    Service -->|Prefix Tokenization| FTS[SQLite FTS5 Virtual Table search_index_fts]
    Service -->|Metadata & Filter Scoping| Relational[(Relational SQLite DB hostel_web.db)]
    Service -->|Async Analytics Log| Telemetry[search_analytics_logs]
    Service -->|Async History Log| History[user_search_history]
    Service -->|Ranked Results| Gateway
    Gateway -->|Sub-10ms JSON Response| User
```

## 2. Technical Components
- **Router Layer**: `backend/app/routers/search.py`
- **Service Layer**: `backend/app/services/search_service.py`
- **Data Transfer Objects**: `backend/app/models/search_dto.py`
- **Virtual Catalog**: `search_index_fts` virtual table using FTS5
- **Registry & Presets**: Relational tables for dynamic configuration
