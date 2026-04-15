"""
main.py
─────────────────────────────────────────────────────────────────────────────
Entry point for the Blockchain-Based Supply Chain Management System.
CMPT672 Academic Project

How to run
──────────
    python main.py

Default credentials  (all passwords: pass123)
─────────────────────────────────────────────
  customer1      │ Customer
  manufacturer1  │ Manufacturer
  designer1      │ Designer
  supplier1      │ Supplier
  transporter1   │ Transporter
  warehouse1     │ Warehouse
─────────────────────────────────────────────────────────────────────────────
"""

import os

from auth               import login
from blockchain         import Blockchain
from customer_menu      import customer_menu
from manufacturer_menu  import manufacturer_menu
from designer_menu      import designer_menu
from supplier_menu      import supplier_menu
from transporter_menu   import transporter_menu
from warehouse_menu     import warehouse_menu

# ─── Role → menu function mapping ────────────────────────────────────────────

ROLE_MENUS = {
    "Customer":     customer_menu,
    "Manufacturer": manufacturer_menu,
    "Designer":     designer_menu,
    "Supplier":     supplier_menu,
    "Transporter":  transporter_menu,
    "Warehouse":    warehouse_menu,
}

# ─── UI strings ──────────────────────────────────────────────────────────────

BANNER = r"""
╔══════════════════════════════════════════════════════════════════╗
║   BLOCKCHAIN-BASED SUPPLY CHAIN MANAGEMENT SYSTEM               ║
║   CMPT672  —  Academic Simulation                                ║
╚══════════════════════════════════════════════════════════════════╝
"""

CREDENTIALS_TABLE = """
  Default Credentials  (all passwords: pass123)
  ────────────────────────────────────────────────
  Username        Role
  ────────────────────────────────────────────────
  customer1       Customer
  manufacturer1   Manufacturer
  designer1       Designer
  supplier1       Supplier
  transporter1    Transporter
  warehouse1      Warehouse
  ────────────────────────────────────────────────
"""


# ─── Main loop ────────────────────────────────────────────────────────────────

def main():
    # Ensure required directories exist before anything tries to write to them
    os.makedirs(os.path.join("data", "transactions"), exist_ok=True)

    print(BANNER)

    # Load (or initialise) the blockchain
    blockchain = Blockchain()
    print(f"  Blockchain status : {len(blockchain.chain)} block(s) loaded.")
    status = "Valid ✓" if blockchain.is_valid() else "TAMPERED ✗"
    print(f"  Chain integrity   : {status}\n")

    while True:
        print("─" * 64)
        print("  MAIN MENU")
        print("─" * 64)
        print("  1. Login")
        print("  2. View Blockchain Ledger  (public view)")
        print("  3. Show Default Credentials")
        print("  4. Exit")
        choice = input("\n  Enter choice: ").strip()

        if choice == "1":
            _do_login(blockchain)

        elif choice == "2":
            blockchain.display_chain()

        elif choice == "3":
            print(CREDENTIALS_TABLE)

        elif choice == "4":
            print("\n  System shutdown. All data saved to  ./data/\n  Goodbye!\n")
            break

        else:
            print("  Invalid choice — enter 1, 2, 3, or 4.")


def _do_login(blockchain: Blockchain):
    print()
    username = input("  Username : ").strip()
    password = input("  Password : ").strip()
    user = login(username, password)
    if not user:
        print("  ✗ Invalid credentials. Please try again.\n")
        return

    print(f"\n  Welcome, {user['name']}!  (Role: {user['role']})")

    menu_fn = ROLE_MENUS.get(user["role"])
    if menu_fn:
        menu_fn(user, blockchain)
    else:
        print(f"  ✗ No dashboard configured for role: {user['role']}")


# ─── Entry ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    main()
