# Module 4.9: Utility Billing & Financial Settlement Guide
**Hostel Management System (HMS) Enterprise Edition v2.4.0**  
*Document Reference: HMS-DOC-MOD49-05*  
*Target Users: Institutional Accountants, Financial Controllers, Internal Auditors*

---

## 1. Accounting Architecture & Integer Paise Precision

To eliminate floating-point rounding errors and ensure exact reconciliation with general ledger accounts (Prompt 14/15), all monetary amounts within Module 4.9 are strictly represented and calculated in **integer paise**:
$$1\text{ Indian Rupee (INR)} = 100\text{ paise}$$

### 1.1 Currency Representation Standards
| Component | Unit | DB Column | Display Conversion |
|:---|:---|:---|:---|
| Tariff Unit Rate | paise/unit | `unit_rate_paise` | $\text{paise} / 100.0 \to \text{INR}$ |
| Monthly Fixed Demand Charge | paise | `fixed_charge_paise` | $\text{paise} / 100.0 \to \text{INR}$ |
| Bill Energy Charges | paise | `consumption_charges_paise` | $\text{paise} / 100.0 \to \text{INR}$ |
| Taxes & Duties (GST) | paise | `taxes_paise` | $\text{paise} / 100.0 \to \text{INR}$ |
| Total Bill Obligation | paise | `total_amount_paise` | $\text{paise} / 100.0 \to \text{INR}$ |
| Water Consignment Cost | paise | `cost_paise` | $\text{paise} / 100.0 \to \text{INR}$ |
| Diesel Generator Fuel Cost | paise | `fuel_cost_paise` | $\text{paise} / 100.0 \to \text{INR}$ |

---

## 2. Institutional Bill Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Bill_Received: Provider Invoice Arrives
    Bill_Received --> Line_Item_Audit: Register in utility_bills
    Line_Item_Audit --> Pending_Approval: Units vs Submeters Verified
    Pending_Approval --> Approved: Financial Authorization
    Approved --> Disbursed: Payment via NEFT/RTGS
    Disbursed --> Settled: payment_status = 'Paid'
    Settled --> Cost_Allocated: Apportion across Hostels/Wings
    Cost_Allocated --> [*]
```

### 2.1 Bill Registration & Line-Item Verification
Upon receipt of the electricity or municipal water bill:
1. Record `bill_number`, `billing_period_start`, `billing_period_end`, and `due_date`.
2. Enter billed units, consumption charges, fixed capacity charges, and statutory electricity duty/tax.
3. System validates:
   $$\text{Total Amount} = \text{Consumption Charges} + \text{Fixed Charges} + \text{Additional Charges} + \text{Taxes}$$
4. The bill status defaults to `Pending`.

### 2.2 Payment Settlement
Upon payment approval by the Finance Officer:
1. Disburse funds via corporate net banking (NEFT/RTGS/Cheque).
2. Record payment via `POST /api/v1/utilities/bills/{id}/payment`:
   - `payment_reference`: e.g., `TXN-NEFT-20260215-001`
   - `payment_date`: Date funds cleared
   - `payment_notes`: Banking transaction details
3. Bill transitions to `Paid`.
