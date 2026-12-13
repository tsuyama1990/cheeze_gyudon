# L3 テスト計画(単体): 人の確認を減らす

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `blockers` | `open`・決定あり・gate 0 | 空 | F02 |
| L3-U02 | `blockers` | 承認が `closed` / `None` | 「open でない」 | F02 |
| L3-U03 | `blockers` | 決定なし / 別の要件の行だけ / `decisions` が `None` | 「完了の決定が無い」 | F02 |
| L3-U04 | `blockers` | gate 1 | 「gate が通らない」 | F02 |
| L3-U05 | `blockers` | すべて満たさない | 3 つの理由が順に出る | F02 |
| L3-U06 | `DEFAULT_BASE` | 定数 | `main` | F01 |
| L3-U07 | `verdict` | 形式が正しく `PASS` | `PASS` | F03 |
| L3-U08 | `verdict` | 形式が正しく `FAIL` / 判定の語が違う / `PASS` だが観点の見出しが無い / `PASS` だが観点の 1 つが `ng` | `FAIL` / `FAIL` / `FAIL` / `FAIL` | F03 |
| L3-U09 | `verdict` | ファイルなし | `FAIL` | F03 |
| L3-U10 | `report` | 欠陥あり 4 件のうち 1 件が `PASS` | `miss_rate` 0.25 | F04 |
| L3-U11 | `report` | 欠陥なし 5 件のうち 1 件が `FAIL` | `false_alarm_rate` 0.2 | F04 |
| L3-U12 | `report` | case A は 5 回とも `FAIL`、case B は 3 回 `PASS` と 2 回 `FAIL` | `stability` (1.0 + 0.6) / 2 = 0.8 | F04 |
| L3-U13 | `report` | 欠陥ありの run が 0 件 | `miss_rate` 0.0 | F04 |
| L3-U14 | `render` | 限界を満たす / 満たさない値 | `OK` / `NG`(境界の値は満たす) | F04 |
| L3-U15 | 設定 | `pipeline.toml` を読む | 工程 `review` があり、s1〜s5 のモデルは今のまま、`[review_eval]` の限界と `runs` がある | F03、F04 |
| L3-U16 | `reopen_blockers` | `withdrawn`・ハッシュ一致 | 空 | F05 |
| L3-U17 | `reopen_blockers` | `open` / `closed` / `None` | 「withdrawn でない」 | F05 |
| L3-U18 | `reopen_blockers` | 文書 1 つのハッシュが違う / 記録にある文書が現在無い / 現在あって記録に無い | 変わった文書の名前が出る | F05 |
| L3-U19 | `_approve_ask` | `--state open` / `closed` / `withdrawn` | 確認の文 / `None` / `None` | F05 |
