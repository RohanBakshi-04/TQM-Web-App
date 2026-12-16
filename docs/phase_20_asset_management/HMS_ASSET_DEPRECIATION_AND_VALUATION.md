# HMS Enterprise Edition — Depreciation Engine & Asset Valuation (Phase 20)

## 1. Overview
The Depreciation & Valuation Engine (`asset_depreciation_profiles`, `asset_depreciation_entries`) provides automated periodic amortization of fixed asset capital expenditures according to Indian Accounting Standards (Ind AS 16) and institutional statutory accounting guidelines.

## 2. Supported Depreciation Methods

### A. Straight-Line Method (SLM)
Evenly distributes the depreciable base across the asset's useful economic life:
$$\text{Depreciable Base} = \text{Total Capitalized Cost} - \text{Salvage Value}$$
$$\text{Annual Depreciation} = \frac{\text{Depreciable Base}}{\text{Useful Life in Years}}$$
$$\text{Monthly Depreciation} = \text{round}\left(\frac{\text{Annual Depreciation}}{12}\right)$$

### B. Written Down Value (WDV) / Reducing Balance
Applies a constant annual percentage rate against the remaining Net Book Value:
$$\text{Period Rate} = \frac{\text{Annual Depreciation Rate \%}}{12}$$
$$\text{Monthly Depreciation} = \text{round}\left(\text{Current Net Book Value} \times \text{Period Rate}\right)$$

Under both methods, periodic depreciation is strictly capped so that the net book value never falls below the configured salvage value:
$$\text{Depreciation Amount} = \min(\text{Calculated Depreciation}, \text{Current Book Value} - \text{Salvage Value})$$

## 3. Automated Periodic Depreciation Runs
Finance teams trigger depreciation runs per fiscal period via `/api/v1/assets/depreciation/calculate-run`:
- The engine scans all active, capitalized, non-disposed assets where `current_book_value_paise > salvage_value_paise`.
- Calculates depreciation in integer paise.
- Generates an immutable `asset_depreciation_entries` record.
- Updates `fixed_assets.accumulated_depreciation_paise` and `fixed_assets.current_book_value_paise`.
- Generates and auto-posts double-entry General Ledger journal vouchers.

## 4. Double-Entry Accounting Journal Posting
When `post_to_gl=True`, the engine posts:
- **Debit**: Depreciation Expense Account (`5080`) for `depreciation_amount_paise`.
- **Credit**: Accumulated Depreciation Contra-Asset Account (`1590`) for `depreciation_amount_paise`.

Voucher Type: `Depreciation_Voucher`.
Source Module: `FIXED_ASSETS`.
Source Reference ID: `DEP-HMS-DEP-YYYYMM-XXXX`.
