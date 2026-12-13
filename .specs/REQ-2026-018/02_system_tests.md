# L1 テスト計画(E2E と手動): 人の確認を減らす

対になる設計書: [02_system_design.md](02_system_design.md)(L1 ↔ E2E)。要件: [01_req_spec.md](01_req_spec.md)。
方針: E2E は一時ディレクトリの実 git リポジトリで、`gov` とパイプラインの入口を呼ぶ。査読の起動は偽の `claude`(REQ-2026-014 の流儀)。テストは `tests/e2e/` に置く。

## 1. E2E
| ID | シナリオ | 期待 | 要件 |
|---|---|---|---|
| L1-E01 | `origin/main` が古く、手元の `main` が進んだ状態で、新しい枝を切って設計済みの要件の変更を commit し、`gov check` | 比較先は `main`。古い `origin/main` を理由にした指摘が出ない | F01 |
| L1-E02 | `GATE_BASE=origin/main` で `gov check` | `origin/main` に対する比較(古ければ、今までの指摘が出る) | F01 |
| L1-E03 | 承認が `open`、完了の決定あり、gate が通る(偽の gate)で `gov close` | 終了コード 0、承認が `closed` | F02 |
| L1-E04 | 完了の決定が無い要件で `gov close` | 終了コード 1、「決定が無い」と出て、承認ファイルは変わらない | F02 |
| L1-E05 | 偽の `claude` が、観点 C01〜C09 と PASS を書く。`pipeline run review` | 終了コード 0、`review.md` が残り、`approval.json` は無い | F03 |
| L1-E06 | 偽の `claude` が、判定の無い `review.md` を書く | 形式の検査が落ち、判定は FAIL | F03 |
| L1-E07 | 種入れ(欠陥あり 2、なし 1)と、偽の `claude` が決まった判定を返す設定で、評価 | 見逃し率・誤指摘率・安定性・費用・時間が、置き換えの条件と並ぶ表で出る | F04 |
| L1-E08 | 承認が `withdrawn` で、記録されたハッシュが現在の文書と一致する要件に `gov reopen` | 終了コード 0、承認が `open` | F05 |
| L1-E09 | 設計文書を 1 つ変えた `withdrawn` の要件に `gov reopen` | 終了コード 1、変わった文書が出て、承認ファイルは不変 | F05 |
| L1-E10 | `gov hook global-guard` に `gov approve --state closed` / `--state withdrawn` / `--state open` を与える | 確認なし / 確認なし / `ask` | F05 |

## 2. 手動
| ID | シナリオ | 期待 | 要件 |
|---|---|---|---|
| L1-M01 | 本物の Haiku で、種入れ集(欠陥あり 9、なし 5)を 5 回ずつ評価する | 表が出て、結果と置き換えの条件との比較を `decisions.md` に記録する | F04 |
