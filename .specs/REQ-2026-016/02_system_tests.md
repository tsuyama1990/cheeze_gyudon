# L1 テスト計画(E2E と手動): 承認の手間を減らす

対になる設計書: [02_system_design.md](02_system_design.md)(L1 ↔ E2E)。要件: [01_req_spec.md](01_req_spec.md)。
方針: E2E は一時ディレクトリの実 git リポジトリで `gov` の入口(`CliRunner`)を呼ぶ。テストは `tests/e2e/` に置く。

## 1. E2E
| ID | シナリオ | 期待 | 要件 |
|---|---|---|---|
| L1-E01 | 要件 B が open、B の `01_req_spec.md` に「置き換える要件: REQ-A」、枝で要件 A のタグのテストを変えて `gov check` | K.c の指摘が出ない | F01 |
| L1-E02 | 同じ枝で、宣言の行が無い | K.c が要件 A を指摘する | F01 |
| L1-E03 | 8 文書がそろい、他の要件に DEC-085 まである要件で `gov approve --state open` | その要件の `decisions.md` に DEC-086 の行。日付・「承認 open」・「無→open」を持つ | F02 |
| L1-E04 | 続けて `gov approve --state closed` | DEC-087 の行が足され、「open→closed」を持つ。前の行は変わらない | F02 |
| L1-E05 | `gov hook global-guard` に `merge-to-main.sh <枝> <文書>` を与える。枝は `.specs/` の文書だけを変える | 確認なし(allow) | F03 |
| L1-E06 | 同じ入力で、枝が `src/` 以下を変える | `ask`。理由に枝・増減・承認の変化 | F03 |
| L1-E07 | 同じ入力で、枝が存在しない | `ask`(固定文) | F03 |
