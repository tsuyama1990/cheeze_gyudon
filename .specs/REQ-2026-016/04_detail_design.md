# L3 詳細設計: 承認の手間を減らす

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数は各モジュールの先頭に `Final` で置く(既存の流儀)。

### 1. `derive/approvals.py`
```python
SUPERSEDES_LINE: Final = re.compile(r"^置き換える要件:(.*)$", re.MULTILINE)
def superseded(repo: Repo, req: str) -> set[str]
```
- `repo.read("base", ".specs/<req>/01_req_spec.md")` を読む(無ければ空集合)。`SUPERSEDES_LINE` に合う各行から、`REQUIREMENT_ID` の形(`REQ-\d{4}-\d{3,}`)の語を集める。

### 2. `checks/k.py` の変更
- K.c の集合: `related_requirements(repo, changes) - {req} - superseded(repo, req)`。他は変えない。

### 3. `adapters/global_hook.py` の変更
```python
PUSH_FACTS: Final = "未 push {commits} 件。要件: {reqs}。src/ の変更: {src}。承認: {approvals}。詳細: gov changes {req}"
def push_ask(cwd: str) -> str
```
- `push_ask`: リポジトリの根を取り、`GitRepo(root, "origin/main", "HEAD")` で、未 push のコミット数、触れた要件(`_changed_requirements`)、変更パスに `SRC_PREFIX` で始まるものか名前が `APPROVAL_FILE` のものがあるか(「あり」/「なし」)、承認の変化を求めて `PUSH_FACTS` に入れる。根が取れない・`RepoError` のときは `PUSH_ASK`。
- `_guard_bash`: `merge-to-main.sh` を含むコマンドは確認を出さない(`MERGE_SCRIPT_ASK`、`merge_ask`、`MERGE_ASK` を削除。R17)。`git push` は `push_ask(cwd)` の文での `ask`。
