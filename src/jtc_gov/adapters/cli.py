import difflib
import json
import os
import re
import subprocess
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import click

from jtc_gov.adapters import agy_hook, ask_log, claude_hook, global_hook
from jtc_gov.adapters.merge_history import merges
from jtc_gov.adapters.repo_git import DEFAULT_BASE, PUSH_BASE, WORKTREE, GitRepo, find_root
from jtc_gov.adapters.report import findings_json, format_changes, format_findings, format_status
from jtc_gov.checks import run_all
from jtc_gov.derive.closing import blockers, reopen_blockers
from jtc_gov.derive.hashing import sha256_hex
from jtc_gov.derive.review import drafted
from jtc_gov.derive.small import documents, is_small
from jtc_gov.derive.stats import rows
from jtc_gov.domain.errors import RepoError
from jtc_gov.domain.gates import APPROVAL_FILE, APPROVED_FILE_PATTERN
from jtc_gov.domain.models import ApprovalState, CheckResult, Finding
from jtc_gov.domain.repo import Repo
from jtc_gov.domain.steps import load as load_steps

EXIT_OK = 0
EXIT_VIOLATION = 1
EXIT_UNEVALUATED = 2


def run_check(
    open_repo: Callable[[], Repo], *, as_json: bool, debug: bool = False
) -> tuple[int, str]:
    try:
        result = run_all(open_repo())
    except RepoError as e:
        result = CheckResult((Finding("E.repo", None, str(e)),), ())
        return EXIT_UNEVALUATED, _render(result, as_json=as_json)
    except Exception as e:  # noqa: BLE001
        message = traceback.format_exc() if debug else f"{type(e).__name__}: {e}"
        result = CheckResult((Finding("E.internal", None, message),), ())
        return EXIT_UNEVALUATED, _render(result, as_json=as_json)
    return (EXIT_OK if result.ok else EXIT_VIOLATION), _render(result, as_json=as_json)


def _render(result: CheckResult, *, as_json: bool) -> str:
    return findings_json(result) if as_json else format_findings(result)


def _opener(base: str, head: str) -> Callable[[], Repo]:
    def open_repo() -> Repo:
        return GitRepo(find_root(Path.cwd()), base, head)

    return open_repo


@click.group()
def main() -> None:
    """jtc-gov: 承認された設計だけが main に入る。"""


_base_option = click.option("--base", default=DEFAULT_BASE, show_default=True)
_head_option = click.option("--head", default=WORKTREE, show_default=True)


@main.command()
@_base_option
@_head_option
@click.option("--json", "as_json", is_flag=True)
@click.option("--debug", is_flag=True)
def check(base: str, head: str, *, as_json: bool, debug: bool) -> None:
    """K・D・T と Q.pragma を実行する。"""
    code, output = run_check(_opener(base, head), as_json=as_json, debug=debug)
    if output:
        click.echo(output)
    raise SystemExit(code)


@main.command()
@_base_option
@_head_option
def status(base: str, head: str) -> None:
    """要件ごとの状態を表示する。"""
    try:
        repo = _opener(base, head)()
        click.echo(format_status(repo, head))
    except RepoError as e:
        click.echo(f"E.repo: {e}", err=True)
        raise SystemExit(EXIT_UNEVALUATED) from e
    except Exception as e:
        click.echo(f"E.internal: {type(e).__name__}: {e}", err=True)
        raise SystemExit(EXIT_UNEVALUATED) from e


def _unknown(req: str) -> SystemExit:
    click.echo(f"E.req: 要件 {req} の文書がない", err=True)
    return SystemExit(EXIT_UNEVALUATED)


@main.command()
@click.argument("req")
@_base_option
@_head_option
def changes(req: str, base: str, head: str) -> None:
    """base から head への、承認の対象の文書の変更を出す。"""
    try:
        repo = _opener(base, head)()
        if not drafted(repo, req):
            raise _unknown(req)
        click.echo(format_changes(repo, req))
    except RepoError as e:
        click.echo(f"E.repo: {e}", err=True)
        raise SystemExit(EXIT_UNEVALUATED) from e


STATS_HEADER: Final = "要件\t時間\t取り込み\t確認"
UNKNOWN: Final = "-"


@main.command()
def stats() -> None:
    """要件ごとの所要時間・取り込み回数・確認の回数を表示する。"""
    table = rows(merges(find_root(Path.cwd())), ask_log.read(ask_log.ASK_LOG))
    click.echo(STATS_HEADER)
    for row in table:
        asks = UNKNOWN if row.asks is None else str(row.asks)
        click.echo(f"{row.req}\t{row.hours:.1f}\t{row.merges}\t{asks}")


