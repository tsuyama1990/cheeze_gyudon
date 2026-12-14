# REQ-2026-021 の受け入れテスト。各シナリオの前の行が、対応する機能タグ。
# 詳細な入力と期待値は 02_system_tests.md が正本。

Feature: 小さな要件の軽い手順

  # [REQ-2026-021-F01]
  Scenario: 小さい要件は文書 2 件で承認できる
    Given 規模: 小 を宣言し、設計文書が 2 件だけの要件
    When gov approve --state open と gov check を実行する
    Then 指摘がない

  # [REQ-2026-021-F02]
  Scenario: 小さい要件の納品書は 2 件でよい
    Given 問題の定義と影響の調査だけがある小さい要件
    When 要件書への書き込みをフックが見る
    Then 拒否しない

  # [REQ-2026-021-F03]
  Scenario: 上限を超える実装は拒否する
    Given 小さい要件が open
    When 承認の後、2 回の取り込みで src/ に合計 51 行を足す
    Then K.d で拒否する
