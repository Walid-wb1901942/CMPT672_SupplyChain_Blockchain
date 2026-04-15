"""
utils.py
─────────────────────────────────────────────────────────────────────────────
Shared display and input-validation helpers used across all actor menus.
─────────────────────────────────────────────────────────────────────────────
"""

W = 64   # console width for dividers


def divider(title: str = ""):
    """Prints a horizontal rule, optionally with a centred title."""
    print("\n" + "─" * W)
    if title:
        print(f"  {title}")
        print("─" * W)


def banner(text: str):
    print("\n" + "=" * W)
    print(f"  {text}")
    print("=" * W)


def prompt(label: str) -> str:
    """Reads a non-empty stripped string from stdin."""
    return input(f"  {label:<24}: ").strip()


def prompt_optional(label: str) -> str:
    """Same as prompt() but allows empty input."""
    return input(f"  {label:<24}: ").strip()


def choose(label: str, options: list[str]) -> str:
    """Presents a numbered list and returns the chosen option string."""
    print(f"\n  {label}")
    for i, opt in enumerate(options, 1):
        print(f"    {i}. {opt}")
    while True:
        raw = input("  Choice: ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print("  Invalid — enter a number from the list.")


def show_request(r: dict):
    """Prints a compact summary of a single request record."""
    print(f"\n  ┌─ {r['type']}")
    print(f"  │  ID      : {r['id'][:8]}…")
    print(f"  │  From    : {r['from_user']} ({r['from_role']})")
    print(f"  │  Status  : {r['status']}")
    print(f"  │  Block   : #{r['block_index']}")
    data = r.get("data", {})
    for k, v in data.items():
        if isinstance(v, list):
            print(f"  │  {k:<10}: {v}")
        else:
            print(f"  │  {k:<10}: {v}")
    if r.get("responses"):
        for resp in r["responses"]:
            print(f"  │  Reply   : {resp['note']}")
    print(f"  └─ {r['created_at'][:19]}")


def collect_parts(prompt_label: str = "Enter parts") -> list:
    """
    Interactive loop to collect a list of parts.
    Each part has: name, quantity, and an optional extra field.
    Returns a list of dicts.
    """
    parts = []
    print(f"\n  {prompt_label} (leave Name blank to finish):")
    while True:
        name = input("    Part Name : ").strip()
        if not name:
            break
        qty  = input("    Quantity  : ").strip() or "1"
        parts.append({"name": name, "quantity": qty})
    return parts


def collect_bom() -> list:
    """
    Interactive loop for a Bill of Materials (name, quantity, material).
    Returns list of dicts.
    """
    bom = []
    print("\n  Enter Bill of Materials (leave Name blank to finish):")
    while True:
        name = input("    Part Name : ").strip()
        if not name:
            break
        qty      = input("    Quantity  : ").strip() or "1"
        material = input("    Material  : ").strip() or "N/A"
        bom.append({"name": name, "quantity": qty, "material": material})
    return bom
