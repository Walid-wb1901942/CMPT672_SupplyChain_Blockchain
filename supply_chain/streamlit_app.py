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

import glob
import os
import sys
import uuid
from datetime import date, datetime, timedelta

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
    create_quote,
    create_dispatch_to_customer,
)
from data_manager import (
    add_request,
    get_all_requests,
    get_requests_by_user,
    get_requests_for_role,
    get_pending_for_role,
    get_request_by_id,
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
if "last_design_doc" not in st.session_state:
    st.session_state.last_design_doc = None
if "show_design_doc" not in st.session_state:
    st.session_state.show_design_doc = False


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

def get_design_bom_for_machine(machine_ref: str) -> list:
    """
    Trace a machine_ref → REQUEST_DESIGN → SEND_DESIGN and return its BOM.
    Returns [] if no matching design response is found.
    """
    if not machine_ref:
        return []
    all_req = get_all_requests()
    design_reqs = [r for r in all_req
                   if r["type"] == "REQUEST_DESIGN"
                   and r.get("data", {}).get("machine_ref") == machine_ref]
    for dr in design_reqs:
        for sd in all_req:
            if sd["type"] == "SEND_DESIGN" and sd.get("data", {}).get("request_ref") == dr["id"]:
                bom = sd.get("data", {}).get("bom", [])
                if bom:
                    return bom
    return []


def get_latest_dispatched_supply(username: str) -> dict | None:
    """Returns the most recent SEND_SUPPLY request dispatched by this supplier."""
    sends = [r for r in get_all_requests()
             if r["type"] == "SEND_SUPPLY" and r["from_user"] == username]
    if not sends:
        return None
    return sorted(sends, key=lambda r: r["created_at"])[-1]


def get_in_transit_shipments() -> list:
    """Transport requests that have been confirmed by a transporter."""
    return [r for r in get_all_requests()
            if r["type"] == "REQUEST_TRANSPORTATION" and r["status"] == "IN_TRANSIT"]


def reset_demo():
    """Wipes requests, blockchain, and XML files so the demo can be re-run."""
    for path in ("data/requests.json", "data/blockchain.json"):
        if os.path.exists(path):
            os.remove(path)
    for xml_path in glob.glob(os.path.join("data", "transactions", "*.xml")):
        os.remove(xml_path)
    for key in ("blockchain", "last_design_doc", "show_design_doc"):
        st.session_state.pop(key, None)


def get_machine_options(username: str = None) -> dict:
    """
    Returns dict mapping display label → canonical machine_ref string for
    machine orders that have been accepted (or are further along the chain).
    If username is given, restricts to that user's own machine requests.
    """
    machines = [r for r in get_all_requests()
                if r["type"] == "REQUEST_MACHINE"
                and r["status"] not in ("PENDING", "REJECTED")]
    if username:
        machines = [r for r in machines if r["from_user"] == username]
    opts = {}
    for r in machines:
        data  = r.get("data", {})
        mtype = data.get("machine_type", "Machine")
        qty   = data.get("quantity", "?")
        short = r["id"][:8]
        label = f"{mtype} — qty {qty} (#{short})"
        ref   = f"{mtype} [ref:{short}]"
        opts[label] = ref
    return opts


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

        st.caption(
            f"Recorded on-chain at {r['created_at'][:19]} "
            f"(Block #{r['block_index']}) · Last updated {r['updated_at'][:19]}"
        )


TRANSACTION_TYPES = [
    "REQUEST_MACHINE", "QUOTE", "REQUEST_PROTOTYPE", "REQUEST_DESIGN",
    "SEND_DESIGN", "REQUEST_SUPPLY", "SEND_SUPPLY", "REQUEST_TRANSPORTATION",
    "CONFIRM_SHIPMENT", "WAREHOUSE_RECEIPT", "DISPATCH_TO_CUSTOMER",
]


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

    # Filter controls
    fc1, fc2 = st.columns([2, 1])
    query = fc1.text_input("Search blocks", placeholder="Search by user, hash, machine, part…",
                           key="bc_search").strip().lower()
    type_filter = fc2.selectbox("Filter by type", ["All"] + TRANSACTION_TYPES, key="bc_type_filter")

    def matches(block) -> bool:
        if block.index == 0:
            return type_filter == "All" and not query
        if type_filter != "All" and f"<Type>{type_filter}</Type>" not in block.data:
            return False
        if query:
            haystack = (block.data + block.hash + str(block.index)).lower()
            if query not in haystack:
                return False
        return True

    visible = [b for b in reversed(bc.chain) if matches(b)]
    if not visible:
        st.info("No blocks match the current filter.")
        return

    if query or type_filter != "All":
        st.caption(f"Showing {len(visible)} of {len(bc.chain)} block(s).")

    latest_index = bc.chain[-1].index
    for block in visible:
        is_genesis = block.index == 0
        title = "Genesis Block" if is_genesis else f"Block #{block.index}"
        with st.expander(title, expanded=(block.index == latest_index)):
            c1, c2 = st.columns(2)
            c1.code(f"Index:         {block.index}\nTimestamp:     {block.timestamp}", language=None)
            c2.code(f"Hash:          {block.hash}\nPrevious Hash: {block.previous_hash}", language=None)
            if not is_genesis:
                st.markdown("**Transaction XML:**")
                st.code(block.data, language="xml")
            else:
                st.info(block.data)


def show_design_document(doc_data: dict):
    """Render a visual Design Document summary after the designer submits."""
    st.markdown("---")
    st.markdown(
        f"""
        <div style="
            border: 2px solid #8E44AD;
            border-radius: 12px;
            padding: 1.5rem 2rem;
            background: linear-gradient(135deg, #f5f0ff, #ede4ff);
            margin: 1rem 0;
            color: #1a1a1a;
        ">
            <div style="text-align:center; border-bottom: 2px solid #8E44AD; padding-bottom: 0.8rem; margin-bottom: 1rem;">
                <h2 style="margin:0; color:#8E44AD;">DESIGN DOCUMENT</h2>
                <p style="margin:0; color:#666; font-size:0.9em;">Supply Chain Blockchain System</p>
            </div>
            <table style="width:100%; border-collapse:collapse; margin-bottom: 1rem;">
                <tr>
                    <td style="padding:4px 8px;"><strong>Document ID:</strong></td>
                    <td style="padding:4px 8px; font-family:monospace;">{doc_data['rid'][:8]}...</td>
                    <td style="padding:4px 8px;"><strong>Date:</strong></td>
                    <td style="padding:4px 8px;">{doc_data['timestamp']}</td>
                </tr>
                <tr>
                    <td style="padding:4px 8px;"><strong>Designer:</strong></td>
                    <td style="padding:4px 8px;">{doc_data['designer']}</td>
                    <td style="padding:4px 8px;"><strong>Block #:</strong></td>
                    <td style="padding:4px 8px;">{doc_data['block_index']}</td>
                </tr>
                <tr>
                    <td style="padding:4px 8px;"><strong>Request Ref:</strong></td>
                    <td style="padding:4px 8px; font-family:monospace;" colspan="3">{doc_data['request_ref'][:8]}...</td>
                </tr>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # CAD Notes section
    if doc_data.get("cad_notes"):
        st.markdown(
            f"""
            <div style="
                border: 1px solid #ccc;
                border-radius: 8px;
                padding: 1rem 1.5rem;
                background: #fafafa;
                margin-bottom: 1rem;
                color: #1a1a1a;
            ">
                <h4 style="margin:0 0 0.5rem 0; color:#8E44AD;">CAD / Conceptual Notes</h4>
                <p style="margin:0;">{doc_data['cad_notes']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # BOM Table
    bom = doc_data.get("bom", [])
    if bom:
        rows_html = ""
        for i, item in enumerate(bom, 1):
            rows_html += f"""
            <tr style="background:{'#f9f4ff' if i % 2 == 0 else 'white'}; color:#1a1a1a;">
                <td style="padding:6px 12px; border:1px solid #ddd; text-align:center;">{i}</td>
                <td style="padding:6px 12px; border:1px solid #ddd;">{item['name']}</td>
                <td style="padding:6px 12px; border:1px solid #ddd; text-align:center;">{item['quantity']}</td>
                <td style="padding:6px 12px; border:1px solid #ddd;">{item.get('material', 'N/A')}</td>
            </tr>"""

        st.markdown(
            f"""
            <div style="
                border: 1px solid #ccc;
                border-radius: 8px;
                padding: 1rem 1.5rem;
                background: #fafafa;
                margin-bottom: 1rem;
                color: #1a1a1a;
            ">
                <h4 style="margin:0 0 0.5rem 0; color:#8E44AD;">Bill of Materials ({len(bom)} items)</h4>
                <table style="width:100%; border-collapse:collapse;">
                    <thead>
                        <tr style="background:#8E44AD; color:white;">
                            <th style="padding:8px 12px; border:1px solid #7D3C98;">#</th>
                            <th style="padding:8px 12px; border:1px solid #7D3C98;">Part Name</th>
                            <th style="padding:8px 12px; border:1px solid #7D3C98;">Qty</th>
                            <th style="padding:8px 12px; border:1px solid #7D3C98;">Material</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Footer with blockchain verification
    st.markdown(
        f"""
        <div style="
            border-top: 2px solid #8E44AD;
            padding-top: 0.5rem;
            margin-top: 0.5rem;
            text-align: center;
            color: #888;
            font-size: 0.85em;
        ">
            Recorded on blockchain at Block #{doc_data['block_index']} | Immutable & Tamper-Proof
        </div>
        """,
        unsafe_allow_html=True,
    )


def _find_machine_image(machine_ref: str) -> str | None:
    """Return the path to a matching machine image if one exists in assets/."""
    keyword = machine_ref.lower().replace(" ", "_")
    for stem in (keyword, "cnc_machine", "machine"):
        for ext in ("png", "jpg", "jpeg", "webp"):
            path = os.path.join("assets", f"{stem}.{ext}")
            if os.path.exists(path):
                return path
    return None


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
            submitted = st.form_submit_button("Login", width='stretch')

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

    # Admin: reset demo
    with st.expander("Admin: Reset Demo"):
        st.warning(
            "This permanently wipes all requests, the blockchain, and every "
            "stored XML transaction, then rebuilds a fresh chain with a new "
            "Genesis block."
        )
        confirm = st.checkbox("I understand this is destructive and cannot be undone.",
                              key="reset_confirm")
        if st.button("Reset Demo", disabled=not confirm, width='stretch'):
            reset_demo()
            st.success("Demo has been reset. A fresh Genesis block will be created on next action.")
            st.rerun()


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

    if st.sidebar.button("Logout", width='stretch'):
        st.session_state.user = None
        st.rerun()


# ═══════════════════════════════════════════════════════════════════════════
#  CUSTOMER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def customer_dashboard():
    user = st.session_state.user
    st.title(f"Customer Dashboard")

    pending_protos = sum(1 for r in get_requests_for_role("Customer")
                         if r["type"] == "REQUEST_PROTOTYPE" and r["status"] == "PENDING")
    pending_quotes = sum(1 for r in get_requests_for_role("Customer")
                         if r["type"] == "QUOTE" and r["status"] == "PENDING")
    approve_label = f"Approve / Reject Prototype ({pending_protos})" if pending_protos else "Approve / Reject Prototype"
    quote_label = f"Review Quote ({pending_quotes})" if pending_quotes else "Review Quote"

    tabs = st.tabs([
        "Request Machine",
        quote_label,
        "Request Prototype",
        approve_label,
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
            submitted = st.form_submit_button("Submit Request", width='stretch')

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

    # ── Tab 2: Review Quote ─────────────────────────────────────────────
    with tabs[1]:
        st.subheader("Quotes from Manufacturer")
        quotes = [r for r in get_requests_for_role("Customer") if r["type"] == "QUOTE"]
        if not quotes:
            st.info("No quotes received yet.")
        else:
            for r in quotes:
                short_id = r["id"][:8]
                data = r.get("data", {})
                with st.container(border=True):
                    st.markdown(f"**Quote** `{short_id}...` from **{r['from_user']}**  —  {status_badge(r['status'])}")
                    if data.get("machine_ref"):
                        st.markdown(f"Machine: **{data['machine_ref']}**")
                    if data.get("estimated_price"):
                        st.markdown(f"Estimated Price: **{data['estimated_price']}**")
                    if data.get("lead_time_days"):
                        st.markdown(f"Lead Time: **{data['lead_time_days']} days**")
                    if data.get("notes"):
                        st.markdown(f"Notes: {data['notes']}")
                    if r["status"] == "PENDING":
                        col_a, col_r = st.columns(2)
                        if col_a.button("Accept Quote", key=f"qaccept_{r['id']}", width='stretch'):
                            update_request_status(r["id"], "ACCEPTED",
                                                  f"Quote accepted by {user['name']}")
                            st.success("Quote accepted — production can begin!")
                            st.rerun()
                        if col_r.button("Reject Quote", key=f"qreject_{r['id']}", width='stretch'):
                            update_request_status(r["id"], "REJECTED",
                                                  f"Quote rejected by {user['name']}")
                            st.warning("Quote rejected.")
                            st.rerun()

    # ── Tab 3: Request Prototype ────────────────────────────────────────
    with tabs[2]:
        st.subheader("Request Prototype Review")
        proto_opts = get_machine_options(username=user["username"])
        with st.form("request_prototype_form"):
            if proto_opts:
                selected_label = st.selectbox("Machine Reference", list(proto_opts.keys()))
                machine_ref = proto_opts[selected_label]
            else:
                st.warning("You have no accepted machine orders to reference yet.")
                machine_ref = ""
            description = st.text_area("Description / Notes (optional)")
            submitted = st.form_submit_button("Request Prototype", width='stretch')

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

    # ── Tab 4: Approve / Reject Prototype ───────────────────────────────
    with tabs[3]:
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

                    img_path = _find_machine_image(data.get("machine_ref", ""))
                    if img_path:
                        st.image(img_path, caption=data.get("machine_ref", "Prototype"), width=400)

                    col_a, col_r = st.columns(2)
                    if col_a.button("Approve", key=f"approve_{r['id']}", width='stretch'):
                        update_request_status(r["id"], "COMPLETED",
                                              f"Prototype approved by {user['name']}")
                        st.success("Prototype approved!")
                        st.rerun()
                    if col_r.button("Reject", key=f"reject_{r['id']}", width='stretch'):
                        update_request_status(r["id"], "REJECTED",
                                              f"Prototype rejected by {user['name']}")
                        st.warning("Prototype rejected.")
                        st.rerun()

    # ── Tab 5: My Requests ──────────────────────────────────────────────
    with tabs[4]:
        st.subheader("My Requests")
        show_request_list(get_requests_by_user(user["username"]))

    # ── Tab 6: Blockchain ───────────────────────────────────────────────
    with tabs[5]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  MANUFACTURER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def manufacturer_dashboard():
    user = st.session_state.user
    st.title("Manufacturer Dashboard")

    pending_machines = sum(1 for r in get_pending_for_role("Manufacturer")
                           if r["type"] == "REQUEST_MACHINE")
    all_incoming = len(get_requests_for_role("Manufacturer"))
    machines_label = f"Pending Machine Requests ({pending_machines})" if pending_machines else "Pending Machine Requests"
    incoming_label = f"All Incoming ({all_incoming})" if all_incoming else "All Incoming"

    tabs = st.tabs([
        machines_label,
        "Send Quote",
        "Request Design",
        "Request Supply",
        "Request Transportation",
        "Send Prototype",
        incoming_label,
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
                    if st.button("Accept Request", key=f"accept_{r['id']}", width='stretch'):
                        update_request_status(r["id"], "ACCEPTED",
                                              f"Accepted by {user['name']}")
                        st.success(f"Request `{short_id}...` accepted!")
                        st.rerun()

    # ── Tab 2: Send Quote ───────────────────────────────────────────────
    with tabs[1]:
        st.subheader("Send Price Quote to Customer")
        quote_opts = get_machine_options()
        sent_quotes = [r for r in get_all_requests()
                       if r["type"] == "QUOTE" and r["from_user"] == user["username"]]
        if sent_quotes:
            st.markdown("**Quote Status:**")
            for q in sent_quotes:
                st.markdown(f"- `{q['id'][:8]}...` — {status_badge(q['status'])} — {q['data'].get('machine_ref','')}")
            st.markdown("---")
        with st.form("send_quote_form"):
            if quote_opts:
                selected_label = st.selectbox("Machine Reference", list(quote_opts.keys()),
                                              key="quote_machine_ref")
                machine_ref = quote_opts[selected_label]
            else:
                st.warning("No accepted machine orders yet. Accept a customer request first.")
                machine_ref = ""
            c1, c2 = st.columns(2)
            estimated_price = c1.text_input("Estimated Price", placeholder="e.g. $45,000")
            lead_time_days  = c2.text_input("Lead Time (days)", placeholder="e.g. 30")
            notes = st.text_area("Additional Notes (optional)")
            submitted = st.form_submit_button("Send Quote", width='stretch')

            if submitted:
                if not machine_ref or not estimated_price or not lead_time_days:
                    st.error("Machine reference, price, and lead time are required.")
                else:
                    bc = get_bc()
                    rid, xml, path = create_quote(
                        user["username"], machine_ref, estimated_price, lead_time_days, notes)
                    block = bc.add_block(xml)
                    add_request(rid, "QUOTE",
                                user["username"], "Manufacturer", "Customer",
                                {"machine_ref": machine_ref, "estimated_price": estimated_price,
                                 "lead_time_days": lead_time_days, "notes": notes},
                                path, block.index)
                    st.success(f"Quote sent to Customer!  Block #{block.index}")
                    st.rerun()

    # ── Tab 3: Request Design ───────────────────────────────────────────
    with tabs[2]:
        st.subheader("Request Design from Designer")
        design_opts = get_machine_options()
        with st.form("request_design_form"):
            if design_opts:
                selected_label = st.selectbox("Machine Reference", list(design_opts.keys()))
                machine_ref = design_opts[selected_label]
            else:
                st.warning("No accepted machine orders yet. Accept a customer request first.")
                machine_ref = ""
            specs = st.text_area("Specifications")
            submitted = st.form_submit_button("Send Design Request", width='stretch')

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

    # ── Tab 4: Request Supply ───────────────────────────────────────────
    with tabs[3]:
        st.subheader("Request Supply from Supplier")
        supply_opts = get_machine_options()
        if supply_opts:
            selected_label = st.selectbox("Machine Reference", list(supply_opts.keys()),
                                          key="supply_machine_ref")
            machine_ref = supply_opts[selected_label]
        else:
            st.warning("No accepted machine orders yet. Accept a customer request first.")
            machine_ref = ""

        bom_prefill = get_design_bom_for_machine(machine_ref)
        if bom_prefill:
            st.info(f"Pre-filled {len(bom_prefill)} items from the Designer's BOM — edit as needed before sending.")

        with st.form("request_supply_form"):
            st.markdown("**Parts Required:**")
            num_parts = st.number_input("Number of parts", min_value=1, max_value=20,
                                        value=max(1, len(bom_prefill)),
                                        key=f"num_supply_parts_{machine_ref}")
            parts = []
            for i in range(int(num_parts)):
                default_name = bom_prefill[i]["name"] if i < len(bom_prefill) else ""
                default_qty = str(bom_prefill[i].get("quantity", "1")) if i < len(bom_prefill) else "1"
                c1, c2 = st.columns(2)
                name = c1.text_input(f"Part {i+1} Name", value=default_name,
                                     key=f"supply_part_name_{machine_ref}_{i}")
                qty = c2.text_input(f"Part {i+1} Qty", value=default_qty,
                                    key=f"supply_part_qty_{machine_ref}_{i}")
                parts.append({"name": name, "quantity": qty})

            submitted = st.form_submit_button("Send Supply Request", width='stretch')
            if submitted:
                valid_parts = [p for p in parts if p["name"].strip()]
                if not machine_ref:
                    st.error("Machine reference is required.")
                elif not valid_parts:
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

    # ── Tab 5: Request Transportation ───────────────────────────────────
    with tabs[4]:
        st.subheader("Request Transportation")
        with st.form("mfr_transport_form"):
            cargo = st.text_input("Cargo Description")
            c1, c2 = st.columns(2)
            origin = c1.text_input("Origin")
            destination = c2.text_input("Destination")
            conditions = st.text_input("Shipping Conditions (optional)")
            submitted = st.form_submit_button("Request Transport", width='stretch')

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

    # ── Tab 6: Send Prototype ───────────────────────────────────────────
    with tabs[5]:
        st.subheader("Send Prototype to Customer")
        _proto_img = _find_machine_image("cnc_machine")
        if _proto_img:
            st.image(_proto_img, caption="CNC Machine Prototype", width=400)
        proto_opts = get_machine_options()
        with st.form("send_prototype_form"):
            if proto_opts:
                selected_label = st.selectbox("Machine Reference", list(proto_opts.keys()),
                                              key="proto_machine_ref")
                machine_ref = proto_opts[selected_label]
            else:
                st.warning("No accepted machine orders yet. Accept a customer request first.")
                machine_ref = ""
            description = st.text_area("Prototype Details / Notes")
            submitted = st.form_submit_button("Send Prototype", width='stretch')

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

    # ── Tab 7: All Incoming ─────────────────────────────────────────────
    with tabs[6]:
        st.subheader("All Incoming Requests")
        incoming = get_requests_for_role("Manufacturer")

        acknowledgeable = [r for r in incoming
                           if r["status"] == "PENDING"
                           and r["type"] in ("SEND_DESIGN", "SEND_SUPPLY")]
        rest = [r for r in incoming if r not in acknowledgeable]

        if acknowledgeable:
            st.markdown("#### Awaiting Acknowledgement")
            for r in acknowledgeable:
                short_id = r["id"][:8]
                label = "Design + BOM" if r["type"] == "SEND_DESIGN" else "Supplies"
                with st.container(border=True):
                    st.markdown(f"**Incoming {label}** `{short_id}...` from **{r['from_user']}**")
                    data = r.get("data", {})
                    for k, v in data.items():
                        st.markdown(f"- **{k}:** {v}")
                    if st.button("Acknowledge Receipt", key=f"ack_{r['id']}", width='stretch'):
                        update_request_status(r["id"], "COMPLETED",
                                              f"Acknowledged by {user['name']}")
                        st.success(f"{label} acknowledged!")
                        st.rerun()
            st.markdown("---")

        if rest:
            st.markdown("#### All Requests")
            show_request_list(rest)
        elif not acknowledgeable:
            st.info("No incoming requests.")

    # ── Tab 8: Blockchain ───────────────────────────────────────────────
    with tabs[7]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  DESIGNER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def designer_dashboard():
    user = st.session_state.user
    st.title("Designer Dashboard")

    pending_designs = len(get_pending_for_role("Designer"))
    requests_label = f"Design Requests ({pending_designs})" if pending_designs else "Design Requests"

    tabs = st.tabs([
        requests_label,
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

            submitted = st.form_submit_button("Send Design + BOM", width='stretch')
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
                                {"request_ref": request_ref, "bom_items": len(valid_bom),
                                 "bom": valid_bom, "cad_notes": cad_notes},
                                path, block.index)
                    # Mark original request as completed
                    req = find_request_by_prefix(request_ref[:8] if len(request_ref) > 8 else request_ref, "Designer")
                    if req:
                        update_request_status(req["id"], "COMPLETED",
                                              f"Design sent by {user['name']}")
                    st.success(f"Design + BOM sent to Manufacturer!  Block #{block.index}")

                    # Store design document data for visual display
                    st.session_state.last_design_doc = {
                        "rid": rid,
                        "designer": user["name"],
                        "request_ref": request_ref,
                        "cad_notes": cad_notes,
                        "bom": valid_bom,
                        "block_index": block.index,
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                    st.session_state.show_design_doc = True

        # Show design document if one was just submitted
        if st.session_state.show_design_doc and st.session_state.last_design_doc:
            show_design_document(st.session_state.last_design_doc)
            if st.button("Dismiss Design Document"):
                st.session_state.show_design_doc = False
                st.rerun()

    # ── Tab 3: Blockchain ───────────────────────────────────────────────
    with tabs[2]:
        show_blockchain_viewer()


# ═══════════════════════════════════════════════════════════════════════════
#  SUPPLIER DASHBOARD
# ═══════════════════════════════════════════════════════════════════════════

def supplier_dashboard():
    user = st.session_state.user
    st.title("Supplier Dashboard")

    pending_supplies = len(get_pending_for_role("Supplier"))
    requests_label = f"Supply Requests ({pending_supplies})" if pending_supplies else "Supply Requests"

    tabs = st.tabs([
        requests_label,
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

        if req_options:
            selected = st.selectbox("Select Supply Request", list(req_options.keys()),
                                    key="send_supply_select")
            request_ref = req_options.get(selected, "")
        else:
            st.info("No pending supply requests.")
            request_ref = st.text_input("Request ID", key="send_supply_manual_ref")

        selected_req = get_request_by_id(request_ref) if request_ref else None
        requested_parts = selected_req.get("data", {}).get("parts", []) if selected_req else []
        if requested_parts:
            st.info(f"Pre-filled {len(requested_parts)} parts from the supply request — adjust quantities if you're partially dispatching.")

        with st.form("send_supply_form"):
            st.markdown("**Parts Being Dispatched:**")
            num_parts = st.number_input("Number of parts", min_value=1, max_value=20,
                                        value=max(1, len(requested_parts)),
                                        key=f"num_send_parts_{request_ref}")
            parts = []
            for i in range(int(num_parts)):
                default_name = requested_parts[i]["name"] if i < len(requested_parts) else ""
                default_qty = str(requested_parts[i].get("quantity", "1")) if i < len(requested_parts) else "1"
                c1, c2 = st.columns(2)
                name = c1.text_input(f"Part {i+1} Name", value=default_name,
                                     key=f"send_part_name_{request_ref}_{i}")
                qty = c2.text_input(f"Part {i+1} Qty", value=default_qty,
                                    key=f"send_part_qty_{request_ref}_{i}")
                parts.append({"name": name, "quantity": qty})

            submitted = st.form_submit_button("Dispatch Supplies", width='stretch')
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

        latest_dispatch = get_latest_dispatched_supply(user["username"])
        default_cargo = ""
        if latest_dispatch:
            sent_parts = latest_dispatch.get("data", {}).get("parts_sent", [])
            if sent_parts:
                summary = ", ".join(f"{p.get('quantity','?')}x {p.get('name','?')}" for p in sent_parts)
                default_cargo = f"Supplies from dispatch #{latest_dispatch['id'][:8]}: {summary}"
                st.caption(f"Pre-filling cargo from your most recent dispatch (Block #{latest_dispatch['block_index']}).")

        dispatch_key = latest_dispatch["id"][:8] if latest_dispatch else "none"
        with st.form("supplier_transport_form"):
            cargo = st.text_input("Cargo Description", value=default_cargo,
                                  key=f"sup_cargo_{dispatch_key}")
            c1, c2 = st.columns(2)
            origin = c1.text_input("Origin", key="sup_origin")
            destination = c2.text_input("Destination", key="sup_dest")
            conditions = st.text_input("Shipping Conditions (optional)", key="sup_cond")
            submitted = st.form_submit_button("Request Transport", width='stretch')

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

    pending_transport = len(get_pending_for_role("Transporter"))
    requests_label = f"Transportation Requests ({pending_transport})" if pending_transport else "Transportation Requests"

    tabs = st.tabs([
        requests_label,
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

            eta = st.date_input(
                "Estimated Arrival Date",
                value=date.today() + timedelta(days=3),
                min_value=date.today(),
            )
            submitted = st.form_submit_button("Confirm Shipment", width='stretch')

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
                    update_request_status(rid, "IN_TRANSIT",
                                          f"Shipment in transit. Tracking: {tracking_no}, ETA: {eta_str}")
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

    awaiting = len(get_in_transit_shipments())
    incoming_label = f"Record Incoming Shipment ({awaiting})" if awaiting else "Record Incoming Shipment"

    tabs = st.tabs([
        incoming_label,
        "Record Receipt",
        "Dispatch to Customer",
        "Warehouse Receipts",
        "Blockchain Ledger",
    ])

    # ── Tab 1: In-Transit Shipments ─────────────────────────────────────
    with tabs[0]:
        st.subheader("In-Transit Shipments Awaiting Receipt")
        shipments = [r for r in get_all_requests()
                     if r["type"] == "CONFIRM_SHIPMENT" and r["status"] == "IN_TRANSIT"]
        if not shipments:
            st.info("No shipments currently in transit.")
        else:
            for r in shipments:
                show_request_card(r)

    # ── Tab 2: Record Receipt ───────────────────────────────────────────
    with tabs[1]:
        st.subheader("Record Incoming Shipment")

        in_transit = get_in_transit_shipments()
        shipment_opts = {"— Manual entry —": None}
        for ship in in_transit:
            data = ship.get("data", {})
            label = (f"#{ship['id'][:8]} · {data.get('cargo','cargo')[:40]} "
                     f"· from {data.get('origin','?')}")
            shipment_opts[label] = ship

        selected_label = st.selectbox("Incoming Shipment",
                                      list(shipment_opts.keys()),
                                      key="warehouse_shipment_pick")
        selected_ship = shipment_opts[selected_label]
        default_cargo = selected_ship.get("data", {}).get("cargo", "") if selected_ship else ""
        ship_key = selected_ship["id"][:8] if selected_ship else "manual"

        with st.form("warehouse_receipt_form"):
            cargo = st.text_input("Cargo Description", value=default_cargo,
                                  key=f"wh_cargo_{ship_key}")
            c1, c2 = st.columns(2)
            quantity = c1.text_input("Quantity", key=f"wh_qty_{ship_key}")
            location = c2.text_input("Storage Location", placeholder="e.g. Bay A-12",
                                     key=f"wh_loc_{ship_key}")
            submitted = st.form_submit_button("Record Receipt", width='stretch')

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
                    update_request_status(rid, "COMPLETED",
                                          f"Goods stored at {location} by {user['name']}")
                    if selected_ship:
                        update_request_status(selected_ship["id"], "STORED",
                                              f"Received and stored by {user['name']} in {location}")
                        # Also mark the corresponding CONFIRM_SHIPMENT as STORED
                        confirm = next(
                            (r for r in get_all_requests()
                             if r["type"] == "CONFIRM_SHIPMENT"
                             and r.get("data", {}).get("request_ref") == selected_ship["id"]),
                            None,
                        )
                        if confirm:
                            update_request_status(confirm["id"], "STORED",
                                                  f"Received at warehouse — {location} by {user['name']}")
                    st.success(f"Warehouse receipt recorded!  Block #{block.index}")
                    st.rerun()

    # ── Tab 3: Dispatch to Customer ─────────────────────────────────────
    with tabs[2]:
        st.subheader("Dispatch Goods to Customer")

        stored_receipts = [r for r in get_all_requests()
                           if r["type"] == "WAREHOUSE_RECEIPT"
                           and r["status"] == "COMPLETED"]
        receipt_opts = {f"#{r['id'][:8]} · {r.get('data', {}).get('cargo', 'cargo')[:40]}": r
                        for r in stored_receipts}

        if not receipt_opts:
            st.info("No stored goods available for dispatch. Record a warehouse receipt first.")
        else:
            with st.form("dispatch_customer_form"):
                selected_receipt_label = st.selectbox(
                    "Select Stored Goods (Warehouse Receipt)",
                    list(receipt_opts.keys()),
                    key="dispatch_receipt_pick",
                )
                selected_receipt = receipt_opts[selected_receipt_label]
                default_cargo = selected_receipt.get("data", {}).get("cargo", "")

                cargo = st.text_input("Cargo Description", value=default_cargo)
                c1, c2 = st.columns(2)
                quantity = c1.text_input("Quantity")
                customer_ref = c2.text_input("Customer Reference", placeholder="e.g. customer1")
                notes = st.text_area("Dispatch Notes", placeholder="Any special handling instructions")
                submitted = st.form_submit_button("Dispatch to Customer", width='stretch')

                if submitted:
                    if not cargo or not quantity or not customer_ref:
                        st.error("Cargo, quantity, and customer reference are required.")
                    else:
                        bc = get_bc()
                        rid, xml, path = create_dispatch_to_customer(
                            user["username"], cargo, quantity, customer_ref, notes)
                        block = bc.add_block(xml)
                        add_request(rid, "DISPATCH_TO_CUSTOMER",
                                    user["username"], "Warehouse", "Customer",
                                    {"cargo": cargo, "quantity": quantity,
                                     "customer_ref": customer_ref, "notes": notes},
                                    path, block.index)
                        st.success(f"Goods dispatched to customer!  Block #{block.index}")
                        st.rerun()

    # ── Tab 4: View Receipts ────────────────────────────────────────────
    with tabs[3]:
        st.subheader("All Warehouse Receipts")
        receipts = [r for r in get_all_requests() if r["type"] == "WAREHOUSE_RECEIPT"]
        show_request_list(receipts, "No warehouse receipts found.")

    # ── Tab 5: Blockchain ───────────────────────────────────────────────
    with tabs[4]:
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
