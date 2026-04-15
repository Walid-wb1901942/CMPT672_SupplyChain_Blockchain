"""
supplier_menu.py
─────────────────────────────────────────────────────────────────────────────
CLI dashboard for the Supplier actor.

Available actions
  1. View Supply Requests           – see part requests from Manufacturer
  2. Send Supplies                  – dispatch parts and record on blockchain
  3. Request Transportation         – arrange shipment of dispatched parts
  4. View Blockchain Ledger
  5. Logout
─────────────────────────────────────────────────────────────────────────────
"""

from blockchain import Blockchain
from xml_handler import create_supply_response, create_transportation_request
from data_manager import (
    add_request, get_requests_for_role,
    update_request_status, find_request_by_prefix,
)
from utils import divider, prompt, prompt_optional, show_request, collect_parts


def supplier_menu(user: dict, blockchain: Blockchain):
    while True:
        divider(f"SUPPLIER DASHBOARD  —  {user['name']}")
        print("  1. View Supply Requests")
        print("  2. Send Supplies")
        print("  3. Request Transportation for Supplies")
        print("  4. View Blockchain Ledger")
        print("  5. Logout")
        choice = input("\n  Enter choice: ").strip()

        if   choice == "1": _view_supply_requests()
        elif choice == "2": _send_supply(user, blockchain)
        elif choice == "3": _request_transport(user, blockchain)
        elif choice == "4": blockchain.display_chain()
        elif choice == "5":
            print("\n  Logged out successfully.\n")
            break
        else:
            print("  Invalid choice.")


def _view_supply_requests():
    divider("SUPPLY REQUESTS")
    reqs = get_requests_for_role("Supplier")
    if not reqs:
        print("  No supply requests found.")
        return
    for r in reqs:
        show_request(r)


def _send_supply(user: dict, blockchain: Blockchain):
    divider("SEND SUPPLIES")
    prefix = prompt("Request ID prefix")
    req    = find_request_by_prefix(prefix, "Supplier")
    if not req:
        print("  ✗ Supply request not found. Check the ID prefix.")
        return

    show_request(req)
    parts_sent = collect_parts("Enter parts being dispatched")
    if not parts_sent:
        print("  ✗ At least one part is required.")
        return

    rid, xml, path = create_supply_response(
        user["username"], req["id"], parts_sent)
    block = blockchain.add_block(xml)
    add_request(rid, "SEND_SUPPLY",
                user["username"], "Supplier", "Manufacturer",
                {"request_ref": req["id"], "parts_sent": parts_sent},
                path, block.index)
    update_request_status(req["id"], "COMPLETED",
                          f"Supplies dispatched by {user['name']}")

    print(f"\n  ✓ Supplies dispatched to Manufacturer!  Block #{block.index}")
    print(f"    XML saved  : {path}")
    print("    Invoices are embedded in the XML document.")


def _request_transport(user: dict, blockchain: Blockchain):
    divider("REQUEST TRANSPORTATION FOR SUPPLIES")
    cargo       = prompt("Cargo Description")
    origin      = prompt("Origin")
    destination = prompt("Destination")
    conditions  = prompt_optional("Shipping Conditions")

    if not cargo or not origin or not destination:
        print("  ✗ Cargo, origin and destination are required.")
        return

    rid, xml, path = create_transportation_request(
        user["username"], "Supplier", cargo, origin, destination, conditions)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_TRANSPORTATION",
                user["username"], "Supplier", "Transporter",
                {"cargo": cargo, "origin": origin, "destination": destination},
                path, block.index)

    print(f"\n  ✓ Transportation requested!  Block #{block.index}")
    print(f"    Request ID : {rid[:8]}…")
    print(f"    XML saved  : {path}")
