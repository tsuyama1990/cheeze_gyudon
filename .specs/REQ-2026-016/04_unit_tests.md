# L3 テスト計画(単体): 承認の手間を減らす

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `superseded` | 「置き換える要件: REQ-2026-010, REQ-2026-011」 | 2 つの ID | F01 |
| L3-U02 | `superseded` | 行なし / 文書なし / 行の途中に書かれた「置き換える要件:」 | 空 / 空 / 空 | F01 |
| L3-U03 | `superseded` | 形の違う語(`REQ-1`、`req-2026-010`) | 取り込まない | F01 |
| L3-U04 | `check_k`(K.c) | 宣言された要件のテストだけを変える | K.c なし | F01 |
| L3-U05 | `check_k`(K.c) | 宣言されない要件のテストを変える | K.c あり | F01 |
| L3-U06 | `next_decision_id` | 85 までの本文 / 複数の本文 / 空 | 86 / 全体の最大 + 1 / 1 | F02 |
| L3-U07 | `next_decision_id` | 表の外の「DEC-999」(行頭が `\| DEC-` でない) | 数えない | F02 |
| L3-U08 | `decision_row` | 前の状態あり / `None` | 「open→closed」/「無→open」。改行なし | F02 |
| L3-U09 | `approve`(記録) | 拒否(7 文書) / 成功 | 拒否は何も足さない / 成功は 1 行足す | F02 |
| L3-U10 | `merge_is_low_risk` | `.specs/` と `tests/` だけの変更 | `True` | F03 |
| L3-U11 | `merge_is_low_risk` | `src/` のファイル / どこかの `approval.json` を含む | `False` | F03 |
| L3-U12 | `merge_is_low_risk` | 枝なし / `RepoError` | `False` | F03 |
| L3-U13 | `_guard_bash` | 低リスク / そうでない | `allow` / `ask` | F03 |
