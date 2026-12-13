# L1 テスト計画(E2E と手動): 承認の手間を減らす

対になる設計書: [02_system_design.md](02_system_design.md)(L1 ↔ E2E)。要件: [01_req_spec.md](01_req_spec.md)。
方針: E2E は一時ディレクトリの実 git リポジトリで `gov` の入口(`CliRunner`)を呼ぶ。テストは `tests/e2e/` に置く。

## 1. E2E
| ID | シナリオ | 期待 | 要件 |
|---|---|---|---|
| L1-E01 | 要件 B が open、B の `01_req_spec.md` に「置き換える要件: REQ-A」、枝で要件 A のタグのテストを変えて `gov check` | K.c の指摘が出ない | F01 |
| L1-E02 | 同じ枝で、宣言の行が無い | K.c が要件 A を指摘する | F01 |
| L1-E03 | `gov hook global-guard` に `merge-to-main.sh <枝> <文書>` を与える | 確認なし(allow) | F02 |
| L1-E04 | 2 つの未 push のコミットがあり `src/` を変えている状態で `git push` を与える | `ask`。理由にコミット数 2・要件・src の変更あり | F02 |
| L1-E05 | リポジトリが取れない(git の外)で `git push` を与える | `ask`(固定文) | F02 |
