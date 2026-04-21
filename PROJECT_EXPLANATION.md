# CMPT672 — Blockchain-Based Supply Chain Management System
## Complete Project Explanation (Presentation Guide)

---

## Table of Contents

1. [What the Project Does](#1-what-the-project-does)
2. [The Six Actors (Roles)](#2-the-six-actors-roles)
3. [Blockchain Fundamentals — How This Project Uses Them](#3-blockchain-fundamentals)
   - Genesis Block
   - What Is a Block?
   - Hashing (SHA-256)
   - The Chain (Linking Blocks)
   - The Ledger
   - Immutability & Tamper Detection
4. [How a Transaction Flows Through the System](#4-how-a-transaction-flows-through-the-system)
5. [XML Transactions — The Data Inside Each Block](#5-xml-transactions)
6. [The Request Board — Off-Chain State](#6-the-request-board)
7. [Data Storage — What Lives on Disk](#7-data-storage)
8. [The Web Interface (Streamlit)](#8-the-web-interface)
9. [Full End-to-End Example](#9-full-end-to-end-example)
10. [Key Design Decisions & Limitations](#10-key-design-decisions--limitations)
11. [Glossary](#11-glossary)

---

## 1. What the Project Does

This system simulates how a **blockchain can be used to track every step of a manufacturing supply chain** — from a customer placing an order all the way through design, parts procurement, shipping, and warehouse storage.

Every time an actor in the supply chain takes an action (placing an order, dispatching parts, confirming a shipment, etc.), that action is:

1. Encoded as a structured **XML document**
2. Wrapped in a **block** and appended to the **blockchain**
3. Recorded on the **shared request board** so other actors can see and respond to it

The result is a tamper-proof, auditable history of every supply chain event — no single party can go back and change what happened.

---

## 2. The Six Actors (Roles)

Each user in the system represents a company or department in a real manufacturing supply chain.

| Role | Username | Person | What They Do |
|---|---|---|---|
| **Customer** | `customer1` | Alice Johnson | Places orders for machines, approves or rejects prototypes |
| **Manufacturer** | `manufacturer1` | Bob Smith | Accepts orders, coordinates design & parts, builds and sends prototypes |
| **Designer** | `designer1` | Carol White | Receives design requests, produces CAD notes and a Bill of Materials |
| **Supplier** | `supplier1` | David Brown | Receives parts requests, dispatches components with invoice numbers |
| **Transporter** | `transporter1` | Eve Davis | Picks up cargo, confirms shipments, generates tracking numbers |
| **Warehouse** | `warehouse1` | Frank Miller | Receives delivered goods and records warehouse receipts |

All accounts use the password `pass123`. In a real system, passwords would be hashed (e.g. with bcrypt) — the project stores them in plain text as an academic simplification.

---

## 3. Blockchain Fundamentals

### What Is a Block?

A **block** is a single record in the chain. Think of it as one row in a spreadsheet that can never be edited. Every block in this project contains five fields:

```
┌────────────────────────────────────────────────┐
│  index         → sequential number (0, 1, 2…) │
│  timestamp     → exact date/time created       │
│  data          → the XML transaction string    │
│  previous_hash → fingerprint of the block      │
│                  that came before this one     │
│  hash          → fingerprint of THIS block     │
└────────────────────────────────────────────────┘
```

In code ([blockchain.py:29-34](supply_chain/blockchain.py#L29-L34)):

```python
class Block:
    def __init__(self, index, timestamp, data, previous_hash):
        self.index         = index
        self.timestamp     = timestamp
        self.data          = data           # XML transaction string
        self.previous_hash = previous_hash
        self.hash          = self.compute_hash()
```

---

### The Genesis Block

The **genesis block** is block #0 — the very first block in the chain. It is special because:

- It has no real predecessor, so its `previous_hash` is simply `"0"` (a placeholder)
- Its `data` field is not a transaction but a plain message: `"Genesis Block — Supply Chain Blockchain Initialized"`
- It is created automatically the very first time the system starts up, if no saved chain exists

```
Block #0 (Genesis)
  index         : 0
  timestamp     : 2024-01-01 10:00:00
  data          : "Genesis Block — Supply Chain Blockchain Initialized"
  previous_hash : "0"          ← no real parent
  hash          : "a3f9c2..."   ← fingerprint of the above fields
```

In code ([blockchain.py:160-168](supply_chain/blockchain.py#L160-L168)):

```python
def _create_genesis_block(self):
    genesis = Block(
        index=0,
        timestamp=str(datetime.now()),
        data="Genesis Block — Supply Chain Blockchain Initialized",
        previous_hash="0",
    )
    self.chain.append(genesis)
    self._save_chain()
```

**Why does it matter?** The genesis block anchors the entire chain. Every subsequent block traces its lineage back to it. If there is no genesis block, there is no chain.

---

### Hashing (SHA-256)

A **hash** is a fixed-length fingerprint of data. SHA-256 always produces a 64-character hexadecimal string, regardless of how long the input is.

Key properties:
- **Deterministic** — the same input always gives the same hash
- **One-way** — you cannot reverse a hash to get the original data
- **Avalanche effect** — changing even one character completely changes the hash

Example:
```
Input : "Hello"         → Hash: 185f8db32...
Input : "hello"         → Hash: 2cf24dba5...  (totally different!)
```

In this project, each block's hash is computed from all four of its core fields combined ([blockchain.py:38-53](supply_chain/blockchain.py#L38-L53)):

```python
def compute_hash(self) -> str:
    payload = json.dumps({
        "index":         self.index,
        "timestamp":     self.timestamp,
        "data":          self.data,
        "previous_hash": self.previous_hash,
    }, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
```

`sort_keys=True` ensures the JSON is always serialised in the same order, so the hash is consistent across machines.

---

### The Chain — Linking Blocks Together

Each block stores the **hash of the block before it** in its `previous_hash` field. This creates a chain:

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Block #0    │     │  Block #1    │     │  Block #2    │
│  (Genesis)   │     │              │     │              │
│              │     │ prev_hash    │     │ prev_hash    │
│  hash: a3f9  │────▶│  = "a3f9"   │     │  = "7d2e"   │
│              │     │  hash: 7d2e  │────▶│  hash: f1c8  │
└──────────────┘     └──────────────┘     └──────────────┘
```

**Why does this matter?** If someone tries to change the data in Block #1, its hash changes. But Block #2 still holds the OLD hash of Block #1 in its `previous_hash` — the chain breaks. This is how tampering is detected.

---

### The Ledger

The **ledger** is the full blockchain — the complete, ordered list of every block from genesis to the most recent transaction. In this project it is:

- Stored in memory as a Python list of `Block` objects
- Persisted to disk at `supply_chain/data/blockchain.json` after every new block is added
- Viewable in the web app under the **Blockchain Ledger** tab (available from every role's dashboard)

The ledger is **append-only** — blocks are only ever added, never removed or changed. This mirrors how real blockchains work.

---

### Immutability & Tamper Detection

The system can verify that the ledger has not been tampered with at any time. The `is_valid()` method checks two things for every block in the chain ([blockchain.py:129-143](supply_chain/blockchain.py#L129-L143)):

1. **Hash integrity** — recompute the block's hash from its fields and check it matches the stored hash
2. **Chain linkage** — check that `current_block.previous_hash == previous_block.hash`

```python
def is_valid(self) -> bool:
    for i in range(1, len(self.chain)):
        curr = self.chain[i]
        prev = self.chain[i - 1]
        if curr.hash != curr.compute_hash():   # Was data altered?
            return False
        if curr.previous_hash != prev.hash:    # Was the chain broken?
            return False
    return True
```

If both checks pass for every block, the chain reports **"Valid"**. If any block was edited — even a single character — it reports **"TAMPERED"**.

The Blockchain Ledger tab in the UI shows this status live, displayed as a green "Chain integrity verified" message or a red error banner.

---

## 4. How a Transaction Flows Through the System

When any actor submits an action through the web interface, three things happen in sequence:

```
User clicks Submit
        │
        ▼
1. XML Document Created
   (xml_handler.py generates a structured XML string
    describing the transaction — who, what, when)
        │
        ▼
2. Block Added to Blockchain
   (blockchain.py wraps the XML in a new Block,
    computes its hash, appends it to the chain,
    saves the updated chain to blockchain.json)
        │
        ▼
3. Request Record Added to Board
   (data_manager.py saves a summary record to
    requests.json so other roles can see and
    respond to the action)
```

Example — Customer requests a machine (from [streamlit_app.py:293-301](supply_chain/streamlit_app.py#L293-L301)):

```python
bc = get_bc()
rid, xml, path = create_machine_request(
    user["username"], machine_type, str(quantity), notes)
block = bc.add_block(xml)          # Step 2 — into the blockchain
add_request(rid, "REQUEST_MACHINE", ...)  # Step 3 — onto the board
```

---

## 5. XML Transactions

**Why XML?** XML provides a human-readable, self-describing format for structured data. Each transaction type has a standard schema with a `<Header>` (metadata) and a `<Body>` (transaction-specific data).

### Standard Header

Every transaction XML includes the same header fields:

```xml
<Header>
  <TransactionID>550e8400-e29b-41d4-a716-...</TransactionID>
  <Type>REQUEST_MACHINE</Type>
  <FromUser>customer1</FromUser>
  <FromRole>Customer</FromRole>
  <ToRole>Manufacturer</ToRole>
  <Timestamp>2024-04-15 10:23:45.123456</Timestamp>
</Header>
```

### Transaction Types

There are 11 transaction types, each representing one step in the supply chain:

| Type | Direction | Triggered By |
|---|---|---|
| `REQUEST_MACHINE` | Customer → Manufacturer | Customer submits a machine order |
| `QUOTE` | Manufacturer → Customer | Manufacturer sends a price quote |
| `REQUEST_PROTOTYPE` | Customer ↔ Manufacturer | Either party requests/sends a prototype |
| `REQUEST_DESIGN` | Manufacturer → Designer | Manufacturer asks for a design |
| `SEND_DESIGN` | Designer → Manufacturer | Designer returns design + Bill of Materials |
| `REQUEST_SUPPLY` | Manufacturer → Supplier | Manufacturer requests parts |
| `SEND_SUPPLY` | Supplier → Manufacturer | Supplier dispatches parts with invoice numbers |
| `REQUEST_TRANSPORTATION` | Supplier/Manufacturer → Transporter | Either party requests shipping |
| `CONFIRM_SHIPMENT` | Transporter → All | Transporter confirms cargo is in transit |
| `WAREHOUSE_RECEIPT` | Warehouse → All | Warehouse logs arrival of goods |
| `DISPATCH_TO_CUSTOMER` | Warehouse → Customer | Warehouse dispatches stored goods to customer |

### Example: Machine Request XML

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Transaction>
  <Header>
    <TransactionID>550e8400-e29b-41d4-a716-446655440000</TransactionID>
    <Type>REQUEST_MACHINE</Type>
    <FromUser>customer1</FromUser>
    <FromRole>Customer</FromRole>
    <ToRole>Manufacturer</ToRole>
    <Timestamp>2024-04-15 10:23:45</Timestamp>
  </Header>
  <Body>
    <MachineType>CNC Milling Machine</MachineType>
    <Quantity>2</Quantity>
    <SpecialNotes>Must support 5-axis operation</SpecialNotes>
    <Status>PENDING</Status>
  </Body>
</Transaction>
```

### Example: Design Response XML (with Bill of Materials)

```xml
<Transaction>
  <Header>
    <Type>SEND_DESIGN</Type>
    <FromRole>Designer</FromRole>
    <ToRole>Manufacturer</ToRole>
    ...
  </Header>
  <Body>
    <RequestReference>550e8400-...</RequestReference>
    <BillOfMaterials>
      <Part>
        <PartName>Steel Frame</PartName>
        <Quantity>2</Quantity>
        <Material>Stainless Steel</Material>
      </Part>
      <Part>
        <PartName>Servo Motor</PartName>
        <Quantity>5</Quantity>
        <Material>Aluminium Alloy</Material>
      </Part>
    </BillOfMaterials>
    <CADNotes>Frame uses 6mm plate; motor mounts are pre-drilled</CADNotes>
    <Status>COMPLETED</Status>
  </Body>
</Transaction>
```

Each XML file is also saved individually to `data/transactions/` as a `.xml` file (e.g. `REQ_MACHINE_550e8400.xml`) for external auditability.

---

## 6. The Request Board

The blockchain is immutable and append-only — you can read it, but you cannot update a block's status. So the system maintains a **separate, mutable off-chain record** in `data/requests.json` called the **request board**.

Think of it as a shared whiteboard all actors can read and write to. Each record on the board looks like this:

```json
{
  "id":          "550e8400-e29b-41d4-a716-446655440000",
  "type":        "REQUEST_MACHINE",
  "from_user":   "customer1",
  "from_role":   "Customer",
  "to_role":     "Manufacturer",
  "status":      "ACCEPTED",
  "created_at":  "2024-04-15 10:23:45",
  "updated_at":  "2024-04-15 10:31:02",
  "data":        { "machine_type": "CNC Milling Machine", "quantity": "2" },
  "xml_path":    "data/transactions/REQ_MACHINE_550e8400.xml",
  "block_index": 3,
  "responses":   [
    { "note": "Accepted by Bob Smith", "timestamp": "2024-04-15 10:31:02" }
  ]
}
```

Key fields:
- **`status`** — can be updated by the receiving party (PENDING → ACCEPTED → COMPLETED / REJECTED / IN_TRANSIT)
- **`block_index`** — links the board record back to the exact block in the blockchain
- **`responses`** — a log of notes added when the status changes

The separation is intentional: the blockchain provides the **immutable audit trail**, while the request board provides the **live operational view** needed for actors to respond to each other.

---

## 7. Data Storage

All data lives inside `supply_chain/data/`:

```
supply_chain/data/
├── users.json          ← user accounts and roles
├── blockchain.json     ← the full blockchain (every block)
├── requests.json       ← the mutable request board
└── transactions/       ← individual XML files, one per transaction
    ├── REQ_MACHINE_550e8400.xml
    ├── REQ_DESIGN_a1b2c3d4.xml
    ├── SUPPLY_RESP_f9e8d7c6.xml
    └── ...
```

### blockchain.json structure

```json
[
  {
    "index": 0,
    "timestamp": "2024-04-15 10:00:00",
    "data": "Genesis Block — Supply Chain Blockchain Initialized",
    "previous_hash": "0",
    "hash": "a3f9c2d1..."
  },
  {
    "index": 1,
    "timestamp": "2024-04-15 10:23:45",
    "data": "<Transaction><Header>...</Header><Body>...</Body></Transaction>",
    "previous_hash": "a3f9c2d1...",
    "hash": "7d2e5f8b..."
  }
]
```

The file is completely rewritten every time a new block is added (not appended) to ensure consistency.

---

## 8. The Web Interface

The web application is built with **Streamlit**, a Python library that turns Python scripts into interactive web pages with no HTML/CSS/JavaScript required.

### Session State

Streamlit is stateless by nature (each interaction re-runs the script). The system uses `st.session_state` to persist the logged-in user and the blockchain instance across interactions:

```python
st.session_state.user       # the currently logged-in user dict
st.session_state.blockchain # the shared Blockchain instance
```

### Role-Based Dashboards

After login, each user is routed to a dashboard specific to their role:

```python
ROLE_DASHBOARDS = {
    "Customer":     customer_dashboard,
    "Manufacturer": manufacturer_dashboard,
    "Designer":     designer_dashboard,
    "Supplier":     supplier_dashboard,
    "Transporter":  transporter_dashboard,
    "Warehouse":    warehouse_dashboard,
}
```

Each dashboard exposes only the actions relevant to that role (e.g. the Customer cannot see the Supply Request form).

### Blockchain Ledger Tab

Every dashboard includes a **Blockchain Ledger** tab showing:
- Total blocks in the chain
- Chain integrity status (Valid / TAMPERED)
- Each block expandable to show its index, timestamp, hashes, and full XML content
- The genesis block is labelled separately and shows its initialization message

---

## 9. Full End-to-End Example

Here is the complete lifecycle of one machine order through all steps, and what happens inside the system at each step:

| Step | Actor | Action | Blockchain Event |
|---|---|---|---|
| 1 | Customer | Requests a CNC Milling Machine | Block #1 added: `REQUEST_MACHINE` XML |
| 2 | Manufacturer | Accepts the order | Request board status updated to ACCEPTED (no new block — status changes are off-chain) |
| 3 | Manufacturer | Sends a price quote to Customer | Block #2 added: `QUOTE` XML (auto-generated quote number) |
| 4 | Customer | Accepts the quote | Request board status updated to ACCEPTED |
| 5 | Manufacturer | Requests a design from Designer | Block #3 added: `REQUEST_DESIGN` XML |
| 6 | Designer | Sends design + Bill of Materials | Block #4 added: `SEND_DESIGN` XML with BOM |
| 7 | Manufacturer | Requests parts from Supplier | Block #5 added: `REQUEST_SUPPLY` XML |
| 8 | Supplier | Dispatches parts with invoice numbers | Block #6 added: `SEND_SUPPLY` XML (auto-generated invoice numbers embedded) |
| 9 | Supplier | Requests transportation | Block #7 added: `REQUEST_TRANSPORTATION` XML |
| 10 | Transporter | Confirms shipment (auto-generates tracking number) | Block #8 added: `CONFIRM_SHIPMENT` XML |
| 11 | Warehouse | Records arrival of goods | Block #9 added: `WAREHOUSE_RECEIPT` XML |
| 12 | Warehouse | Dispatches stored goods to Customer | Block #10 added: `DISPATCH_TO_CUSTOMER` XML (auto-generated dispatch number) |
| 13 | Manufacturer | Sends prototype to Customer | Block #11 added: `REQUEST_PROTOTYPE` XML |
| 14 | Customer | Approves prototype | Request board status updated to COMPLETED |
| 15 | Anyone | Views Blockchain Ledger | All 12 blocks (Genesis + 11 transactions) displayed; integrity = Valid |

At the end, the blockchain contains 12 blocks. Each one is permanently linked to the previous, forming a complete, tamper-evident audit trail of the entire supply chain event.

---

## 10. Key Design Decisions & Limitations

### What This Project Does Well

- **Append-only ledger** — once a transaction is recorded, it cannot be silently changed
- **Hash-linked chain** — tampering with any block is immediately detectable
- **Structured XML payloads** — every transaction type has a consistent, human-readable schema
- **Role separation** — each actor only sees and does what their role permits
- **Persistence** — the chain survives restarts; data is loaded from disk on startup

### Academic Simplifications (Not Production-Ready)

| Simplification | What a Real System Would Do |
|---|---|
| Single-node blockchain (one file on disk) | Distributed across many nodes; consensus required (e.g. Proof of Work, Proof of Stake) |
| Plain-text passwords in `users.json` | Salted password hashing (bcrypt, Argon2) |
| Status updates are off-chain | In a real blockchain system, status changes would also be on-chain transactions |
| No digital signatures | Real blockchain transactions are signed with private keys to prove identity |
| No network layer | All actors share the same machine; a real system runs over a network |
| `requests.json` as a shared "database" | A real system would use a proper database with access controls |

---

## 11. Glossary

| Term | Definition |
|---|---|
| **Block** | A single record in the blockchain, containing a transaction and cryptographic links to its neighbours |
| **Genesis Block** | The first block in any blockchain (index 0). Has no real predecessor; its `previous_hash` is `"0"` |
| **Hash / SHA-256** | A one-way cryptographic function that converts any data into a fixed 64-character fingerprint |
| **Previous Hash** | A field in each block that stores the hash of the block before it, forming the chain |
| **Ledger** | The complete, ordered list of all blocks — the full transaction history |
| **Immutability** | Property of the blockchain meaning past records cannot be altered without detection |
| **Tamper Detection** | The system's ability to notice if any block's data has been modified, by recomputing hashes |
| **XML** | Extensible Markup Language — the structured data format used for each supply chain transaction |
| **Bill of Materials (BOM)** | A list of parts, quantities, and materials required to manufacture a product |
| **Request Board** | The mutable off-chain store (`requests.json`) that tracks the live status of each transaction |
| **Session State** | Streamlit's mechanism for persisting data (like the logged-in user) across page interactions |
| **Append-Only** | Data structure property where records can only be added, never removed or changed |
| **Invoice Number** | Auto-generated identifier (e.g. `INV-A3F9C2`) attached to each part dispatched by the Supplier |
| **Tracking Number** | Auto-generated identifier (e.g. `TRK-7D2E5F8B`) assigned by the Transporter when confirming a shipment |
| **Quote Number** | Auto-generated identifier (e.g. `QT-A3F2C1`) assigned to a price quote sent by the Manufacturer |
| **Dispatch Number** | Auto-generated identifier (e.g. `DISP-B7E3A2`) assigned when the Warehouse dispatches goods to the Customer |
