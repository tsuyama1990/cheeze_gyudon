import os
import subprocess
from pathlib import Path

HOUR = 3600
BASE_TIME = 1_700_000_000


def run(root: Path, at: int, *args: str) -> None:
    date = f"{at} +0000"
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t",
        "GIT_AUTHOR_DATE": date,
        "GIT_COMMITTER_DATE": date,
    }
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env=env)  # noqa: S603, S607


def merge_branch(root: Path, name: str, req: str, started: int, merged: int) -> None:
    run(root, started, "checkout", "-q", "-b", name, "main")
    file_name = name.replace("/", "-") + ".txt"
    (root / file_name).write_text(name, encoding="utf-8")
    run(root, started, "add", file_name)
    run(root, started, "commit", "-q", "-m", f"work {name}")
    run(root, merged, "checkout", "-q", "main")
    run(root, merged, "merge", "-q", "--no-ff", "-m", f"Merge {name} ({req})", name)


def make_history(root: Path, merges: list[tuple[str, str, int, int]]) -> None:
    """Each merge is (branch, requirement, started, merged); times are seconds after BASE_TIME."""
    run(root, BASE_TIME, "init", "-q", "-b", "main")
    (root / "README.md").write_text("x", encoding="utf-8")
    run(root, BASE_TIME, "add", "README.md")
    run(root, BASE_TIME, "commit", "-q", "-m", "init")
    for name, req, started, merged in merges:
        merge_branch(root, name, req, BASE_TIME + started, BASE_TIME + merged)
