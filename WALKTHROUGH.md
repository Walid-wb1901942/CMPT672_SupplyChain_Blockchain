# Full Walkthrough: Supply Chain Blockchain System
## CMPT672 Presentation Demo Script

> **Pre-requisite:** Start the app with `cd supply_chain && streamlit run streamlit_app.py`
> All users share password: **`pass123`**
>
> **Clean slate before demo:** On the login page, open **"Admin: Reset Demo"**,
> tick the confirmation box, and click **"Reset Demo"**. This clears the
> previous run's requests, XML files, and blockchain, giving you a fresh
> Genesis block to start with.

---

## Step 1: Customer Requests a Machine
**Login as:** `customer1` (Alice Johnson — Customer)

1. Go to **"Request Machine"** tab
2. Fill in:
   - **Machine Type:** `CNC Milling Machine`
   - **Quantity:** `2`
   - **Special Notes:** `High-precision model for aerospace components. Must support titanium alloy machining.`
3. Click **"Submit Request"**
4. Note the Request ID and Block number in the success message
5. Go to **"My Requests"** tab — you should see your request with status **PENDING**
6. **Logout**

---

## Step 2: Manufacturer Accepts the Order
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Pending Machine Requests (1)"** tab — note the tab now shows the pending-work count
2. You will see Alice's machine request with details
3. Click **"Accept Request"** — status changes to **ACCEPTED**
4. **Stay logged in** for the next step

---

## Step 3: Manufacturer Requests a Design
**Still logged in as:** `manufacturer1`

1. Go to **"Request Design"** tab
2. The **"Machine Reference"** is now a **dropdown** of accepted machine orders — pick `CNC Milling Machine — qty 2 (#…)`
3. Fill in **Specifications:** `5-axis capability, titanium alloy compatible, tolerance ±0.001mm, automated tool changer with 30+ slots, coolant system for high-temp machining`
4. Click **"Send Design Request"**
5. Note the Block number — this is now permanently on the blockchain
6. **Logout**

---

## Step 4: Designer Creates the Design + BOM
**Login as:** `designer1` (Carol White — Designer)

1. Go to **"Design Requests (1)"** tab — see the incoming request from the Manufacturer
2. Go to **"Send Design Response"** tab
3. Select the pending request from the dropdown
4. Fill in **CAD Notes:**
   ```
   5-axis CNC frame design completed. Spindle rated for 15,000 RPM.
   Reinforced gantry for titanium machining vibration dampening.
   Coolant channels integrated into spindle housing.
   ```
5. Set **Number of BOM items** to `5` and fill in:

   | # | Part Name | Qty | Material |
   |---|-----------|-----|----------|
   | 1 | Main Frame Assembly | 1 | Cast Iron (Grade 40) |
   | 2 | 5-Axis Spindle Head | 1 | Hardened Steel |
   | 3 | Linear Guide Rails | 6 | Chrome-Plated Steel |
   | 4 | Ball Screws | 3 | Alloy Steel |
   | 5 | Coolant Pump System | 1 | Stainless Steel 316 |

6. Click **"Send Design + BOM"**
7. **Visual Design Document appears** — this is the formal design document summary showing:
   - Document ID, designer name, date, block number
   - CAD/Conceptual notes
   - Full Bill of Materials table
   - Blockchain verification footer
8. **Point out:** This document is proof that the design was recorded on the blockchain — immutable and verifiable. The BOM is also saved on the off-chain request board so it can feed the Manufacturer's next step automatically.
9. **Logout**

---

