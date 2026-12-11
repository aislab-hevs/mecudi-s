# SPDX-License-Identifier: MIT
"""An EREBOTS A2A client that filters what it forwards and records it.

``ScopedA2AClient`` replaces the context EREBOTS attaches to every A2A message.
It is passed to the orchestrator through its documented parameter::

    OrchestratorAgent(..., a2a_client=ScopedA2AClient(...))

It overrides ``A2AClient._message_for``, the one place where the outgoing
message is built for both the plain and the streaming call. That method is
private and ``A2AClient`` is marked experimental in EREBOTS, which is why the
dependency is pinned to a commit.
"""

from __future__ import annotations

import json
from collections.abc import Callable

from erebots.agents.a2a.client import A2AClient

from mecudis.filter import allowed_streams, declared_streams, pseudonym, scope_profile
from mecudis.ledger import Ledger, content_hash


class ScopedA2AClient(A2AClient):
    """Forwards only declared, approved and unblocked streams, under a pseudonym."""

    def __init__(
        self,
        *,
        agent_cards: dict[str, dict],
        approved: dict[str, list[str]],
        blocked: Callable[[str], list[str]],
        profile: Callable[[str], dict],
        ledger: Ledger,
        key: bytes,
        salt: bytes,
        **kwargs,
    ):
        """Bind the client to its three permission sources and the ledger.

        Args:
            agent_cards: Specialist name to its agent card, as a dict.
            approved: Specialist name to the streams the operator approved.
            blocked: Returns the streams a person blocked, by user id.
            profile: Returns a person's profile as a dict of streams, by user id.
            ledger: The person's ledger.
            key: Secret for the per-specialist pseudonyms.
            salt: Salt for the content hashes in the ledger.
            **kwargs: Passed to :class:`A2AClient`.
        """
        super().__init__(**kwargs)
        self._cards = agent_cards
        self._approved = approved
        self._blocked = blocked
        self._profile = profile
        self._ledger = ledger
        self._key = key
        self._salt = salt

    async def _message_for(self, agent_name, content, context, task_id):
        context = context or {}
        user_id = context.get("user_id")
        scoped: dict = {}
        released: list[str] = []
        alias = None
        if user_id:
            declared = declared_streams(self._cards.get(agent_name) or {})
            released = allowed_streams(
                declared, self._approved.get(agent_name) or [], self._blocked(user_id)
            )
            alias = pseudonym(self._key, user_id, agent_name)
            scoped["user_id"] = alias
            fields = scope_profile(self._profile(user_id), released)
            if fields:
                scoped["user_context"] = "Profile: " + json.dumps(fields, sort_keys=True)
        # The orchestrator's note on how a fan-out was split holds no personal data.
        if "delegation" in context:
            scoped["delegation"] = context["delegation"]
        # The chat history is never forwarded: only the current request leaves.

        self._ledger.append(
            "forward",
            recipient=agent_name,
            pseudonym=alias,
            released=released,
            context_keys=sorted(scoped),
            content_sha256=content_hash(self._salt, {"content": content, "context": scoped}),
        )
        return await super()._message_for(agent_name, content, scoped, task_id)
