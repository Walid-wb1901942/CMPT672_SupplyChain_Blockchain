"""
warehouse_menu.py
─────────────────────────────────────────────────────────────────────────────
CLI dashboard for the Warehouse actor.

Available actions
  1. Record Incoming Shipment  – log receipt of goods into the blockchain
  2. View All Warehouse Receipts
  3. View Blockchain Ledger
  4. Logout
─────────────────────────────────────────────────────────────────────────────
"""

from blockchain import Blockchain
from xml_handler import create_warehouse_receipt
from data_manager import add_request, get_all_requests
from utils import divider, prompt, show_request


def warehouse_menu(user: dict, blockchain: Blockchain):
    while True:
        divider(f"WAREHOUSE DASHBOARD  —  {user['name']}")
        print("  1. Record Incoming Shipment")
        print("  2. View All Warehouse Receipts")
        print("  3. View Blockchain Ledger")
        print("  4. Logout")
        choice = input("\n  Enter choice: ").strip()

        if   choice == "1": _record_receipt(user, blockchain)
        elif choice == "2": _view_receipts()
        elif choice == "3": blockchain.display_chain()
        elif choice == "4":
            print("\n  Logged out successfully.\n")
            break
        else:
            print("  Invalid choice.")


def _record_receipt(user: dict, blockchain: Blockchain):
    divider("RECORD INCOMING SHIPMENT")
    cargo    = prompt("Cargo Description")
    quantity = prompt("Quantity")
    location = prompt("Storage Location")

    if not cargo or not quantity or not location:
        print("  ✗ All fields are required.")
        return

    rid, xml, path = create_warehouse_receipt(
        user["username"], cargo, quantity, location)
    block = blockchain.add_block(xml)
    add_request(rid, "WAREHOUSE_RECEIPT",
                user["username"], "Warehouse", "All",
                {"cargo": cargo, "quantity": quantity, "location": location},
                path, block.index)

    print(f"\n  ✓ Warehouse receipt recorded on blockchain!")
    print(f"    Block #    : {block.index}")
    print(f"    XML saved  : {path}")


def _view_receipts():
    divider("WAREHOUSE RECEIPTS")
    receipts = [r for r in get_all_requests()
                if r["type"] == "WAREHOUSE_RECEIPT"]
    if not receipts:
        print("  No warehouse receipts found.")
        return
    for r in receipts:
        show_request(r)
