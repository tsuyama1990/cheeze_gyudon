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

## 宣言が必要な要件
`置き換える要件: REQ-2026-011, REQ-2026-012, REQ-2026-015, REQ-2026-018`。

## 納品書
- [ok] 全テストを実行した結果(件数)がある: 33 失敗・816 成功
- [ok] 影響を受ける要件と、置き換えの宣言の案がある
