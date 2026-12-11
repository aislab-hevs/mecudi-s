# SPDX-License-Identifier: MIT
"""The same request through the filter, with every message written to a ledger.

Usage: python demo/scoped_forwarding.py LEDGER.jsonl

The clock, the pseudonym key and the salt are fixed here so that the output
can be compared with ``expected/``. A real deployment draws the key and the
salt at random and keeps them with the person's assistant.
"""

import asyncio
import json
import sys
from pathlib import Path

from common import HERE, PERSON, REQUEST, InMemoryStore, received_context, show
from erebots.runtime.conversation import ConversationService
from mecudis.client import ScopedA2AClient
from mecudis.ledger import Ledger

DEMO_KEY = b"demo-key-do-not-use"
DEMO_SALT = b"demo-salt-do-not-use"


def fixed_clock():
    second = 0

    def tick() -> str:
        nonlocal second
        second += 1
        return f"2026-12-11T09:00:{second:02d}Z"

    return tick


async def main(ledger_path: str) -> None:
    Path(ledger_path).unlink(missing_ok=True)
    ledger = Ledger(ledger_path, clock=fixed_clock())
    cards = {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted((HERE / "agent_cards").glob("*.json"))
    }
    approved = json.loads((HERE / "operator_approved.json").read_text(encoding="utf-8"))
    blocked: list[str] = []

    for agent, streams in approved.items():
        ledger.append("permission", actor="operator", action="approve", recipient=agent, streams=streams)

    client = ScopedA2AClient(
        agent_cards=cards,
        approved=approved,
        blocked=lambda user_id: blocked,
        profile=lambda user_id: PERSON["profile"],
        ledger=ledger,
        key=DEMO_KEY,
        salt=DEMO_SALT,
    )
    conversation = ConversationService(InMemoryStore())
    context = await conversation.build_request_context({"user_id": PERSON["user_id"]})

    message = await client._message_for("conversion", REQUEST, context, None)
    print(f'Request to the unit converter: "{REQUEST}"')
    print()
    show("1. The unit converter declares no data needs. It receives:", received_context(message))

    message = await client._message_for("nutrition", "Suggest a dinner for tonight.", context, None)
    show(
        "2. The nutrition specialist declares diet, allergies and medications.\n"
        "   The operator approved diet and allergies. It receives:",
        received_context(message),
    )

    blocked.append("allergies")
    ledger.append("permission", actor="person", action="block", recipient="*", streams=["allergies"])
    message = await client._message_for("nutrition", "Suggest a dinner for tonight.", context, None)
    show("3. The person blocks allergies. The nutrition specialist now receives:", received_context(message))

    print(f"Ledger: {ledger.rows} rows, head {ledger.head[:16]}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "out/ledger.jsonl"))
