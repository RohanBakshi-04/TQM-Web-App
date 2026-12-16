# HMS Enterprise Edition — Payment Gateway Database Schema

## 1. Overview
Migration `042_m35_online_payment_gateway_reconciliation` establishes the normalized database structures for online payment orders, gateway configurations, webhooks, refunds, settlements, and reconciliation. Total tables in database: **211 tables**.

---

## 2. Table Specifications

### 2.1 `payment_gateway_configs`
Configurable merchant configurations for multi-tenant and multi-provider payment operations.
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `config_code TEXT UNIQUE NOT NULL`
- `provider_name TEXT NOT NULL`
- `provider_account_id TEXT`
- `institution_id INTEGER REFERENCES institutions(id)`
- `campus_id INTEGER REFERENCES campuses(id)`
- `environment TEXT NOT NULL DEFAULT 'Sandbox'`
- `public_key TEXT NOT NULL`
- `secret_key_ref TEXT NOT NULL`
- `webhook_secret_ref TEXT`
- `supported_methods TEXT NOT NULL DEFAULT 'UPI,NetBanking,Card,Wallet'`
- `currency TEXT NOT NULL DEFAULT 'INR'`
- `is_active INTEGER NOT NULL DEFAULT 1`
- `last_validated_at TIMESTAMP`
- `validation_status TEXT DEFAULT 'Unvalidated'`
- `created_by_user_id INTEGER REFERENCES users(id)`
- `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

### 2.2 `payment_orders`
Authoritative server-side payment order sessions.
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `order_reference TEXT UNIQUE NOT NULL` (`HMS-PAY-YYYYMM-XXXXXX`)
- `invoice_id INTEGER NOT NULL REFERENCES invoices(id)`
- `student_id INTEGER NOT NULL REFERENCES students(id)`
- `institution_id INTEGER REFERENCES institutions(id)`
- `campus_id INTEGER REFERENCES campuses(id)`
- `gateway_config_id INTEGER REFERENCES payment_gateway_configs(id)`
- `gateway_provider TEXT NOT NULL`
- `gateway_order_id TEXT`
- `amount_paise INTEGER NOT NULL`
- `currency TEXT NOT NULL DEFAULT 'INR'`
- `payment_method_selected TEXT DEFAULT 'All'`
- `status TEXT NOT NULL DEFAULT 'Created'`
- `upi_vpa TEXT`
- `upi_intent_uri TEXT`
- `qr_code_data TEXT`
- `checkout_url TEXT`
- `failure_reason TEXT`
- `expires_at TIMESTAMP`
- `completed_at TIMESTAMP`
- `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

### 2.3 Extended `payments` Columns
Enriched with gateway traceability:
- `payment_order_id INTEGER REFERENCES payment_orders(id)`
- `gateway_provider TEXT`
- `gateway_payment_id TEXT`
- `gateway_signature TEXT`
- `verified_at TIMESTAMP`

### 2.4 `payment_status_history`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `payment_order_id INTEGER NOT NULL REFERENCES payment_orders(id)`
- `previous_status TEXT`
- `new_status TEXT NOT NULL`
- `change_source TEXT NOT NULL`
- `gateway_status_raw TEXT`
- `notes TEXT`
- `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

### 2.5 `webhook_events`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `event_id TEXT UNIQUE NOT NULL`
- `gateway_provider TEXT NOT NULL`
- `event_type TEXT NOT NULL`
- `signature TEXT`
- `payload_json TEXT NOT NULL`
- `status TEXT NOT NULL DEFAULT 'Received'`
- `error_message TEXT`
- `processed_at TIMESTAMP`
- `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

### 2.6 `refund_transactions`
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `refund_reference TEXT UNIQUE NOT NULL` (`HMS-REF-YYYYMM-XXXXXX`)
- `payment_order_id INTEGER REFERENCES payment_orders(id)`
- `payment_id INTEGER NOT NULL REFERENCES payments(id)`
- `invoice_id INTEGER NOT NULL REFERENCES invoices(id)`
- `student_id INTEGER NOT NULL REFERENCES students(id)`
- `gateway_refund_id TEXT`
- `gateway_provider TEXT NOT NULL`
- `amount_paise INTEGER NOT NULL`
- `currency TEXT NOT NULL DEFAULT 'INR'`
- `reason TEXT NOT NULL`
- `status TEXT NOT NULL DEFAULT 'Pending'`
- `failure_reason TEXT`
- `requested_by_user_id INTEGER NOT NULL REFERENCES users(id)`
- `approved_by_user_id INTEGER REFERENCES users(id)`
- `approved_at TIMESTAMP`
- `processed_at TIMESTAMP`
- `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`

### 2.7 `reconciliation_batches` & `reconciliation_records`
- Batches tracking provider statements and matched vs mismatched discrepancies.

### 2.8 `settlement_records`
- Tracks actual bank deposits, merchant fees, GST, and net liquid funds.
