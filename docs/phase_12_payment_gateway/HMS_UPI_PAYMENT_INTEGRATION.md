# HMS Enterprise Edition — UPI Payment Integration Manual

## 1. Scope & Objective
This manual details the Unified Payments Interface (UPI) integration implemented in **Phase 12 of the HMS Enterprise Edition v2.4.0 roadmap**. The system enables real-time peer-to-merchant (P2M) fee collection via standard NPCI UPI specifications through regulated payment gateway providers.

---

## 2. Supported UPI Checkout Flows
1. **Dynamic UPI QR Code:** Generates a dynamic QR payload conforming to NPCI specification:
   `upi://pay?pa={merchant_vpa}&pn={merchant_name}&am={amount_inr}&tr={gateway_order_id}&cu=INR`
   Students scanning the QR code with any BHIM, Google Pay, PhonePe, or Paytm application see the exact payable amount pre-populated.
2. **UPI Intent Flow:** Mobile browser handoff that directly launches installed UPI applications on Android and iOS devices.
3. **UPI Collect / VPA Request:** Collect request dispatched directly to the student's Virtual Payment Address (e.g., `student@upi`) with in-app authorization notifications.

---

## 3. Security & Regulatory Compliance Rules
- **No Direct PIN Collection:** HMS never prompts for, collects, stores, or logs UPI PINs or MPINs. All authorization occurs within regulated banking/PSP applications.
- **No Unofficial QR Codes:** Static personal merchant QRs are prohibited; only gateway-generated dynamic transaction QRs are permitted.
- **Server Verification Only:** Neither displaying the QR code nor launching a UPI application constitutes proof of payment. Payments are marked `Captured` strictly after server-side cryptographic verification or webhook notification.
- **Pending State Handling:** Real-time polling and safe manual refresh endpoints (`POST /api/v1/payments/orders/{order_ref}/refresh-status`) allow resolving delayed UPI settlement states without creating duplicate charges.
