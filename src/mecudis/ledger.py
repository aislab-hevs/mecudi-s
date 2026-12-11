# SPDX-License-Identifier: MIT
"""Append-only, hash-chained ledger of forwarded messages and permission changes.

Each row holds the hash of the previous row, so a later change to any row
breaks the chain from that row on. A row never holds message content. It
holds a salted hash of the content, and the content stays on the person's
device.

Detecting that the whole file was replaced by another valid chain needs a
checkpoint, the head hash the person noted earlier. ``verify`` accepts one.

Command line::

    python -m mecudis.ledger verify LEDGER.jsonl [--checkpoint HASH]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

GENESIS = "0" * 64


def canonical(value) -> str:
    """Deterministic JSON, the form every hash is computed over."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def content_hash(salt: bytes, value) -> str:
    """Salted SHA-256 of a forwarded payload."""
    return hashlib.sha256(salt + canonical(value).encode()).hexdigest()


def _row_hash(prev: str, body: dict) -> str:
    return hashlib.sha256((prev + canonical(body)).encode()).hexdigest()


def _utc_now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Ledger:
    """One person's ledger, stored as JSON lines."""

    def __init__(self, path: str | Path, clock: Callable[[], str] = _utc_now):
        self.path = Path(path)
        self._clock = clock
        self._seq = 0
        self.head = GENESIS
        if self.path.exists():
            result = verify(self.path)
            if not result["ok"]:
                raise ValueError(f"ledger is not intact: {result['error']}")
            self._seq, self.head = result["rows"], result["head"]

    @property
    def rows(self) -> int:
        """Number of rows written so far."""
        return self._seq

    def append(self, kind: str, **fields) -> dict:
        """Append one row and return it."""
        self._seq += 1
        body = {"seq": self._seq, "ts": self._clock(), "kind": kind, **fields}
        row = {**body, "prev": self.head, "hash": _row_hash(self.head, body)}
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(canonical(row) + "\n")
        self.head = row["hash"]
        return row


def read(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def verify(path: str | Path, checkpoint: str | None = None) -> dict:
    """Recompute the chain.

    Returns:
        ``ok``, the number of ``rows``, the ``head`` hash and, on failure, an
        ``error`` naming the first row that does not fit.
    """
    prev, count = GENESIS, 0
    seen_checkpoint = checkpoint is None
    for row in read(path):
        count += 1
        body = {key: value for key, value in row.items() if key not in ("prev", "hash")}
        if row.get("seq") != count:
            return {"ok": False, "rows": count, "head": prev, "error": f"row {count}: wrong sequence number"}
        if row.get("prev") != prev:
            return {"ok": False, "rows": count, "head": prev, "error": f"row {count}: does not follow row {count - 1}"}
        if row.get("hash") != _row_hash(prev, body):
            return {"ok": False, "rows": count, "head": prev, "error": f"row {count}: content was changed"}
        prev = row["hash"]
        seen_checkpoint = seen_checkpoint or prev == checkpoint
    if not seen_checkpoint:
        return {"ok": False, "rows": count, "head": prev, "error": "checkpoint is not part of this chain"}
    return {"ok": True, "rows": count, "head": prev, "error": None}


def summary(path: str | Path) -> list[str]:
    """What the ledger says was sent to whom. Counts and stream names only."""
    per_recipient: dict[str, dict] = {}
    for row in read(path):
        if row["kind"] != "forward":
            continue
        entry = per_recipient.setdefault(row["recipient"], {"messages": 0, "streams": set()})
        entry["messages"] += 1
        entry["streams"].update(row["released"])
    lines = []
    for recipient in sorted(per_recipient):
        entry = per_recipient[recipient]
        streams = ", ".join(sorted(entry["streams"])) or "none"
        lines.append(f"  {recipient}: {entry['messages']} message(s), streams released: {streams}")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m mecudis.ledger")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("verify", help="recompute the hash chain of a ledger")
    check.add_argument("ledger")
    check.add_argument("--checkpoint", help="a head hash noted earlier that must be part of the chain")
    args = parser.parse_args(argv)

    result = verify(args.ledger, args.checkpoint)
    if not result["ok"]:
        print(f"LEDGER NOT INTACT: {result['error']}")
        return 1
    print(f"ledger intact: {result['rows']} rows, head {result['head'][:16]}")
    for line in summary(args.ledger):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
