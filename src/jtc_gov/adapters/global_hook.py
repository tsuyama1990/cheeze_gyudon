import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, NoReturn

from jtc_gov.adapters.claude_hook import EXIT_REJECT, WRITE_TOOLS, HookOutcome
from jtc_gov.adapters.repo_git import GitRepo
from jtc_gov.adapters.report import REQUIREMENT_DIR
from jtc_gov.derive.git_commands import GitInvocation, parse_git_invocations
from jtc_gov.derive.review import UNCHANGED, approval_change, design_changes
from jtc_gov.domain.errors import RepoError

EVENTS: Final = ("global-guard",)
PROTECTED_BRANCHES: Final = ("main", "master")
GIT_TIMEOUT_SECONDS: Final = 5
APPROVAL_PATH: Final = re.compile(r"(?:^|/)\.specs/[^/]+/approval\.json$")
APPROVAL_NAME: Final = "approval.json"
WRITE_TOKENS: Final = re.compile(
    r"(?:>|\btee\b|\bsed\s+-i\b|\bcp\b|\bmv\b|\bpython3?\b|\bdd\b|\binstall\b)"
)
REDIRECT_TO_STREAM: Final = re.compile(r"\d*>&\d+|\d*>\s*/dev/null")
MERGE_SCRIPT: Final = "merge-to-main.sh"
ADD_ALL_ARGS: Final = frozenset({"-A", "--all", "."})
MERGE_CONTINUATIONS: Final = frozenset({"--abort", "--continue", "--quit"})
COMMIT_DENIED: Final = "{branch} への直接のコミットは禁止です。作業ブランチを切ってください"
EDIT_DENIED: Final = "{branch} 上の直接の編集は禁止です。作業ブランチを切ってください"
ADD_ALL_DENIED: Final = "git add -A / --all / . は禁止です。パスを指定してください"
MERGE_DENIED: Final = "{branch} 上の git merge は禁止です。merge-to-main.sh を使ってください"
PUSH_ASK: Final = "git push は利用者の指示があるときだけ行います"
MERGE_SCRIPT_ASK: Final = "merge-to-main.sh は結果が変わるマージです。承認してください"
MERGE_ASK: Final = "{branch} を main へ。承認の対象の文書 +{added} {minus}{removed} 行。承認: {approvals}。push 前なら戻せます。詳細: gov changes {req}"  # noqa: E501
APPROVE_ASK: Final = "{req} の承認ファイルを {state} で作ります。詳細: gov changes {req}"
APPROVE_FALLBACK: Final = "承認ファイルを作ります。承認してください"
APPROVE_COMMAND: Final = "approve"
GOV_NAME: Final = "gov"
STATE_OPTION: Final = "--state"
VALUE_OPTIONS: Final = (STATE_OPTION, "--base")
MINUS: Final = "\N{MINUS SIGN}"
MAIN_BRANCH: Final = "main"
APPROVAL_ASK: Final = "approval.json は人間が作ります。承認してください"
RANK: Final = {"allow": 0, "ask": 1, "deny": 2}

Kind = Literal["allow", "ask", "deny"]


@dataclass(frozen=True)
class Decision:
    kind: Kind
    reason: str = ""


ALLOW: Final = Decision("allow")


def strongest(decisions: Iterable[Decision]) -> Decision:
    return max(decisions, key=lambda d: RANK[d.kind], default=ALLOW)


def decide_invocation(inv: GitInvocation, branch: str | None) -> Decision:
    protected = branch in PROTECTED_BRANCHES
    if inv.subcommand == "commit" and protected:
        return Decision("deny", COMMIT_DENIED.format(branch=branch))
    if inv.subcommand == "add" and ADD_ALL_ARGS & set(inv.args):
        return Decision("deny", ADD_ALL_DENIED)
    if inv.subcommand == "merge" and protected and not MERGE_CONTINUATIONS & set(inv.args):
        return Decision("deny", MERGE_DENIED.format(branch=branch))
    if inv.subcommand == "push":
        return Decision("ask", PUSH_ASK)
    return ALLOW


def _words(command: str) -> list[str]:
    try:
        return shlex.split(command)
    except ValueError:
        return []


def _approve_ask(command: str) -> str | None:
    words = _words(command)
    index = next((i for i, w in enumerate(words) if w.rsplit("/", 1)[-1] == GOV_NAME), None)
    if index is None or words[index + 1 : index + 2] != [APPROVE_COMMAND]:
        return None
    args = words[index + 2 :]
    positional: list[str] = []
    values: dict[str, str] = {}
    skip = False
    for i, arg in enumerate(args):
        if skip:
            skip = False
        elif arg.partition("=")[0] in VALUE_OPTIONS:
            name, equals, value = arg.partition("=")
            skip = not equals
            values[name] = value if equals else (args[i + 1] if i + 1 < len(args) else "")
        elif not arg.startswith("-"):
            positional.append(arg)
    req, state = (positional[0] if positional else None), values.get(STATE_OPTION)
    if not req or not state:
        return APPROVE_FALLBACK
    return APPROVE_ASK.format(req=req, state=state)


def decide_command_text(command: str) -> Decision:
    decisions = []
    if MERGE_SCRIPT in command:
        decisions.append(Decision("ask", MERGE_SCRIPT_ASK))
    if (approve := _approve_ask(command)) is not None:
        decisions.append(Decision("ask", approve))
    if APPROVAL_NAME in command and WRITE_TOKENS.search(REDIRECT_TO_STREAM.sub("", command)):
        decisions.append(Decision("ask", APPROVAL_ASK))
    return strongest(decisions)


