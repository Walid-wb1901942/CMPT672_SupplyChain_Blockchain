"""
customer_menu.py
─────────────────────────────────────────────────────────────────────────────
CLI dashboard for the Customer actor.

Available actions
  1. Request Machine          – submit a new machine order to the Manufacturer
  2. Request Prototype Review – ask the Manufacturer to present a prototype
  3. Approve / Reject Prototype – respond to an incoming prototype
  4. View My Requests         – track all requests the customer has made
  5. View Blockchain Ledger
  6. Logout
─────────────────────────────────────────────────────────────────────────────
"""

from blockchain import Blockchain
from xml_handler import create_machine_request, create_prototype_request
from data_manager import (
    add_request, get_requests_by_user,
    get_pending_for_role, update_request_status,
    find_request_by_prefix,
)
from utils import divider, prompt, prompt_optional, show_request


def customer_menu(user: dict, blockchain: Blockchain):
    while True:
        divider(f"CUSTOMER DASHBOARD  —  {user['name']}")
        print("  1. Request Machine")
        print("  2. Request Prototype Review")
        print("  3. Approve / Reject Incoming Prototype")
        print("  4. View My Requests")
        print("  5. View Blockchain Ledger")
        print("  6. Logout")
        choice = input("\n  Enter choice: ").strip()

        if   choice == "1": _request_machine(user, blockchain)
        elif choice == "2": _request_prototype(user, blockchain)
        elif choice == "3": _approve_prototype(user)
        elif choice == "4": _view_my_requests(user)
        elif choice == "5": blockchain.display_chain()
        elif choice == "6":
            print("\n  Logged out successfully.\n")
            break
        else:
            print("  Invalid choice — please enter a number between 1 and 6.")


# ─── Actions ──────────────────────────────────────────────────────────────────

def _request_machine(user: dict, blockchain: Blockchain):
    divider("REQUEST A MACHINE")
    machine_type = prompt("Machine Type")
    quantity     = prompt("Quantity")
    notes        = prompt_optional("Special Notes")

    if not machine_type or not quantity:
        print("  ✗ Machine type and quantity are required.")
        return

    rid, xml, path = create_machine_request(
        user["username"], machine_type, quantity, notes)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_MACHINE",
                user["username"], "Customer", "Manufacturer",
                {"machine_type": machine_type, "quantity": quantity, "notes": notes},
                path, block.index)

    print(f"\n  ✓ Machine request submitted!")
    print(f"    Request ID  : {rid[:8]}…")
    print(f"    XML saved   : {path}")
    print(f"    Block #     : {block.index}")
    print(f"    Block Hash  : {block.hash[:32]}…")


def _request_prototype(user: dict, blockchain: Blockchain):
    divider("REQUEST PROTOTYPE REVIEW")
    machine_ref = prompt("Machine Reference")
    description = prompt_optional("Description / Notes")

    rid, xml, path = create_prototype_request(
        user["username"], "Customer", machine_ref, description)
    block = blockchain.add_block(xml)
    add_request(rid, "REQUEST_PROTOTYPE",
                user["username"], "Customer", "Manufacturer",
                {"machine_ref": machine_ref, "description": description},
                path, block.index)

    print(f"\n  ✓ Prototype review requested!  Block #{block.index}")


def _approve_prototype(user: dict):
    """
    The Customer can approve or reject a prototype that the Manufacturer
    has sent (stored as REQUEST_PROTOTYPE where to_role == 'Customer').
    """
    divider("INCOMING PROTOTYPES")
    # Prototypes sent to Customer appear as requests from Manufacturer → Customer
    from data_manager import get_requests_for_role
    all_for_customer = [r for r in get_requests_for_role("Customer")
                        if r["type"] == "REQUEST_PROTOTYPE" and r["status"] == "PENDING"]
    if not all_for_customer:
        print("  No pending prototype approvals.")
        return

    for r in all_for_customer:
        show_request(r)

    prefix = input("\n  Enter Request ID prefix to act on (or Enter to skip): ").strip()
    if not prefix:
        return

    req = find_request_by_prefix(prefix, "Customer")
    if not req:
        print("  ✗ Request not found.")
        return

    action = input("  Approve or Reject? [A/R]: ").strip().upper()
    if action == "A":
        update_request_status(req["id"], "COMPLETED",
                              f"Prototype approved by {user['name']}")
        print("  ✓ Prototype approved.")
    elif action == "R":
        reason = prompt_optional("Rejection Reason")
        update_request_status(req["id"], "REJECTED",
                              f"Prototype rejected by {user['name']}: {reason}")
        print("  ✓ Prototype rejected.")
    else:
        print("  Unrecognised option — no action taken.")


def _view_my_requests(user: dict):
    divider("MY REQUESTS")
    requests = get_requests_by_user(user["username"])
    if not requests:
        print("  No requests found.")
        return
    for r in requests:
        show_request(r)
