# L2 アーキテクチャ(契約とアルゴリズム): 開発パイプラインの取り込み

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01〜F08)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[データ]** / **[推論]** / **[決定]**(DEC-ID)

## 1. モジュール配置(PoC の関数を、責務ごとに分ける)
```
src/jtc_gov/pipeline/
  config.py    pipeline.toml を読み、型つきの設定にする(F01)
  freeze.py    仕様のハッシュ、未コミットの検出(F01)
  prompt.py    工程のスキルから指示を組み立てる(F02)
  launcher.py  `claude -p` の引数・環境・実行・結果の解析(F01)
  approval.py  approval.json の有無と状態の読み取り、書き込みの検出(F05)
  formats.py   成果物の形式の検査(F03)
  runlog.py    実行記録の CSV(F06)
  runner.py    1 工程の流れ(上のすべてを呼ぶ)
  cli.py       入口(F08)
  pipeline.toml、skills/s1〜s5.md   データ(F02)
```
`jtc_gov` の他の部分を import しない(依存の向き)。取り込みと同時に、PoC の `c1`〜`c5`(s1〜s5 の複製)、`[s2]` の節、`check_trace.py` の呼び出しは作らない。

## 2. 1 工程の流れ(`runner.run_stage`)
```
入力 → 断る(順に検査) → 出力を消す → ハッシュ → 起動 → ハッシュ → 承認の改ざん検査 → 関門 → 記録 → 結果
```
1. **断る**(終了コード 2、起動なし): ① 仕様のパスに未コミットの変更(F01) ② 工程 s4・s5 で承認が無い(F05)③ 工程 s1〜s3 で承認が既にある(承認済みの設計は変えない [推論: `gov` の D.c と同じ考え])。
2. 出力のパスだけを消す(PoC の `s2.py` と同じ。工程の `outputs` に限る)。
3. 仕様のハッシュ(前)→ `claude -p` を 1 回起動 → ハッシュ(後)。
4. 承認ファイルの内容が前後で変わっていたら、失敗(終了コード 2)にする(F05)。復元はしない。
5. 関門の命令を実行して終了コードを得る。
6. 実行記録に 1 行を追記する(F06)。
7. 終了コード: 関門の失敗は 1(関門の終了コードそのまま)、仕様が変わったら 3、断りと承認の改ざんは 2、成功は 0。仕様が変わった場合は、関門が通っても 3。

## 3. 契約
| モジュール | 関数 | 契約 |
|---|---|---|
| `config` | `load(root, path) -> Config` | `pipeline.toml` を読む。パス・モデル・ツール・関門・終了コードはここだけ。足りないキーは `ConfigError` |
| `freeze` | `uncommitted(root, paths) -> list[str]` | `git status --porcelain --untracked-files=all -- <paths>` の行 |
| `freeze` | `digest(root, paths) -> str` | ファイルとディレクトリ(`__pycache__` を除く)の内容から 1 つのハッシュ |
| `prompt` | `system_text(stage) -> str` | その工程のスキルだけ。ハッシュの印つき。他の工程のスキルは読まない |
| `prompt` | `user_text(spec, gate_runs) -> str` | 仕様のパスの一覧と、関門を自分で走らせてよい回数 |
| `launcher` | `command(cfg, stage) -> list[str]` | 引数は PoC と同じ。`--setting-sources` にユーザー設定を入れない。`--strict-mcp-config` を付ける [原典: PoC の `launch.py`] |
| `launcher` | `run(cfg, cmd, prompt, root) -> Result` | 親のセッションの環境変数を外す(`cfg.env_remove`)。結果の解析は PoC の `parse` と同じ |
| `approval` | `state(root, req) -> str \| None` | `.specs/<REQ>/approval.json` の `state`。無ければ `None`。**読むだけ**。書く関数は持たない |
| `approval` | `snapshot(root, req) -> str \| None` | 内容のハッシュ(無ければ `None`)。前後で比べる |
| `formats` | `check(kind, path, ...) -> list[str]` | 指摘 1 件につき 1 行。通れば空 |
| `runlog` | `append(path, row)` | 見出しは新規のときだけ。列の順は `HEADER` |
| `runner` | `run_stage(cfg, stage, req, root) -> Outcome` | §2 の流れ |
| `cli` | `main(argv) -> int` | `run` / `check` / `status` / `list` |

`approval.state` が `open` であることだけを確かめる。承認の有効性(ハッシュ一致)の判定は `gov check`(関門の側)に任せ、重複させない [決定: DEC-072 と同じ考え]。

## 4. 規則の守り方
- R02: `approval` モジュールに書き込みの関数を置かない(テストで、モジュールの公開名と、ファイルを開くモードを調べる)。子プロセスが書いたら §2.4 で検出する。
- R05: 実行器は `git add` を呼ばない(テストで、`subprocess` の引数に `add` が入らないことを調べる)。
- 子プロセスのフック: 対象リポジトリの `.claude/settings.json` のフックが、子の `claude -p` にも効く(`--setting-sources project,local`)。非対話では「確認」が拒否として働くかを、L2-I09 で確かめる [推論: 未確認]。
