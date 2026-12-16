# HMS Searchable Module Registry

The Searchable Entity Registry (`searchable_entity_registry`) defines the metadata and search weights for all operational modules.

| Entity Type | Source Table | Searchable Columns | Default Weight | Target Category |
| :--- | :--- | :--- | :--- | :--- |
| `students` | `students` | first_name, last_name, enrollment_number, email | 2.5 | residents |
| `employees` | `employees` | first_name, last_name, employee_code, designation | 2.0 | hr |
| `hostels` | `hostels` | name, code, block_type | 2.0 | infrastructure |
| `rooms` | `rooms` | room_number, floor, room_type | 1.8 | infrastructure |
| `allocations`| `room_allocations` | student_id, room_id, status | 1.5 | operations |
| `complaints` | `complaints` | title, description, category, status | 2.2 | maintenance |
| `payments` | `fee_payments` | transaction_id, receipt_number | 1.8 | finance |
| `invoices` | `student_invoices` | invoice_number, fee_type | 1.8 | finance |
| `tasks` | `tasks` | task_number, title, description, status | 2.0 | operations |
| `incidents` | `security_incidents` | incident_number, title, location | 2.2 | security |
| `visitors` | `visitor_logs` | visitor_name, purpose, phone | 1.5 | security |
| `assets` | `fixed_assets` | asset_tag, name, subcategory | 1.6 | inventory |
| `inventory` | `inventory_items` | item_code, item_name, category | 1.6 | logistics |
| `healthcare` | `health_records` | resident_id, diagnosis | 2.0 | medical |
| `documents` | `digital_documents`| doc_title, doc_number | 1.7 | records |
| `events` | `event_registry` | event_code, event_name | 1.5 | integration |
