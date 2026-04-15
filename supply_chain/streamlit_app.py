"""
streamlit_app.py
─────────────────────────────────────────────────────────────────────────────
Streamlit GUI for the Blockchain-Based Supply Chain Management System.

How to run
──────────
    cd supply_chain
    streamlit run streamlit_app.py
─────────────────────────────────────────────────────────────────────────────
"""

import os
import sys
import uuid

import streamlit as st

# ── Ensure supply_chain/ is on the Python path so sibling modules resolve ───
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
os.chdir(_HERE)

from auth import login
from blockchain import Blockchain
from xml_handler import (
    create_machine_request,
    create_prototype_request,
    create_design_request,
    create_design_response,
    create_supply_request,
    create_supply_response,
    create_transportation_request,
    create_shipment_confirmation,
    create_warehouse_receipt,
)
from data_manager import (
    add_request,
    get_all_requests,
    get_requests_by_user,
    get_requests_for_role,
    get_pending_for_role,
    update_request_status,
    find_request_by_prefix,
)

# ── Page config ─────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Supply Chain Blockchain",
    page_icon="\u26d3\ufe0f",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Ensure data dirs exist ──────────────────────────────────────────────────

os.makedirs(os.path.join("data", "transactions"), exist_ok=True)

# ── Session state defaults ──────────────────────────────────────────────────

if "user" not in st.session_state:
    st.session_state.user = None
if "blockchain" not in st.session_state:
    st.session_state.blockchain = Blockchain()


def get_bc() -> Blockchain:
    """Return the shared Blockchain instance, reloading from disk."""
    bc = st.session_state.blockchain
    bc._load_chain()
    if not bc.chain:
        bc._create_genesis_block()
    return bc


# ═══════════════════════════════════════════════════════════════════════════
#  COLOUR HELPERS
# ═══════════════════════════════════════════════════════════════════════════

ROLE_COLOURS = {
    "Customer": "#4A90D9",
    "Manufacturer": "#D97B4A",
    "Designer": "#8E44AD",
    "Supplier": "#27AE60",
    "Transporter": "#2C3E50",
    "Warehouse": "#C0392B",
}

STATUS_COLOURS = {
    "PENDING": "orange",
    "ACCEPTED": "blue",
    "COMPLETED": "green",
    "REJECTED": "red",
    "IN_TRANSIT": "violet",
    "DISPATCHED": "blue",
    "STORED": "green",
}


def status_badge(status: str) -> str:
    colour = STATUS_COLOURS.get(status, "gray")
    return f":{colour}[**{status}**]"


# ═══════════════════════════════════════════════════════════════════════════
#  SHARED WIDGETS
# ═══════════════════════════════════════════════════════════════════════════

def show_request_card(r: dict):
    """Render a single request as an expander card."""
    short_id = r["id"][:8]
    label = f"{r['type']}  |  `{short_id}...`  |  {status_badge(r['status'])}"
    with st.expander(label, expanded=False):
        c1, c2, c3 = st.columns(3)
        c1.markdown(f"**From:** {r['from_user']} ({r['from_role']})")
        c2.markdown(f"**To:** {r['to_role']}")
        c3.markdown(f"**Block:** #{r['block_index']}")

        data = r.get("data", {})
        if data:
            st.markdown("**Details:**")
            for k, v in data.items():
                st.markdown(f"- **{k}:** {v}")

        if r.get("responses"):
            st.markdown("**Responses:**")
            for resp in r["responses"]:
                st.info(f"{resp['note']}  \n*{resp['timestamp'][:19]}*")

        st.caption(f"Created: {r['created_at'][:19]}  |  Updated: {r['updated_at'][:19]}")


