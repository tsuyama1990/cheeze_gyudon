# L2 テスト計画(結合): 人が判断できる表示

対になる設計書: [03_architecture.md](03_architecture.md)(L2 ↔ 結合)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリと `CliRunner` で、`gov` の入口を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `_src_line`: base と head が同じ / 違う / どちらも 0 個 | 同じは 1 つ。違えば両方。0 個は「不可」 | F01 |
| L2-I02 | `steps`: 設計 7 文書 / 8 文書、承認 無し・有効・失効・closed、タグとテストの数 | 段階の印と数が、仕様どおり | F02 |
| L2-I03 | `waiting`: 設計そろい+承認無し / 失効 / 有効 / 設計未完 | 「あなたの承認」は前の 2 つだけ | F02 |
| L2-I04 | `design_changes`: 追加・変更・削除・変更なし・文書以外の変更 | 差のある承認対象の文書だけ。行数は `difflib` の増減 | F03 |
| L2-I05 | `added_decisions`: 行の追加 / 既存の行の変更 / `decisions.md` が無い | 追加された `\| DEC-` の行だけ。無ければ空 | F03 |
| L2-I06 | `approval_change`: 新規 / 状態の変更 / ハッシュだけの更新 / 変更なし | 4 つの文言 | F03 |
| L2-I07 | `gov changes`: 20 行以内 / 超える | 20 行まで。超えれば「ほか N 件」 | F03 |
| L2-I08 | `gov approve`: open で 8 文書 / 7 文書 / closed / withdrawn / 要件が無い | 書く / 書かずに終了コード 2 / 書く / 書く / 終了コード 2 | F04 |
| L2-I09 | `gov approve` が書いた `approval.json` | 既存の承認と同じ書式で、`gov check` の D.b がハッシュ一致を確認する | F04 |
| L2-I10 | `merge_ask`: 正常 / 要件が無い / 枝が無い / git が無い環境 | 事実の 1 行 / 固定文 / 固定文 / 固定文(いずれも `ask`) | F05 |
| L2-I11 | `global-guard`: `merge-to-main.sh`、`gov approve`、他のコマンド | 前の 2 つは `ask`。後者は今までの判定と同じ | F05 |
| L2-I12 | 011・012 の既存のテスト(`global-guard`、`agy-pre-tool-use`) | 変更なしで通る。ただし固定文を検査するものは、事実が取れない入力で同じ | F05 |
| L2-I13 | `tested_tags` を移した後の `checks/d.py` | D.c の結果が移動の前後で同じ(R17: 旧い定義は無い) | F02 |
