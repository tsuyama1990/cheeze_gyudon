import re
import subprocess
from pathlib import Path
from typing import Final

from jtc_gov.derive.stats import Merge

MERGE_FORMAT: Final = "%H %P %ct %s"
REQ_ID: Final = re.compile(r"REQ-\d{4}-\d{3,}")
MAIN_BRANCH: Final = "main"
PARENTS: Final = 2


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(  # noqa: S603
        ["git", "-C", str(root), *args],  # noqa: S607
        capture_output=True,
        check=True,
        text=True,
    )
    return done.stdout


def _started_at(root: Path, first: str, second: str, merged_at: int) -> int:
    times = _git(root, "log", "--format=%ct", "--reverse", f"{first}..{second}").split()
    return int(times[0]) if times else merged_at


def merges(root: Path) -> list[Merge]:
    log = _git(root, "log", "--merges", "--first-parent", f"--format={MERGE_FORMAT}", MAIN_BRANCH)
    result = []
    for line in log.splitlines():
        fields = line.split(" ", PARENTS + 2)
        parents = fields[1 : PARENTS + 1]
        found = REQ_ID.search(fields[-1])
        if len(parents) != PARENTS or found is None:
            continue
        merged_at = int(fields[PARENTS + 1])
        first, second = parents
        result.append(Merge(found.group(), _started_at(root, first, second, merged_at), merged_at))
    return result
