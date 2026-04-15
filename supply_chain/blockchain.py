"""
blockchain.py
─────────────────────────────────────────────────────────────────────────────
Simple Blockchain implementation for the Supply Chain Management System.
Each block wraps one XML transaction record.

Block fields
  index         – sequential block number (0 = genesis)
  timestamp     – ISO-style creation time
  data          – raw XML string of the supply-chain transaction
  previous_hash – SHA-256 hash of the preceding block
  hash          – SHA-256 hash of this block's contents

The full chain is persisted to  data/blockchain.json  after every write.
─────────────────────────────────────────────────────────────────────────────
"""

import hashlib
import json
import os
from datetime import datetime


# ─── Block ───────────────────────────────────────────────────────────────────

class Block:
    """A single immutable record in the chain."""

    def __init__(self, index: int, timestamp: str, data: str, previous_hash: str):
        self.index         = index
        self.timestamp     = timestamp
        self.data          = data           # XML transaction string
        self.previous_hash = previous_hash
        self.hash          = self.compute_hash()

    # ── Hashing ──────────────────────────────────────────────────────────────

    def compute_hash(self) -> str:
        """
        Produces a deterministic SHA-256 digest of the block's core fields.
        sort_keys=True ensures consistent serialisation regardless of dict
        insertion order (important for cross-platform reproducibility).
        """
        payload = json.dumps(
            {
                "index":         self.index,
                "timestamp":     self.timestamp,
                "data":          self.data,
                "previous_hash": self.previous_hash,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    # ── Serialisation ────────────────────────────────────────────────────────

    def to_dict(self) -> dict:
        """Converts the block to a plain dict for JSON storage."""
        return {
            "index":         self.index,
            "timestamp":     self.timestamp,
            "data":          self.data,
            "previous_hash": self.previous_hash,
            "hash":          self.hash,
        }

    @staticmethod
    def from_dict(d: dict) -> "Block":
        """
        Reconstructs a Block from a stored dict.
        The stored hash is restored directly (not recomputed) so that
        genesis/historical blocks remain byte-for-byte identical.
        """
        b = Block(d["index"], d["timestamp"], d["data"], d["previous_hash"])
        b.hash = d["hash"]
        return b

    # ── Display ──────────────────────────────────────────────────────────────

    def short_repr(self) -> str:
        label = "Genesis" if self.index == 0 else self.data[:60].replace("\n", " ").strip() + "…"
        return (
            f"  Block #{self.index:>4}\n"
            f"    Timestamp      : {self.timestamp}\n"
            f"    Prev Hash      : {self.previous_hash[:32]}…\n"
            f"    Current Hash   : {self.hash[:32]}…\n"
            f"    Data Preview   : {label}\n"
        )


# ─── Blockchain ───────────────────────────────────────────────────────────────

class Blockchain:
    """
    An append-only chain of Block objects.

    Persistence
    ───────────
    Every call to add_block() triggers a full rewrite of
    data/blockchain.json so the latest state is always on disk.
    """

    CHAIN_FILE = os.path.join("data", "blockchain.json")

    def __init__(self):
        self.chain: list[Block] = []
        self._load_chain()
        if not self.chain:
            self._create_genesis_block()

    # ── Public API ───────────────────────────────────────────────────────────

    def add_block(self, xml_data: str) -> Block:
        """
        Creates a new block from the given XML string, appends it to the
        chain, persists the chain, and returns the new block.
        """
        last = self.chain[-1]
        new_block = Block(
            index=last.index + 1,
            timestamp=str(datetime.now()),
            data=xml_data,
            previous_hash=last.hash,
        )
        self.chain.append(new_block)
        self._save_chain()
        return new_block

    def is_valid(self) -> bool:
        """
        Verifies the chain's integrity by:
          1. Recomputing each block's hash and comparing with the stored value.
          2. Confirming each block's previous_hash matches its predecessor.
        Returns True only if both checks pass for the entire chain.
        """
        for i in range(1, len(self.chain)):
            curr = self.chain[i]
            prev = self.chain[i - 1]
            if curr.hash != curr.compute_hash():
                return False
            if curr.previous_hash != prev.hash:
                return False
        return True

    def display_chain(self):
        """Prints a human-readable summary of the full chain to stdout."""
        W = 72
        print("\n" + "=" * W)
        print("  BLOCKCHAIN LEDGER".center(W))
        print("=" * W)
        for block in self.chain:
            print(block.short_repr())
        status = "✓  CHAIN IS VALID" if self.is_valid() else "✗  CHAIN TAMPERED — INTEGRITY BROKEN!"
        print(f"  Chain Integrity : {status}")
        print(f"  Total Blocks    : {len(self.chain)}")
        print("=" * W + "\n")

    # ── Persistence ──────────────────────────────────────────────────────────

    def _create_genesis_block(self):
        genesis = Block(
            index=0,
            timestamp=str(datetime.now()),
            data="Genesis Block — Supply Chain Blockchain Initialized",
            previous_hash="0",
        )
        self.chain.append(genesis)
        self._save_chain()

    def _save_chain(self):
        os.makedirs("data", exist_ok=True)
        with open(self.CHAIN_FILE, "w", encoding="utf-8") as f:
            json.dump([b.to_dict() for b in self.chain], f, indent=2)

    def _load_chain(self):
        if not os.path.exists(self.CHAIN_FILE):
            return
        try:
            with open(self.CHAIN_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.chain = [Block.from_dict(d) for d in raw]
        except (json.JSONDecodeError, KeyError, TypeError):
            # Corrupted file — start fresh
            self.chain = []
