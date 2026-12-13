# L2 テスト計画(結合): 手順を検査するフック

対になる設計書: [03_architecture.md](03_architecture.md)(L2 ↔ 結合)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリと `CliRunner` で入口を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `load`: パッケージの `steps.toml` / 型が違う内容 | ステップ 4 つ、`since` が要件 ID / `ValueError` | F02 |
| L2-I02 | `global-guard`: 承認ファイルへの書き込み(Write ツール、`echo >`、`tee`、`python`)と `gov approve --state` の各値、`git push` | 書き込みと `gov approve` は確認なし、`git push` は `ask` | F01 |
| L2-I03 | `check_d`: 承認の新規 / 状態の変更 / ハッシュの更新で、決定に引用なし・あり | 引用なしは D.e。ありは出ない。変更のない承認は出ない | F01 |
| L2-I04 | `first_unmet`: ステップ 1〜4 の合格 / 4 が無い / 3 に `[ng]` / 2 の根拠のパスが無い | `None` / ステップ 4・成果物が無い / ステップ 3・ng / ステップ 2・根拠が無効 | F03 |
| L2-I05 | フックの書き込み検査: 設計文書への Write を、4 が無い状態・合格の状態・`since` 以前の要件・`work/` 以外で | 2 / 0 / 0 / 0 | F04 |
| L2-I06 | フックの検査: 後ろのステップ(ステップ 3)の成果物を、ステップ 1 が無い状態で書く | 2、ステップ 1 を指す | F04 |
| L2-I07 | `check_d` の D.f: `open` にする要件で、ステップが揃う・ステップ 3 が無い・揃っていて `review.md` が FAIL | 出ない / ステップ 3 / 出ない | F05 |
| L2-I08 | `check_d` の D.f: `closed` にする要件で、ステップが揃う・揃わない | 出ない / 指摘 | F05 |
| L2-I09 | `since` より前の要件(`work/` 無し)で、承認の変更 | D.f は出ない(D.e だけ) | F05 |
