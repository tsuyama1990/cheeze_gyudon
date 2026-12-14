# L2 テスト計画(結合): push の検査を merge 1 件ずつにする

対になる設計書: [03_architecture.md](03_architecture.md)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリで `push_units` を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `main` に merge 2 件と直接のコミット 1 件が未 push | 3 単位が古い順。各単位の差分は、そのコミットの第 1 親との差だけ | F01 |
| L2-I02 | 今の枝が `main` でない | 空 | F01 |
| L2-I03 | `main` で未 push が無い / `origin/main` が無い | 空 / 空 | F01 |
