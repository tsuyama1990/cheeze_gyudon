# L2 アーキテクチャ(契約とアルゴリズム): 承認の手間を減らす

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01・F02)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[推論]** / **[決定]**(DEC-ID)

## 1. 配置(変更分。新規モジュールは無い)
```
src/jtc_gov/
  derive/    approvals.py   (変更: superseded を足す。F01)
  checks/    k.py           (変更: K.c が宣言された要件を除く。F01)
             global_hook.py (変更: 低リスクの取り込みは確認なし。F02)
```
依存の向き(`adapters → checks → derive → domain`)は変えない。

## 2. 契約
| モジュール | 関数 | 契約 |
|---|---|---|
| `derive/approvals.py` | `superseded(repo, req) -> set[str]` | `base` の `.specs/<req>/01_req_spec.md` から、`置き換える要件:` で始まる行の要件 ID(`REQ-NNNN-NNN`)を集める。ファイルや行が無ければ空 |
| `checks/k.py` | `check_k` | K.c の対象を `related_requirements - {req} - superseded(repo, req)` にする |
| `adapters/global_hook.py` | `merge_is_low_risk(command, cwd) -> bool` | コマンドから枝を取り、`main` と枝の変更パスを取る。`src/` で始まるパス、または名前が `approval.json` のパスがあれば `False`。取れない(枝が無い・git の失敗・枝が取れない)ときも `False` |

## 3. 振る舞い
- **F01**: 宣言は `base` から読む。実装の PR が `head` にだけ宣言を足しても、K.b が `01_req_spec.md` の変更を拒むので、すり抜けない [原典: `checks/k.py` の `_guarded`]。宣言された要件が存在するかは調べない(存在しない ID は、効果が無いだけ)。
- **F02**: `_guard_bash` は、`MERGE_SCRIPT_ASK` を `merge_ask` に差し替える前に `merge_is_low_risk` を見て、`True` なら確認の判定(`ask`)を `allow` に落とす。他のコマンドの判定(`git merge` の拒否など)は変えない。比べる単位は、`main` と枝の変更パス([原典: `merge-to-main.sh` が取り込む差])。
