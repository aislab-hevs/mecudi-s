# SPDX-License-Identifier: MIT
"""What both demo scripts share: the invented person and an in-memory store."""

from __future__ import annotations

import json
from pathlib import Path

from erebots.persistence.user_context import UserContext
from google.protobuf.json_format import MessageToDict

HERE = Path(__file__).parent
PERSON = json.loads((HERE / "person.json").read_text(encoding="utf-8"))
REQUEST = "How many pounds are 70 kg?"


class InMemoryStore:
    """Stands in for the EREBOTS database, with the same two methods."""

    async def get_or_create(self, user_id, seed=None):
        return UserContext(
            user_id=user_id,
            username=PERSON["username"],
            profile=PERSON["profile"],
            chat_history=PERSON["chat_history"],
        )

    async def set_chat_history(self, user_id, history):
        return None


def received_context(message) -> dict:
    """The context a specialist reads out of an A2A message."""
    return MessageToDict(message)["metadata"]["context"]


def show(title: str, context: dict) -> None:
    print(title)
    print(json.dumps(context, indent=2, sort_keys=True, ensure_ascii=False))
    print()
