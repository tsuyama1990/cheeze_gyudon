# L2 アーキテクチャ(契約とアルゴリズム): 止まる回数と時間を測る

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01〜F03)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[推論]** / **[決定]**(DEC-ID)

## 1. 配置
```
src/jtc_gov/
  derive/    stats.py          (新規: 履歴と記録から要件ごとの行を作る。純粋)
  adapters/  ask_log.py        (新規: 確認の記録の追記と読み取り)
             merge_history.py  (新規: git の履歴から取り込みの記録を読む)
             global_hook.py    (変更: 判定が ask・deny のとき ask_log に追記する。F01)
             cli.py            (変更: `gov stats` を足す。F03)
```
依存の向き(`adapters → checks → derive → domain`)は変えない。`derive/stats.py` は git もファイルも触らない。

## 2. 契約
| モジュール | 関数・型 | 契約 |
|---|---|---|
| `derive/stats.py` | `Merge(req, started_at, merged_at)` | 取り込み 1 件。時刻は UNIX 秒 |
| | `AskEntry(at, decision)` | 確認の記録 1 件 |
| | `Row(req, hours, merges, asks)` | `asks` は `int` または `None`(不明) |
| | `rows(merges, asks) -> list[Row]` | 要件 ID ごとに、最初の `started_at` から最後の `merged_at` までの時間(時間単位)、取り込み回数、その期間(両端を含む)に入る記録の数。`asks` が `None` なら各行の `asks` は `None`。要件 ID の昇順 |
| `adapters/ask_log.py` | `record(path, at, decision, reason)` | 1 行の JSON(`at`、`decision`、`reason` の先頭 `REASON_CHARS` 文字)を追記する。親ディレクトリが無ければ作る。書けなければ何もしない(例外を出さない) |
| | `read(path) -> list[AskEntry] \| None` | ファイルが無ければ `None`。壊れた行は飛ばす |
| `adapters/merge_history.py` | `merges(root) -> list[Merge]` | `main` 上の取り込みコミット(親が 2 つ)を読む。件名の要件 ID を `req` とする(無ければ飛ばす)。`started_at` は、第 2 親側の最初のコミット(`第1親..第2親` の最古)の時刻、`merged_at` は取り込みコミットの時刻 |
| `adapters/cli.py` | `stats` | `merges(root)` と `read(ASK_LOG)` から `rows` を作り、表で出す |

## 3. 振る舞い
- **F01**: `guard` が判定を得た後、`decision.kind` が `ask` または `deny` のときだけ `record` を呼ぶ。`record` の失敗は無視するので、判定の戻り値と終了コードは変わらない [決定: 測定は判定に影響しない]。
- **F02**: 記録の場所は `ask_log.ASK_LOG`(`~/.claude/gov/asks.jsonl`)。取り込みの履歴は、要件 ID の無い件名を飛ばす(今の取り込みスクリプトは ID を要求する [原典: A1])。
- **F03**: 表の列は、要件・時間・取り込み回数・確認の回数。不明は `-`。
- 重なる期間の確認は、両方の要件に数える(N3)。
