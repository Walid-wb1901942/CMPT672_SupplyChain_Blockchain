# Blockchain-Based Supply Chain Management System
### CMPT672 — Technical Report

---

## 1. Introduction

Modern supply chains involve multiple independent actors — customers, manufacturers, designers, suppliers, transporters, and warehouses — who must exchange critical information (orders, invoices, designs, bills of materials) in a trustworthy and auditable way. Traditional centralised approaches create single points of failure and offer little transparency across organisational boundaries.

This project implements a **blockchain-based supply chain simulation** in Python that addresses these challenges by:

- Providing each actor with a dedicated dashboard for performing their role-specific tasks.
- Serialising every inter-actor transaction to a structured **XML document** saved to disk.
- Recording the hash and content of every XML document as an **immutable block** in a shared blockchain ledger, ensuring tamper-evidence and full audit traceability.

The system directly implements the scenario described in the project specification, covering all six actors and all six use cases shown in the UML use-case diagram.

---

## 2. System Architecture

The implementation follows the three-layer architecture defined in the project:

```
┌─────────────────────────────────────────────────────────┐
│  INTERFACE LAYER  (CLI menus per actor)                  │
│  customer_menu.py  │  manufacturer_menu.py  │  ...       │
├─────────────────────────────────────────────────────────┤
│  APPLICATION LAYER  (business logic)                     │
│  xml_handler.py  │  data_manager.py  │  auth.py          │
├─────────────────────────────────────────────────────────┤
│  BLOCKCHAIN INTEGRATION LAYER                            │
│  blockchain.py  →  data/blockchain.json                  │
│  Simulated DBs: APS, MES, PLM, CAD, ERP                 │
│  (modelled as XML files in data/transactions/)           │
└─────────────────────────────────────────────────────────┘
```

### 2.1 Interface Layer

Each supply chain actor is given a dedicated command-line dashboard (`*_menu.py`). A common utility module (`utils.py`) provides shared display and input-collection functions to ensure consistent UX across all dashboards.

### 2.2 Application Layer

| Module | Responsibility |
|---|---|
| `auth.py` | User login; credential lookup in `data/users.json` |
| `xml_handler.py` | Generates and saves XML for all 9 transaction types |
| `data_manager.py` | Shared request board persisted to `data/requests.json` |
| `utils.py` | Input prompts, display helpers, part/BOM collectors |

### 2.3 Blockchain Integration Layer

| File | Corresponds To |
|---|---|
| `data/blockchain.json` | Immutable chain of all transaction records |
| `data/transactions/*.xml` | APS, MES, PLM, CAD, ERP database entries (XML format) |
| `data/requests.json` | Supply-chain request board (status tracking) |

---

## 3. Supply Chain Actors and Functions

| Actor | Role | Key Actions |
|---|---|---|
| **Customer** | Places machine orders; approves prototypes | Request Machine, Request Prototype Review, Approve/Reject Prototype |
| **Manufacturer** | Orchestrates the whole chain | Accept Machine Requests, Request Design, Request Supply, Request Transportation, Send Prototype |
| **Designer** | Produces machine designs and BOMs | View Design Requests, Send Design Response with BOM |
| **Supplier** | Provides machine components | View Supply Requests, Send Supplies, Request Transportation |
| **Transporter** | Ships goods between actors | View Transportation Requests, Confirm Shipment |
| **Warehouse** | Stores and manages received goods | Record Incoming Shipment, View Receipts |

---

## 4. Use Case Descriptions

### UC1: Login
All actors authenticate via `auth.py`. Credentials are loaded from `data/users.json`, which is auto-seeded on first run with the six default accounts. The `login()` function returns the user's role, which determines which dashboard is presented.

### UC2: Request Machine
**Customer → Manufacturer.** The customer provides the machine type, quantity, and special notes. A `REQUEST_MACHINE` XML document is generated, saved to disk, and appended as a new block to the blockchain. The request appears in the Manufacturer's dashboard as a pending item.

### UC3: Request Design
**Manufacturer → Designer.** The manufacturer specifies a machine reference and technical specifications. A `REQUEST_DESIGN` XML document is generated and recorded on the blockchain. The Designer sees the request in their dashboard and responds with a `SEND_DESIGN` document that includes a full **Bill of Materials (BOM)** with part names, quantities, and materials.

### UC4: Request Supply
**Manufacturer → Supplier.** Based on the BOM received from the Designer, the Manufacturer sends a `REQUEST_SUPPLY` XML document listing the required parts. The Supplier responds with a `SEND_SUPPLY` document that includes auto-generated invoice numbers for each dispatched part.

