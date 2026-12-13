# L2 アーキテクチャ(契約とアルゴリズム): 人の確認を減らす

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01〜F04)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[推論]** / **[決定]**(DEC-ID)

## 1. 配置
```
src/jtc_gov/
  derive/     closing.py          (新規: 閉じる条件と再開の条件の判定。純粋。F02・F05)
  adapters/   repo_git.py         (変更: 既定の比較先を手元の main にする。F01)
              cli.py              (変更: `gov close`、`gov reopen` を足す。F02・F05)
              global_hook.py      (変更: `gov approve` の確認を `--state open` だけにする。F05)
  pipeline/   review.py           (新規: review.md の判定の読み取り。F03)
              evaluate.py         (新規: 種入れ集の評価と表。F04)
              pipeline.toml       (変更: 工程 review と形式 rv。モデルの割り当ては変えない)
              skills/review.md    (新規: 査読者の指示文。観点 C01〜C09)
              cli.py              (変更: `review-eval` を足す。F04)
scripts/gate.sh                   (変更: 既定の比較先を main にする。F01)
tests/reviews/                    (新規: 種入れ集とその説明。F04)
```
依存の向き(`adapters → checks → derive → domain`)は変えない。`pipeline/` は他の `jtc_gov` を import しない。

## 2. 契約
| モジュール | 関数・型 | 契約 |
|---|---|---|
| `derive/closing.py` | `blockers(approval_state, decisions_text, req, gate_code) -> list[str]` | 閉じられない理由の一覧。承認が `open` でない / `decisions.md` に、その要件を `closed` にする決定の行(`closed にする`を含む行)が無い / `gate_code != 0`。空なら閉じられる |
| `adapters/repo_git.py` | `DEFAULT_BASE` | `"main"`(手元)。`origin/main` を使うのは、明示された `--base` と `GATE_BASE` |
| `adapters/cli.py` | `close` | 承認の状態・`decisions.md` を読み、`scripts/gate.sh` を実行して `blockers` を求める。空なら `approve(... closed)` と同じ書き込み。空でなければ、理由を 1 行ずつ出して終了コード 1、何も書かない |
| `derive/closing.py` | `reopen_blockers(state, recorded, current) -> list[str]` | 再開できない理由の一覧。`state != "withdrawn"` なら「withdrawn でない」。`recorded`(承認ファイルのファイル名→ハッシュ)と `current`(現在の文書の同じ対応)で、値が違う・片方にだけある名前を、変わった文書として挙げる。空なら再開できる |
| `adapters/cli.py` | `reopen` | 承認ファイルと現在の文書から `reopen_blockers` を求め、空なら `open` を書く(`approve` の書き込みと同じ関数)。空でなければ理由を 1 行ずつ出して終了コード 1、何も書かない |
| `adapters/global_hook.py` | `_approve_ask` | `gov approve` の `--state` が `open` のときだけ確認の文を返す。`closed`・`withdrawn` は `None`。値なしは今の固定の確認 |/
| `pipeline/review.py` | `Verdict`(`PASS`/`FAIL`)、`verdict(path, fmt) -> Verdict` | `review.md` の `## Verdict` 節の最初の語が `PASS`、形式の検査(形式 `rv`)を通り、かつどの観点の `Status` も `ng` でないときだけ `PASS`。ファイルが無い・形式不正・他の語は `FAIL` |
| `pipeline/evaluate.py` | `Case(name, expected, defect)`、`Run(case, verdict, cost, seconds)`、`Report` | `Case.expected` は `FAIL`(欠陥あり)か `PASS`(欠陥なし) |
| | `report(runs) -> Report` | 見逃し率 = 欠陥ありの run のうち `PASS` と判定された割合。誤指摘率 = 欠陥なしの run のうち `FAIL` の割合。安定性 = 各 case の判定が同じだった割合の平均。費用 = 平均、時間 = 平均 |
| | `render(report, limits) -> str` | 値と、置き換えの条件(`limits`)を並べ、満たすかを `OK`/`NG` で出す |

## 3. 振る舞い
- **F01**: `scripts/gate.sh` の `BASE` の既定を `main` にする(`GATE_BASE` は残す)。CI は `GATE_BASE` を明示するので変わらない [原典: gate_pipeline.yml]。フック・CLI は `DEFAULT_BASE` を使う。`main` が無い(新規リポジトリなど)ときは、今の `RepoError` の流れに入る。
- **F02**: 書き込みは `approve` の書き込みと同じ関数を使う(新しい書き方を作らない)。gate の実行は、`GATE_BASE` を変えずに今のとおり。
- **F03**: `review` は `approval = "any"` の工程(承認の有無を問わない。設計を直した後の再承認の前にも査読するため)。出力は `.specs/<REQ>/review.md`。形式の検査(`rv`): 節 `Verdict`、観点の見出し `## C01 ...`、各観点に `Status`(`ok`/`ng`)と `Evidence`。承認ファイルは、runner の改変検査が守る(REQ-2026-014)。
- **F04**: 種入れ集 `tests/reviews/` は、`<case>/` の下に、設計 8 文書と `case.toml`(`expected`、`defect` の種類)。評価は、各 case を一時ディレクトリに写して `review` の起動(`launcher`)を `runs` 回行い、`review.md` を `verdict` で読む。本物のモデルを呼ぶのは、手動の行(L1-M01)だけ。テストは偽の `claude`。
- 観点(`skills/review.md` に書く): C01 追跡の抜け、C02 文書間の数字の不整合、C03 根拠の種類の欠落、C04 過去の決定を変えるのに「見直し」と書かない、C05 範囲外の機能の混入、C06 設計と配置の不一致、C07 異常系・境界のテストの欠落、C08 要件に紐づかない抽象化(YAGNI)、C09 完了した要件のテストとの衝突(その要件のテストの期待値を変えるのに、置き換えの宣言が無い)。
