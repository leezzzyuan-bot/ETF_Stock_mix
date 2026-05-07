"""Tests for the CrewAI Multi-Agent Framework."""

import pytest


def test_project_imports():
    """Verify that all core packages can be imported."""
    from config import get_settings, PROJECT_ROOT
    from memory import MemoryStore
    from utils.logger import setup_logging

    settings = get_settings()
    assert settings is not None
    assert PROJECT_ROOT.exists()

    store = MemoryStore()
    store.set("key", "value")
    assert store.get("key") == "value"


def test_memory_store():
    """Test MemoryStore CRUD operations."""
    from memory import MemoryStore

    store = MemoryStore()

    # set / get
    store.set("a", 1)
    assert store.get("a") == 1

    # default
    assert store.get("missing") is None
    assert store.get("missing", "fallback") == "fallback"

    # update
    store.update({"b": 2, "c": 3})
    assert store.keys() == ["a", "b", "c"]

    # delete
    store.delete("b")
    assert store.get("b") is None

    # clear
    store.clear()
    assert store.keys() == []

    # to_dict
    store.set("x", [1, 2, 3])
    assert store.to_dict() == {"x": [1, 2, 3]}
