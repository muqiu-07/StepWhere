from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def force_local_model_mode(monkeypatch: pytest.MonkeyPatch):
    """Keep every test deterministic even when the host process has a key."""

    monkeypatch.setenv("STEPWHERE_MODEL_MODE", "off")
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