### UC5: Request Transportation
**Supplier or Manufacturer → Transporter.** Either actor can initiate a `REQUEST_TRANSPORTATION` transaction specifying cargo, origin, destination, and shipping conditions. The Transporter confirms the shipment by generating a tracking number and estimated arrival date, recorded as a `CONFIRM_SHIPMENT` block.

### UC6: Request Prototype
**Manufacturer → Customer.** The Manufacturer sends a prototype for approval using `REQUEST_PROTOTYPE`. The Customer can then approve or reject it from their dashboard. The decision is recorded as a status update on the blockchain-tracked request.

---

## 5. Blockchain Design

### 5.1 Block Structure

Each block contains four fields that are hashed together:

```
Block {
  index          : int     — sequential position in the chain (0 = genesis)
  timestamp      : str     — ISO datetime of block creation
  data           : str     — full XML transaction document
  previous_hash  : str     — SHA-256 hash of the preceding block
  hash           : str     — SHA-256 hash of all four fields above
}
```

### 5.2 Hash Computation

The `compute_hash()` method serialises the four fields to JSON (`sort_keys=True` for determinism) and computes their SHA-256 digest:

```python
payload = json.dumps(
    {"index": …, "timestamp": …, "data": …, "previous_hash": …},
    sort_keys=True
)
return hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

### 5.3 Chain Integrity Verification

The `is_valid()` method walks the entire chain and performs two checks per block:

1. **Self-consistency:** recomputes the block's hash and compares it with the stored value. Any modification to a block's data changes its hash and fails this check.
2. **Linkage:** confirms that `block.previous_hash` equals the hash of the preceding block. Tampering with one block breaks the hash pointer of every subsequent block.

### 5.4 Persistence

After each `add_block()` call the complete chain is serialised to `data/blockchain.json`. On startup `Blockchain.__init__()` loads the file and restores all blocks. This means the ledger survives process restarts.

### 5.5 Genesis Block

Block #0 carries no transaction data. It is created automatically if `blockchain.json` is absent or empty. Its `previous_hash` field is the literal string `"0"`.

---

## 6. XML Transaction Format

All supply-chain messages are serialised as XML documents stored in `data/transactions/`. Every document shares a common `<Header>` element:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Transaction>
  <Header>
    <TransactionID>uuid-v4</TransactionID>
    <Type>REQUEST_MACHINE</Type>
    <FromUser>customer1</FromUser>
    <FromRole>Customer</FromRole>
    <ToRole>Manufacturer</ToRole>
    <Timestamp>2026-03-31 13:23:12</Timestamp>
  </Header>
  <Body>
    <!-- type-specific fields -->
  </Body>
</Transaction>
```

### 6.1 Transaction Types

| Type | Direction | Key Body Fields |
|---|---|---|
| `REQUEST_MACHINE` | Customer → Manufacturer | MachineType, Quantity, SpecialNotes |
| `REQUEST_PROTOTYPE` | Customer ↔ Manufacturer | MachineReference, Description |
| `REQUEST_DESIGN` | Manufacturer → Designer | MachineReference, Specifications |
| `SEND_DESIGN` | Designer → Manufacturer | BillOfMaterials (Part list + Material), CADNotes |
| `REQUEST_SUPPLY` | Manufacturer → Supplier | MachineReference, RequestedParts |
| `SEND_SUPPLY` | Supplier → Manufacturer | PartsSent (with InvoiceNumber per part) |
| `REQUEST_TRANSPORTATION` | Supplier/Manufacturer → Transporter | CargoDescription, Origin, Destination, ShippingConditions |
| `CONFIRM_SHIPMENT` | Transporter → All | TrackingNumber, EstimatedArrival |
| `WAREHOUSE_RECEIPT` | Warehouse → All | Cargo, Quantity, StorageLocation, ReceiptNumber |

### 6.2 Sample: Bill of Materials (SEND_DESIGN)

```xml
<BillOfMaterials>
  <Part>
    <PartName>Steel Frame</PartName>
    <Quantity>1</Quantity>
    <Material>Stainless Steel 304</Material>
  </Part>
  <Part>
    <PartName>Spindle Motor</PartName>
    <Quantity>1</Quantity>
    <Material>Alloy Steel</Material>
  </Part>
</BillOfMaterials>
```

---

## 7. Data Persistence

The system writes three categories of files to the `data/` directory:

| File / Directory | Format | Contents |
|---|---|---|
| `data/blockchain.json` | JSON array | Every block (index, timestamp, data, hashes) |
| `data/requests.json` | JSON array | Request board: status, actor metadata, XML path, block index |
| `data/transactions/*.xml` | XML | One file per transaction event |
| `data/users.json` | JSON | User credentials and roles |

