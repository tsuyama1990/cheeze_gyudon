import re
import shutil
import subprocess
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from jtc_gov.pipeline import review, runner
from jtc_gov.pipeline.config import Config

CASE_FILE: Final = "case.toml"
OK: Final = "OK"
NG: Final = "NG"
OWN_ID: Final = re.compile(r"\[(REQ-\d{4}-\d{3})\]")
GIT_USER: Final = ("-c", "user.name=review-eval", "-c", "user.email=review-eval@localhost")


@dataclass(frozen=True)
class Case:
    name: str
    expected: str
    defect: str


@dataclass(frozen=True)
class Run:
    case: Case
    verdict: str
    cost_usd: float
    seconds: float


@dataclass(frozen=True)
class Report:
    miss_rate: float
    false_alarm_rate: float
    stability: float
    cost_usd: float
    seconds: float


def _rate(hits: int, total: int) -> float:
    return hits / total if total else 0.0


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def report(runs: list[Run]) -> Report:
    defective = [r for r in runs if r.case.expected == review.FAIL]
    clean = [r for r in runs if r.case.expected == review.PASS]
    by_case: dict[str, list[str]] = {}
    for r in runs:
        by_case.setdefault(r.case.name, []).append(r.verdict)
    agreement = [Counter(v).most_common(1)[0][1] / len(v) for v in by_case.values()]
    return Report(
        miss_rate=_rate(sum(r.verdict == review.PASS for r in defective), len(defective)),
        false_alarm_rate=_rate(sum(r.verdict == review.FAIL for r in clean), len(clean)),
        stability=_mean(agreement),
        cost_usd=_mean([r.cost_usd for r in runs]),
        seconds=_mean([r.seconds for r in runs]),
    )


def render(rep: Report, limits: dict[str, float]) -> str:
    def mark(value: float, key: str, *, upper: bool) -> str:
        return OK if (value <= limits[key] if upper else value >= limits[key]) else NG

    return "\n".join(
        [
            f"miss_rate\t{rep.miss_rate:.2f}\t<= {limits['miss_rate']}\t"
            + mark(rep.miss_rate, "miss_rate", upper=True),
            f"false_alarm_rate\t{rep.false_alarm_rate:.2f}\t<= {limits['false_alarm_rate']}\t"
            + mark(rep.false_alarm_rate, "false_alarm_rate", upper=True),
            f"stability\t{rep.stability:.2f}\t>= {limits['stability']}\t"
            + mark(rep.stability, "stability", upper=False),
            f"cost_usd\t{rep.cost_usd:.4f}",
            f"seconds\t{rep.seconds:.1f}",
        ]
    )


def load_cases(directory: Path) -> list[tuple[Case, Path]]:
    found = []
    for case_file in sorted(directory.glob(f"*/{CASE_FILE}")):
        data = tomllib.loads(case_file.read_text(encoding="utf-8"))
        case = Case(case_file.parent.name, str(data["expected"]), str(data["defect"]))
        found.append((case, case_file.parent))
    return found


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *GIT_USER, "-C", str(root), *args], check=True, capture_output=True)  # noqa: S603, S607


def run_case(cfg: Config, case: Case, source: Path, work: Path) -> Run:
    req = cfg.review_eval.req
    shutil.rmtree(work, ignore_errors=True)
    specs = work / ".specs" / req
    specs.mkdir(parents=True)
    docs = [doc for doc in source.iterdir() if doc.name != CASE_FILE]
    own = OWN_ID.search((source / "01_req_spec.md").read_text(encoding="utf-8"))
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        (specs / doc.name).write_text(
            text.replace(own.group(1), req) if own else text, encoding="utf-8"
        )
    _git(work, "init", "-q")
    _git(work, "add", ".specs")
    _git(work, "commit", "-q", "-m", case.name)
    outcome = runner.run_stage(cfg, "review", req, work)
    found = review.verdict(specs / "review.md", cfg.formats["rv"])
    return Run(case, found, outcome.cost_usd, outcome.seconds)
