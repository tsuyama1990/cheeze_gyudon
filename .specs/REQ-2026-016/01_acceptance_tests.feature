# REQ-2026-016 の受け入れテスト。各シナリオの前の行が、対応する機能タグ。
# 詳細な入力と期待値は 02_system_tests.md が正本。

Feature: 承認の手間を減らす

  # [REQ-2026-016-F01]
  Scenario: 置き換えを宣言した要件は、完了した要件のテストを変えられる
    Given 要件 B が open で、その 01_req_spec.md に「置き換える要件: REQ-A」があり、要件 A のタグを持つテストを変える枝
    When 利用者が gov check を実行する
    Then K.c は指摘を出さない

  # [REQ-2026-016-F01]
  Scenario: 宣言が無ければ、今までどおり拒まれる
    Given 要件 B が open で宣言が無く、要件 A のタグを持つテストを変える枝
    When 利用者が gov check を実行する
    Then K.c が要件 A を指摘する

  # [REQ-2026-016-F03]
  Scenario: 文書だけの取り込みは確認なしで通る
    Given main に対して .specs/ 以下の文書だけを変える枝
    When エージェントが merge-to-main.sh をその枝で実行する
    Then 確認の画面は出ない

  # [REQ-2026-016-F03]
  Scenario: src を変える取り込みは確認が出る
    Given main に対して src/ 以下を変える枝
    When エージェントが merge-to-main.sh をその枝で実行する
    Then 事実を述べた確認の画面が出る

  # [REQ-2026-016-F02]
  Scenario: 承認を作ると、決定の記録が 1 行増える
    Given 8 文書がそろい、他の要件の decisions.md に DEC-085 まである要件
    When 利用者が gov approve REQ --state open を実行する
    Then その要件の decisions.md に DEC-086 の行が足され、日付と「承認 open」と「無→open」を持つ
