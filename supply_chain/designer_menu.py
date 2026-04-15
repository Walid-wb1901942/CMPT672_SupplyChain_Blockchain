"""
designer_menu.py
─────────────────────────────────────────────────────────────────────────────
CLI dashboard for the Designer actor.

Available actions
  1. View Design Requests      – see requests sent by the Manufacturer
  2. Send Design Response      – return completed design + Bill of Materials
  3. View Blockchain Ledger
  4. Logout
─────────────────────────────────────────────────────────────────────────────
"""

from blockchain import Blockchain
from xml_handler import create_design_response
from data_manager import (
    add_request, get_requests_for_role,
    update_request_status, find_request_by_prefix,
)
from utils import divider, prompt, prompt_optional, show_request, collect_bom


def designer_menu(user: dict, blockchain: Blockchain):
    while True:
        divider(f"DESIGNER DASHBOARD  —  {user['name']}")
        print("  1. View Design Requests")
        print("  2. Send Design Response  (with Bill of Materials)")
        print("  3. View Blockchain Ledger")
        print("  4. Logout")
        choice = input("\n  Enter choice: ").strip()

        if   choice == "1": _view_design_requests()
        elif choice == "2": _send_design(user, blockchain)
        elif choice == "3": blockchain.display_chain()
        elif choice == "4":
            print("\n  Logged out successfully.\n")
            break
        else:
            print("  Invalid choice.")


def _view_design_requests():
    divider("DESIGN REQUESTS")
    reqs = get_requests_for_role("Designer")
    if not reqs:
        print("  No design requests found.")
        return
    for r in reqs:
        show_request(r)


def _send_design(user: dict, blockchain: Blockchain):
    divider("SEND DESIGN RESPONSE")
    prefix    = prompt("Request ID prefix")
    cad_notes = prompt_optional("CAD / Conceptual Notes")
    bom       = collect_bom()

    if not bom:
        print("  ✗ Bill of Materials must have at least one entry.")
        return

    req = find_request_by_prefix(prefix, "Designer")
    full_ref = req["id"] if req else prefix

    rid, xml, path = create_design_response(
        user["username"], full_ref, bom, cad_notes)
    block = blockchain.add_block(xml)
    add_request(rid, "SEND_DESIGN",
                user["username"], "Designer", "Manufacturer",
                {"request_ref": full_ref, "bom_items": len(bom), "cad_notes": cad_notes},
                path, block.index)
    if req:
        update_request_status(req["id"], "COMPLETED",
                              f"Design sent by {user['name']}")

    print(f"\n  ✓ Design + BOM sent to Manufacturer!  Block #{block.index}")
    print(f"    XML saved  : {path}")