def decide_write_path(relative_path: str, branch: str | None, *, ignored: bool) -> Decision:
    decisions = []
    if APPROVAL_PATH.search(relative_path):
        decisions.append(Decision("ask", APPROVAL_ASK))
    if not ignored and branch in PROTECTED_BRANCHES:
        decisions.append(Decision("deny", EDIT_DENIED.format(branch=branch)))
    return strongest(decisions)


def _git(directory: Path, *args: str) -> subprocess.CompletedProcess[str] | None:
    try:
        return subprocess.run(  # noqa: S603
            ["git", "-C", str(directory), *args],  # noqa: S607
            capture_output=True,
            text=True,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _toplevel(directory: Path) -> Path | None:
    while not directory.is_dir() and directory != directory.parent:
        directory = directory.parent
    done = _git(directory, "rev-parse", "--show-toplevel")
    return Path(done.stdout.strip()) if done and done.returncode == 0 else None


def _branch(repo: Path) -> str | None:
    done = _git(repo, "branch", "--show-current")
    return (done.stdout.strip() or None) if done and done.returncode == 0 else None


def _guard_write(cwd: Path, raw: str) -> Decision:
    path = Path(os.path.normpath(cwd / raw))
    repo = _toplevel(path.parent)
    if repo is None:
        return ALLOW
    relative = path.relative_to(repo).as_posix() if path.is_relative_to(repo) else raw
    done = _git(repo, "check-ignore", "-q", relative)
    return decide_write_path(
        relative, _branch(repo), ignored=done is not None and done.returncode == 0
    )


def _guard_invocation(cwd: Path, inv: GitInvocation) -> Decision:
    repo = _toplevel(Path(os.path.normpath(cwd / (inv.directory or "."))))
    decision = decide_invocation(inv, _branch(repo) if repo else None)
    return (
        Decision(decision.kind, f"{decision.reason} [{repo}]")
        if repo and decision.reason
        else decision
    )


def _merge_branch(command: str) -> str | None:
    words = _words(command)
    index = next((i for i, w in enumerate(words) if w.rsplit("/", 1)[-1] == MERGE_SCRIPT), None)
    return words[index + 1] if index is not None and index + 1 < len(words) else None


def _changed_requirements(repo: GitRepo) -> list[str]:
    found = {
        m.group(1)
        for ref in ("base", "head")
        for p in repo.list(ref)
        if (m := REQUIREMENT_DIR.match(p))
    }
    return sorted(
        r for r in found if approval_change(repo, r) != UNCHANGED or design_changes(repo, r)
    )


def merge_ask(command: str, cwd: str) -> str:
    branch, root = _merge_branch(command), _toplevel(Path(cwd))
    if branch is None or root is None:
        return MERGE_SCRIPT_ASK
    try:
        repo = GitRepo(root, MAIN_BRANCH, branch)
        reqs = _changed_requirements(repo)
        changes = [c for r in reqs for c in design_changes(repo, r)]
    except RepoError:
        return MERGE_SCRIPT_ASK
    if not reqs:
        return MERGE_SCRIPT_ASK
    approvals = " / ".join(f"{r} {approval_change(repo, r)}" for r in reqs)
    return MERGE_ASK.format(
        branch=branch,
        added=sum(c.added for c in changes),
        minus=MINUS,
        removed=sum(c.removed for c in changes),
        approvals=approvals,
        req=reqs[0],
    )


def _guard_bash(cwd: Path, command: str) -> Decision:
    text = decide_command_text(command)
    if text.reason == MERGE_SCRIPT_ASK:
        text = Decision("ask", merge_ask(command, str(cwd)))
    return strongest(
        [text] + [_guard_invocation(cwd, inv) for inv in parse_git_invocations(command)]
    )


@dataclass(frozen=True)
class ToolCall:
    cwd: str
    command: str | None = None
    path: str | None = None


def decide_call(call: ToolCall) -> Decision:
    if call.path is not None:
        return _guard_write(Path(call.cwd), call.path)
    if call.command is not None:
        return _guard_bash(Path(call.cwd), call.command)
    return ALLOW


def claude_call(payload: dict[str, object]) -> ToolCall | None:
    cwd, tool_input = payload.get("cwd"), payload.get("tool_input")
    if not isinstance(cwd, str) or not isinstance(tool_input, dict):
        return None
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    command = tool_input.get("command")
    if payload.get("tool_name") in WRITE_TOOLS and isinstance(raw, str):
        return ToolCall(cwd, path=raw)
    if payload.get("tool_name") == "Bash" and isinstance(command, str):
        return ToolCall(cwd, command=command)
    return None


def _claude_outcome(decision: Decision) -> HookOutcome:
    if decision.kind == "deny":
        return HookOutcome(EXIT_REJECT, stderr=f"Blocked: {decision.reason}")
    if decision.kind == "ask":
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": decision.reason,
            }
        }
        return HookOutcome(0, stdout=json.dumps(output, ensure_ascii=False))
    return HookOutcome(0)


def guard(payload: dict[str, object]) -> HookOutcome:
    call = claude_call(payload)
    return HookOutcome(0) if call is None else _claude_outcome(decide_call(call))


def emit(outcome: HookOutcome) -> NoReturn:
    if outcome.stdout:
        sys.stdout.write(outcome.stdout + "\n")
    if outcome.stderr:
        sys.stderr.write(outcome.stderr + "\n")
    raise SystemExit(outcome.exit_code)


def main(event: str) -> NoReturn:
    outcome = HookOutcome(0)
    try:
        payload = json.loads(sys.stdin.read())
        if event in EVENTS and isinstance(payload, dict):
            outcome = guard(payload)
    except Exception:  # noqa: BLE001 - the hook is advisory (DEC-002)
        outcome = HookOutcome(0)
    emit(outcome)