def _current_hashes(repo: Repo, req: str) -> dict[str, str]:
    prefix = f".specs/{req}/"
    names = sorted(
        p.removeprefix(prefix)
        for p in repo.list("head")
        if p.startswith(prefix) and APPROVED_FILE_PATTERN.match(p.removeprefix(prefix))
    )
    return {n: sha256_hex(repo.read(prefix + n, "head") or b"") for n in names}


def _approval_text(repo: Repo, req: str, state: str) -> str:
    files = _current_hashes(repo, req)
    small = is_small(repo, "head", req, load_steps())
    missing = [n for n in documents(small=small) if n not in files]
    if state == ApprovalState.OPEN and missing:
        click.echo("E.approve: 文書が足りない: " + ", ".join(missing), err=True)
        raise SystemExit(EXIT_UNEVALUATED)
    body = {"requirement": req, "state": state, "files": files}
    return json.dumps(body, indent=2, ensure_ascii=False) + "\n"


def _write_approval(repo: Repo, req: str, state: str) -> None:
    text = _approval_text(repo, req, state)
    (find_root(Path.cwd()) / ".specs" / req / APPROVAL_FILE).write_text(text, encoding="utf-8")


@main.command()
@click.argument("req")
@click.option("--state", type=click.Choice([s.value for s in ApprovalState]), required=True)
@_base_option
def approve(req: str, state: str, base: str) -> None:
    """承認ファイルを、現在の文書から作る。"""
    try:
        repo = _opener(base, WORKTREE)()
        if not drafted(repo, req):
            raise _unknown(req)
        _write_approval(repo, req, state)
        click.echo(format_changes(repo, req))
    except RepoError as e:
        click.echo(f"E.repo: {e}", err=True)
        raise SystemExit(EXIT_UNEVALUATED) from e


GATE_COMMAND: Final = ("bash", "scripts/gate.sh")
DECISIONS_FILE: Final = "decisions.md"
EXIT_BLOCKED = 1


def _recorded(root: Path, req: str) -> tuple[str | None, dict[str, str]]:
    try:
        data = json.loads((root / ".specs" / req / APPROVAL_FILE).read_text(encoding="utf-8"))
        return str(data["state"]), dict(data["files"])
    except (OSError, ValueError, KeyError, TypeError):
        return None, {}


def _refuse(reasons: list[str]) -> SystemExit:
    for reason in reasons:
        click.echo(f"E.blocked: {reason}", err=True)
    return SystemExit(EXIT_BLOCKED)


@main.command()
@click.argument("req")
def close(req: str) -> None:
    """条件(open・完了の決定・gate)を満たすとき、承認を closed にする。"""
    root = find_root(Path.cwd())
    state, _ = _recorded(root, req)
    try:
        decisions = (root / ".specs" / req / DECISIONS_FILE).read_text(encoding="utf-8")
    except OSError:
        decisions = None
    gate = subprocess.run(GATE_COMMAND, cwd=root, check=False)  # noqa: S603
    reasons = blockers(state, decisions, req, gate.returncode)
    if reasons:
        raise _refuse(reasons)
    _write_approval(_opener(DEFAULT_BASE, WORKTREE)(), req, ApprovalState.CLOSED)
    click.echo(f"{req}: closed")


@main.command()
@click.argument("req")
def reopen(req: str) -> None:
    """withdrawn の承認を、文書が変わっていないときだけ open に戻す。"""
    root = find_root(Path.cwd())
    state, recorded = _recorded(root, req)
    repo = _opener(DEFAULT_BASE, WORKTREE)()
    reasons = reopen_blockers(state, recorded, _current_hashes(repo, req))
    if reasons:
        raise _refuse(reasons)
    _write_approval(repo, req, ApprovalState.OPEN)
    click.echo(f"{req}: open")


SETTINGS_PATH = Path(".claude/settings.json")
GITATTRIBUTES_PATH = Path(".gitattributes")
GITATTRIBUTES = ".specs/** text eol=lf\n"
DEFAULT_HOOK_BIN = '"$CLAUDE_PROJECT_DIR"/.venv/bin/gov'
WRITE_MATCHER = "|".join(sorted(claude_hook.WRITE_TOOLS))


def _hook_entry(command: str, event: str, matcher: str | None = None) -> dict[str, object]:
    entry: dict[str, object] = {
        "hooks": [{"type": "command", "command": f"{command} hook {event}"}]
    }
    return {"matcher": matcher, **entry} if matcher else entry


def render_settings(command: str = DEFAULT_HOOK_BIN) -> str:
    hooks = {
        "PreToolUse": [
            _hook_entry(command, "pre-tool-use", WRITE_MATCHER),
            _hook_entry(command, "pre-tool-use", "Bash"),
        ],
        "SessionStart": [_hook_entry(command, "session-start")],
        "UserPromptSubmit": [_hook_entry(command, "user-prompt-submit")],
    }
    return json.dumps({"hooks": hooks}, indent=2) + "\n"


def render_gitattributes() -> str:
    return GITATTRIBUTES


