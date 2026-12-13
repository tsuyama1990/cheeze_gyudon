# L2 テスト計画(結合): 承認の手間を減らす

対になる設計書: [03_architecture.md](03_architecture.md)(L2 ↔ 結合)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリと `CliRunner` で、`gov` の入口を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `superseded`: 宣言あり(2 件) / 行なし / 文書なし | 2 件の ID / 空 / 空 | F01 |
| L2-I02 | `check_k`: 宣言あり / 宣言なし / 宣言が head にだけある | 指摘なし / K.c / K.c と K.b | F01 |
| L2-I03 | `check_k`: 宣言された要件と、宣言されない第三の要件のテストを同時に変える | 第三の要件だけ K.c | F01 |
| L2-I04 | `merge_is_low_risk`: `.specs/` だけ / `src/` を含む / `approval.json` を含む / `tests/` だけ | `True` / `False` / `False` / `True` | F02 |
| L2-I05 | `merge_is_low_risk`: 枝が無い / 引数が無い / git の外 | いずれも `False` | F02 |
| L2-I06 | `global-guard`: 低リスクの枝 / `src/` を変える枝 / 他のコマンド | allow / `ask` / 今までと同じ | F02 |
