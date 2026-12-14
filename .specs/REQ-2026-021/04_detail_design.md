# L3 詳細設計: 小さな要件の軽い手順

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)。入力: [03_architecture.md](03_architecture.md)。

### 1. `derive/small.py`
```python
def declares(repo: Repo, ref: Ref, path: str, cfg: StepsConfig) -> bool
def is_small(repo: Repo, ref: Ref, req: str, cfg: StepsConfig) -> bool
def documents(*, small: bool) -> list[str]
def small_steps(cfg: StepsConfig) -> StepsConfig
def added_lines(before: bytes | None, after: bytes) -> int
```
`declares` は `path` の行を調べ、ファイルが無ければ偽。`is_small` は要件書を調べる。`documents` は、小さければ `DELIVERABLES` の最初の組、他は全部の名前。`small_steps` は `cfg.small.steps` の名前だけを順に残す。`added_lines` は `difflib.SequenceMatcher`(`autojunk=False`)の挿入と置換の、後ろ側の行数の合計。

### 2. `domain/steps.py`
`Small(declaration: str, max_added_lines: int, steps: tuple[str, ...])` を足し、`StepsConfig.small` に持つ。表が無い、上限が 1 未満か整数でない、`steps` が空か定義に無い名前を含むときは、`ValueError`。

### 3. `domain/repo.py` と `adapters/repo_git.py`
`Repo` に `since(path: str) -> Repo` を足す。`GitRepo.since` は `git log --first-parent -1 --format=%H <base> -- <path>` でコミットを得て、`GitRepo(root, そのコミット, head)` を返す。出力が空なら自分を返す。

### 4. `steps.toml`
```toml
[small]
declaration = "規模: 小"
max_added_lines = 50
steps = ["problem", "impact"]
```
