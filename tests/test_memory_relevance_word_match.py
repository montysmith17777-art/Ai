"""Memory relevance must classify queries by whole words, not substrings.

get_relevant_memories matched keyword lists with `word in query_lower`. The
1-char identity keyword "i" (and "me"/"am") is a substring of almost every
English query, so nearly all queries were classified "identity" and the
user's identity memories (name, location) were force-injected at score 0.9
regardless of relevance, drowning out actually-relevant memories.
"""
import importlib.util
import sys
import types

import pytest


@pytest.fixture
def mgr(tmp_path, monkeypatch):
    pkg = types.ModuleType("services"); pkg.__path__ = []
    sub = types.ModuleType("services.memory"); sub.__path__ = []
    monkeypatch.setitem(sys.modules, "services", pkg)
    monkeypatch.setitem(sys.modules, "services.memory", sub)
    name = "services.memory.memory"
    monkeypatch.delitem(sys.modules, name, raising=False)
    spec = importlib.util.spec_from_file_location(name, "services/memory/memory.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, mod)
    spec.loader.exec_module(mod)
    return mod.MemoryManager(str(tmp_path))


_NAME = {"text": "User's name is Sam Carter", "category": "identity", "id": "1"}


def test_unrelated_fact_query_does_not_force_inject_identity(mgr):
    out = mgr.get_relevant_memories(
        "what is the capital of Brazil", [_NAME], threshold=0.05, max_items=20
    )
    assert all("Sam Carter" not in m["text"] for m in out),         "identity memory force-injected for an unrelated query"


def test_identity_query_still_returns_name(mgr):
    out = mgr.get_relevant_memories(
        "what is my name", [_NAME], threshold=0.05, max_items=20
    )
    assert any("Sam Carter" in m["text"] for m in out)


def test_no_memories_or_blank_query(mgr):
    assert mgr.get_relevant_memories("hello", []) == []
    assert mgr.get_relevant_memories("   ", [_NAME]) == []
