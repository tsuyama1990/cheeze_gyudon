# L3 詳細設計: 承認の手間を減らす

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数は各モジュールの先頭に `Final` で置く(既存の流儀)。

### 1. `derive/approvals.py`
```python
SUPERSEDES_LINE: Final = re.compile(r"^置き換える要件:(.*)$", re.MULTILINE)
def superseded(repo: Repo, req: str) -> set[str]
```
- `repo.read("base", ".specs/<req>/01_req_spec.md")` を読む(無ければ空集合)。`SUPERSEDES_LINE` に合う各行から、`REQUIREMENT_ID` の形(`REQ-\d{4}-\d{3,}`)の語を集める。

### 2. `derive/review.py`
```python
DECISION_ID: Final = re.compile(r"^\| DEC-(\d+) \|", re.MULTILINE)
def next_decision_id(texts: Iterable[str]) -> int
def decision_row(number: int, day: str, state: str, previous: str | None) -> str
```
- `next_decision_id`: すべての本文から `DECISION_ID` の番号を集め、最大 + 1。無ければ 1。
- `decision_row`: `| DEC-<number> | <day> | 承認 <state> | 記録 | <previous or 無>→<state> |`(改行なし)。

### 3. `checks/k.py` の変更
- K.c の集合: `related_requirements(repo, changes) - {req} - superseded(repo, req)`。他は変えない。

### 4. `adapters/cli.py` の変更
- `approve`: 承認ファイルを書いた後(拒否したときは書かない)、
  1. 書く前の `approval.json` の `state`(無ければ `None`)を、書く前に控える。
  2. `.specs/*/decisions.md` の本文を集め、`next_decision_id`、`decision_row(番号, 今日の日付, state, 控えた状態)` で行を作る。
  3. その要件の `decisions.md` の末尾に、その行と改行を足す。ファイルが無ければ、`# 決定記録: <REQ>`、空行、表の見出しの 2 行、その行、の順で作る。
  4. 日付は設定の定数の書式(`DATE_FORMAT`)で、現在の日付から作る。

### 5. `adapters/global_hook.py` の変更
```python
def merge_is_low_risk(command: str, cwd: str) -> bool
```
- `_merge_branch` で枝を取り、`GitRepo` の `base`(main)と `head`(枝)の変更パス一覧を取る。パスの先頭が `SRC_PREFIX`(`domain/gates.py`)、またはパスの最後の名が `APPROVAL_FILE` のものがあれば `False`。枝・リポジトリが取れないとき、`RepoError` のときも `False`。
- `_guard_bash`: `text.reason == MERGE_SCRIPT_ASK` のとき、`merge_is_low_risk` が `True` なら `ALLOW`、そうでなければ今までどおり `merge_ask` の `ask`。
