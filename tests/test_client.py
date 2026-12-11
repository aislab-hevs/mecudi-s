# SPDX-License-Identifier: MIT
import asyncio

from google.protobuf.json_format import MessageToDict
from mecudis.client import ScopedA2AClient
from mecudis.filter import DATA_NEEDS_EXTENSION
from mecudis.ledger import Ledger, read

PROFILE = {"conditions": ["type 2 diabetes"], "diet": ["vegetarian"]}
CONTEXT = {
    "user_id": "real-id",
    "user_context": f"User: maria\nProfile: {PROFILE}",
    "chat_history": [{"role": "user", "content": "I take metformin"}],
}
CARDS = {
    "conversion": {"capabilities": {}},
    "nutrition": {"capabilities": {"extensions": [{"uri": DATA_NEEDS_EXTENSION, "params": {"streams": [{"stream": "diet", "purpose": "meals"}]}}]}},
}


def build(tmp_path, agent):
    client = ScopedA2AClient(
        agent_cards=CARDS,
        approved={"nutrition": ["diet"]},
        blocked=lambda user_id: [],
        profile=lambda user_id: PROFILE,
        ledger=Ledger(tmp_path / "l.jsonl"),
        key=b"k",
        salt=b"s",
    )
    message = asyncio.run(client._message_for(agent, "How many pounds are 70 kg?", CONTEXT, None))
    return MessageToDict(message)["metadata"]["context"], read(tmp_path / "l.jsonl")


def test_specialist_without_declaration_gets_request_and_pseudonym_only(tmp_path):
    context, rows = build(tmp_path, "conversion")
    assert set(context) == {"user_id"}
    assert context["user_id"].startswith("p-") and "real-id" not in str(context)
    assert "metformin" not in str(context) and "diabetes" not in str(context)
    assert rows[-1]["released"] == [] and rows[-1]["recipient"] == "conversion"


def test_declared_and_approved_stream_is_forwarded_and_nothing_else(tmp_path):
    context, rows = build(tmp_path, "nutrition")
    assert "vegetarian" in context["user_context"]
    assert "diabetes" not in str(context) and "chat_history" not in context
    assert rows[-1]["released"] == ["diet"]


def test_ledger_row_holds_no_content(tmp_path):
    _, rows = build(tmp_path, "nutrition")
    assert "vegetarian" not in str(rows) and "pounds" not in str(rows) and "real-id" not in str(rows)
