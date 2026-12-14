from pathlib import Path

import pytest

from jtc_gov.adapters.repo_git import push_units
from tests.integration.test_repo_git import commit, git
from tests.support.push_repo import README, merge, published

pytestmark = pytest.mark.requirement("REQ-2026-020-F01")


@pytest.mark.spec("L2-I01")
def test_each_first_parent_commit_is_a_unit_oldest_first(tmp_path: Path) -> None:
    repo = published(tmp_path)
    one = merge(repo, {**README, "a": b"1"})
    two = merge(repo, {**README, "a": b"1", "b": b"2"})
    commit(repo, {**README, "a": b"1", "b": b"2", "c": b"3"})
    three = git(repo, "rev-parse", "--short", "HEAD")
    units = push_units(repo)
    assert [name for name, _ in units] == [one, two, three]
    assert [[c.new_path for c in unit.changes()] for _, unit in units] == [["a"], ["b"], ["c"]]


@pytest.mark.spec("L2-I02")
def test_another_branch_has_no_units(tmp_path: Path) -> None:
    repo = published(tmp_path)
    git(repo, "switch", "-q", "-c", "work")
    commit(repo, {**README, "a": b"1"})
    assert push_units(repo) == []


@pytest.mark.spec("L2-I03")
def test_nothing_unpushed_or_no_remote_has_no_units(tmp_path: Path) -> None:
    repo = published(tmp_path)
    assert push_units(repo) == []
    git(repo, "remote", "remove", "origin")
    assert push_units(repo) == []