def show_blockchain_viewer():
    """Render the blockchain ledger."""
    bc = get_bc()
    valid = bc.is_valid()

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Blocks", len(bc.chain))
    col2.metric("Chain Integrity", "Valid" if valid else "TAMPERED")
    col3.metric("Latest Block", f"#{bc.chain[-1].index}" if bc.chain else "N/A")

    if not valid:
        st.error("CHAIN INTEGRITY BROKEN -- The blockchain has been tampered with!")
    else:
        st.success("Chain integrity verified -- all hashes are valid.")

    st.markdown("---")

    for block in reversed(bc.chain):
        is_genesis = block.index == 0
        title = "Genesis Block" if is_genesis else f"Block #{block.index}"
        with st.expander(title, expanded=(block.index == bc.chain[-1].index)):
            c1, c2 = st.columns(2)
            c1.code(f"Index:         {block.index}\nTimestamp:     {block.timestamp}", language=None)
            c2.code(f"Hash:          {block.hash}\nPrevious Hash: {block.previous_hash}", language=None)
            if not is_genesis:
                st.markdown("**Transaction XML:**")
                st.code(block.data, language="xml")
            else:
                st.info(block.data)


def show_request_list(requests: list, empty_msg: str = "No requests found."):
    if not requests:
        st.info(empty_msg)
        return
    for r in requests:
        show_request_card(r)


# ═══════════════════════════════════════════════════════════════════════════
#  LOGIN PAGE
# ═══════════════════════════════════════════════════════════════════════════

