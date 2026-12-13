# L2 テスト計画(結合): 承認の手間を減らす

対になる設計書: [03_architecture.md](03_architecture.md)(L2 ↔ 結合)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリと `CliRunner` で、`gov` の入口を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `superseded`: 宣言あり(2 件) / 行なし / 文書なし | 2 件の ID / 空 / 空 | F01 |
| L2-I02 | `check_k`: 宣言あり / 宣言なし / 宣言が head にだけある | 指摘なし / K.c / K.c と K.b | F01 |
| L2-I03 | `check_k`: 宣言された要件と、宣言されない第三の要件のテストを同時に変える | 第三の要件だけ K.c | F01 |
| L2-I04 | `push_ask`: 未 push 2 コミット・src の変更あり / 文書だけ / リポジトリ外 | 事実の 1 行(コミット数・要件・src 変更あり) / 事実の 1 行(src なし) / 固定文 | F02 |
| L2-I05 | `global-guard`: `merge-to-main.sh` / `git push` / 他のコマンド | allow / `ask` / 今までと同じ | F02 |
