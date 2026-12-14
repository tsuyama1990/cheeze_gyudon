# REQ-2026-020 の受け入れテスト。各シナリオの前の行が、対応する機能タグ。
# 詳細な入力と期待値は 02_system_tests.md が正本。

Feature: push の検査を merge 1 件ずつにする

  # [REQ-2026-020-F01]
  Scenario: 1 件ずつなら通る merge の列は、まとめた push も通る
    Given main に、要件の異なる merge が 2 件あり、どちらも単独なら指摘がない
    When git push のフックが検査する
    Then 拒否しない

  # [REQ-2026-020-F01]
  Scenario: 違反のある merge は示して止める
    Given main に、承認のない振る舞いの変更を含む merge が混じる
    When git push のフックが検査する
    Then そのコミットを示して拒否する

  # [REQ-2026-020-F01]
  Scenario: main 以外の枝は全体を 1 つとして検査する
    Given main でない枝に、2 つのコミットがある
    When git push のフックが検査する
    Then 枝の全体を 1 つの変更として判定する
