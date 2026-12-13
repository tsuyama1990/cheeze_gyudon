from dataclasses import dataclass
from typing import Final

SECONDS_PER_HOUR: Final = 3600


@dataclass(frozen=True)
class Merge:
    req: str
    started_at: int
    merged_at: int


@dataclass(frozen=True)
class AskEntry:
    at: int
    decision: str


@dataclass(frozen=True)
class Row:
    req: str
    hours: float
    merges: int
    asks: int | None


def rows(merges: list[Merge], asks: list[AskEntry] | None) -> list[Row]:
    by_req: dict[str, list[Merge]] = {}
    for merge in merges:
        by_req.setdefault(merge.req, []).append(merge)
    result = []
    for req in sorted(by_req):
        group = by_req[req]
        start = min(m.started_at for m in group)
        end = max(m.merged_at for m in group)
        count = None if asks is None else sum(start <= a.at <= end for a in asks)
        result.append(Row(req, (end - start) / SECONDS_PER_HOUR, len(group), count))
    return result
