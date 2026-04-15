"""
data_manager.py
─────────────────────────────────────────────────────────────────────────────
Manages the shared supply-chain request board persisted in data/requests.json.

All actors read and write to this file to simulate the inter-actor
message exchange that would occur over a real network in production.

Request schema
──────────────
{
  "id"          : str   – UUID
  "type"        : str   – e.g. "REQUEST_MACHINE"
  "from_user"   : str   – username of initiator
  "from_role"   : str   – role of initiator
  "to_role"     : str   – target role
  "status"      : str   – PENDING | ACCEPTED | COMPLETED | REJECTED | IN_TRANSIT
  "created_at"  : str
  "updated_at"  : str
  "data"        : dict  – type-specific summary fields
  "xml_path"    : str   – path to the saved XML file
  "block_index" : int   – index of the corresponding blockchain block
  "responses"   : list  – [{note, timestamp}, ...]
}
─────────────────────────────────────────────────────────────────────────────
"""

import json
import os
from datetime import datetime

REQUESTS_FILE = os.path.join("data", "requests.json")


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _load() -> dict:
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(REQUESTS_FILE):
        _write({"requests": []})
    with open(REQUESTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _write(data: dict):
    os.makedirs("data", exist_ok=True)
    with open(REQUESTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# ─── Public API ───────────────────────────────────────────────────────────────

def add_request(request_id: str, req_type: str,
                from_user: str, from_role: str,
                to_role: str, data_summary: dict,
                xml_path: str, block_index: int):
    """Appends a new request record to the shared board."""
    db = _load()
    db["requests"].append({
        "id":          request_id,
        "type":        req_type,
        "from_user":   from_user,
        "from_role":   from_role,
        "to_role":     to_role,
        "status":      "PENDING",
        "created_at":  str(datetime.now()),
        "updated_at":  str(datetime.now()),
        "data":        data_summary,
        "xml_path":    xml_path,
        "block_index": block_index,
        "responses":   [],
    })
    _write(db)


def get_all_requests() -> list:
    """Returns the full request list."""
    return _load()["requests"]


def get_requests_for_role(role: str) -> list:
    """Returns all requests directed at the given role."""
    return [r for r in _load()["requests"] if r["to_role"] == role]


def get_requests_by_user(username: str) -> list:
    """Returns all requests submitted by the given user."""
    return [r for r in _load()["requests"] if r["from_user"] == username]


def get_pending_for_role(role: str) -> list:
    """Returns only PENDING requests for the given role."""
    return [r for r in _load()["requests"]
            if r["to_role"] == role and r["status"] == "PENDING"]


def get_request_by_id(request_id: str) -> dict | None:
    """Finds a single request by its full UUID."""
    for r in _load()["requests"]:
        if r["id"] == request_id:
            return r
    return None


def find_request_by_prefix(prefix: str, role_filter: str = None) -> dict | None:
    """
    Looks up a request whose ID starts with the given prefix.
    Optionally restricts to a specific to_role.
    Returns the first match, or None.
    """
    for r in _load()["requests"]:
        if r["id"].startswith(prefix):
            if role_filter is None or r["to_role"] == role_filter:
                return r
    return None


def update_request_status(request_id: str, status: str, response_note: str = ""):
    """
    Updates the status of an existing request and optionally appends a
    response note (used to log actor replies).
    """
    db = _load()
    for r in db["requests"]:
        if r["id"] == request_id:
            r["status"]     = status
            r["updated_at"] = str(datetime.now())
            if response_note:
                r["responses"].append({
                    "note":      response_note,
                    "timestamp": str(datetime.now()),
                })
            break
    _write(db)
