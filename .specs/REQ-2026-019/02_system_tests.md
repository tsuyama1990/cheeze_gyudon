# L1 テスト計画(E2E と手動): 手順を検査するフック

対になる設計書: [02_system_design.md](02_system_design.md)(L1 ↔ E2E)。要件: [01_req_spec.md](01_req_spec.md)。
方針: E2E は一時ディレクトリの実 git リポジトリで、`gov` の入口(`CliRunner`)とフックの入口を呼ぶ。テストは `tests/e2e/` に置く。

## 1. E2E
| ID | シナリオ | 期待 | 要件 |
|---|---|---|---|
| L1-E01 | `gov hook global-guard` に、`approval.json` への書き込み(`echo x > .specs/R/approval.json`、Write ツール)と `gov approve R --state open` を与える | どれも確認なし(allow)。`git push` は今までどおり `ask` | F01 |
| L1-E02 | 承認ファイルを新規に作る枝で、`decisions.md` に引用の行が無い | `gov check` が D.e を返す | F01 |
| L1-E03 | 同じ枝で、`decisions.md` に `利用者「進めて」` を含む行がある | D.e は出ない | F01 |
| L1-E04 | 合格する納品書(定義の項目がすべてあり、指し先が実在する)と、項目が欠ける・`[ng]`・指し先が実在しない納品書を検査する | 合格 / 不合格(それぞれの項目の ID が返る) | F02、F03 |
| L1-E05 | `since` 以降の要件で、ステップ 1〜3 が合格、ステップ 4 が無い状態で、設計文書への Write を `gov hook pre-tool-use` に与える | 終了コード 2。理由に「ステップ 4」と、作るべき成果物のパス | F03、F04 |
| L1-E06 | ステップ 1〜4 が合格の状態で、同じ Write | 終了コード 0 | F04 |
| L1-E07 | `since` より前の要件の設計文書への Write | 終了コード 0(検査しない) | F04 |
| L1-E08 | ステップ 3 の納品書が無いまま承認が `open` の要件で `gov check` | D.f がステップ 3 を返す | F05 |

## 2. 手動
| ID | シナリオ | 期待 | 要件 |
|---|---|---|---|
| L1-M01 | この要件(019)自身の設計を、ステップ 1〜4 の納品書で進めたことを確かめる | `work/00_problem.md` から `work/03_impact.md` がそれぞれ `## 納品書` を持ち、`decisions.md` に結果を記録する | F02、F05 |
