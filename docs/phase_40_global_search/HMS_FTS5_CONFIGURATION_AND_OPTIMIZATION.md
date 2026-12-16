# HMS SQLite FTS5 Configuration & Optimization

## 1. Virtual Table Definition
```sql
CREATE VIRTUAL TABLE search_index_fts USING fts5(
    entity_type UNINDEXED,
    entity_id UNINDEXED,
    title,
    subtitle,
    content,
    tags,
    hostel_id UNINDEXED,
    tokenize = 'porter unicode61'
);
```

## 2. Tokenizer & BM25 Scoring
- **Porter Stemmer**: Reduces inflections (e.g., 'plumbing' matches 'plumber').
- **Unicode61**: Provides multi-lingual case-folding and strip accents.
- **BM25 Ranking**: Uses SQLite FTS5 internal `rank` score for precision ordering.
- **Prefix Matching**: Transforms query tokens `abc` into `abc*` to deliver instant sub-word matching.
