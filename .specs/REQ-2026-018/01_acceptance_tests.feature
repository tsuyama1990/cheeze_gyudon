# REQ-2026-018 の受け入れテスト。各シナリオの前の行が、対応する機能タグ。
# 詳細な入力と期待値は 02_system_tests.md が正本。

Feature: 人の確認を減らす

  # [REQ-2026-018-F01]
  Scenario: merge の後も、次の枝の検査が通る
    Given 手元の main が origin/main より進んでいる
    When 新しい枝で変更を commit して gov check を実行する
    Then 比較先は手元の main で、origin/main が古いことを理由に止まらない

  # [REQ-2026-018-F01]
  Scenario: 比較先は指定で変えられる
    Given GATE_BASE を origin/main にした
    When gov check を実行する
    Then 比較は origin/main に対して行われる

  # [REQ-2026-018-F02]
  Scenario: 条件を満たす要件は、gov close で閉じる
    Given 承認が open で、完了の決定があり、gate が通る要件
    When 利用者が gov close を実行する
    Then 承認が closed になる

  # [REQ-2026-018-F02]
  Scenario: 条件を満たさない要件は閉じず、理由を挙げる
    Given 完了の決定が無い要件
    When 利用者が gov close を実行する
    Then 承認は変わらず、決定が無いことが示される

  # [REQ-2026-018-F03]
  Scenario: 査読は判定と観点ごとの根拠を出す
    Given 要件の設計 8 文書
    When 工程 review を実行する
    Then review.md に判定と観点 C01 から C08 の状態と根拠が出る

  # [REQ-2026-018-F03]
  Scenario: 形式が不正な査読は FAIL として扱う
    Given 判定の無い review.md
    When 判定を読む
    Then FAIL として扱い、承認は書かれない

  # [REQ-2026-018-F04]
  Scenario: 査読者の評価が表になる
    Given 種入れ 8 件と欠陥なし 5 件
    When 評価を実行する
    Then 見逃し率・誤指摘率・安定性・費用・時間が、置き換えの条件と並んで出る