## Step 5: Manufacturer Requests Supplies
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Request Supply"** tab
2. Pick the same machine from the **"Machine Reference"** dropdown
3. **The parts grid pre-fills automatically from the Designer's BOM** — a blue info banner confirms it. Adjust the quantities you actually want to order:

   | # | Part Name | Qty |
   |---|-----------|-----|
   | 1 | Main Frame Assembly | 2 |
   | 2 | 5-Axis Spindle Head | 2 |
   | 3 | Linear Guide Rails | 12 |

   (Delete or ignore the remaining prefilled rows you don't need by reducing **Number of parts**.)
4. Click **"Send Supply Request"**
5. **Logout**

---

## Step 6: Supplier Dispatches Parts
**Login as:** `supplier1` (David Brown — Supplier)

1. Go to **"Supply Requests (1)"** tab — see the incoming request
2. Go to **"Send Supplies"** tab
3. Select the pending supply request from the dropdown
4. **The parts grid pre-fills with exactly what the Manufacturer asked for** — a blue banner confirms it. Adjust quantities only if you're partially dispatching.
5. Click **"Dispatch Supplies"**
6. Note: Invoice numbers are auto-generated in the XML document
7. **Stay logged in** for the next step

---

## Step 7: Supplier Requests Transportation
**Still logged in as:** `supplier1`

1. Go to **"Request Transportation"** tab
2. The **Cargo Description** is pre-filled from your most recent dispatch (e.g. `Supplies from dispatch #…: 2x Main Frame Assembly, 2x 5-Axis Spindle Head, 12x Linear Guide Rails`). You can edit if needed.
3. Fill in:
   - **Origin:** `Supplier Warehouse, Vancouver, BC`
   - **Destination:** `Manufacturing Plant, Burnaby, BC`
   - **Shipping Conditions:** `Fragile — Handle with care. Climate controlled.`
4. Click **"Request Transport"**
5. **Logout**

---

## Step 8: Transporter Confirms Shipment
**Login as:** `transporter1` (Eve Davis — Transporter)

1. Go to **"Transportation Requests (1)"** tab — see the shipping request
2. Go to **"Confirm Shipment"** tab
3. Select the pending request from the dropdown
4. **Estimated Arrival Date** defaults to 3 days out and now rejects past dates
5. Click **"Confirm Shipment"**
6. Note the auto-generated **Tracking Number** (e.g., `TRK-7D2E5F8B`)
7. **Logout**

---

## Step 9: Warehouse Records Receipt
**Login as:** `warehouse1` (Frank Miller — Warehouse)

1. Go to **"Record Incoming Shipment (1)"** tab — the count shows shipments that are in-transit and awaiting arrival
2. Pick the **Incoming Shipment** from the dropdown — cargo description pre-fills from the shipment record
3. Fill in:
   - **Quantity:** `16` (total parts: 2 + 2 + 12)
   - **Storage Location:** `Bay A-12, Rack 3`
4. Click **"Record Receipt"** — the transport request is automatically marked **STORED**
5. Go to **"Warehouse Receipts"** tab — see the receipt with auto-generated receipt number
6. **Logout**

---

## Step 10: Manufacturer Sends Prototype
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Send Prototype"** tab
2. Pick the machine from the **"Machine Reference"** dropdown
3. Fill in **Prototype Details:** `Fully assembled 5-axis CNC prototype. Passed internal QA: spindle RPM test, axis calibration, coolant flow test. Ready for customer review.`
4. Click **"Send Prototype"**
5. **Logout**

---

## Step 11: Customer Approves Prototype
**Login as:** `customer1` (Alice Johnson — Customer)

1. Go to **"Approve / Reject Prototype (1)"** tab
2. See the prototype from the Manufacturer with details
3. Click **"Approve"**
4. Status changes to **COMPLETED**
5. Go to **"My Requests"** tab — see the full history of all your requests

---

## Step 12: Verify Blockchain Integrity
**From any user's dashboard (or the login page):**

1. Go to **"Blockchain Ledger"** tab
2. Observe:
   - **Total Blocks:** Should be ~11 (Genesis + 10 transactions)
   - **Chain Integrity:** Shows **"Valid"** with green success message
   - **Each block** is expandable showing the full XML transaction
3. **Try the new filters:**
   - Use the **"Filter by type"** dropdown to isolate, say, only `SEND_SUPPLY` blocks
   - Type a username or machine name into **"Search blocks"** to trace a specific actor's contributions
4. **Key talking point:** Every transaction from every role is permanently recorded. No single party can alter the history — the hash chain ensures tamper detection. The filter/search doesn't modify the chain, it only helps navigate it.

---

## Presentation Talking Points

### New UX conveniences to call out during the demo
- **Machine Reference dropdowns** tie every downstream request back to a real, accepted machine order — the XML record is no longer free-text guesswork.
- **Auto-prefilled parts grids** (Designer BOM → Supply Request, Supply Request → Dispatch) cut typing and show the data handoff between actors.
- **Pending-count badges** on tab labels make it obvious at a glance what each role has to do next.
- **Blockchain Ledger filters** let you pivot from "here is the whole chain" to "here are only the transport events" during audit scenarios.
- **Reset Demo** (login page) wipes state cleanly between rehearsals or between class sessions.

### Why Blockchain for Supply Chain?
- **Transparency:** Every participant sees the same immutable ledger
- **Traceability:** Each part can be traced from supplier → transporter → warehouse → manufacturer → customer
- **Trust:** No single party can alter transaction history — SHA-256 hash chain ensures integrity
- **Auditability:** XML documents provide detailed, structured records for each transaction

### System Architecture Highlights
- **6 Roles** with role-based dashboards
- **9 Transaction Types** covering the full supply chain lifecycle
- **XML Documents** for structured, auditable business records
- **SHA-256 Hash Chain** linking every block to its predecessor
- **Off-chain Request Board** for mutable status tracking (PENDING → ACCEPTED → IN_TRANSIT → STORED → COMPLETED)
- **On-chain Blockchain** for immutable transaction history

### Flow Summary
```
Customer → Manufacturer → Designer → Manufacturer → Supplier → Transporter → Warehouse → Manufacturer → Customer
   |            |             |            |             |            |             |            |            |
 Request     Accept       Design +     Request       Dispatch     Confirm       Record       Send       Approve
 Machine     Order          BOM        Supply        Parts       Shipment      Receipt    Prototype   Prototype
```
