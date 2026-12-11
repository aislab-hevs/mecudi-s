# SPDX-License-Identifier: MIT
"""The permission rule and the pieces it needs.

A data stream is forwarded to a specialist only if three conditions hold:
the specialist declares the stream in its agent card, the operator approved
it, and the person has not blocked it. Nothing in this module calls a
language model, so no prompt can skip or widen the rule.
"""

from __future__ import annotations

import hashlib
import hmac

# URI of the agent-card extension in which a specialist declares its data needs.
DATA_NEEDS_EXTENSION = "urn:mecudi-s:data-needs:v1"


def declared_streams(agent_card: dict) -> dict[str, str]:
    """Read the declared data needs from an agent card.

    The declaration is an entry in ``capabilities.extensions`` with the URI
    :data:`DATA_NEEDS_EXTENSION` and ``params.streams``, a list of
    ``{"stream": ..., "purpose": ...}``.

    Returns:
        Stream name to purpose. Empty when the card declares nothing.
    """
    extensions = (agent_card.get("capabilities") or {}).get("extensions") or []
    for extension in extensions:
        if extension.get("uri") == DATA_NEEDS_EXTENSION:
            streams = (extension.get("params") or {}).get("streams") or []
            return {item["stream"]: item.get("purpose", "") for item in streams}
    return {}


def allowed_streams(declared, approved, blocked) -> list[str]:
    """Streams that are declared, approved and not blocked, in sorted order."""
    return sorted((set(declared) & set(approved)) - set(blocked))


def pseudonym(key: bytes, user_id: str, agent_name: str) -> str:
    """A stable identifier for one person towards one specialist.

    Two specialists receive different pseudonyms for the same person. The key
    stays on the side of the person's assistant.
    """
    digest = hmac.new(key, f"{user_id}|{agent_name}".encode(), hashlib.sha256).hexdigest()
    return f"p-{digest[:16]}"


def scope_profile(profile: dict, streams: list[str]) -> dict:
    """The part of a profile that may be forwarded."""
    return {stream: profile[stream] for stream in streams if stream in profile}
