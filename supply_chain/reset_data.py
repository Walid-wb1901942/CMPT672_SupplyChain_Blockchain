"""
reset_data.py
─────────────────────────────────────────────────────────────────────────────
Utility script that wipes all generated data so the simulation can be
demonstrated from a clean state.

Deletes
  data/blockchain.json
  data/requests.json
  data/transactions/*.xml

Does NOT delete
  data/users.json   (credentials are preserved)

Usage
──────
  python reset_data.py
─────────────────────────────────────────────────────────────────────────────
"""

import os
import glob

FILES_TO_DELETE = [
    os.path.join("data", "blockchain.json"),
    os.path.join("data", "requests.json"),
]

DIRS_TO_CLEAN = [
    os.path.join("data", "transactions"),
]


def reset():
    print("\n  Resetting simulation data…\n")

    for path in FILES_TO_DELETE:
        if os.path.exists(path):
            os.remove(path)
            print(f"  ✓ Deleted  {path}")
        else:
            print(f"  – Skipped  {path}  (not found)")

    for directory in DIRS_TO_CLEAN:
        xml_files = glob.glob(os.path.join(directory, "*.xml"))
        for f in xml_files:
            os.remove(f)
        if xml_files:
            print(f"  ✓ Deleted  {len(xml_files)} XML file(s) from  {directory}/")
        else:
            print(f"  – No XML files found in  {directory}/")

    print("\n  Reset complete. Run  python main.py  for a fresh demo.\n")


if __name__ == "__main__":
    confirm = input("  This will erase all blockchain and transaction data. Continue? [y/N]: ")
    if confirm.strip().lower() == "y":
        reset()
    else:
        print("  Cancelled.\n")
