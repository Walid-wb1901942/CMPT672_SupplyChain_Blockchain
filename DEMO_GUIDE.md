# Blockchain-Based Supply Chain Management System — Demo Guide
## CMPT672 Presentation Script

---

## Prerequisites

- **Python 3.9 or higher** — verify with `python --version`
- Install dependencies: `pip install -r requirements.txt`

---

## Quick Start

### Launch the Web GUI

```bash
cd supply_chain
python -m streamlit run streamlit_app.py
```

A browser window opens at `http://localhost:8501`.

> If the browser does not open, copy the URL from the terminal and paste it into your browser.

### Alternative: Command-Line Interface

```bash
cd supply_chain
python main.py
```

---

## Default Login Credentials

All accounts share the password **`pass123`**.

| Username         | Role           | Name           |
|------------------|----------------|----------------|
| `customer1`      | Customer       | Alice Johnson  |
| `manufacturer1`  | Manufacturer   | Bob Smith      |
| `designer1`      | Designer       | Carol White    |
| `supplier1`      | Supplier       | David Brown    |
| `transporter1`   | Transporter    | Eve Davis      |
| `warehouse1`     | Warehouse      | Frank Miller   |

---

## Resetting the Demo

To start fresh before a demo run, open the **"Admin: Reset Demo"** expander on the login page, tick the confirmation box, and click **"Reset Demo"**. This clears all requests, XML files, and the blockchain (keeping user accounts), leaving a single Genesis block.

Alternatively, run from the terminal:

```bash
cd supply_chain
python reset_data.py
```

---

## Full Demo Walkthrough

Follow these steps in order. Each step indicates which user to log in as.

---

### Step 1 — Customer Places an Order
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

### Step 2 — Manufacturer Accepts the Order
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Pending Machine Requests (1)"** tab — the count badge shows pending work
2. See Alice's machine request with details
3. Click **"Accept Request"** — status changes to **ACCEPTED**
4. **Stay logged in** for the next step

---

### Step 3 — Manufacturer Sends a Price Quote
**Still logged in as:** `manufacturer1`

1. Go to **"Send Quote"** tab
2. Select the accepted machine from the **Machine Reference** dropdown
3. Fill in:
   - **Estimated Price:** `$85,000`
   - **Lead Time (days):** `45`
   - **Notes:** `Price includes installation and 1-year warranty.`
4. Click **"Send Quote"**
5. Note the auto-generated Quote Number (e.g., `QT-A3F2C1`)
6. **Logout**

---

### Step 4 — Customer Reviews the Quote
**Login as:** `customer1` (Alice Johnson — Customer)

1. Go to **"Review Quote (1)"** tab
2. See the incoming quote with price and lead time
3. Click **"Accept Quote"** — status changes to **ACCEPTED**
4. **Logout**

---

### Step 5 — Manufacturer Requests a Design
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Request Design"** tab
2. The **Machine Reference** is a dropdown of accepted machine orders — pick `CNC Milling Machine — qty 2 (#…)`
3. Fill in **Specifications:** `5-axis capability, titanium alloy compatible, tolerance ±0.001mm, automated tool changer with 30+ slots, coolant system for high-temp machining`
4. Click **"Send Design Request"**
5. Note the Block number — permanently on the blockchain
6. **Logout**

---

### Step 6 — Designer Creates the Design + BOM
**Login as:** `designer1` (Carol White — Designer)

1. Go to **"Design Requests (1)"** tab — see the incoming request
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
7. A **Visual Design Document** appears showing Document ID, designer name, date, block number, CAD notes, and the full BOM table
8. **Talking point:** This document is immutable proof the design was recorded on-chain. The BOM automatically feeds the Manufacturer's next step.
9. **Logout**

---

### Step 7 — Manufacturer Requests Supplies
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Request Supply"** tab
2. Pick the machine from the **Machine Reference** dropdown
3. **The parts grid pre-fills from the Designer's BOM** — a blue banner confirms it. Adjust quantities:

   | # | Part Name | Qty |
   |---|-----------|-----|
   | 1 | Main Frame Assembly | 2 |
   | 2 | 5-Axis Spindle Head | 2 |
   | 3 | Linear Guide Rails | 12 |

