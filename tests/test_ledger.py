# SPDX-License-Identifier: MIT
import json

from mecudis.ledger import Ledger, verify


def filled(path):
    ledger = Ledger(path, clock=lambda: "2026-01-01T00:00:00Z")
    for index in range(3):
        ledger.append("forward", recipient="a", pseudonym="p", released=[], context_keys=[], content_sha256=str(index))
    return ledger


def test_intact_chain_verifies(tmp_path):
    ledger = filled(tmp_path / "l.jsonl")
    result = verify(ledger.path)
    assert result["ok"] and result["rows"] == 3 and result["head"] == ledger.head


def test_changed_row_is_detected(tmp_path):
    ledger = filled(tmp_path / "l.jsonl")
    rows = [json.loads(line) for line in ledger.path.read_text().splitlines()]
    rows[1]["recipient"] = "b"
    ledger.path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    result = verify(ledger.path)
    assert not result["ok"] and "row 2" in result["error"]


def test_removed_row_is_detected(tmp_path):
    ledger = filled(tmp_path / "l.jsonl")
    lines = ledger.path.read_text().splitlines()
    ledger.path.write_text(lines[0] + "\n" + lines[2] + "\n")
    assert not verify(ledger.path)["ok"]


def test_replaced_chain_fails_the_checkpoint(tmp_path):
    first = filled(tmp_path / "a.jsonl")
    other = Ledger(tmp_path / "b.jsonl", clock=lambda: "2026-01-02T00:00:00Z")
    other.append("forward", recipient="x", pseudonym="p", released=[], context_keys=[], content_sha256="z")
    assert verify(other.path)["ok"]
    assert not verify(other.path, checkpoint=first.head)["ok"]
    assert verify(first.path, checkpoint=first.head)["ok"]


def test_reopened_ledger_continues_the_chain(tmp_path):
    ledger = filled(tmp_path / "l.jsonl")
    again = Ledger(ledger.path, clock=lambda: "2026-01-01T00:00:01Z")
    again.append("permission", actor="person", action="block", recipient="*", streams=["diet"])
    assert verify(ledger.path)["rows"] == 4
