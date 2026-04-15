"""
auth.py
─────────────────────────────────────────────────────────────────────────────
User authentication for the Supply Chain Blockchain System.

Credentials are stored in  data/users.json.
If the file does not exist it is created automatically with the six
default accounts listed below (all share the password "pass123").

  Username       Role
  ─────────────  ─────────────
  customer1      Customer
  manufacturer1  Manufacturer
  designer1      Designer
  supplier1      Supplier
  transporter1   Transporter
  warehouse1     Warehouse

Note: passwords are stored in plain text as this is an academic simulation.
A production system must use salted password hashing (e.g. bcrypt).
─────────────────────────────────────────────────────────────────────────────
"""

import json
import os

USERS_FILE = os.path.join("data", "users.json")

_DEFAULT_USERS = [
    {"username": "customer1",     "password": "pass123", "role": "Customer",     "name": "Alice Johnson"},
    {"username": "manufacturer1", "password": "pass123", "role": "Manufacturer", "name": "Bob Smith"},
    {"username": "designer1",     "password": "pass123", "role": "Designer",     "name": "Carol White"},
    {"username": "supplier1",     "password": "pass123", "role": "Supplier",     "name": "David Brown"},
    {"username": "transporter1",  "password": "pass123", "role": "Transporter",  "name": "Eve Davis"},
    {"username": "warehouse1",    "password": "pass123", "role": "Warehouse",    "name": "Frank Miller"},
]


def _bootstrap_users_file():
    """Creates users.json with default accounts if the file is absent."""
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump({"users": _DEFAULT_USERS}, f, indent=2)


def _load_users() -> list:
    _bootstrap_users_file()
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)["users"]


def login(username: str, password: str) -> dict | None:
    """
    Validates the supplied credentials against the user store.

    Returns the user dict  {"username", "password", "role", "name"}
    on success, or  None  on failure.
    """
    for user in _load_users():
        if user["username"] == username and user["password"] == password:
            return user
    return None
