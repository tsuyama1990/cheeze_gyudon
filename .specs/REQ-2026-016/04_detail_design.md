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
def merge_is_low_risk(command: str, cwd: str) -> bool
```
- `_merge_branch` で枝を取り、`GitRepo` の `base`(main)と `head`(枝)の変更パス一覧を取る。パスの先頭が `SRC_PREFIX`(`domain/gates.py`)、またはパスの最後の名が `APPROVAL_FILE` のものがあれば `False`。枝・リポジトリが取れないとき、`RepoError` のときも `False`。
- `_guard_bash`: `text.reason == MERGE_SCRIPT_ASK` のとき、`merge_is_low_risk` が `True` なら `ALLOW`、そうでなければ今までどおり `merge_ask` の `ask`。