@main.command(name="hook")
@click.argument(
    "event", type=click.Choice(claude_hook.EVENTS + global_hook.EVENTS + agy_hook.EVENTS)
)
def hook_command(event: str) -> None:
    """Claude Code のフックの入口(標準入力の JSON)。"""
    if event in agy_hook.EVENTS:
        agy_hook.main(event)
    (global_hook if event in global_hook.EVENTS else claude_hook).main(event)


@main.command()
@click.option("--bin", "hook_bin", default=DEFAULT_HOOK_BIN, show_default=True)
def init(hook_bin: str) -> None:
    """フック設定と .gitattributes を作る。既存と違えば差分を出して終了コード 1。"""
    try:
        root = find_root(Path.cwd())
    except RepoError as e:
        click.echo(f"E.repo: {e}", err=True)
        raise SystemExit(EXIT_VIOLATION) from e
    conflict = False
    for rel, content in (
        (SETTINGS_PATH, render_settings(hook_bin)),
        (GITATTRIBUTES_PATH, render_gitattributes()),
    ):
        target = root / rel
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
            click.echo(f"作成: {rel}")
            continue
        current = target.read_text(encoding="utf-8")
        if current != content:
            conflict = True
            diff = difflib.unified_diff(
                current.splitlines(),
                content.splitlines(),
                f"{rel} (現在)",
                f"{rel} (gov init)",
                lineterm="",
            )
            click.echo("\n".join(diff))
    raise SystemExit(EXIT_VIOLATION if conflict else EXIT_OK)


@dataclass(frozen=True)
class DoctorItem:
    name: str
    ok: bool
    detail: str = ""


GATE_SCRIPT = Path("scripts/gate.sh")
PRE_COMMIT_CONFIG = Path(".pre-commit-config.yaml")
WORKFLOWS_DIR = Path(".github/workflows")
YAML_COMMENT = re.compile(r"(?:^|\s)#.*$")
DUPLICATED_TOOLS = ("ruff", "mypy", "vulture", "pytest", "gate.sh", "gov check")


def _gate_script(root: Path) -> DoctorItem:
    path = root / GATE_SCRIPT
    return DoctorItem(
        f"{GATE_SCRIPT} が実行可能",
        path.is_file() and os.access(path, os.X_OK),
        "ない、または実行権限がない",
    )


def _pre_commit(root: Path) -> DoctorItem:
    path = root / PRE_COMMIT_CONFIG
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    text = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
    found = [t for t in DUPLICATED_TOOLS if t in text]
    ok = path.is_file() and not found
    return DoctorItem(f"{PRE_COMMIT_CONFIG} が衛生フックだけ", ok, ", ".join(found) or "ない")


def _settings(root: Path) -> DoctorItem:
    path = root / SETTINGS_PATH
    try:
        hooks = json.loads(path.read_text(encoding="utf-8"))["hooks"]
        ok = isinstance(hooks, dict) and "gov hook" in json.dumps(hooks)
    except (OSError, ValueError, KeyError, TypeError):
        ok = False
    return DoctorItem(f"{SETTINGS_PATH} が gov hook を呼ぶ", ok, "ない、または形式が違う")


def _calls_gate(workflow: Path) -> bool:
    try:
        lines = workflow.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return False
    return any(GATE_SCRIPT.as_posix() in YAML_COMMENT.sub("", line) for line in lines)


def _ci_calls_gate(root: Path) -> DoctorItem:
    workflows = [*(root / WORKFLOWS_DIR).glob("*.yml"), *(root / WORKFLOWS_DIR).glob("*.yaml")]
    ok = any(_calls_gate(w) for w in workflows)
    return DoctorItem(f"CI のワークフローが {GATE_SCRIPT} を呼ぶ", ok, "呼んでいない")


def _origin_main(root: Path) -> DoctorItem:
    try:
        GitRepo(root, PUSH_BASE, "HEAD")
    except RepoError as e:
        return DoctorItem(f"{PUSH_BASE} が解決できる", ok=False, detail=str(e))
    return DoctorItem(f"{PUSH_BASE} が解決できる", ok=True)


CHECKS: tuple[Callable[[Path], DoctorItem], ...] = (
    _gate_script,
    _pre_commit,
    _settings,
    _ci_calls_gate,
    _origin_main,
)


@main.command()
def doctor() -> None:
    """前提を検査する。"""
    try:
        root = find_root(Path.cwd())
    except RepoError as e:
        click.echo(f"E.repo: {e}", err=True)
        raise SystemExit(EXIT_VIOLATION) from e
    items = [check(root) for check in CHECKS]
    for item in items:
        click.echo(
            f"{'OK' if item.ok else 'NG'} {item.name}" + ("" if item.ok else f": {item.detail}")
        )
    raise SystemExit(EXIT_OK if all(i.ok for i in items) else EXIT_VIOLATION)
