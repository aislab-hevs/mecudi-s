# SPDX-License-Identifier: MIT
from mecudis.filter import DATA_NEEDS_EXTENSION, allowed_streams, declared_streams, pseudonym


def card(*streams):
    return {"capabilities": {"extensions": [{"uri": DATA_NEEDS_EXTENSION, "params": {"streams": [{"stream": s, "purpose": "test"} for s in streams]}}]}}


def test_stream_needs_all_three_conditions():
    declared = declared_streams(card("diet", "allergies", "medications"))
    assert allowed_streams(declared, ["diet", "allergies"], ["allergies"]) == ["diet"]


def test_approval_without_declaration_releases_nothing():
    assert allowed_streams(declared_streams({"capabilities": {}}), ["diet"], []) == []


def test_declaration_without_approval_releases_nothing():
    assert allowed_streams(declared_streams(card("diet")), [], []) == []


def test_pseudonyms_differ_per_specialist_and_are_stable():
    key = b"k"
    assert pseudonym(key, "u", "a") == pseudonym(key, "u", "a")
    assert pseudonym(key, "u", "a") != pseudonym(key, "u", "b")
    assert "u" != pseudonym(key, "u", "a")