The request board (`requests.json`) acts as the shared message bus: actor A writes a request, actor B reads and responds to it, and the status field (`PENDING → ACCEPTED → COMPLETED / REJECTED / IN_TRANSIT`) tracks progression through the workflow.

---

## 8. Running the System

### 8.1 Requirements

- Python 3.9 or later (no third-party packages required; only standard library modules)

### 8.2 Starting the Application

```bash
cd supply_chain/
python main.py
```

### 8.3 Default Credentials

All passwords are `pass123`.

| Username | Role |
|---|---|
| customer1 | Customer |
| manufacturer1 | Manufacturer |
| designer1 | Designer |
| supplier1 | Supplier |
| transporter1 | Transporter |
| warehouse1 | Warehouse |

### 8.4 Recommended Demo Walkthrough

Run the simulation with multiple terminal sessions (one per actor) or log in and out sequentially in a single terminal:

| Step | Actor | Action |
|---|---|---|
| 1 | Customer | Request Machine (e.g. "CNC Lathe", qty 3) |
| 2 | Manufacturer | View Pending Machine Requests → Accept |
| 3 | Manufacturer | Request Design (send specs to Designer) |
| 4 | Designer | View Design Requests → Send Design Response (enter BOM) |
| 5 | Manufacturer | Request Supply (send BOM parts list to Supplier) |
| 6 | Supplier | View Supply Requests → Send Supplies |
| 7 | Supplier | Request Transportation |
| 8 | Transporter | Confirm Shipment (auto-generates tracking number) |
| 9 | Manufacturer | Send Prototype to Customer |
| 10 | Customer | Approve/Reject Prototype |
| 11 | Warehouse | Record Incoming Shipment |
| Any | Any | View Blockchain Ledger at any time |

### 8.5 Resetting for a Fresh Demo

```bash
python reset_data.py
```

This deletes `blockchain.json`, `requests.json`, and all XML transaction files without removing user credentials.

---

## 9. How Blockchain Improves Trust and Information Sharing

The project's central research question is: *"How can blockchain technology influence companies' way of information sharing and resulting trust issues?"*

The system demonstrates four key properties:

1. **Immutability.** Once a transaction is written into a block and the block is added to the chain, altering the transaction data changes the block's hash and breaks the `previous_hash` link in every subsequent block. The `is_valid()` check immediately detects this.

2. **Transparency.** Every actor — regardless of role — can call "View Blockchain Ledger" and read the full transaction history. No single organisation controls the record.

3. **Traceability.** Each XML document is cross-referenced to a block index, and each request in `requests.json` records the block where it was written. An auditor can trace any machine from its original customer order through design, supply, transport, and warehouse receipt.

4. **Non-repudiation.** Because every transaction is signed with the actor's username and cryptographically chained, actors cannot deny having sent or accepted a request.

---

## 10. Project File Structure

```
supply_chain/
├── main.py               Entry point — main menu and login
├── blockchain.py         Block and Blockchain classes (SHA-256)
├── xml_handler.py        XML generators for all 9 transaction types
├── auth.py               User authentication
├── data_manager.py       Shared request board (requests.json)
├── utils.py              Shared CLI display / input helpers
├── customer_menu.py      Customer dashboard
├── manufacturer_menu.py  Manufacturer dashboard
├── designer_menu.py      Designer dashboard
├── supplier_menu.py      Supplier dashboard
├── transporter_menu.py   Transporter dashboard
├── warehouse_menu.py     Warehouse dashboard
├── reset_data.py         Utility to wipe simulation data
└── data/
    ├── users.json         User accounts (auto-created)
    ├── blockchain.json    Persistent blockchain ledger
    ├── requests.json      Inter-actor request board
    └── transactions/      One XML file per transaction event
```

---

## 11. Conclusion

This project demonstrates that a blockchain architecture — even a simple one built without a distributed network — can meaningfully improve trust and auditability in a multi-actor supply chain. Every information exchange (orders, designs, invoices, BOMs, shipment confirmations) becomes a permanent, tamper-evident record that all parties can inspect. The XML-based transaction format maps naturally onto the information flows described in the project specification (invoices, specifications, quotes, receipts, orders, bills of material) and can be extended to any additional document type without architectural changes.

The layered design (Interface → Application → Blockchain Integration) follows the high-level architecture slide from the project, and the six actor dashboards directly implement the use cases shown in the UML scenario diagram.
