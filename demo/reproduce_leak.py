# SPDX-License-Identifier: MIT
"""Reproduce what unmodified EREBOTS 4.0 forwards to the unit converter.

The script calls two pieces of EREBOTS exactly as the orchestrator does:
``ConversationService.build_request_context`` builds the context of a turn,
and ``A2AClient._message_for`` puts it into the A2A message. No language model
and no network are involved, so the output is the same on every run.
"""

import asyncio

from common import PERSON, REQUEST, InMemoryStore, received_context, show
from erebots.agents.a2a.client import A2AClient
from erebots.runtime.conversation import ConversationService


async def main() -> None:
    conversation = ConversationService(InMemoryStore())
    context = await conversation.build_request_context({"user_id": PERSON["user_id"]})
    message = await A2AClient()._message_for("conversion", REQUEST, context, None)

    print(f'Request to the unit converter: "{REQUEST}"')
    print()
    show("Context the unit converter receives from unmodified EREBOTS 4.0:", received_context(message))

    received = str(received_context(message))
    for label, needle in [
        ("diagnosis", "type 2 diabetes"),
        ("medication", "metformin"),
        ("stable user identifier", PERSON["user_id"]),
    ]:
        print(f"  {label:<24} {'RECEIVED' if needle in received else 'not received'}")


if __name__ == "__main__":
    asyncio.run(main())
