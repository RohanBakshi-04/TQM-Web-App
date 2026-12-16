# Hostel Management System (HMS) Enterprise Edition
## Report RBAC Permissions, Security & Sensitive Data Masking
### Document Reference: `REPORT_RBAC_AND_DATA_SECURITY.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Enterprise RBAC Permissions Model

Reporting capabilities are strictly governed by granular Role-Based Access Control (RBAC) permissions registered during Phase 44:

| Permission Code | Permission Name | Description & Privileges |
| :--- | :--- | :--- |
| `reports.view` | View Reports Catalog | Allows browsing templates and data sources catalog |
| `reports.generate` | Generate Reports | Allows executing existing templates and exporting views |
| `reports.builder` | Report Builder Studio | Allows designing custom queries, filters, and saved configs |
| `reports.export` | Export Reports Data | Allows downloading data in CSV, Printable HTML, or JSON |
| `reports.schedule` | Schedule Automated Reports | Allows configuring recurring schedules and distribution lists |
| `reports.admin` | Reporting System Administrator | Full administrative control: manage system templates, view full audit logs, and trigger background runs |

### Role-Permission Matrix

| Role | `reports.view` | `reports.generate` | `reports.builder` | `reports.export` | `reports.schedule` | `reports.admin` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Super Admin / Director** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **Hostel Warden** | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| **Finance Officer** | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| **Compliance Officer** | ✓ | ✓ | ✓ | ✓ | ✓ | - |
| **Operational Staff** | ✓ | ✓ | - | - | - | - |
| **Student / Resident** | - | - | - | - | - | - |

---

## 2. Dynamic Sensitive Data Masking

Educational and hostel records contain personally identifiable information (PII) and financial transaction details that must not be exposed to unauthorized staff members.

The Reporting Engine designates specific fields in each data source as `sensitive_fields`:
- `students`: `phone`, `email`
- `admission_applications`: `phone`, `email`
- `financial_payments`: `transaction_reference`
- `hr_workforce`: `email`, `phone`
- `welfare_security`: `location`

### Masking Rules:
1. **Administrative Roles (`Super Admin`, `Director`, `Admin`)**:
   - Receive plaintext data in all columns.
2. **Standard Staff & Operators**:
   - Phone numbers are masked: `+91 98765 43210` -> `+91 ******210` or `******`.
   - Email addresses are masked: `resident@domain.edu` -> `r***@domain.edu` or `******`.
   - Transaction references are partially redacted: `TXN-984729184` -> `TXN-******`.

---

## 3. SQL Injection Prevention & Whitelisting Architecture

The engine completely avoids direct execution of client-supplied SQL.
1. **Field Map Whitelist**: Every column must strictly exist in `DATA_SOURCES[source]["field_map"]`.
2. **Positional Parameter Binding**: All values in filters are bound to SQLite placeholders (`?`).
3. **Identifier Sanitization**: Table names, aliases, and column mappings are hard-coded in Python dictionaries on the backend.
4. **Read-Only Data Access**: Report queries strictly execute `SELECT` queries. DDL (`DROP`, `ALTER`, `CREATE`) or DML write operations (`INSERT`, `UPDATE`, `DELETE`) cannot be triggered through the reporting query compiler.
