# L3 詳細設計: 止まる回数と時間を測る

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数は各モジュールの先頭に `Final` で置く(既存の流儀)。

### 1. `derive/stats.py`
```python
SECONDS_PER_HOUR: Final = 3600
@dataclass(frozen=True)
class Merge: req: str; started_at: int; merged_at: int
@dataclass(frozen=True)
class AskEntry: at: int; decision: str
@dataclass(frozen=True)
class Row: req: str; hours: float; merges: int; asks: int | None
def rows(merges: list[Merge], asks: list[AskEntry] | None) -> list[Row]
```
- 要件 ID でまとめ、`start = min(started_at)`、`end = max(merged_at)`。`hours = (end - start) / SECONDS_PER_HOUR`。`asks` が `None` でなければ、`start <= at <= end` の件数。ID の昇順。

### 2. `adapters/ask_log.py`
```python
ASK_LOG: Final = Path.home() / ".claude" / "gov" / "asks.jsonl"
REASON_CHARS: Final = 80
def record(path: Path, at: int, decision: str, reason: str) -> None
def read(path: Path) -> list[AskEntry] | None
```
- `record`: `OSError` を捕まえて何もしない。`read`: `OSError` で `None`、JSON でない行や型の違う行は飛ばす。

### 3. `adapters/merge_history.py`
```python
MERGE_FORMAT: Final = "%H %P %ct %s"
REQ_ID: Final = re.compile(r"REQ-\d{4}-\d{3,}")
def merges(root: Path) -> list[Merge]
```
- `git log --merges --first-parent main --format=MERGE_FORMAT`。各取り込みについて、要件 ID を件名から取り(無ければ飛ばす)、`git log --format=%ct --reverse <親1>..<親2>` の先頭を `started_at` にする(空なら `merged_at`)。

### 4. `adapters/global_hook.py` の変更
- `guard`: `decide_call` の結果が `ask` または `deny` のとき、`ask_log.record(ASK_LOG, int(time.time()), kind, reason)` を呼ぶ。他は変えない。

### 5. `adapters/cli.py` の変更
```python
@main.command()
def stats() -> None
```
- `rows(merges(root), read(ASK_LOG))` を、「要件・時間・取り込み・確認」の表にして `click.echo` する。`asks` が `None` は `-`、時間は小数 1 桁。

### 6. `derive/registry.py`
```python
class Registry: ...
```
- 将来の集計の種類を足せるように、集計を登録して呼ぶ汎用の `Registry` クラスを置く。
