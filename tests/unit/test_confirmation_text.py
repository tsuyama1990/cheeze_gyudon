import pytest

from jtc_gov.adapters.global_hook import (
    APPROVE_FALLBACK,
    decide_command_text,
)

REQ = "REQ-2026-099"


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L3-U18")
@pytest.mark.parametrize(
    "command",
    [
        f"gov approve {REQ} --state open",
        f"uv run gov approve --state open {REQ}",
        f".venv/bin/gov approve {REQ} --state=closed --base main",
    ],
)
def test_gov_approve_asks_and_names_the_requirement_and_state(command: str) -> None:
    decision = decide_command_text(command)
    assert decision.kind == "ask"
    assert REQ in decision.reason
    assert f"gov changes {REQ}" in decision.reason
    assert ("closed" if "closed" in command else "open") in decision.reason


@pytest.mark.requirement("REQ-2026-015-F04")
@pytest.mark.spec("L3-U18")
@pytest.mark.parametrize(
    "command", ["gov approve", "gov approve --state open", "gov approve --help"]
)
def test_gov_approve_with_missing_arguments_asks_with_the_fixed_text(command: str) -> None:
    decision = decide_command_text(command)
    assert (decision.kind, decision.reason) == ("ask", APPROVE_FALLBACK)


@pytest.mark.requirement("REQ-2026-015-F05")
@pytest.mark.spec("L3-U18", "L2-I12")
def test_other_commands_still_get_their_old_decisions() -> None:
    assert decide_command_text("git status").kind == "allow"
    assert decide_command_text("echo gov approved").kind == "allow"
    assert decide_command_text("merge-to-main.sh feat/x msg.md").kind == "allow"
