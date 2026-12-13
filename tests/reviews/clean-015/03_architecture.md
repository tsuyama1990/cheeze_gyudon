# L2 アーキテクチャ(契約とアルゴリズム): 人が判断できる表示

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01〜F05)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[推論]** / **[決定]**(DEC-ID)

## 1. 配置(追加・変更分)
```
src/jtc_gov/
  domain/    models.py        (変更: FileChange を足す)
  derive/    progress.py      (新規: 進み具合。F02)
             review.py        (新規: 承認の対象の文書の変更。F03・F05)
             markers.py       (変更: tested_tags を checks/d.py から移す。R17)
  checks/    d.py             (変更: tested_tags を derive から使う。旧い定義は消す)
  adapters/  report.py        (変更: 状態・一行・変更の表示。F01〜F03)
             cli.py           (変更: changes、approve を足す。F03・F04)
             global_hook.py   (変更: 確認文に事実を入れる。F05)
```
依存の向き(`adapters → checks → derive → domain`)は変えない。`derive` は純粋で、読むのは `Repo.read` と `Repo.list` だけ。

## 2. 契約
| モジュール | 関数 | 契約 |
|---|---|---|
| `derive/progress.py` | `steps(repo, ref, req) -> list[Step]` | 設計(8 文書の有無)、承認(有効/失効/無し/closed)、テスト(機能タグのうちテストがある数 / 全数)、完了(closed)。`Step(name, mark, detail)`。`mark` は `✔` / `▢` / `!` |
| `derive/progress.py` | `waiting(repo, ref, req) -> str \| None` | 設計がそろい承認が無い/失効のとき「あなたの承認」。それ以外は `None` |
| `derive/review.py` | `design_changes(repo, req) -> list[FileChange]` | `base` と `head` の `.specs/<REQ>/0[1-5]_*` を `difflib` で比べる。`FileChange(name, kind, added, removed)`。`kind` は追加・変更・削除。差が無いものは含めない |
| `derive/review.py` | `added_decisions(repo, req) -> list[str]` | `decisions.md` で `head` にあり `base` に無い、`\| DEC-` で始まる行の「ID と問い」 |
| `derive/review.py` | `approval_change(repo, req) -> str` | `base` と `head` の承認の状態から「新規 open」「open→open(ハッシュ更新)」「open→closed」など。変更なしは「変更なし」 |
| `adapters/report.py` | `format_status`、`short_status`、`format_changes` | 表示の組み立て(順序・行数の上限は設定の定数) |
| `adapters/cli.py` | `changes`、`approve` | §3 |
| `adapters/global_hook.py` | `merge_ask(command, cwd) -> str` | コマンドから枝を取り、`GitRepo(root, base=main, head=枝)` で `review` を呼び、1 行にする。取れなければ固定文 |

## 3. 振る舞い
- **F01**: `_src_line` は `valid_open(repo, "base")` と `valid_open(repo, "head")` の両方を出す。同じなら 1 つ、違えば「base: … / head: …」。base が `origin/main` で、ローカルの `main` が先にあるとき、違いの理由は「未 push」の可能性があると 1 語添える [推論]。
- **F02**: `format_status` は従来の要件の行(「req: open / 有効 / ゲート 5」など)を変えずに、その下に `設計 ✔ › 承認 ✔ › テスト 3/4 › 完了 ▢` の 1 行を足す。待ちがあれば次の行に「待ち: あなたの承認」。承認ファイルが無く文書だけある要件は「req: 承認なし」の行から始める。`short_status` は、第 1 行(「…現在ゲート N」)の末尾に、開いている有効な要件 1 つの同じ進み具合を足す。
- **F03**: `gov changes` は `req` を必須とし、`--base`・`--head` を `check` と同じに持つ。出力: 1 行目に承認の状態の変化、次に文書ごとに `名前 状態 +n −m`、続いて追加された決定。20 行を超えたら残りを「ほか N 件」。
- **F04**: `gov approve REQ --state S`: 現在の `.specs/<REQ>/0[1-5]_*` を読み、`{"requirement", "state", "files": {名前: sha256}}` を、既存の書式(キー順・インデント 2・末尾に改行)で `approval.json` に書く。`S == open` で `DELIVERABLES` の 8 文書が欠けていれば、書かずに欠けた名前を出して終了コード 2。書いた後、`gov changes` と同じ要約を出す。
- **F05**: `global_hook` の判定で、`merge-to-main.sh` を含むコマンドは `merge_ask`、`gov approve` を含むコマンドは「`<REQ>` の承認ファイルを `<state>` で作ります。詳細: gov changes `<REQ>`」の `ask` にする。確認の `ask` は、事実が取れなくても出す。
