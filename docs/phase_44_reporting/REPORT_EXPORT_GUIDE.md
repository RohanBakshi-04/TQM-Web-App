# Hostel Management System (HMS) Enterprise Edition
## Multi-Format Report Export Engine: CSV, HTML, JSON, Excel & PDF
### Document Reference: `REPORT_EXPORT_GUIDE.md`
### Version: 1.0.0 Enterprise | Phase: 44 of 60

---

## 1. Export Formats & Specifications

The HMS Reporting Engine allows users to export any generated or filtered dataset across multiple standardized formats:

| Format Code | Content Type | Output Description | Primary Use Case |
| :--- | :--- | :--- | :--- |
| `CSV` | `text/csv; charset=utf-8` | Comma-separated values with quoted fields and standard RFC 4180 compliance | Spreadsheets, Excel import, automated pipelines |
| `HTML` | `text/html; charset=utf-8` | Formatted institutional printable report document with institutional header, summary cards, and print styles | Board presentations, official audit submissions, printouts |
| `JSON` | `application/json` | Structured JSON document containing metadata, column definitions, filter criteria, and record objects | API integrations, mobile clients, downstream processing |
| `EXCEL` | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | Rich formatted multi-sheet workbook | Financial audits, tabular calculations |
| `PDF` | `application/pdf` | Paginated PDF document rendered from institutional print layout | Formal executive signatures, archive records |

---

## 2. CSV Generation Details

The CSV exporter formats output using standard Python `csv.writer`:
- UTF-8 encoding ensures accurate representation of localized names and address characters.
- First line contains human-readable column headers (e.g. `Student Id`, `First Name`, `Room Number`).
- Null or missing values are output as empty strings (`""`).
- Sensitive columns (e.g., student phone numbers or personal emails) are masked (`"******"`) automatically when requested by non-administrative users.

### Sample CSV Output:
```csv
Student Id,First Name,Last Name,Branch,Academic Year,Email,Phone,Status
26HMS001,Aarav,Sharma,Computer Science,2026-2027,aarav.sharma@hostel.edu,******,Active
26HMS002,Aditi,Patel,Electrical Engineering,2026-2027,aditi.patel@hostel.edu,******,Active
26HMS003,Rohan,Verma,Mechanical Engineering,2026-2027,rohan.verma@hostel.edu,******,Active
```

---

## 3. Printable Institutional HTML Template

The HTML format generates an institutional document ready for physical printing or PDF generation (`@media print` optimized):

### Document Structure
1. **Header Block**:
   - Institutional Title: *"Hostel Management System — Enterprise Edition"*
   - Report Title & Code: e.g. *"Bed Occupancy & Vacancy Summary (TPL-OCC-SUMMARY)"*
   - Generation Metadata: Generated timestamp, authorized user name, total records count.
2. **Summary Statistics Cards**:
   - Total matching records.
   - Aggregate totals (e.g. *Total Base Fee: ₹1,850,000*).
3. **Data Grid**:
   - Clean, high-contrast, alternating zebra-striped rows.
   - Monospace typography for reference codes and financial numbers.
4. **Institutional Footer**:
   - Confidentiality notice.
   - Verification timestamp.
   - Page numbering (`Page X of Y` print CSS).

---

## 4. API Export Triggering

To export a report programmatically, submit a `POST /api/v1/reporting/export` request:

```json
{
  "template_code": "TPL-FIN-COLLECTION",
  "format": "csv",
  "filters": [
    {
      "column": "balance_due",
      "operator": "GT",
      "value": 1000
    }
  ],
  "sort_column": "due_date",
  "sort_direction": "ASC"
}
```

Response:
```json
{
  "format": "csv",
  "filename": "financial_invoices_report_20261119_0108.csv",
  "content_type": "text/csv; charset=utf-8",
  "data": "Invoice Number,Student Id,Total Amount,Paid Amount,Balance Due,Due Date,Status\n...",
  "row_count": 84,
  "generated_at": "2026-11-19T01:08:45.123456"
}
```
