# HMS Search Query & Filtering Guide

## 1. Query Parameterization
- `q` (string, required): Keyword or phrase (min 1, max 100 characters).
- `category` (string, optional): Entity scope filter (`all`, `students`, `hostels`, `rooms`, `complaints`, `payments`, `tasks`, etc.).
- `limit` (int, default 20): Result pagination limit.
- `offset` (int, default 0): Pagination offset.

## 2. Autocomplete Suggestions
- Endpoint: `GET /api/v1/search/suggestions?q=pre&limit=5`
- Returns instant entity title matches and categories within <3ms.
