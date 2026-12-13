# L3 テスト計画(単体): 手順を検査するフック

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `load` | パッケージの `steps.toml` | `since`、節の見出し、項目つきのステップ 4 つ(順序: problem、options、choice、impact) | F02 |
| L3-U02 | `load` | 必須キーが無い / 型が違う | `ValueError` | F02 |
| L3-U03 | `applies` | `since` 以上 / 未満 / 同じ | 真 / 偽 / 真 | F02 |
| L3-U04 | `note_problems` | 定義の項目がすべて `[ok]`、指し先が実在、確認していないことあり | 空 | F03 |
| L3-U05 | `note_problems` | 節が無い | 「納品書の節が無い」 | F03 |
| L3-U06 | `note_problems` | 項目が欠ける / 文を書き換えた | 「項目 P2 が無い」 | F03 |
| L3-U07 | `note_problems` | `[ng]` の項目 | 「項目 P2 が ng」 | F03 |
| L3-U08 | `note_problems` | 根拠の形が違う / `file:` のパスが無い / `dec:` の番号が無い | 「項目 P1 の根拠が無効」 | F03 |
| L3-U09 | `step_index` | ステップの成果物 / 設計文書 / 他のパス | 番号 / ステップ数 / `None` | F04 |
| L3-U10 | `note_problems` | 「確認していないこと」の行が無い / 空 | 「確認していないことが無い」 | F03 |
| L3-U11 | `quoted` | `利用者「進めて」` を含む行 / 引用なし / 閉じ括弧なし | 真 / 偽 / 偽 | F01 |
| L3-U12 | `decide_command_text`、`decide_write_path` | 承認ファイルへの書き込み、`gov approve` | 確認なし(allow)。`git push` は `ask` | F01 |
| L3-U13 | 旧い定義 | `APPROVAL_ASK`、`APPROVE_ASK`、`_approve_ask` ほか(詳細設計 §5) | コードに無い(R17) | F01 |
