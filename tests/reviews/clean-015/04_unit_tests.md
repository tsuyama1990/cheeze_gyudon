# L3 テスト計画(単体): 人が判断できる表示

対になる設計書: [04_detail_design.md](04_detail_design.md)(L3 ↔ 単体)。要件: [01_req_spec.md](01_req_spec.md)。テストは `tests/unit/` に置く。

| ID | 対象 | 入力 | 期待 | 要件 |
|---|---|---|---|---|
| L3-U01 | `steps`(設計) | 8 文書 / 7 文書 / 空の文書あり | `✔` / `▢` と「7/8」 / `▢` | F02 |
| L3-U02 | `steps`(承認) | 無し / open・有効 / open・失効 / closed / withdrawn | `▢` / `✔` / `!` / `✔` / `▢`(取り下げ) | F02 |
| L3-U03 | `steps`(テスト) | タグ 0 個 / 4 つ中 3 / 4 つ中 4 | `▢`(タグなし) / `▢`(3/4) / `✔` | F02 |
| L3-U04 | `steps`(完了) | closed / open | `✔` / `▢` | F02 |
| L3-U05 | `waiting` | 設計✔+承認無し / 設計✔+失効 / 設計✔+有効 / 設計✔+取り下げ / 設計▢ | 「あなたの承認」 / 同 / `None` / `None` / `None` | F02 |
| L3-U06 | `design_changes`(種類) | 追加 / 変更 / 削除 / 同一 / 承認対象でない文書 | 追加・変更・削除だけ。同一と対象外は含まない | F03 |
| L3-U07 | `design_changes`(行数) | 3 行を足し 2 行を消した文書 | `added=3`、`removed=2` | F03 |
| L3-U08 | `added_decisions` | 行の追加 / 既存の行の書き換え / ファイル無し | 追加の ID と問い / 書き換えは新しい行として数える / 空 | F03 |
| L3-U09 | `approval_change` | 無→open / open→open(ハッシュ違い) / open→closed / 同じ | 「新規 open」/「open→open(ハッシュ更新)」/「open→closed」/「変更なし」 | F03 |
| L3-U10 | `_src_line` | base=A・head=A / base=A・head=B / base 0 個 / 2 個以上 | 1 つ / 両方 / 「不可」 / 「不可」 | F01 |
| L3-U11 | `format_status` | 4 段階の組み合わせ | 従来の行(「head: …」、「req: open / 有効 / ゲート N」)が残り、下に `設計 ✔ › 承認 ✔ › テスト 3/4 › 完了 ▢`。承認ファイルが無い要件は「承認なし」から始まる | F02 |
| L3-U12 | `short_status` | 開いた有効な要件 1 つ / 0 個 / 失効 | 第 1 行の末尾に進み具合が加わる。0 個と失効は今までの文 | F02 |
| L3-U13 | `format_changes` | 25 行ぶんの変更 | 20 行で、最終行が「ほか N 件」 | F03 |
| L3-U14 | `approve`(書式) | 8 文書 | キーの順・インデント 2・`ensure_ascii=False`・末尾の改行。ハッシュは `sha256_hex` と同じ | F04 |
| L3-U15 | `approve`(拒否) | open+7 文書 / 要件の文書が無い | 書かない。終了コード 2。欠けた名前(または要件 ID)が出る | F04 |
| L3-U16 | `merge_ask` | `merge-to-main.sh feat/x msg.md`(正常) / 引数なし / 枝が無い | 事実の 1 行 / 固定文 / 固定文 | F05 |
| L3-U17 | `merge_ask`(長さ) | 通常の入力 | 1 行(改行なし)で 150 字以内 | F05 |
| L3-U18 | `gov approve` の確認 | `gov approve REQ-x --state open` / 引数が不完全 | `APPROVE_ASK` / 固定文。どちらも `ask` | F04、F05 |
| L3-U19 | `tested_tags` | 移動の後 | `checks/d.py` に旧い定義が無い。D.c の結果が同じ | F02 |
