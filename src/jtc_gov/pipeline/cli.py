import argparse
import subprocess
import tempfile
from pathlib import Path

import click

from jtc_gov.pipeline import config, evaluate, formats, runlog, runner
from jtc_gov.pipeline.config import ConfigError

CONFIG_PATH = Path(__file__).with_name("pipeline.toml")
EXIT_OK = 0
EXIT_REFUSED = 2


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise ConfigError(message.splitlines()[0])


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m jtc_gov.pipeline", add_help=False)
    parser.add_argument("--root", default=".")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", add_help=False)
    run.add_argument("stage")
    run.add_argument("--req", required=True)
    run.add_argument("--model", default="")
    run.add_argument("--tag", default="")
    check = sub.add_parser("check", add_help=False)
    check.add_argument("kind")
    check.add_argument("paths", nargs="+")
    evaluation = sub.add_parser("review-eval", add_help=False)
    evaluation.add_argument("--cases", required=True)
    sub.add_parser("status", add_help=False)
    sub.add_parser("list", add_help=False)
    return parser


def _is_git_repo(root: Path) -> bool:
    probe = subprocess.run(
        ["git", "rev-parse", "--git-dir"],  # noqa: S607
        cwd=root,
        capture_output=True,
        check=False,
    )
    return probe.returncode == 0


def _check(cfg: config.Config, kind: str, paths: list[str], root: Path) -> int:
    if kind != formats.FEATURE_KIND and kind not in cfg.formats:
        msg = f"unknown kind {kind}"
        raise ConfigError(msg)
    found: list[str] = []
    for p in paths:
        text = (root / p).read_text(encoding="utf-8")
        if kind == formats.FEATURE_KIND:
            found += formats.check_feature(text, p)
        else:
            found += formats.check(cfg.formats[kind], text, p)
    click.echo("\n".join(found) if found else f"format ok: {kind} ({len(paths)} file(s))")
    return 1 if found else EXIT_OK


def _review_eval(cfg: config.Config, cases_dir: Path) -> int:
    runs = []
    with tempfile.TemporaryDirectory() as work:
        for case, source in evaluate.load_cases(cases_dir):
            runs += [
                evaluate.run_case(cfg, case, source, Path(work))
                for _ in range(cfg.review_eval.runs)
            ]
    click.echo(evaluate.render(evaluate.report(runs), cfg.review_eval.limits))
    return EXIT_OK


def _dispatch(args: argparse.Namespace, cfg: config.Config, root: Path) -> int:
    if args.command == "run":
        outcome = runner.run_stage(
            cfg, args.stage, args.req, root, runner.Options(model=args.model, tag=args.tag)
        )
        if outcome.reason:
            click.echo(outcome.reason, err=True)
        return outcome.code
    if args.command == "check":
        return _check(cfg, args.kind, args.paths, root)
    if args.command == "review-eval":
        return _review_eval(cfg, Path(args.cases))
    if args.command == "status":
        row = runlog.last(root / cfg.runs_csv)
        click.echo(", ".join(f"{k}={v}" for k, v in row.items()) if row else "no runs yet")
        return EXIT_OK
    click.echo("\n".join(cfg.stages))
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        root = Path(args.root).resolve()
        if not _is_git_repo(root):
            msg = f"not a git repository: {root}"
            raise ConfigError(msg)  # noqa: TRY301
        return _dispatch(args, config.load(CONFIG_PATH), root)
    except (ConfigError, subprocess.CalledProcessError, FileNotFoundError, ValueError) as e:
        click.echo(f"error: {e}".splitlines()[0], err=True)
        return EXIT_REFUSED
