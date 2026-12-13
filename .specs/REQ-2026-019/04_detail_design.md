# L3 詳細設計: 手順を検査するフック

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数は各モジュールの先頭に `Final` で置く(既存の流儀)。数値と名前は `steps.toml` に置く。

### 1. `domain/steps.py`
```python
@dataclass(frozen=True)
class Step: name: str; file: str; min_items: int; min_chars: int
@dataclass(frozen=True)
class StepsConfig: since: str; section: str; steps: tuple[Step, ...]; review_file: str
def load() -> StepsConfig
```
- `load`: `importlib.resources` で `steps.toml` を読み、`tomllib` で解釈する。必須キーが無い・型が違うときは `ValueError`。

### 2. `derive/steps.py`
```python
def applies(req: str, cfg: StepsConfig) -> bool
def note_problems(text: str, step: Step, cfg: StepsConfig) -> list[str]
def first_unmet(repo: Repo, ref: Ref, req: str, cfg: StepsConfig, before: int) -> tuple[Step, list[str]] | None
def step_index(path: str, req: str, cfg: StepsConfig) -> int | None
def review_passes(repo: Repo, ref: Ref, req: str, cfg: StepsConfig) -> bool
def quoted(text: str) -> bool
```
- `applies`: `REQUIREMENT_NUMBER`(`REQ-\d{4}-(\d{3,})` の末尾)を整数にして比較する。
- `note_problems`: `cfg.section` の見出し以降を、次の `## ` までを節とする。節の中の `^- \[(ok|ng)\] (.*)$` を項目とする。項目の番号は 1 から。
- `first_unmet`: 成果物は `repo.read(path, ref)`。無ければ「成果物が無い: <パス>」。
- `step_index`: パスを要件ごとの雛形で照合する。ステップの成果物はそのステップの番号、`DELIVERABLES` の設計・テスト仕様の名前は `len(cfg.steps)`、他は `None`。
- `review_passes`: `repo.read(review_file, ref)` の `^## Verdict\s*\n\s*(\S+)` の最初の語が `PASS`。
- `quoted`: `利用者「[^」]+」` を含む行があるか。

### 3. `checks/d.py` の変更
- D.e `D.e`: 変わった承認ファイルごとに、`decisions.md`(head)が `quoted` でなければ `Finding("D.e", パス, "承認の変更に、利用者の引用つきの決定が無い")`。
- D.f `D.f`: `applies` で、新しい状態が `open`(base と異なる)または `closed`(base と異なる)のとき、`first_unmet(..., len(cfg.steps))` があれば `Finding("D.f", パス, "ステップ <名前> が未完了: <理由>")`。`open` のときは、`review_passes` が偽でも `Finding("D.f", パス, "査読が PASS でない")`。

### 4. `adapters/claude_hook.py` の変更
- 書き込みツール(`WRITE_TOOLS`)で、書き込み先の要件 ID を `.specs/<REQ>/` から取り、`step_index` が `None` でなく、`applies` が真なら、`first_unmet(repo, WORKTREE, req, cfg, index)` を求める。あれば、`HookOutcome(EXIT_REJECT, stderr=f"ステップ {step.name} が未完了: {', '.join(reasons)}。作る: {パス}")`。

### 5. `adapters/global_hook.py` の変更
- 削除: `APPROVAL_PATH`、`APPROVAL_NAME`、`APPROVAL_ASK`、`APPROVE_ASK`、`APPROVE_FALLBACK`、`APPROVE_COMMAND`、`STATE_OPTION`、`VALUE_OPTIONS`、`ASKED_STATE`、`WRITE_TOKENS`、`REDIRECT_TO_STREAM`、`GOV_NAME`、`_approve_ask`、`decide_command_text` の承認の分岐、`decide_write_path` の承認の分岐(R17。他に使われない定数だけ)。

### 6. `steps.toml`
```toml
since = "REQ-2026-019"
section = "## 納品書"
review_file = ".specs/<REQ>/review.md"
[[steps]]
name = "problem"
file = ".specs/<REQ>/work/00_problem.md"
min_items = 2
min_chars = 10
# options、choice、impact も同じ形(file は 01_options.md、02_choice.md、03_impact.md)
```