def login_page():
    st.markdown(
        """
        <div style="text-align:center; padding: 2rem 0 1rem 0;">
            <h1>Blockchain-Based Supply Chain Management</h1>
            <p style="color:gray;">CMPT672 -- Academic Simulation</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_left, col_mid, col_right = st.columns([1, 2, 1])
    with col_mid:
        st.markdown("### Login")
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                if not username or not password:
                    st.error("Please enter both username and password.")
                else:
                    user = login(username, password)
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error("Invalid credentials. Please try again.")

        with st.expander("Show Default Credentials"):
            st.markdown(
                """
                | Username | Role | Password |
                |----------|------|----------|
                | `customer1` | Customer | `pass123` |
                | `manufacturer1` | Manufacturer | `pass123` |
                | `designer1` | Designer | `pass123` |
                | `supplier1` | Supplier | `pass123` |
                | `transporter1` | Transporter | `pass123` |
                | `warehouse1` | Warehouse | `pass123` |
                """
            )

    # Public blockchain view
    st.markdown("---")
    with st.expander("View Public Blockchain Ledger"):
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  SIDEBAR (logged-in)
# ═══════════════════════════════════════════════════════════════════════════

def render_sidebar():
    user = st.session_state.user
    role = user["role"]
    colour = ROLE_COLOURS.get(role, "#888")

    st.sidebar.markdown(
        f"""
        <div style="
            background: linear-gradient(135deg, {colour}22, {colour}44);
            border-left: 4px solid {colour};
            padding: 1rem;
            border-radius: 0.5rem;
            margin-bottom: 1rem;
        ">
            <h3 style="margin:0;">{user['name']}</h3>
            <p style="margin:0; color: {colour}; font-weight: bold;">{role}</p>
            <p style="margin:0; font-size: 0.85em; color: gray;">@{user['username']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    bc = get_bc()
    st.sidebar.metric("Blockchain Blocks", len(bc.chain))
    st.sidebar.metric("Chain Valid", "Yes" if bc.is_valid() else "NO -- TAMPERED")

    st.sidebar.markdown("---")

    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════
#  CUSTOMER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def customer_dashboard():
    user = st.session_state.user
    st.title(f"Customer Dashboard")
    tabs = st.tabs([
        "Request Machine",
        "Request Prototype",
        "Approve / Reject Prototype",
        "My Requests",
        "Blockchain Ledger",
    ])

    # ── Tab 1: Request Machine ──────────────────────────────────────────
    with tabs[0]:
        st.subheader("Request a Machine")
        with st.form("request_machine_form"):
            machine_type = st.text_input("Machine Type", placeholder="e.g. CNC Milling Machine")
            quantity = st.number_input("Quantity", min_value=1, value=1)
            notes = st.text_area("Special Notes (optional)", placeholder="Any special requirements...")
            submitted = st.form_submit_button("Submit Request", use_container_width=True)

            if submitted:
                if not machine_type:
                    st.error("Machine type is required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_machine_request(
                        user["username"], machine_type, str(quantity), notes)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_MACHINE",
                                user["username"], "Customer", "Manufacturer",
                                {"machine_type": machine_type, "quantity": str(quantity), "notes": notes},
                                path, block.index)
                    st.success(f"Machine request submitted!  \nRequest ID: `{rid[:8]}...`  |  Block #{block.index}")

    # ── Tab 2: Request Prototype ────────────────────────────────────────
    with tabs[1]:
        st.subheader("Request Prototype Review")
        with st.form("request_prototype_form"):
            machine_ref = st.text_input("Machine Reference", placeholder="Machine type or order reference")
            description = st.text_area("Description / Notes (optional)")
            submitted = st.form_submit_button("Request Prototype", use_container_width=True)

            if submitted:
                if not machine_ref:
                    st.error("Machine reference is required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_prototype_request(
                        user["username"], "Customer", machine_ref, description)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_PROTOTYPE",
                                user["username"], "Customer", "Manufacturer",
                                {"machine_ref": machine_ref, "description": description},
                                path, block.index)
                    st.success(f"Prototype review requested!  Block #{block.index}")

    # ── Tab 3: Approve / Reject Prototype ───────────────────────────────
    with tabs[2]:
        st.subheader("Incoming Prototypes")
        protos = [r for r in get_requests_for_role("Customer")
                  if r["type"] == "REQUEST_PROTOTYPE" and r["status"] == "PENDING"]
        if not protos:
            st.info("No pending prototype approvals.")
        else:
            for r in protos:
                short_id = r["id"][:8]
                with st.container(border=True):
                    st.markdown(f"**Prototype** `{short_id}...` from **{r['from_user']}**")
                    data = r.get("data", {})
                    if data.get("machine_ref"):
                        st.markdown(f"Machine Ref: **{data['machine_ref']}**")
                    if data.get("description"):
                        st.markdown(f"Description: {data['description']}")

                    col_a, col_r = st.columns(2)
                    if col_a.button("Approve", key=f"approve_{r['id']}", use_container_width=True):
                        update_request_status(r["id"], "COMPLETED",
                                              f"Prototype approved by {user['name']}")
                        st.success("Prototype approved!")
                        st.rerun()
                    if col_r.button("Reject", key=f"reject_{r['id']}", use_container_width=True):
                        update_request_status(r["id"], "REJECTED",
                                              f"Prototype rejected by {user['name']}")
                        st.warning("Prototype rejected.")
                        st.rerun()

    # ── Tab 4: My Requests ──────────────────────────────────────────────
    with tabs[3]:
        st.subheader("My Requests")
        show_request_list(get_requests_by_user(user["username"]))

    # ── Tab 5: Blockchain ───────────────────────────────────────────────
    with tabs[4]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  MANUFACTURER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def manufacturer_dashboard():
    user = st.session_state.user
    st.title("Manufacturer Dashboard")
    tabs = st.tabs([
        "Pending Machine Requests",
        "Request Design",
        "Request Supply",
        "Request Transportation",
        "Send Prototype",
        "All Incoming",
        "Blockchain Ledger",
    ])

    # ── Tab 1: Pending Machine Requests ─────────────────────────────────
    with tabs[0]:
        st.subheader("Pending Machine Requests")
        reqs = [r for r in get_pending_for_role("Manufacturer")
                if r["type"] == "REQUEST_MACHINE"]
        if not reqs:
            st.info("No pending machine requests.")
        else:
            for r in reqs:
                short_id = r["id"][:8]
                with st.container(border=True):
                    data = r.get("data", {})
                    st.markdown(f"**Order** `{short_id}...` from **{r['from_user']}**")
                    st.markdown(f"Machine: **{data.get('machine_type', 'N/A')}** | Qty: **{data.get('quantity', '?')}**")
                    if data.get("notes"):
                        st.markdown(f"Notes: {data['notes']}")
                    if st.button("Accept Request", key=f"accept_{r['id']}", use_container_width=True):
                        update_request_status(r["id"], "ACCEPTED",
                                              f"Accepted by {user['name']}")
                        st.success(f"Request `{short_id}...` accepted!")
                        st.rerun()

    # ── Tab 2: Request Design ───────────────────────────────────────────
    with tabs[1]:
        st.subheader("Request Design from Designer")
        with st.form("request_design_form"):
            machine_ref = st.text_input("Machine Reference")
            specs = st.text_area("Specifications")
            submitted = st.form_submit_button("Send Design Request", use_container_width=True)

            if submitted:
                if not machine_ref:
                    st.error("Machine reference is required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_design_request(user["username"], machine_ref, specs)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_DESIGN",
                                user["username"], "Manufacturer", "Designer",
                                {"machine_ref": machine_ref, "specs": specs},
                                path, block.index)
                    st.success(f"Design request sent!  Request ID: `{rid[:8]}...`  |  Block #{block.index}")

    # ── Tab 3: Request Supply ───────────────────────────────────────────
    with tabs[2]:
        st.subheader("Request Supply from Supplier")
        with st.form("request_supply_form"):
            machine_ref = st.text_input("Machine Reference", key="supply_machine_ref")
            st.markdown("**Parts Required:**")
            num_parts = st.number_input("Number of parts", min_value=1, max_value=20, value=1, key="num_supply_parts")
            parts = []
            for i in range(int(num_parts)):
                c1, c2 = st.columns(2)
                name = c1.text_input(f"Part {i+1} Name", key=f"supply_part_name_{i}")
                qty = c2.text_input(f"Part {i+1} Qty", value="1", key=f"supply_part_qty_{i}")
                parts.append({"name": name, "quantity": qty})

            submitted = st.form_submit_button("Send Supply Request", use_container_width=True)
            if submitted:
                valid_parts = [p for p in parts if p["name"].strip()]
                if not valid_parts:
                    st.error("At least one part is required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_supply_request(user["username"], machine_ref, valid_parts)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_SUPPLY",
                                user["username"], "Manufacturer", "Supplier",
                                {"machine_ref": machine_ref, "parts": valid_parts},
                                path, block.index)
                    st.success(f"Supply request sent!  Request ID: `{rid[:8]}...`  |  Block #{block.index}")

    # ── Tab 4: Request Transportation ───────────────────────────────────
    with tabs[3]:
        st.subheader("Request Transportation")
        with st.form("mfr_transport_form"):
            cargo = st.text_input("Cargo Description")
            c1, c2 = st.columns(2)
            origin = c1.text_input("Origin")
            destination = c2.text_input("Destination")
            conditions = st.text_input("Shipping Conditions (optional)")
            submitted = st.form_submit_button("Request Transport", use_container_width=True)

            if submitted:
                if not cargo or not origin or not destination:
                    st.error("Cargo, origin and destination are required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_transportation_request(
                        user["username"], "Manufacturer", cargo, origin, destination, conditions)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_TRANSPORTATION",
                                user["username"], "Manufacturer", "Transporter",
                                {"cargo": cargo, "origin": origin, "destination": destination},
                                path, block.index)
                    st.success(f"Transport request sent!  Request ID: `{rid[:8]}...`  |  Block #{block.index}")

    # ── Tab 5: Send Prototype ───────────────────────────────────────────
    with tabs[4]:
        st.subheader("Send Prototype to Customer")
        with st.form("send_prototype_form"):
            machine_ref = st.text_input("Machine Reference", key="proto_machine_ref")
            description = st.text_area("Prototype Details / Notes")
            submitted = st.form_submit_button("Send Prototype", use_container_width=True)

            if submitted:
                if not machine_ref:
                    st.error("Machine reference is required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_prototype_request(
                        user["username"], "Manufacturer", machine_ref, description)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_PROTOTYPE",
                                user["username"], "Manufacturer", "Customer",
                                {"machine_ref": machine_ref, "description": description},
                                path, block.index)
                    st.success(f"Prototype sent to Customer for approval!  Block #{block.index}")

    # ── Tab 6: All Incoming ─────────────────────────────────────────────
    with tabs[5]:
        st.subheader("All Incoming Requests")
        show_request_list(get_requests_for_role("Manufacturer"))

    # ── Tab 7: Blockchain ───────────────────────────────────────────────
    with tabs[6]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  DESIGNER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def designer_dashboard():
    user = st.session_state.user
    st.title("Designer Dashboard")
    tabs = st.tabs([
        "Design Requests",
        "Send Design Response",
        "Blockchain Ledger",
    ])

    # ── Tab 1: View Design Requests ─────────────────────────────────────
    with tabs[0]:
        st.subheader("Design Requests")
        show_request_list(get_requests_for_role("Designer"), "No design requests found.")

    # ── Tab 2: Send Design Response ─────────────────────────────────────
    with tabs[1]:
        st.subheader("Send Design with Bill of Materials")

        # Show pending requests to pick from
        pending = [r for r in get_requests_for_role("Designer") if r["status"] == "PENDING"]
        req_options = {f"{r['id'][:8]}... - {r.get('data',{}).get('machine_ref','N/A')}": r["id"]
                       for r in pending}

        with st.form("send_design_form"):
            if req_options:
                selected = st.selectbox("Select Request to Respond To", list(req_options.keys()))
                request_ref = req_options.get(selected, "")
            else:
                st.info("No pending design requests. You can enter a reference ID manually.")
                request_ref = st.text_input("Request ID / Reference")

            cad_notes = st.text_area("CAD / Conceptual Notes")

            st.markdown("**Bill of Materials:**")
            num_items = st.number_input("Number of BOM items", min_value=1, max_value=30, value=3)
            bom = []
            for i in range(int(num_items)):
                c1, c2, c3 = st.columns(3)
                name = c1.text_input(f"Part {i+1} Name", key=f"bom_name_{i}")
                qty = c2.text_input(f"Part {i+1} Qty", value="1", key=f"bom_qty_{i}")
                material = c3.text_input(f"Part {i+1} Material", key=f"bom_mat_{i}")
                bom.append({"name": name, "quantity": qty, "material": material})

            submitted = st.form_submit_button("Send Design + BOM", use_container_width=True)
            if submitted:
                valid_bom = [b for b in bom if b["name"].strip()]
                if not valid_bom:
                    st.error("Bill of Materials must have at least one entry.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_design_response(
                        user["username"], request_ref, valid_bom, cad_notes)
                    block = bc.add_block(xml)
                    add_request(rid, "SEND_DESIGN",
                                user["username"], "Designer", "Manufacturer",
                                {"request_ref": request_ref, "bom_items": len(valid_bom), "cad_notes": cad_notes},
                                path, block.index)
                    # Mark original request as completed
                    req = find_request_by_prefix(request_ref[:8] if len(request_ref) > 8 else request_ref, "Designer")
                    if req:
                        update_request_status(req["id"], "COMPLETED",
                                              f"Design sent by {user['name']}")
                    st.success(f"Design + BOM sent to Manufacturer!  Block #{block.index}")

    # ── Tab 3: Blockchain ───────────────────────────────────────────────
    with tabs[2]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  SUPPLIER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def supplier_dashboard():
    user = st.session_state.user
    st.title("Supplier Dashboard")
    tabs = st.tabs([
        "Supply Requests",
        "Send Supplies",
        "Request Transportation",
        "Blockchain Ledger",
    ])

    # ── Tab 1: View Supply Requests ─────────────────────────────────────
    with tabs[0]:
        st.subheader("Supply Requests")
        show_request_list(get_requests_for_role("Supplier"), "No supply requests found.")

    # ── Tab 2: Send Supplies ────────────────────────────────────────────
    with tabs[1]:
        st.subheader("Send Supplies")

        pending = [r for r in get_requests_for_role("Supplier") if r["status"] == "PENDING"]
        req_options = {f"{r['id'][:8]}... - {r.get('data',{}).get('machine_ref','N/A')}": r["id"]
                       for r in pending}

        with st.form("send_supply_form"):
            if req_options:
                selected = st.selectbox("Select Supply Request", list(req_options.keys()))
                request_ref = req_options.get(selected, "")
            else:
                st.info("No pending supply requests.")
                request_ref = st.text_input("Request ID")

            st.markdown("**Parts Being Dispatched:**")
            num_parts = st.number_input("Number of parts", min_value=1, max_value=20, value=1, key="num_send_parts")
            parts = []
            for i in range(int(num_parts)):
                c1, c2 = st.columns(2)
                name = c1.text_input(f"Part {i+1} Name", key=f"send_part_name_{i}")
                qty = c2.text_input(f"Part {i+1} Qty", value="1", key=f"send_part_qty_{i}")
                parts.append({"name": name, "quantity": qty})

            submitted = st.form_submit_button("Dispatch Supplies", use_container_width=True)
            if submitted:
                valid_parts = [p for p in parts if p["name"].strip()]
                if not valid_parts or not request_ref:
                    st.error("Select a request and enter at least one part.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_supply_response(
                        user["username"], request_ref, valid_parts)
                    block = bc.add_block(xml)
                    add_request(rid, "SEND_SUPPLY",
                                user["username"], "Supplier", "Manufacturer",
                                {"request_ref": request_ref, "parts_sent": valid_parts},
                                path, block.index)
                    req = find_request_by_prefix(request_ref[:8] if len(request_ref) > 8 else request_ref, "Supplier")
                    if req:
                        update_request_status(req["id"], "COMPLETED",
                                              f"Supplies dispatched by {user['name']}")
                    st.success(f"Supplies dispatched!  Block #{block.index}  \nInvoices are embedded in the XML document.")

    # ── Tab 3: Request Transportation ───────────────────────────────────
    with tabs[2]:
        st.subheader("Request Transportation for Supplies")
        with st.form("supplier_transport_form"):
            cargo = st.text_input("Cargo Description", key="sup_cargo")
            c1, c2 = st.columns(2)
            origin = c1.text_input("Origin", key="sup_origin")
            destination = c2.text_input("Destination", key="sup_dest")
            conditions = st.text_input("Shipping Conditions (optional)", key="sup_cond")
            submitted = st.form_submit_button("Request Transport", use_container_width=True)

            if submitted:
                if not cargo or not origin or not destination:
                    st.error("Cargo, origin and destination are required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_transportation_request(
                        user["username"], "Supplier", cargo, origin, destination, conditions)
                    block = bc.add_block(xml)
                    add_request(rid, "REQUEST_TRANSPORTATION",
                                user["username"], "Supplier", "Transporter",
                                {"cargo": cargo, "origin": origin, "destination": destination},
                                path, block.index)
                    st.success(f"Transport requested!  Request ID: `{rid[:8]}...`  |  Block #{block.index}")

    # ── Tab 4: Blockchain ───────────────────────────────────────────────
    with tabs[3]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  TRANSPORTER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def transporter_dashboard():
    user = st.session_state.user
    st.title("Transporter Dashboard")
    tabs = st.tabs([
        "Transportation Requests",
        "Confirm Shipment",
        "Blockchain Ledger",
    ])

    # ── Tab 1: View Requests ────────────────────────────────────────────
    with tabs[0]:
        st.subheader("Transportation Requests")
        show_request_list(get_requests_for_role("Transporter"), "No transportation requests found.")

    # ── Tab 2: Confirm Shipment ─────────────────────────────────────────
    with tabs[1]:
        st.subheader("Confirm Shipment")

        pending = [r for r in get_requests_for_role("Transporter") if r["status"] == "PENDING"]
        req_options = {f"{r['id'][:8]}... - {r.get('data',{}).get('cargo','N/A')}": r["id"]
                       for r in pending}

        with st.form("confirm_shipment_form"):
            if req_options:
                selected = st.selectbox("Select Transportation Request", list(req_options.keys()))
                request_ref = req_options.get(selected, "")
            else:
                st.info("No pending transportation requests.")
                request_ref = st.text_input("Request ID")

            eta = st.date_input("Estimated Arrival Date")
            submitted = st.form_submit_button("Confirm Shipment", use_container_width=True)

            if submitted:
                if not request_ref:
                    st.error("Please select or enter a request.")
                else:
                    bc = get_bc()
                    tracking_no = f"TRK-{uuid.uuid4().hex[:8].upper()}"
                    eta_str = str(eta)
                    rid, xml, path = create_shipment_confirmation(
                        user["username"], request_ref, tracking_no, eta_str)
                    block = bc.add_block(xml)
                    add_request(rid, "CONFIRM_SHIPMENT",
                                user["username"], "Transporter", "All",
                                {"request_ref": request_ref, "tracking": tracking_no, "eta": eta_str},
                                path, block.index)
                    req = find_request_by_prefix(request_ref[:8] if len(request_ref) > 8 else request_ref, "Transporter")
                    if req:
                        update_request_status(req["id"], "IN_TRANSIT",
                                              f"Shipment confirmed by {user['name']}. "
                                              f"Tracking: {tracking_no}, ETA: {eta_str}")
                    st.success(f"Shipment confirmed!  \nTracking: **{tracking_no}**  |  ETA: **{eta_str}**  |  Block #{block.index}")

    # ── Tab 3: Blockchain ───────────────────────────────────────────────
    with tabs[2]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  WAREHOUSE DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def warehouse_dashboard():
    user = st.session_state.user
    st.title("Warehouse Dashboard")
    tabs = st.tabs([
        "Record Incoming Shipment",
        "Warehouse Receipts",
        "Blockchain Ledger",
    ])

    # ── Tab 1: Record Receipt ───────────────────────────────────────────
    with tabs[0]:
        st.subheader("Record Incoming Shipment")
        with st.form("warehouse_receipt_form"):
            cargo = st.text_input("Cargo Description")
            c1, c2 = st.columns(2)
            quantity = c1.text_input("Quantity")
            location = c2.text_input("Storage Location", placeholder="e.g. Bay A-12")
            submitted = st.form_submit_button("Record Receipt", use_container_width=True)

            if submitted:
                if not cargo or not quantity or not location:
                    st.error("All fields are required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_warehouse_receipt(
                        user["username"], cargo, quantity, location)
                    block = bc.add_block(xml)
                    add_request(rid, "WAREHOUSE_RECEIPT",
                                user["username"], "Warehouse", "All",
                                {"cargo": cargo, "quantity": quantity, "location": location},
                                path, block.index)
                    st.success(f"Warehouse receipt recorded!  Block #{block.index}")

    # ── Tab 2: View Receipts ────────────────────────────────────────────
    with tabs[1]:
        st.subheader("All Warehouse Receipts")
        receipts = [r for r in get_all_requests() if r["type"] == "WAREHOUSE_RECEIPT"]
        show_request_list(receipts, "No warehouse receipts found.")

    # ── Tab 3: Blockchain ───────────────────────────────────────────────
    with tabs[2]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  MAIN ROUTER
# ═══════════════════════════════════════════════════════════════════════════

ROLE_DASHBOARDS = {
    "Customer":     customer_dashboard,
    "Manufacturer": manufacturer_dashboard,
    "Designer":     designer_dashboard,
    "Supplier":     supplier_dashboard,
    "Transporter":  transporter_dashboard,
    "Warehouse":    warehouse_dashboard,
}


def main():
    if st.session_state.user is None:
        login_page()
    else:
        render_sidebar()
        role = st.session_state.user["role"]
        dashboard_fn = ROLE_DASHBOARDS.get(role)
        if dashboard_fn:
            dashboard_fn()
        else:
            st.error(f"No dashboard configured for role: {role}")


if __name__ == "__main__":
    main()
