# L2 アーキテクチャ(契約とアルゴリズム): 承認の手間を減らす

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01・F02)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[推論]** / **[決定]**(DEC-ID)

## 1. 配置(変更分。新規モジュールは無い)
```
src/jtc_gov/
  derive/    approvals.py   (変更: superseded を足す。F01)
  checks/    k.py           (変更: K.c が宣言された要件を除く。F01)
             global_hook.py (変更: merge の確認を消し、push の確認に事実を入れる。F02。旧い merge_ask・MERGE_ASK・MERGE_SCRIPT_ASK は消す)
```
依存の向き(`adapters → checks → derive → domain`)は変えない。

## 2. 契約
| モジュール | 関数 | 契約 |
|---|---|---|
| `derive/approvals.py` | `superseded(repo, req) -> set[str]` | `base` の `.specs/<req>/01_req_spec.md` から、`置き換える要件:` で始まる行の要件 ID(`REQ-NNNN-NNN`)を集める。ファイルや行が無ければ空 |
| `checks/k.py` | `check_k` | K.c の対象を `related_requirements - {req} - superseded(repo, req)` にする |
| `adapters/global_hook.py` | `push_ask(cwd) -> str` | `origin/main` と `HEAD` の間の、未 push のコミット数、触れた要件(`_changed_requirements`)、`src/` 以下または `approval.json` の変更の有無、承認の変化を 1 行にする。取れなければ `PUSH_ASK`(今の固定文) |

## 3. 振る舞い
- **F01**: 宣言は `base` から読む。実装の PR が `head` にだけ宣言を足しても、K.b が `01_req_spec.md` の変更を拒むので、すり抜けない [原典: `checks/k.py` の `_guarded`]。宣言された要件が存在するかは調べない(存在しない ID は、効果が無いだけ)。
- **F02**: `merge-to-main.sh` を含むコマンドは `allow`(`MERGE_SCRIPT_ASK` の経路を消す)。`git push` の判定は、`push_ask` の文での `ask`。他のコマンドの判定は変えない。比べる単位は、`origin/main` と `HEAD`。
