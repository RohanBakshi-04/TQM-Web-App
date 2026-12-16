# HMS Enterprise Edition — Asset Acquisition & Capitalization Workflow (Phase 20)

## 1. Overview
Fixed assets enter the institutional register through two distinct pathways:
1. **Procurement-Linked Onboarding**: Seamlessly converted from completed Purchase Orders (PO) and Goods Receipt Notes (GRN) under Prompt 19.
2. **Direct Capital Registration**: Legacy onboarding, donated equipment, or direct institutional capital additions.

## 2. Procurement-Linked Registration
When goods arrive and pass quality inspection:
- The system extracts line-item pricing, vendor ID, purchase invoice number, warranty terms, and GRN reference.
- An anti-duplication invariant is strictly enforced: `AssetService.register_asset_from_procurement()` checks whether an asset has already been created for that specific `(po_id, grn_id, item_name)` tuple. If an asset already exists, registration is blocked with a 400 Bad Request error.
- An `asset_acquisitions` entry is generated linking the procurement source directly to the newly registered asset.

## 3. Total Capitalized Cost Calculation
The total recognized cost of an asset includes all qualifying acquisition and preparation expenditures, calculated in integer paise ($1\text{ INR} = 100\text{ paise}$):
$$\text{Total Capitalized Cost} = \text{Acquisition Cost} + \text{Installation Cost} + \text{Freight Cost} + \text{Customs/Import Duties} + \text{Other Capitalized Expenses}$$

## 4. Maker-Checker Capitalization Workflow
Newly created assets remain in `Draft` capitalization status with operational status `Draft`. They cannot be depreciated or assigned until authorized through a maker-checker review:
1. **Creation**: Asset Custodian or Procurement Officer creates the draft asset record.
2. **Finance Review**: Finance Officer / Head of Finance inspects the capitalized cost components, useful life estimate, and salvage value.
3. **Approval & Voucher Posting**:
   - The approver signs off via `/api/v1/assets/fixed-assets/capitalize`.
   - The asset's `capitalization_status` is updated to `Capitalized`.
   - An active `asset_depreciation_profiles` record is automatically instantiated.
   - If `post_journal_voucher=True`, the system posts a double-entry journal voucher to the Prompt 14 General Ledger.

## 5. Capitalization General Ledger Posting
The double-entry journal voucher for asset capitalization records:
- **Debit**: Fixed Asset Account (e.g., `1510` Furniture & Fixtures, `1520` Electrical Equipment, `1530` IT Hardware) for `total_capitalized_cost_paise`.
- **Credit**: Accounts Payable (`2010`) or Capital Clearing Account for `total_capitalized_cost_paise`.

Voucher Type: `Adjustment_Voucher` / `Capitalization_Voucher`.
Source Module: `FIXED_ASSETS`.
Source Reference ID: `CAP-HMS-AST-YYYYMM-XXXX`.
