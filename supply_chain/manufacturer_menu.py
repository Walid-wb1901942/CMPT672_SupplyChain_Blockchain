"""
manufacturer_menu.py
─────────────────────────────────────────────────────────────────────────────
CLI dashboard for the Manufacturer actor.

Available actions
  1. View Pending Machine Requests (from Customer)
  2. Request Design from Designer
  3. Request Supply from Supplier
  4. Request Transportation
  5. Send Prototype to Customer
  6. View All Incoming Requests
  7. View Blockchain Ledger
  8. Logout
─────────────────────────────────────────────────────────────────────────────
"""

from blockchain import Blockchain
from xml_handler import (
    create_design_request,
    create_supply_request,
    create_transportation_request,
    create_prototype_request,
)
from data_manager import (
    add_request,
    get_pending_for_role,
    get_requests_for_role,
    update_request_status,
    find_request_by_prefix,
)
from utils import divider, prompt, prompt_optional, show_request, collect_parts


def manufacturer_menu(user: dict, blockchain: Blockchain):
    while True:
        divider(f"MANUFACTURER DASHBOARD  —  {user['name']}")
        print("  1. View Pending Machine Requests  (from Customer)")
        print("  2. Request Design                 (from Designer)")
        print("  3. Request Supply                 (from Supplier)")
        print("  4. Request Transportation")
        print("  5. Send Prototype to Customer")
        print("  6. View All Incoming Requests")
        print("  7. View Blockchain Ledger")
        print("  8. Logout")
        choice = input("\n  Enter choice: ").strip()

        if   choice == "1": _view_pending_machine_requests(user)
        elif choice == "2": _request_design(user, blockchain)
        elif choice == "3": _request_supply(user, blockchain)
        elif choice == "4": _request_transportation(user, blockchain)
        elif choice == "5": _send_prototype(user, blockchain)
        elif choice == "6": _view_all_incoming()
        elif choice == "7": blockchain.display_chain()
        elif choice == "8":
            print("\n  Logged out successfully.\n")
            break
        else:
            print("  Invalid choice.")


# ─── Actions ──────────────────────────────────────────────────────────────────

def _view_pending_machine_requests(user: dict):
    divider("PENDING MACHINE REQUESTS")
    reqs = [r for r in get_pending_for_role("Manufacturer")
            if r["type"] == "REQUEST_MACHINE"]
    if not reqs:
        print("  No pending machine requests.")
        return

    for r in reqs:
        show_request(r)

    prefix = input("\n  Enter Request ID prefix to ACCEPT (or Enter to skip): ").strip()
    if not prefix:
        return
    req = find_request_by_prefix(prefix, "Manufacturer")
    if req:
        update_request_status(req["id"], "ACCEPTED",
                              f"Accepted by {user['name']}")
        print(f"  ✓ Request {prefix}… accepted.")
    else:
        print("  ✗ Request not found.")


def _request_design(user: dict, blockchain: Blockchain):
    divider("REQUEST DESIGN FROM DESIGNER")
    machine_ref = prompt("Machine Reference")
    specs       = prompt("Specifications")

    if not machine_ref:
        print("  ✗ Machine reference is required.")
        return

    rid, xml, path = create_design_request(user["username"], machine_ref, specs)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_DESIGN",
                user["username"], "Manufacturer", "Designer",
                {"machine_ref": machine_ref, "specs": specs},
                path, block.index)

    print(f"\n  ✓ Design request sent to Designer!  Block #{block.index}")
    print(f"    Request ID : {rid[:8]}…")
    print(f"    XML saved  : {path}")


def _request_supply(user: dict, blockchain: Blockchain):
    divider("REQUEST SUPPLY FROM SUPPLIER")
    machine_ref = prompt("Machine Reference")
    parts = collect_parts("Enter required parts")

    if not parts:
        print("  ✗ At least one part is required.")
        return

    rid, xml, path = create_supply_request(user["username"], machine_ref, parts)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_SUPPLY",
                user["username"], "Manufacturer", "Supplier",
                {"machine_ref": machine_ref, "parts": parts},
                path, block.index)

    print(f"\n  ✓ Supply request sent to Supplier!  Block #{block.index}")
    print(f"    Request ID : {rid[:8]}…")
    print(f"    XML saved  : {path}")


def _request_transportation(user: dict, blockchain: Blockchain):
    divider("REQUEST TRANSPORTATION")
    cargo       = prompt("Cargo Description")
    origin      = prompt("Origin")
    destination = prompt("Destination")
    conditions  = prompt_optional("Shipping Conditions")

    if not cargo or not origin or not destination:
        print("  ✗ Cargo, origin and destination are required.")
        return

    rid, xml, path = create_transportation_request(
        user["username"], "Manufacturer", cargo, origin, destination, conditions)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_TRANSPORTATION",
                user["username"], "Manufacturer", "Transporter",
                {"cargo": cargo, "origin": origin, "destination": destination},
                path, block.index)

    print(f"\n  ✓ Transportation request sent!  Block #{block.index}")
    print(f"    Request ID : {rid[:8]}…")
    print(f"    XML saved  : {path}")


def _send_prototype(user: dict, blockchain: Blockchain):
    divider("SEND PROTOTYPE TO CUSTOMER")
    machine_ref = prompt("Machine Reference")
    description = prompt("Prototype Details / Notes")

    rid, xml, path = create_prototype_request(
        user["username"], "Manufacturer", machine_ref, description)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_PROTOTYPE",
                user["username"], "Manufacturer", "Customer",
                {"machine_ref": machine_ref, "description": description},
                path, block.index)

    print(f"\n  ✓ Prototype sent to Customer for approval!  Block #{block.index}")
    print(f"    XML saved  : {path}")


def _view_all_incoming():
    divider("ALL INCOMING REQUESTS — MANUFACTURER")
    reqs = get_requests_for_role("Manufacturer")
    if not reqs:
        print("  No requests found.")
        return
    for r in reqs:
        show_request(r)
