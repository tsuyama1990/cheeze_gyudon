# L2 テスト計画(結合): 人の確認を減らす

対になる設計書: [03_architecture.md](03_architecture.md)(L2 ↔ 結合)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリと `CliRunner`、偽の `claude` で入口を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `GitRepo` の既定の比較先で、`origin/main` が古い・`main` が進んだ状態の差分を取る | `main` からの差分だけが出る | F01 |
| L2-I02 | `scripts/gate.sh` の既定の比較先と `GATE_BASE` の上書き(スクリプトの文面を読む) | 既定は `main`、`GATE_BASE` が優先 | F01 |
| L2-I03 | `gov close`: 条件を満たす / 決定なし / 承認が `closed` / gate が失敗 | 閉じる / 1 / 1 / 1。満たさないとき承認ファイルは不変 | F02 |
| L2-I04 | `gov close` が閉じた後の承認ファイル | `gov approve --state closed` と同じ内容 | F02 |
| L2-I05 | 工程 `review` を偽の `claude` で実行: 形式が正しい出力 / 判定の無い出力 / 起動失敗 | 終了コード 0 / 関門の失敗 / 失敗。承認ファイルは書かれない | F03 |
| L2-I06 | `verdict` の読み取りを、`PASS`・`FAIL`・不正・ファイルなしで | `PASS` / `FAIL` / `FAIL` / `FAIL` | F03 |
| L2-I07 | 工程 `review` のモデルが、他の工程の割り当てを変えない(設定の読み取り) | s1〜s5 のモデルは変わらない | F03 |
| L2-I08 | `review-eval` を、偽の `claude` と種入れ 3 件(欠陥あり 2・なし 1)で実行 | 表が出て、見逃し率・誤指摘率・安定性が期待値と一致 | F04 |
| L2-I09 | 種入れ集の構造: 各 case に設計 8 文書と `case.toml`、欠陥の種類は C01〜C09 に対応 | 欠けなし。欠陥あり 9 件(C01〜C09 各 1 件)と欠陥なし 5 件 | F04 |
| L2-I10 | `gov reopen`: ハッシュ一致 / 文書が 1 つ変更 / 承認が `open` / 承認が `closed` | `open` になる / 1(変更した文書を挙げる) / 1 / 1。満たさないとき承認ファイルは不変 | F05 |
| L2-I11 | `global-guard`: `gov approve --state` の `open` / `closed` / `withdrawn`、値なし | `ask` / 確認なし / 確認なし / 固定の確認 | F05 |
