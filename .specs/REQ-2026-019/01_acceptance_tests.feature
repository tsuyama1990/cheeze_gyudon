# REQ-2026-019 の受け入れテスト。各シナリオの前の行が、対応する機能タグ。
# 詳細な入力と期待値は 02_system_tests.md が正本。

Feature: 手順を検査するフック

  # [REQ-2026-019-F01]
  Scenario: 承認ファイルの書き込みと gov approve に確認は出ない
    Given グローバルフックが approval.json の書き込みまたは gov approve を見る
    When 判定が出る
    Then 確認は出ない

  # [REQ-2026-019-F01]
  Scenario: 引用つきの決定が無い承認の変更は gov check が指摘する
    Given 承認ファイルが変わったのに、decisions.md に利用者の引用を含む行が無い要件
    When 利用者が gov check を実行する
    Then D.e がその要件を指摘する

  # [REQ-2026-019-F01]
  Scenario: 引用つきの決定があれば指摘しない
    Given 承認ファイルが変わり、decisions.md に利用者の引用を含む行がある要件
    When 利用者が gov check を実行する
    Then D.e は指摘しない

  # [REQ-2026-019-F03]
  Scenario: 合格した納品書
    Given 定義の項目がすべてあり、ng が無く、根拠の指し先が実在する納品書
    When 納品書を検査する
    Then 合格する

  # [REQ-2026-019-F03]
  Scenario: 不合格の納品書は、項目の ID つきで理由が返る
    Given 定義の項目が欠ける、または ng を含む、または根拠の指し先が実在しない納品書
    When 納品書を検査する
    Then 不合格で、満たさない項目の ID が示される

  # [REQ-2026-019-F04]
  Scenario: 前のステップが未納品のとき、設計文書は書けない
    Given ステップ 1 から 3 の納品書が合格し、ステップ 4 が無い要件
    When エージェントが設計文書に書き込む
    Then 拒否され、ステップ 4 が未完了と返る

  # [REQ-2026-019-F04]
  Scenario: 前のステップが合格なら、書ける
    Given ステップ 1 から 4 の納品書が合格した要件
    When エージェントが設計文書に書き込む
    Then 拒否されない

  # [REQ-2026-019-F05]
  Scenario: 納品書が揃わない要件の承認は、gov check が指摘する
    Given ステップ 3 の納品書が無いまま承認が open になった要件
    When 利用者が gov check を実行する
    Then D.f がステップ 3 を指摘する