4. Click **"Send Supply Request"**
5. **Logout**

---

### Step 8 — Supplier Dispatches Parts
**Login as:** `supplier1` (David Brown — Supplier)

1. Go to **"Supply Requests (1)"** tab — see the incoming request
2. Go to **"Send Supplies"** tab
3. Select the pending supply request from the dropdown
4. **The parts grid pre-fills with exactly what the Manufacturer ordered** — adjust only if partially dispatching
5. Click **"Dispatch Supplies"**
6. Invoice numbers are auto-generated in the XML document
7. **Stay logged in** for the next step

---

### Step 9 — Supplier Requests Transportation
**Still logged in as:** `supplier1`

1. Go to **"Request Transportation"** tab
2. The **Cargo Description** is pre-filled from your most recent dispatch
3. Fill in:
   - **Origin:** `Supplier Warehouse, Vancouver, BC`
   - **Destination:** `Manufacturing Plant, Burnaby, BC`
   - **Shipping Conditions:** `Fragile — Handle with care. Climate controlled.`
4. Click **"Request Transport"**
5. **Logout**

---

### Step 10 — Transporter Confirms Shipment
**Login as:** `transporter1` (Eve Davis — Transporter)

1. Go to **"Transportation Requests (1)"** tab — see the shipping request
2. Go to **"Confirm Shipment"** tab
3. Select the pending request from the dropdown
4. **Estimated Arrival Date** defaults to 3 days out (past dates are rejected)
5. Click **"Confirm Shipment"**
6. Note the auto-generated **Tracking Number** (e.g., `TRK-7D2E5F8B`)
7. **Logout**

---

### Step 11 — Warehouse Records Receipt
**Login as:** `warehouse1` (Frank Miller — Warehouse)

The warehouse is the physical receiving point for in-transit goods. When a shipment arrives, the warehouse logs the receipt — this closes the chain of custody and marks the shipment as stored.

1. Go to **"Record Incoming Shipment (1)"** tab — the count shows shipments awaiting arrival
2. Go to **"Record Receipt"** tab
3. Pick the **Incoming Shipment** from the dropdown — cargo description pre-fills from the shipment record
4. Fill in:
   - **Quantity:** `16` (total parts: 2 + 2 + 12)
   - **Storage Location:** `Bay A-12, Rack 3`
5. Click **"Record Receipt"** — the transport request is automatically marked **STORED** on the blockchain
6. Go to **"Warehouse Receipts"** tab — see the receipt with auto-generated receipt number

---

### Step 12 — Warehouse Dispatches to Customer
**Still logged in as:** `warehouse1`

1. Go to **"Dispatch to Customer"** tab
2. Select the stored goods from the dropdown (the receipt recorded in the previous step)
3. Fill in:
   - **Quantity:** `16`
   - **Customer Reference:** `customer1`
   - **Dispatch Notes:** `Final delivery — CNC machine components for Alice Johnson.`
4. Click **"Dispatch to Customer"**
5. Note the auto-generated **Dispatch Number** (e.g., `DISP-B7E3A2`)
6. **Logout**

---

### Step 13 — Manufacturer Sends Prototype
**Login as:** `manufacturer1` (Bob Smith — Manufacturer)

1. Go to **"Send Prototype"** tab
2. Pick the machine from the **Machine Reference** dropdown
3. Fill in **Prototype Details:** `Fully assembled 5-axis CNC prototype. Passed internal QA: spindle RPM test, axis calibration, coolant flow test. Ready for customer review.`
4. Click **"Send Prototype"**
5. **Logout**

---

### Step 14 — Customer Approves Prototype
**Login as:** `customer1` (Alice Johnson — Customer)

1. Go to **"Approve / Reject Prototype (1)"** tab
2. See the prototype from the Manufacturer with details and prototype image
3. Click **"Approve"**
4. Status changes to **COMPLETED**
5. Go to **"My Requests"** tab — see the full history of all your requests

