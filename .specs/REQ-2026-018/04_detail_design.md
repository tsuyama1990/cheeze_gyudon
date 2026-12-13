# L3 詳細設計: 人の確認を減らす

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数は各モジュールの先頭に `Final` で置く(既存の流儀)。

### 1. `derive/closing.py`
```python
CLOSING_MARK: Final = "closed にする"
def blockers(state: str | None, decisions: str | None, req: str, gate_code: int) -> list[str]
```
- `state != "open"` なら「承認が open でない」。`decisions` が `None`、または `req` を含み `CLOSING_MARK` を含む行が無ければ「完了の決定が無い」。`gate_code != 0` なら「gate が通らない」。順に、該当する理由を追加する。

### 2. `adapters/repo_git.py` の変更
- `DEFAULT_BASE = "main"`。他は変えない。

### 3. `adapters/cli.py` の変更
```python
@main.command()
@click.argument("req")
def close(req: str) -> None
```
- 承認の状態は `derive.approvals` の既存の読み取り、`decisions.md` は `.specs/<req>/decisions.md`(無ければ `None`)。gate は `scripts/gate.sh` を子プロセスで実行して終了コードを得る。`blockers` が空のときだけ、`approve` と同じ関数で `closed` を書く。空でなければ、理由を 1 行ずつ `click.echo(err=True)` し、`SystemExit(1)`。

### 4. `pipeline/review.py`
```python
PASS: Final = "PASS"
FAIL: Final = "FAIL"
VERDICT_SECTION: Final = re.compile(r"(?ms)^## Verdict\s*\n\s*(\S+)")
def verdict(path: Path, fmt: Format) -> str
```
- ファイルが読めない、`formats.check(fmt, text, label)` が指摘を返す、`VERDICT_SECTION` が合わない、最初の語が `PASS` でない、のどれかなら `FAIL`。それ以外は `PASS`。

### 5. `pipeline/evaluate.py`
```python
@dataclass(frozen=True)
class Case: name: str; expected: str; defect: str
@dataclass(frozen=True)
class Run: case: Case; verdict: str; cost_usd: float; seconds: float
@dataclass(frozen=True)
class Report: miss_rate: float; false_alarm_rate: float; stability: float; cost_usd: float; seconds: float
def report(runs: list[Run]) -> Report
def render(rep: Report, limits: dict[str, float]) -> str
```
- `report`: 欠陥あり(`expected == FAIL`)の run のうち `verdict == PASS` の割合 = `miss_rate`。欠陥なしの run のうち `FAIL` の割合 = `false_alarm_rate`。case ごとに最頻の判定と同じ run の割合を求め、case の平均 = `stability`。対象の run が 0 件の割合は `0.0`。費用・時間は run の平均。
- `render`: 4 つの値と `limits`(`miss_rate`、`false_alarm_rate`、`stability` の限界)を 1 行ずつ並べ、満たすなら `OK`、満たさなければ `NG`(見逃し・誤指摘は以下、安定性は以上)。
- 限界の値は `pipeline.toml` の `[review_eval]` に置く(`miss_rate = 0.10`、`false_alarm_rate = 0.20`、`stability = 0.80`、`runs = 5`)。

### 6. `pipeline/cli.py` の変更
- `review-eval --cases <dir>`: `<dir>/<case>/case.toml` を読み、各 case を一時ディレクトリに写し、`review` の起動を `[review_eval] runs` 回行い、`verdict` を読み、`render(report(runs), limits)` を出す。

### 7. `pipeline/pipeline.toml` と `skills/review.md`
- 工程 `review`: `approval = "none"`、`outputs = [".specs/<REQ>/review.md"]`、関門は `check rv`。`model` は既定のまま。形式 `rv`: `sections = ["Verdict"]`、`item_heading = '^## (C\d{2}) \S'`、`fields = ["Status", "Evidence"]`。
- `skills/review.md`: 観点 C01〜C09 の定義、出力の形、「根拠の無い指摘は書かない」「承認ファイルに触れない」。

### 8. `derive/closing.py` の追加(F05)
```python
def reopen_blockers(state: str | None, recorded: dict[str, str], current: dict[str, str]) -> list[str]
```
- `state != "withdrawn"` なら「withdrawn でない」。`recorded` と `current` の名前の和集合で、値が違う、または片方にだけある名前を「文書が変わった: <名前>」として、名前の昇順で追加する。

### 9. `adapters/cli.py` と `adapters/global_hook.py` の追加(F05)
- `@main.command() def reopen(req: str)`: `recorded` は承認ファイルの `files`、`current` は `_approval_text` と同じ方法で求めたハッシュ。`reopen_blockers` が空のときだけ `open` を書く。
- `_approve_ask`: 状態の値(`STATE_OPTION`)が `open` 以外なら `None`。値が無いときは今の `APPROVE_FALLBACK`。
