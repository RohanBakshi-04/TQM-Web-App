# HMS Search Database Schema

The search engine introduces 6 dedicated relational tables and 1 virtual full-text search table.

## 1. Relational Tables (Migration 070)
- `searchable_entity_registry`: Metadata and weights for indexed entity types.
- `user_search_history`: Per-user query audit logs with execution times.
- `user_saved_searches`: User-defined bookmarks for queries and filter presets.
- `search_filter_presets`: Institutional filter shortcuts per role.
- `search_analytics_logs`: Centralized search performance and zero-result tracking.
- `search_sync_queue`: Asynchronous staging queue for index modifications.

## 2. Virtual Table
- `search_index_fts`: SQLite FTS5 porter/unicode61 virtual search catalog.