---

### Step 15 — Verify Blockchain Integrity
**From any user's dashboard (or the login page):**

1. Go to **"Blockchain Ledger"** tab
2. Observe:
   - **Total Blocks:** Should be ~14 (Genesis + 13 transactions)
   - **Chain Integrity:** Shows **"Valid"** with green success message
   - **Each block** is expandable showing the full XML transaction
3. Use the filters:
   - **"Filter by type"** dropdown — isolate only `SEND_SUPPLY` or `QUOTE` blocks
   - **"Search blocks"** — type a username or machine name to trace a specific actor
4. **Talking point:** Every transaction from every role is permanently recorded. No single party can alter the history — the SHA-256 hash chain ensures tamper detection.

---

## Presentation Talking Points

### UX Conveniences to Highlight
- **Machine Reference dropdowns** tie every downstream request to a real, accepted machine order
- **Auto-prefilled parts grids** (Designer BOM → Supply Request, Supply Request → Dispatch) show the data handoff between actors
- **Pending-count badges** on tab labels make it immediately obvious what each role must do next
- **Blockchain Ledger filters** let you pivot from "here is the whole chain" to "here are only the transport events" during audit scenarios
- **Reset Demo** on the login page wipes state cleanly between rehearsals

### Why Blockchain for Supply Chain?
- **Transparency:** Every participant sees the same immutable ledger
- **Traceability:** Each part traced from supplier → transporter → warehouse → manufacturer → customer
- **Trust:** No single party can alter transaction history — SHA-256 hash chain ensures integrity
- **Auditability:** XML documents provide detailed, structured records for each transaction

### System Architecture
- **6 Roles** with role-based dashboards: Customer, Manufacturer, Designer, Supplier, Transporter, Warehouse
- **11 Transaction Types** covering the full supply chain lifecycle
- **XML Documents** for structured, auditable business records
- **SHA-256 Hash Chain** linking every block to its predecessor
- **Off-chain Request Board** for mutable status tracking (PENDING → ACCEPTED → IN_TRANSIT → STORED → COMPLETED)
- **On-chain Blockchain** for immutable transaction history

### End-to-End Flow
```
Customer → Manufacturer → Customer → Manufacturer → Designer → Manufacturer → Supplier → Transporter → Warehouse → Manufacturer → Customer
   |            |            |            |             |            |             |            |             |            |            |
Request      Accept       Review       Request       Design +     Request       Dispatch    Confirm       Record     Send       Approve
Machine      Order        Quote        Design          BOM        Supply         Parts      Shipment      Receipt   Prototype  Prototype
                            |
                         Send Quote (Mfr→Cust)
```

---

## Project Structure

```
supply_chain/
├── streamlit_app.py      — Web GUI (Streamlit)
├── main.py               — CLI entry point
├── blockchain.py         — Block & Blockchain classes
├── auth.py               — User authentication
├── xml_handler.py        — XML transaction generators
├── data_manager.py       — Shared request board
├── utils.py              — CLI display helpers
├── customer_menu.py      — Customer CLI dashboard
├── manufacturer_menu.py  — Manufacturer CLI dashboard
├── designer_menu.py      — Designer CLI dashboard
├── supplier_menu.py      — Supplier CLI dashboard
├── transporter_menu.py   — Transporter CLI dashboard
├── warehouse_menu.py     — Warehouse CLI dashboard
├── reset_data.py         — Data reset utility
├── assets/               — Static assets (cnc_machine.png)
└── data/                 — Persisted data (auto-created)
    ├── users.json
    ├── blockchain.json
    ├── requests.json
    └── transactions/*.xml
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `streamlit: command not found` | Use `python -m streamlit run streamlit_app.py` instead |
| `ModuleNotFoundError: No module named 'streamlit'` | Run `pip install -r requirements.txt` |
| `python: command not found` | Try `python3` instead of `python` |
| Port 8501 already in use | Run `python -m streamlit run streamlit_app.py --server.port 8502` |
| Data looks stale in the GUI | Click the refresh button or reload the browser tab |
