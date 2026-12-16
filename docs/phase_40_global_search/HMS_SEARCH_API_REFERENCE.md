# HMS Search REST API Reference

## Endpoints
1. `GET /api/v1/search`
   - Parameters: `q`, `category`, `limit`, `offset`
   - Response: `SearchResponse` (sub-10ms SLA)
2. `GET /api/v1/search/suggestions`
   - Parameters: `q`, `limit`
   - Response: `SearchSuggestionResponse`
3. `POST /api/v1/search/saved`
   - Body: `SavedSearchCreateDTO`
4. `GET /api/v1/search/saved`
   - Returns list of saved searches for authenticated user.
5. `DELETE /api/v1/search/saved/{id}`
   - Removes saved search bookmark.
6. `GET /api/v1/search/history`
   - Returns recent search history.
7. `DELETE /api/v1/search/history`
   - Clears search history.
8. `GET /api/v1/search/presets`
   - Returns operational search filter presets.
9. `POST /api/v1/search/presets`
   - Creates new filter preset (Admin only).
10. `GET /api/v1/search/entities`
    - Lists all registered searchable entities.
11. `GET /api/v1/search/analytics/dashboard`
    - Returns latencies, query counts, and zero-match telemetry.
12. `POST /api/v1/search/rebuild-index`
    - Rebuilds SQLite FTS5 index (Admin/Auditor only).
