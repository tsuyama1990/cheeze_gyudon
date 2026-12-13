import pytest

from jtc_gov.adapters.repo_git import DEFAULT_BASE, PUSH_BASE


@pytest.mark.requirement("REQ-2026-018-F01")
@pytest.mark.spec("L3-U06")
def test_work_is_judged_on_main_and_pushes_on_origin_main() -> None:
    assert (DEFAULT_BASE, PUSH_BASE) == ("main", "origin/main")
