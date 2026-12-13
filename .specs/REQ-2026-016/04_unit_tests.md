# L3 テスト計画(単体): 承認の手間を減らす

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `superseded` | 「置き換える要件: REQ-2026-010, REQ-2026-011」 | 2 つの ID | F01 |
| L3-U02 | `superseded` | 行なし / 文書なし / 行の途中に書かれた「置き換える要件:」 | 空 / 空 / 空 | F01 |
| L3-U03 | `superseded` | 形の違う語(`REQ-1`、`req-2026-010`) | 取り込まない | F01 |
| L3-U04 | `check_k`(K.c) | 宣言された要件のテストだけを変える | K.c なし | F01 |
| L3-U05 | `check_k`(K.c) | 宣言されない要件のテストを変える | K.c あり | F01 |
| L3-U06 | `push_ask` | 未 push 2 件・src あり / 文書だけ | コミット数 2・src あり / src なし | F02 |
| L3-U07 | `push_ask` | 根が取れない / `RepoError` | `PUSH_ASK` | F02 |
| L3-U08 | `_guard_bash` | `merge-to-main.sh` / `git push` | allow / ask | F02 |
| L3-U09 | 旧い定義 | `merge_ask`・`MERGE_ASK`・`MERGE_SCRIPT_ASK` | コードに無い(R17) | F02 |
