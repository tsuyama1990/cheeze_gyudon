# ステップ 4: 影響の調査

## 実施した試し
確認のフックを外した試しの変更(`global_hook.py` の `decide_command_text` と `decide_write_path` の承認の確認を無効化)で、全テストを実行した [データ 2026-12-13、`pytest`]。結果は、**33 件が落ち、816 件が通った**。試しの変更は戻した。

## 影響を受ける既存の要件のテスト(落ちた件数、要件の数は所属ファイルのタグ)
| 要件 | テストファイル | 落ちた件数 |
|---|---|---|
| REQ-2026-011 | `tests/e2e/test_global_guard_scenarios.py`、`tests/integration/test_global_guard.py`、`tests/unit/test_global_hook.py` | 1 + 11 + 8 = 20 |
| REQ-2026-012 | `tests/e2e/test_agy_guard_scenarios.py`、`tests/integration/test_agy_guard.py` | 1 + 2 = 3 |
| REQ-2026-015 | `tests/integration/test_approve_ask.py`、`tests/unit/test_confirmation_text.py` | 1 + 6 = 7 |
| REQ-2026-018 | `tests/e2e/test_review_scenarios.py`、`tests/integration/test_review_flow.py`、`tests/unit/test_review_close.py` | 1 + 1 + 1 = 3(018 の F05 のテスト。確認が `open` で出ることを確かめている) |

## テストに現れない影響
`AGENT.md` の R02・R19 の文言。利用者の全体フックの設定は、同じ `gov` を呼ぶので、入れ直しは要らない [推論]。

## 宣言が必要な要件
`置き換える要件: REQ-2026-010, REQ-2026-011, REQ-2026-012, REQ-2026-015, REQ-2026-018`。

**追記(2026-12-14)**: 最初の試しは確認フックだけを外し、D.e と D.f を足していなかった。実装して全テストを流すと、35 件が落ち、3 ファイルが読み込めなかった。`tests/unit/test_checks.py` と `tests/e2e/test_scenarios.py`(REQ-2026-010)は、宣言の外だった。

## 納品書
- [ok] I1 実行したコマンドと日付と件数がある | 根拠: cmd:pytest(2026-12-13、33 失敗・816 成功)
- [ok] I2 落ちたテストと要件の対応がある | 根拠: file:.specs/REQ-2026-019/work/03_impact.md
- [ok] I3 置き換える要件の宣言が、落ちたテストの要件と一致する | 根拠: file:.specs/REQ-2026-019/01_req_spec.md
- [ok] I4 テストに現れない影響(文書・設定・フック)を書いた | 根拠: file:AGENT.md
- [ok] I5 試しの変更を戻した | 根拠: cmd:git status(差分なし)
確認していないこと: 試しの実行のログは保存していない。件数は記録した値の写し
