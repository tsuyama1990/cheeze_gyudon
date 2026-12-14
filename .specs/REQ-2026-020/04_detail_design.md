# L3 詳細設計: push の検査を merge 1 件ずつにする

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)。入力: [03_architecture.md](03_architecture.md)。

## 1. `adapters/repo_git.py`
```python
def push_units(root: Path) -> list[tuple[str, GitRepo]]
```
- 枝の名前は `git symbolic-ref --short HEAD`。`DEFAULT_BASE` と違う、または失敗なら `[]`。
- 一覧は `git rev-list --first-parent --reverse --abbrev-commit PUSH_BASE..HEAD`。失敗なら `[]`。
- 各コミット `c` は `(c, GitRepo(root, f"{c}^1", c))`。

## 2. `adapters/claude_hook.py`
```python
def judge(results: Sequence[tuple[str, CheckResult]]) -> HookOutcome
```
- 純粋な関数。どれかに `REJECTING_RULES` の指摘があれば終了コード 2。標準エラーには、指摘のある単位ごとに、名前の行と `format_findings` を並べる。名前が空の単位は、名前の行を出さない(今までの出力と同じ)。
- 拒否がなく指摘だけあれば、今までの警告の行と同じ形で、終了コード 0。指摘がなければ、出力なしで 0。
- `_gate`: `commit` は今までどおり全体 1 つ(名前は空)。`push` は全体の `Repo` を作った後、`push_units(root)` が空でなければそれを使う。
