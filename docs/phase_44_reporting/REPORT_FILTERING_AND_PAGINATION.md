# Hostel Management System (HMS) Enterprise Edition
## Report Filtering, Sorting & Server-Side Pagination Engine
### Document Reference: `REPORT_FILTERING_AND_PAGINATION.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Filter Operators & Query Compiling

The Reporting Engine supports 9 SQL filter operators evaluated strictly via positional parameters.

| Operator | Meaning | SQL Equivalent | Example Usage |
| :--- | :--- | :--- | :--- |
| `EQ` | Equals | `col = ?` | `{"column": "status", "operator": "EQ", "value": "Active"}` |
| `NEQ` | Not Equals | `col != ?` | `{"column": "bed_status", "operator": "NEQ", "value": "Maintenance"}` |
| `CONTAINS` | Substring match | `col LIKE ?` | `{"column": "hostel_name", "operator": "CONTAINS", "value": "Block A"}` |
| `GT` | Greater than | `col > ?` | `{"column": "balance_due", "operator": "GT", "value": 0}` |
| `GTE` | Greater than or equal | `col >= ?` | `{"column": "base_fee", "operator": "GTE", "value": 5000}` |
| `LT` | Less than | `col < ?` | `{"column": "merit_score", "operator": "LT", "value": 60}` |
| `LTE` | Less than or equal | `col <= ?` | `{"column": "quantity_in_stock", "operator": "LTE", "value": 10}` |
| `IN` | In list of values | `col IN (?, ?, ...)` | `{"column": "room_type", "operator": "IN", "value": ["Single", "Double"]}` |
| `BETWEEN` | Range between bounds | `col BETWEEN ? AND ?` | `{"column": "due_date", "operator": "BETWEEN", "value": ["2026-11-01", "2026-11-30"]}` |

### Multi-Predicate Evaluation
When multiple filters are specified, the compiler joins all predicates using logical `AND`:
```sql
WHERE s.status = ? AND s.branch = ? AND s.academic_year = ?
```
The parameter values are securely appended to `where_params` for SQLite driver binding.

---

## 2. Server-Side Pagination & Safety Caps

Large institutions manage tens of thousands of transactional records. To avoid out-of-memory errors and excessive SQLite lock duration, all tabular queries enforce server-side pagination:

### Pagination Equations
- **Offset Calculation**: `OFFSET = (page - 1) * page_size`
- **Total Pages Calculation**: `total_pages = ceil(total_records / page_size)`
- **Boundaries**:
  - Minimum page: 1
  - Default page size: 25 rows
  - Maximum allowed page size: 500 rows

### Two-Phase Execution
1. **Count & Aggregation Query**:
   ```sql
   SELECT COUNT(*) as total_count, SUM(inv.total_amount) as sum_total_amount
   FROM invoices inv WHERE inv.status = ?
   ```
2. **Windowed Data Query**:
   ```sql
   SELECT inv.id, inv.invoice_number, inv.total_amount, inv.status
   FROM invoices inv WHERE inv.status = ?
   ORDER BY inv.due_date ASC
   LIMIT ? OFFSET ?
   ```
Both queries use identical `WHERE` clauses and bound parameters, ensuring exact synchronization between summary cards and tabular row sets.

---

## 3. Dynamic Multi-Column Sorting

Sorting is applied safely without exposing column injections:
- Column names are verified against the data source's `field_map`.
- The sorting direction must strictly be `ASC` or `DESC` (case-insensitive, defaulting to `ASC`).
- If no sort column is requested, the data source's `default_sort` clause is used.

Example compiled sort clause:
```sql
ORDER BY b.bed_status ASC, r.room_number ASC
```
