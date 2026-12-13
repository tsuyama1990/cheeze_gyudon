# L2 アーキテクチャ(契約とアルゴリズム): 手順を検査するフック

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)(L2 ↔ 結合)。入力: [01_req_spec.md](01_req_spec.md)(F01〜F05)、[02_system_design.md](02_system_design.md)。
根拠の種類: **[原典]** / **[推論]** / **[決定]**(DEC-ID)

## 1. 配置
```
src/jtc_gov/
  steps.toml                  (新規: ステップ・納品書・開始の定義。調整値はここだけ)
  domain/    steps.py         (新規: 定義の型と読み込み)
  derive/    steps.py         (新規: 納品書の検査、未合格のステップの判定、引用つき決定の判定。純粋)
  checks/    d.py             (変更: D.e、D.f を足す)
  adapters/  claude_hook.py   (変更: 設計文書・後ろのステップへの書き込みで順序を検査して拒否する)
             global_hook.py   (変更: 承認の書き込みと gov approve の確認を消す。旧い定数・関数・分岐も消す)
```
依存の向き(`adapters → checks → derive → domain`)は変えない。

## 2. 契約
| モジュール | 関数・型 | 契約 |
|---|---|---|
| `domain/steps.py` | `Step(name, file, min_items, min_chars)` | `file` は `.specs/<REQ>/work/<名前>.md` の `<REQ>` を要件 ID に置き換える雛形 |
| | `StepsConfig(since, section, steps, review_file)` | `since` は要件 ID(これ以上の番号に効く)。`section` は納品書の節の見出し。`steps` は順序つき。`review_file` は査読の出力の雛形 |
| | `load() -> StepsConfig` | パッケージ内の `steps.toml` を読む。型が違うときは `ValueError` |
| `derive/steps.py` | `applies(req, cfg) -> bool` | 要件 ID の末尾の番号が `since` の番号以上 |
| | `note_problems(text, step, cfg) -> list[str]` | 納品書の節が無い→「納品書の節が無い」。`- [ok] ` と `- [ng] ` で始まる行を項目とし、項目数が `min_items` 未満→「項目が足りない(n/min)」。`[ng]` の項目→「項目 i が ng」。本文が `min_chars` 未満→「項目 i が短い(m 文字)」。空なら合格 |
| | `first_unmet(repo, ref, req, cfg, before) -> tuple[Step, list[str]] \| None` | `steps[:before]` を順に見て、成果物が無い(理由「成果物が無い: パス」)か `note_problems` が空でない最初のステップとその理由。全部合格なら `None` |
| | `step_index(path, req, cfg) -> int \| None` | `path` が、ステップの成果物ならその番号、設計文書(`DELIVERABLES`)なら `len(steps)`(全ステップの後)、他は `None` |
| | `review_passes(repo, ref, req, cfg) -> bool` | `review_file` の `## Verdict` の次の最初の語が `PASS` |
| | `quoted(text) -> bool` | `利用者「…」` を含む行が 1 つ以上ある |
| `checks/d.py` | D.e | `since` 以降でなくても、承認ファイルが base から変わった(新規・状態・ハッシュ)全ての要件に、head の `decisions.md` に `quoted` が成り立たなければ指摘する |
| | D.f | `applies` かつ head の状態が `open`(base と違うとき)または `closed`(同上): `first_unmet(…, len(steps))` が `None` でない、または(`open` のとき)`review_passes` が偽なら指摘する |
| `adapters/claude_hook.py` | 書き込みの検査 | 書き込み先の要件 ID と `step_index` が決まり、`applies` が真なら、`first_unmet(…, index)` がある限り、終了コード 2 と理由(ステップ名・理由・作るべきパス)を返す |
| `adapters/global_hook.py` | `decide_command_text`、`decide_write_path` | 承認に関する確認を出さない。`git push` は今までどおり `ask` |

## 3. 振る舞い
- **F01**: 事後の検知(D.e)は、承認ファイルの変更が `main` に入る前(`gov check`、CI)に効く。引用の中身が本当に利用者の発言かは、機械では見ない(N2)。
- **F04**: 書き込み先が `since` より前の要件、`work/` と設計文書以外は、検査しない(許可)。フックが失敗したときは、今までどおり許可して警告する(権威は `gov check`)。
- **F05**: `first_unmet` は `ref`(head)の内容を読む。ワークツリーのときは、書き込み途中のファイルも見える。
- 既存の要件(`since` より前)は D.f の対象外。D.e は全要件に効く(新しい変更だけが対象なので、過去の承認は指摘されない)。
