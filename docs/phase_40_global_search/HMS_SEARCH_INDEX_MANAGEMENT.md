# HMS Search Index Management

## 1. Index Lifecycle
- **Virtual Table Creation**: Automated schema verification via `SearchService.ensure_fts5_schema()`.
- **Full Rebuild**: Triggered via `POST /api/v1/search/rebuild-index` by authorized administrators.
- **Incremental Synchronization**: Real-time queue `search_sync_queue` ingests mutation events.

## 2. Rebuild Procedure
```python
conn = get_db_connection()
count = SearchService.rebuild_fts5_index(conn)
print(f'Successfully indexed {count} entities into SQLite FTS5.')
```
The rebuild process synchronizes active records across all domains, populates tokenized titles, subtitles, and searchable content, ensuring 100% indexing consistency.
