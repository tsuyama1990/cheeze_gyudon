from pathlib import Path

import pytest

from jtc_gov.adapters import ask_log


@pytest.fixture(autouse=True)
def ask_log_path(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path_factory.mktemp("ask-log") / "asks.jsonl"
    monkeypatch.setattr(ask_log, "ASK_LOG", path)
    return path
