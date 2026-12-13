# L3 テスト計画(単体): 手順を検査するフック

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `load` | パッケージの `steps.toml` | `since`、節の見出し、ステップ 4 つ(順序: problem、options、choice、impact) | F02 |
| L3-U02 | `load` | 必須キーが無い / 型が違う | `ValueError` | F02 |
| L3-U03 | `applies` | `since` 以上 / 未満 / 同じ | 真 / 偽 / 真 | F02 |
| L3-U04 | `note_problems` | 節があり、項目 2 つ以上、すべて `[ok]`、長さ十分 | 空 | F03 |
| L3-U05 | `note_problems` | 節が無い | 「納品書の節が無い」 | F03 |
| L3-U06 | `note_problems` | 項目が足りない | 「項目が足りない(1/2)」 | F03 |
| L3-U07 | `note_problems` | `[ng]` の項目 | 「項目 2 が ng」 | F03 |
| L3-U08 | `note_problems` | 短い項目 | 「項目 1 が短い(3 文字)」 | F03 |
| L3-U09 | `step_index` | ステップの成果物 / 設計文書 / 他のパス | 番号 / ステップ数 / `None` | F04 |
| L3-U10 | `review_passes` | `PASS` / `FAIL` / ファイルなし | 真 / 偽 / 偽 | F05 |
| L3-U11 | `quoted` | `利用者「進めて」` を含む行 / 引用なし / 閉じ括弧なし | 真 / 偽 / 偽 | F01 |
| L3-U12 | `decide_command_text`、`decide_write_path` | 承認ファイルへの書き込み、`gov approve` | 確認なし(allow)。`git push` は `ask` | F01 |
| L3-U13 | 旧い定義 | `APPROVAL_ASK`、`APPROVE_ASK`、`_approve_ask` ほか(詳細設計 §5) | コードに無い(R17) | F01 |
