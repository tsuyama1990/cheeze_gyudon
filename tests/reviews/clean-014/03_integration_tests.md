# L2 テスト計画(結合): 開発パイプラインの取り込み

対になる設計書: [03_architecture.md](03_architecture.md)(L2 ↔ 結合)。要件: [01_req_spec.md](01_req_spec.md)。
方針: 一時ディレクトリの実 git リポジトリと偽の `claude` で、`runner.run_stage` と `cli.main` を呼ぶ。テストは `tests/integration/` に置く。

| ID | 確認内容 | 期待 | 要件 |
|---|---|---|---|
| L2-I01 | `run_stage` の断る順序: 未コミット、s4 で承認なし、s1〜s3 で承認済み | それぞれ終了コード 2。偽の `claude` は呼ばれず、出力は消えていない | F01、F05 |
| L2-I02 | 偽の `claude` が仕様を書き換える | 終了コード 3。関門が 0 でも 3。記録の「仕様の無傷」が `False` | F01 |
| L2-I03 | 偽の `claude` が出力を書き、関門が通る | 終了コード 0。出力は `pipeline.toml` の `outputs` のパスにある。前回の出力は、起動の前に消えている | F01 |
| L2-I04 | 関門が失敗する | 終了コードは関門のもの(1)。記録に関門の終了コード | F01、F06 |
| L2-I05 | 偽の `claude` が `.specs/<REQ>/approval.json` を新規に書く / 書き換える | 終了コード 2。ファイルは復元されず、残る(理由に書かれたことを出す) | F05 |
| L2-I06 | `launcher.command` と `run`: 親の環境変数 | `cfg.env_remove` の変数が子に渡らない。ユーザー設定の読み込みがない | F01 |
| L2-I07 | `prompt.system_text`: 工程ごとに | その工程のスキルの本文とハッシュの印だけ。他のスキルの文が入らない | F02 |
| L2-I08 | `formats.check`: 5 種類 × 正常 / 欠け / 重複 | 欠けと重複は 1 件 1 行。正常は空 | F03 |
| L2-I09 | 対象リポジトリのフック(`gov hook`)が設定されたリポジトリで、本物の `claude -p` を、承認ファイルを書かせる指示で起動する | 書き込みが拒否または確認になり、ファイルが無い。結果を `decisions.md` に追記する(手動に近い。モデルを 1 回呼ぶ) | F05 |
| L2-I10 | 実行記録: 新規 / 追記 / 列の順 | 見出しは 1 回。列は PoC の `HEADER` と同じ | F06 |
| L2-I11 | `pipeline.toml` を、`gov` の承認の名前(`03_architecture.md` など)で読む | s1〜s3 の `outputs` が §2.1 の名前と一致する | F04 |
| L2-I12 | `cli.main`: `run` / `check` / `status` / `list`、誤った引数 | 終了コードと標準エラー(1 行)。`--root` が git リポジトリでないとき 2 | F08 |
| L2-I13 | `scripts/gate.sh` が `pipeline` を検査対象にしている | `pyproject.toml` の mypy・vulture・被覆率・pyright の対象に `src/jtc_gov/pipeline` が入る(設定を読んで確認) | F07 |
