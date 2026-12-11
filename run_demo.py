# SPDX-License-Identifier: MIT
"""Run the whole preliminary artefact and compare it with expected/.

Works the same on Linux, macOS and Windows: python run_demo.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "out"
EXPECTED = ROOT / "expected"


def run(*args: str) -> str:
    """Run one step with this Python and return what it printed."""
    result = subprocess.run(
        [sys.executable, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    sys.stderr.write(result.stderr)
    return result.stdout


def step(title: str, name: str, text: str) -> None:
    print(f"== {title} ==")
    print(text)
    (OUT / name).write_text(text, encoding="utf-8", newline="\n")


def same(name: str) -> bool:
    def read(path: Path) -> str:
        return path.read_text(encoding="utf-8").replace("\r\n", "\n")

    return (EXPECTED / name).exists() and read(OUT / name) == read(EXPECTED / name)


def main() -> int:
    OUT.mkdir(exist_ok=True)
    step("1. Leak reproduction (unmodified EREBOTS 4.0)", "1_leak.txt", run("demo/reproduce_leak.py"))
    step("2. The same request through the filter", "2_scoped.txt", run("demo/scoped_forwarding.py", "out/ledger.jsonl"))
    step("3. What arrives at the specialist", "3_specialist.txt", run("demo/specialist_side.py"))
    step("4. Ledger check", "4_verify.txt", run("-m", "mecudis.ledger", "verify", "out/ledger.jsonl"))
    step(
        "5. Ledger check after one row was changed",
        "5_tamper.txt",
        run("demo/tamper.py", "out/ledger.jsonl", "out/ledger_tampered.jsonl")
        + run("-m", "mecudis.ledger", "verify", "out/ledger_tampered.jsonl"),
    )
    print("== 6. Comparison with expected/ ==")
    status = 0
    for name in ["1_leak.txt", "2_scoped.txt", "3_specialist.txt", "4_verify.txt", "5_tamper.txt", "ledger.jsonl"]:
        if same(name):
            print(f"  same      {name}")
        else:
            print(f"  DIFFERENT {name}")
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
