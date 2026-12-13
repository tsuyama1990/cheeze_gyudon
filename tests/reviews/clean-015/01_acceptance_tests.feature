# REQ-2026-015 の受け入れテスト。各シナリオの前の行が、対応する機能タグ。
# 詳細な入力と期待値は 02_system_tests.md が正本。

Feature: 人が判断できる表示

  # [REQ-2026-015-F01]
  Scenario: base と head の承認が違うとき、両方が表示される
    Given base では要件 A が open、head では要件 A が取り下げられ要件 B が open のリポジトリ
    When 利用者が gov status を実行する
    Then src/ の変更の行に base の判定と head の判定が出て、違うことが言われる

  # [REQ-2026-015-F02]
  Scenario: 進み具合が段階の名前で出る
    Given 設計の文書がそろい、承認が有効で、仕様の機能タグ 4 つのうち 3 つにテストがある要件
    When 利用者が gov status を実行する
    Then 従来の要件の行の下に、設計 ✔、承認 ✔、テスト 3/4、完了 ▢ の順で 1 行が加わる

  # [REQ-2026-015-F02]
  Scenario: 承認が無いとき、人を待つ旨が出る
    Given 設計の文書 8 つがそろい、承認ファイルが無い要件
    When 利用者が gov status を実行する
    Then 「待ち: あなたの承認」の行が出る

  # [REQ-2026-015-F03]
  Scenario: 変更の中身が 20 行以内で出る
    Given base から head で、設計の文書 2 つが変わり、決定の行が 1 つ増えたブランチ
    When 利用者が gov changes を要件 ID で実行する
    Then 承認の状態の変化、文書ごとの状態と増減の行数、追加された決定の行が出て、20 行を超えない

  # [REQ-2026-015-F04]
  Scenario: 文書がそろっていれば承認ファイルが作られる
    Given 設計の文書 8 つがそろった要件
    When 利用者が gov approve を要件 ID と状態 open で実行する
    Then approval.json が作られ、gov check の D が通り、変更の要約が出る

  # [REQ-2026-015-F04]
  Scenario: 文書が欠けていれば承認は作られない
    Given 設計の文書が 7 つしかない要件
    When 利用者が gov approve を要件 ID と状態 open で実行する
    Then approval.json は作られず、欠けた文書の名前が出て、終了コードは 2

  # [REQ-2026-015-F05]
  Scenario: マージの確認文に事実が入る
    Given 作業ブランチの変更が 13 行増・12 行減で、承認が open のまま更新されるリポジトリ
    When エージェントが merge-to-main.sh をそのブランチで実行しようとする
    Then 確認の文に、要件 ID・ブランチ・増減の行数・承認の状態の変化・戻せることが 1 行で入る

  # [REQ-2026-015-F05]
  Scenario: 事実が取れないときは固定文に戻る
    Given gov の要件が無いリポジトリ
    When エージェントが merge-to-main.sh を実行しようとする
    Then 今までの固定の確認文が出る
