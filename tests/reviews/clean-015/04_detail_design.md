# L3 詳細設計: 人が判断できる表示

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数は各モジュールの先頭に `Final` で置く(既存の流儀)。表示の行数の上限・印・文言は、ロジックの中に直接書かない。

### 1. `domain/models.py` の変更
```python
@dataclass(frozen=True)
class FileChange:
    name: str
    kind: Literal["追加", "変更", "削除"]
    added: int
    removed: int


@dataclass(frozen=True)
class Step:
    name: str
    mark: Literal["✔", "▢", "!"]
    detail: str = ""
```

### 2. `derive/progress.py`
```python
def steps(repo: Repo, ref: Ref, req: str) -> list[Step]
def waiting(repo: Repo, ref: Ref, req: str) -> str | None
```
- `steps` は `設計`、`承認`、`テスト`、`完了` の 4 つをこの順に返す。
  - 設計: `DELIVERABLES` の 8 文書がすべて空でなければ `✔`。足りなければ `▢` で、`detail` は「n/8」。
  - 承認: 承認が無ければ `▢`。`open` で `validity` が空なら `✔`、失効なら `!`(`detail` は失効の種類)。`closed` は `✔`。`withdrawn` は `▢` で `detail` は「取り下げ」。
  - テスト: 仕様の機能タグの数 `m` と、`tested_tags` と交わる数 `n`。`m == 0` なら `▢`(`detail` は「タグなし」)。`n == m` なら `✔`、そうでなければ `▢` で `detail` は「n/m」。
  - 完了: `closed` なら `✔`、そうでなければ `▢`。
- `waiting`: 設計が `✔` で、承認が `!`、または `▢` で `detail` が「取り下げ」でないとき `"あなたの承認"`。取り下げた要件は待たない。それ以外は `None`。

### 3. `derive/review.py`
```python
def design_changes(repo: Repo, req: str) -> list[FileChange]
def added_decisions(repo: Repo, req: str) -> list[str]
def approval_change(repo: Repo, req: str) -> str
```
- `design_changes`: `repo.list("base")` と `repo.list("head")` の和集合のうち `.specs/<req>/0[1-5]_*`(`APPROVED_FILE_PATTERN`)を、名前の昇順に見る。両方にあれば `difflib.ndiff` の `+ ` と `- ` の行数を数え、どちらも 0 なら含めない。`head` だけなら `追加`(行数は全行)、`base` だけなら `削除`。
- `added_decisions`: `decisions.md` の各行のうち `| DEC-` で始まるものについて、`head` にあって `base` に無い行の、最初の 2 つのセル(ID と問い)を ` ` でつなぐ。ファイルが無ければ空。
- `approval_change`: `base`・`head` の承認(無ければ `None`)の `state` と `files` を比べ、(無→open)「新規 open」、(open→open でハッシュが違う)「open→open(ハッシュ更新)」、(状態が違う)「<前>→<後>」、同じなら「変更なし」。

### 4. `derive/markers.py` の変更
- `tested_tags(repo) -> set[str]` を `checks/d.py` の `_tested_tags` から移す(中身は同じ)。`checks/d.py` はこれを import し、旧い定義を消す。

### 5. `adapters/report.py` の変更
```python
STATUS_SEPARATOR: Final = " › "
CHANGES_MAX_LINES: Final = 20
def format_status(repo: Repo, head_label: str) -> str
def short_status(repo: Repo) -> str
def format_changes(repo: Repo, req: str) -> str
```
- `_src_line`: `base` の有効な open と `head` のそれを比べる。同じ 1 つなら「src/ の変更(…): 可能 (REQ)」。違えば「base: 可能 (A) / head: 可能 (B)」のように両方。どちらかが 0 個、または 2 個以上なら、その側は「不可」。
- `format_status(repo, head_label)`: 従来の出力(「head: …」、要件ごとの行、src の行)を変えない。要件は、承認ファイルがあるものに、`.specs/` に文書だけあるものを足して数える。要件ごとの行(承認ファイルが無ければ「<req>: 承認なし」)の下に、`steps` を ` › ` でつないだ 1 行(`✔`・`▢`・`!` に `detail` があれば添える)を足し、`waiting` があれば次の行に「待ち: …」。
- `short_status`: 今までの出力を変えない。開いている有効な要件が 1 つなら、第 1 行(「…現在ゲート N」)の末尾に「、」と、その要件の `steps` を足す。
- `format_changes`: 1 行目 `approval_change`、続いて `design_changes` を `<名前> <状態> +<n> −<m>`、続いて `added_decisions` を `決定: <…>`。全体が `CHANGES_MAX_LINES` を超えたら、超えた分を落として最終行を「ほか N 件」にする。

### 6. `adapters/cli.py` の変更
- `changes REQ [--base --head]`: `format_changes` を出す。要件が `head` にも `base` にも無ければ、標準エラーに理由 1 行、終了コード 2。
- `approve REQ --state [open|closed|withdrawn]`:
  1. 常に作業ツリー(`worktree`)を対象とし、`--head` は持たない。要件の文書が無ければ、終了コード 2。
  2. `state == open` で `DELIVERABLES` の文書が欠けるとき、欠けた名前を標準エラーに出して終了コード 2。ファイルは作らない。
  3. 承認対象の文書(`APPROVED_FILE_PATTERN`)から `{名前: sha256_hex}` を作り、`approval.json` に書く(`json.dumps(indent=2, ensure_ascii=False)`、キーは `requirement`・`state`・`files` の順、末尾に改行)。
  4. `format_changes` と同じ要約を出す。

### 7. `adapters/global_hook.py` の変更
```python
MERGE_ASK: Final = "{branch} を main へ。承認の対象の文書 +{added} −{removed} 行。承認: {approvals}。push 前なら戻せます。詳細: gov changes {req}"
APPROVE_ASK: Final = "{req} の承認ファイルを {state} で作ります。詳細: gov changes {req}"
def merge_ask(command: str, cwd: str) -> str
```
- `merge_ask`: コマンドを `shlex.split` し、`merge-to-main.sh` の次の語を枝とする。リポジトリの根と `main`・枝の存在を確かめ、`GitRepo(root, "main", 枝)` で、承認または承認対象の文書が変わる要件をすべて選ぶ(`approvals` は「<要件> <承認の変化>」を ` / ` でつなぐ。`req` は最初の要件)。無ければ、または取れなければ `MERGE_SCRIPT_ASK`(今の固定文)を返す。例外は固定文に落とす。
- `gov approve` を含む Bash コマンドは、`APPROVE_ASK`(要件・状態を引数から取れなければ固定文「承認ファイルを作ります」)の `ask`。
