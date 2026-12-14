# ステップ 1: 問題の定義

## 困りごと
1. **まとめて push すると、フックが止める** [データ 2026-12-14: 承認を得た 25 コミット(merge 12 件)の push が、K.b・K.c・D.c で拒否された]。利用者は自分のターミナルで push し直した。
2. **原因は、検査の単位の違い** [原典: `claude_hook.py` の `_gate`、`repo_git.py` の `PUSH_BASE`]。`origin/main..HEAD` の全体を、1 つの変更として検査している。K と D の規則は、PR 1 件を単位に作られている。
3. **利用者の「push は最後にまとめて」という進め方と合わない** [データ 2026-12-13、利用者の発言]。

## 解けたと言える条件
merge 1 件ずつなら通るコミットの列は、まとめた push も通る。違反のある merge が混じる push は、その merge を示して止まる(L1-E01、L1-E02)。

## 対象外
`git push` の利用者への確認。CI の設定。コマンドの文字列に「git push」が含まれるだけで push と判定する挙動。

## 根拠の種類
今回の拒否の出力と、同じ範囲を分けて検査した実測([03_impact.md](03_impact.md))。

## 納品書
- [ok] P1 困りごとの各項に根拠の種類と指し先がある | 根拠: file:src/jtc_gov/adapters/claude_hook.py
- [ok] P2 解決策を書いていない | 根拠: file:.specs/REQ-2026-020/work/00_problem.md
- [ok] P3 解けたと言える条件を確かめられる形で書いた | 根拠: file:.specs/REQ-2026-020/work/00_problem.md
- [ok] P4 対象外を書いた | 根拠: file:.specs/REQ-2026-020/work/00_problem.md
確認していないこと: 他のリポジトリで同じ拒否が起きたか
