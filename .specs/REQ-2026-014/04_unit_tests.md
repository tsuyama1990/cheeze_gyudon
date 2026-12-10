# L3 テスト計画(単体): 開発パイプラインの取り込み

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `config.load` | 正常な `pipeline.toml` / キー欠け / 型違い | 正常は `Config`。欠けと型違いは `ConfigError` にキー名が入る | F01 |
| L3-U02 | `config.load` の既定値 | 工程の表が `model` を持たない / 持つ | 持たなければ `[defaults]` の値。持てば上書き | F01 |
| L3-U03 | `<REQ>` の置換 | `.specs/<REQ>/03_architecture.md` | 要件 ID に置き換わる。`<REQ>` が無いパスは変わらない | F04 |
| L3-U04 | `freeze.uncommitted` | 変更なし / 変更あり / 未追跡 / パスが空 | 空 / そのパス / そのパス / 空 | F01 |
| L3-U05 | `freeze.digest` | 同じ内容 / 1 バイト違い / `__pycache__` の追加 / 存在しないパス | 同じ / 違う / 同じ / 飛ばす(例外なし) | F01 |
| L3-U06 | `prompt.system_text` | スキルの本文 | ハッシュの印の行が先頭にあり、本文を含み、末尾は `\n` 1 つ | F02 |
| L3-U07 | `prompt.user_text` | `gate_runs` が 0 / 3 | 0 は回数の行なし、3 は「at most 3 times」 | F02 |
| L3-U08 | `launcher.command` | 工程のツールが空 / 空でない | 空は `--allowedTools` なし。空でなければ付く。`--setting-sources` に `user` が入らない | F01 |
| L3-U09 | `launcher.run` の環境 | 親に `CLAUDECODE` などがある | `env_remove` の変数が子にない。`cfg.env` の値は入る | F01 |
| L3-U10 | `launcher.parse` | 正常なストリーム / JSON でない行が混じる / `result` なし / `is_error` | 費用が入る / 飛ばす / `ok=False`、`error="no result event"` / `ok=False` | F01 |
| L3-U11 | `approval.state` | 無い / `open` / 壊れた JSON | `None` / `"open"` / `ValueError` | F05 |
| L3-U12 | `approval` の公開名 | モジュールの中身 | 書き込み・削除の呼び出し(`write_text`、`open` の書き込みモード、`unlink`)が無い | F05 |
| L3-U13 | `approval.snapshot` | 無い / 内容が変わる | `None` / ハッシュが変わる | F05 |
| L3-U14 | 実行器が `git add` を呼ばない | `subprocess` を差し替えて 1 工程を流す | 呼ばれた引数に `add` が無い | F05 |
| L3-U15 | `formats.check`(各種) | 見出し欠け / ID 重複 / 必須欄なし / 件数が上限超え / 重複する Action・Expected | 1 件 1 文字列。正常は空 | F03 |
| L3-U16 | `formats.check`(`at`、`.feature`) | `Feature:` なし / `Given` なし / タグなし / 正常 | 欠けごとに 1 件 / 正常は空 | F03 |
| L3-U17 | `runlog.append` | ファイルなし / 追記 / 親ディレクトリなし | 見出し 1 回、行が増える、親を作る | F06 |
| L3-U18 | `runner` の終了コード | 関門 0・無傷 / 関門 1 / 仕様が変わった(関門 0) / 断り | 0 / 1 / 3 / 2 | F01 |
| L3-U19 | `runner` の承認の検査 | s4 で `None` / s4 で `open` / s2 で `open` | 断り / 進む / 断り | F05 |
| L3-U20 | `cli.main` | 正常 / 未知の工程 / `--root` が git でない / `ConfigError` | 終了コード 0 / 2 / 2 / 2。標準エラーは 1 行、トレースバックなし | F08 |
