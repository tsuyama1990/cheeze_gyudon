# L3 テスト計画(単体): 承認の手間を減らす

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `superseded` | 「置き換える要件: REQ-2026-010, REQ-2026-011」 | 2 つの ID | F01 |
| L3-U02 | `superseded` | 行なし / 文書なし / 行の途中に書かれた「置き換える要件:」 | 空 / 空 / 空 | F01 |
| L3-U03 | `superseded` | 形の違う語(`REQ-1`、`req-2026-010`) | 取り込まない | F01 |
| L3-U04 | `check_k`(K.c) | 宣言された要件のテストだけを変える | K.c なし | F01 |
| L3-U05 | `check_k`(K.c) | 宣言されない要件のテストを変える | K.c あり | F01 |
| L3-U06 | `merge_is_low_risk` | `.specs/` と `tests/` だけの変更 | `True` | F02 |
| L3-U07 | `merge_is_low_risk` | `src/` のファイル / どこかの `approval.json` を含む | `False` | F02 |
| L3-U08 | `merge_is_low_risk` | 枝なし / `RepoError` | `False` | F02 |
| L3-U09 | `_guard_bash` | 低リスク / そうでない | `allow` / `ask` | F02 |
