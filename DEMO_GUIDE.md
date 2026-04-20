# Blockchain-Based Supply Chain Management System — Demo Guide

## Prerequisites

- **Python 3.9 or higher**
  - Download from [python.org](https://www.python.org/downloads/) if not installed
  - Verify by running: `python --version`

## Quick Start

### 1. Install Dependencies

Open a terminal in the project folder and run:

```bash
pip install -r requirements.txt
```

### 2. Launch the Web GUI (Streamlit)

```bash
cd supply_chain
python -m streamlit run streamlit_app.py
```

A browser window will open automatically at `http://localhost:8501`.

> If the browser does not open, copy the URL from the terminal and paste it into your browser.

### 3. Alternative: Command-Line Interface

If you prefer the terminal-based interface:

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

## Demo Walkthrough

Follow these steps in order to demonstrate the full supply chain workflow. Each step should be performed by logging in as the indicated role.

### Step 1 — Customer Places an Order

1. Log in as **customer1**
2. Go to **Request Machine**
3. Enter a machine type (e.g. `CNC Milling Machine`), quantity, and any notes
4. Submit the request

### Step 2 — Manufacturer Accepts the Order

1. Log out and log in as **manufacturer1**
2. Go to **Pending Machine Requests**
3. Accept the incoming request from the customer

### Step 3 — Manufacturer Requests a Design

1. Still logged in as **manufacturer1**
2. Go to **Request Design**
3. Enter the machine reference and specifications
4. Submit the design request to the Designer

### Step 4 — Designer Sends Design + Bill of Materials

1. Log out and log in as **designer1**
2. Go to **Send Design Response**
3. Select the pending design request
4. Add BOM items (e.g. `Steel Frame`, qty `2`, material `Stainless Steel`)
5. Submit the design

### Step 5 — Manufacturer Requests Supplies

1. Log out and log in as **manufacturer1**
2. Go to **Request Supply**
3. Enter the machine reference and the parts needed (from the BOM)
4. Submit the supply request

### Step 6 — Supplier Dispatches Parts

1. Log out and log in as **supplier1**
2. Go to **Send Supplies**
3. Select the pending supply request
4. Enter the parts being dispatched
5. Submit — invoice numbers are generated automatically

### Step 7 — Supplier Requests Transportation

1. Still logged in as **supplier1**
2. Go to **Request Transportation**
3. Enter cargo description, origin, and destination
4. Submit the transport request

### Step 8 — Transporter Confirms Shipment

1. Log out and log in as **transporter1**
2. Go to **Confirm Shipment**
3. Select the pending transport request
4. Set the estimated arrival date
5. Submit — a tracking number is generated automatically

### Step 9 — Manufacturer Sends Prototype

1. Log out and log in as **manufacturer1**
2. Go to **Send Prototype**
3. Enter the machine reference and prototype details
4. Submit the prototype to the customer

### Step 10 — Customer Approves the Prototype

1. Log out and log in as **customer1**
2. Go to **Approve / Reject Prototype**
3. Approve the incoming prototype

### Step 11 — Warehouse Records Receipt

The warehouse is the physical receiving point for in-transit goods. After the transporter confirms a shipment (Step 8), that shipment appears in the warehouse's queue with a tracking number and ETA. When the goods physically arrive, the warehouse logs the receipt and closes the chain of custody.

1. Log out and log in as **warehouse1**
2. Go to **Incoming Shipments** — confirm the in-transit shipment is listed with its tracking number
3. Go to **Record Receipt**
4. Select the in-transit shipment from the dropdown to link this receipt to it
5. Enter cargo description, quantity, and storage location (e.g. `Bay A-12`)
6. Submit — the shipment status updates to **STORED** on the blockchain, and a warehouse receipt block is added

### Step 12 — Verify the Blockchain

1. From any dashboard, go to the **Blockchain Ledger** tab
2. Confirm the chain shows all transactions in order
3. The integrity status should read **Valid**

---

## Resetting the Demo Data

To start fresh (clears the blockchain and all requests but keeps user accounts):

```bash
cd supply_chain
python reset_data.py
```

---

## Project Structure

```
supply_chain/
├── streamlit_app.py      ← Web GUI (Streamlit)
├── main.py               ← CLI entry point
├── blockchain.py          ← Block & Blockchain classes
├── auth.py                ← User authentication
├── xml_handler.py         ← XML transaction generators
├── data_manager.py        ← Shared request board
├── utils.py               ← CLI display helpers
├── customer_menu.py       ← Customer CLI dashboard
├── manufacturer_menu.py   ← Manufacturer CLI dashboard
├── designer_menu.py       ← Designer CLI dashboard
├── supplier_menu.py       ← Supplier CLI dashboard
├── transporter_menu.py    ← Transporter CLI dashboard
├── warehouse_menu.py      ← Warehouse CLI dashboard
├── reset_data.py          ← Data reset utility
└── data/                  ← Persisted data (auto-created)
    ├── users.json
    ├── blockchain.json
    ├── requests.json
    └── transactions/*.xml
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `streamlit: command not found` | Use `python -m streamlit run streamlit_app.py` instead |
| `ModuleNotFoundError: No module named 'streamlit'` | Run `pip install -r requirements.txt` |
| `python: command not found` | Try `python3` instead of `python` |
| Port 8501 already in use | Run `python -m streamlit run streamlit_app.py --server.port 8502` |
| Data looks stale in the GUI | Click the refresh button or reload the browser tab |
