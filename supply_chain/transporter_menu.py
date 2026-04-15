"""
transporter_menu.py
─────────────────────────────────────────────────────────────────────────────
CLI dashboard for the Transporter actor.

Available actions
  1. View Transportation Requests – pending shipment assignments
  2. Confirm Shipment             – generate tracking number and ETA
  3. View Blockchain Ledger
  4. Logout
─────────────────────────────────────────────────────────────────────────────
"""

import uuid

from blockchain import Blockchain
from xml_handler import create_shipment_confirmation
from data_manager import (
    add_request, get_requests_for_role,
    update_request_status, find_request_by_prefix,
)
from utils import divider, prompt, show_request


def transporter_menu(user: dict, blockchain: Blockchain):
    while True:
        divider(f"TRANSPORTER DASHBOARD  —  {user['name']}")
        print("  1. View Transportation Requests")
        print("  2. Confirm Shipment")
        print("  3. View Blockchain Ledger")
        print("  4. Logout")
        choice = input("\n  Enter choice: ").strip()

        if   choice == "1": _view_transport_requests()
        elif choice == "2": _confirm_shipment(user, blockchain)
        elif choice == "3": blockchain.display_chain()
        elif choice == "4":
            print("\n  Logged out successfully.\n")
            break
        else:
            print("  Invalid choice.")


def _view_transport_requests():
    divider("TRANSPORTATION REQUESTS")
    reqs = get_requests_for_role("Transporter")
    if not reqs:
        print("  No transportation requests found.")
        return
    for r in reqs:
        show_request(r)


def _confirm_shipment(user: dict, blockchain: Blockchain):
    divider("CONFIRM SHIPMENT")
    prefix = prompt("Request ID prefix")
    req    = find_request_by_prefix(prefix, "Transporter")
    if not req:
        print("  ✗ Transportation request not found.")
        return

    show_request(req)
    eta = prompt("Estimated Arrival Date")

    tracking_no = f"TRK-{uuid.uuid4().hex[:8].upper()}"

    rid, xml, path = create_shipment_confirmation(
        user["username"], req["id"], tracking_no, eta)
    block = blockchain.add_block(xml)
    add_request(rid, "CONFIRM_SHIPMENT",
                user["username"], "Transporter", "All",
                {"request_ref": req["id"], "tracking": tracking_no, "eta": eta},
                path, block.index)
    update_request_status(req["id"], "IN_TRANSIT",
                          f"Shipment confirmed by {user['name']}. "
                          f"Tracking: {tracking_no}, ETA: {eta}")

    print(f"\n  ✓ Shipment confirmed and recorded on blockchain!")
    print(f"    Tracking No : {tracking_no}")
    print(f"    ETA         : {eta}")
    print(f"    Block #     : {block.index}")
    print(f"    XML saved   : {path}")
