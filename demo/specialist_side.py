# SPDX-License-Identifier: MIT
"""What arrives at the specialist, seen from the specialist's side.

A unit-conversion specialist is served with the EREBOTS A2A server
(``create_a2a_app``) and called with the EREBOTS A2A client over an in-process
HTTP transport. The request is sent twice, once with the unmodified client and
once with the filter.

The specialist is built on ``BaseSpecialist``, the class the conversion
specialist shipped with EREBOTS extends. It uses the unchanged
``build_messages`` of that class to assemble the prompt for its language
model, prints that prompt and returns a fixed answer. No language model is
called, so the output is the same on every run.
"""

import asyncio
import logging
import tempfile
from pathlib import Path

import httpx
from common import HERE, PERSON, REQUEST, InMemoryStore
from erebots.agents.a2a.client import A2AClient
from erebots.agents.a2a.server import create_a2a_app
from erebots.agents.skill import Skill
from erebots.agents.specialist import BaseSpecialist
from erebots.runtime.conversation import ConversationService
from mecudis.client import ScopedA2AClient
from mecudis.ledger import Ledger

URL = "http://conversion.test"

# The A2A SDK logs a notice that EREBOTS skills carry no tags. It does not
# concern what is shown here.
logging.getLogger("a2a").setLevel(logging.ERROR)


class RecordingConverter(BaseSpecialist):
    """Unit converter that records what it receives and calls no model."""

    def __init__(self):
        super().__init__(
            agent_name="conversion",
            api_key="not-used",
            api_base_url="http://not-used.test",
            model="not-used",
            system_prompt="You convert quantities between units of measure.",
            description="Converts quantities between units of measure.",
        )
        self.received: list[tuple[dict, list[dict]]] = []
        self.setup_skills()

    def setup_skills(self):
        self.skills.register(
            Skill(name="convert_units", description="Convert a quantity between units of the same kind.")
        )

    async def process_stream(self, message, context=None):
        self.received.append((context or {}, self.build_messages(message, context)))
        yield "70 kg are 154.32 lb."


def one_line(text: str, limit: int = 150) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


async def ask(client: A2AClient, converter: RecordingConverter, context: dict, title: str) -> None:
    client.register_agent("conversion", URL)
    answer = await client.send_message("conversion", REQUEST, context)
    received, prompt = converter.received[-1]
    print(title)
    print(f"  user identifier received: {received.get('user_id')}")
    print("  prompt the unit converter builds for its language model:")
    for message in prompt:
        print(f"    [{message['role']}] {one_line(message['content'])}")
    print(f"  answer returned: {answer.content}")
    whole = str(prompt) + str(received)
    for label, needle in [
        ("diagnosis", "type 2 diabetes"),
        ("medication", "metformin"),
        ("stable user identifier", PERSON["user_id"]),
    ]:
        print(f"  {label:<24} {'RECEIVED' if needle in whole else 'not received'}")
    print()
    await client.aclose()


async def main() -> None:
    converter = RecordingConverter()
    transport = httpx.ASGITransport(app=create_a2a_app(converter, url=URL))
    conversation = ConversationService(InMemoryStore())
    context = await conversation.build_request_context({"user_id": PERSON["user_id"]})

    print(f'Request to the unit converter: "{REQUEST}"')
    print()
    await ask(A2AClient(transport=transport), converter, context, "Unmodified EREBOTS 4.0 client:")

    with tempfile.TemporaryDirectory() as folder:
        # This step looks at the specialist's side only. The ledger of the
        # demo is the one written by scoped_forwarding.py.
        scoped = ScopedA2AClient(
            agent_cards={"conversion": {"capabilities": {}}},
            approved={},
            blocked=lambda user_id: [],
            profile=lambda user_id: PERSON["profile"],
            ledger=Ledger(Path(folder) / "ledger.jsonl"),
            key=b"demo-key-do-not-use",
            salt=b"demo-salt-do-not-use",
            transport=transport,
        )
        await ask(scoped, converter, context, "Client with the filter:")


if __name__ == "__main__":
    asyncio.run(main())
