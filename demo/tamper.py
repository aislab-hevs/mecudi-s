# SPDX-License-Identifier: MIT
"""Copy a ledger and change one row, to show that the check notices it.

Usage: python demo/tamper.py LEDGER.jsonl TAMPERED.jsonl
"""

import json
import sys
from pathlib import Path

source, target = Path(sys.argv[1]), Path(sys.argv[2])
rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
for row in rows:
    if row["kind"] == "forward" and row["released"]:
        row["released"] = []  # pretend nothing was released
        break
target.write_text("".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8", newline="\n")
print(f"changed row {row['seq']} in a copy of the ledger")
