import json
from pathlib import Path

from tests.integration.test_repo_git import commit, git
from tests.support.fake_repo import with_approval

REQ = "REQ-2026-090"
SPEC = f"- **[{REQ}-F01] x**\n"
DECISION = f"| DEC-1 | 2026-12-13 | {REQ} を closed にする | 提案 | x |\n"


def make_close_repo(
    root: Path, state: str = "open", decisions: str = DECISION, gate_code: int = 0
) -> Path:
    git(root, "init", "-q", "-b", "main")
    files = {
        "README.md": b"r",
        "scripts/gate.sh": f"exit {gate_code}\n".encode(),
        **with_approval(REQ, state, SPEC),
        f".specs/{REQ}/decisions.md": f"| DEC-0 | 利用者「承認」 |\n{decisions}".encode(),
    }
    commit(root, files)
    return root


def approval_state(root: Path) -> str:
    return str(json.loads((root / ".specs" / REQ / "approval.json").read_text("utf-8"))["state"])
