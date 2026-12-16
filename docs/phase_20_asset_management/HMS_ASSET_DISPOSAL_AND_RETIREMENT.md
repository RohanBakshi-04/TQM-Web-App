# HMS Enterprise Edition — Asset Disposal & Retirement Lifecycle (Phase 20)

## 1. Overview
The Asset Disposal subsystem (`asset_disposals`) manages the retirement, auction, sale, donation, or scrapping of obsolete, unserviceable, damaged, or end-of-life institutional equipment.

## 2. Disposal Request & Valuation
An asset disposal request records:
- `disposal_method`: `Scrap`, `Sale`, `Auction`, `Donation`, `Trade_In`.
- `original_cost_paise`: Snapshot of original capitalized acquisition cost.
- `accumulated_depreciation_paise`: Total depreciation accumulated up to the disposal date.
- `net_book_value_paise`: Current book value:
$$\text{Net Book Value} = \text{Original Cost} - \text{Accumulated Depreciation}$$
- `disposal_proceeds_paise`: Cash or auction proceeds realized.
- `gain_loss_paise`: Realized financial gain (positive) or loss (negative):
$$\text{Gain / Loss} = \text{Disposal Proceeds} - \text{Net Book Value}$$

## 3. Maker-Checker Disposal Approval Workflow
1. **Disposal Proposal**: Estate Officer or Hostel Warden requests disposal with condition notes, buyer details, and proposed proceeds.
2. **Finance Review**: Head of Finance or Condemnation Board inspects technical justification and Net Book Value.
3. **Execution & Finalization**:
   - Authorized via `/api/v1/assets/disposals/decide`.
   - Asset operational status transitions to `Disposed`.
   - **Crucial Invariant**: Asset records are **NEVER deleted** from `fixed_assets`. They remain historically preserved for statutory and audit compliance.

## 4. General Ledger Derecognition Journal Posting
Upon approval with `post_to_gl=True`, the system posts a compound derecognition journal entry to Prompt 14 General Ledger:
1. **Debit**: Bank / Cash Account (`1020`) for `disposal_proceeds_paise` (if proceeds > 0).
2. **Debit**: Accumulated Depreciation (`1590`) for `accumulated_depreciation_paise`.
3. **Credit**: Fixed Asset Account (e.g., `1510`–`1550`) for `original_cost_paise`.
4. Balancing Entry:
   - If `gain_loss_paise < 0`: **Debit** Loss on Disposal of Assets (`5090`) for `abs(gain_loss_paise)`.
   - If `gain_loss_paise > 0`: **Credit** Gain on Disposal of Assets (`4090`) for `gain_loss_paise`.

Voucher Type: `Adjustment_Voucher` / `Disposal_Voucher`.
Total debits strictly balance total credits in integer paise.
