# L2 アーキテクチャ: 小さな要件の軽い手順

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)。要件: [01_req_spec.md](01_req_spec.md)。

## 1. 配置
```
src/jtc_gov/
  steps.toml              (変更: [small] 表を足す)
  domain/steps.py         (変更: [small] 表を読む)
  domain/repo.py          (変更: ある時点からの比較 since を足す)
  adapters/repo_git.py    (変更: since を git の履歴で実装する)
  derive/small.py         (新規: 宣言、必要な文書、納品書の絞り込み、足した行の数。純粋)
  derive/gates.py         (変更: 表示の工程が、必要な文書を使う)
  derive/progress.py      (変更: 進み具合が、必要な文書を使う)
  checks/d.py             (変更: D.a と D.f が小さい要件を扱う)
  checks/k.py             (変更: K.d を足す)
  adapters/cli.py         (変更: gov approve の不足の確認が、必要な文書を使う)
  adapters/claude_hook.py (変更: 順序の検査が、問題の定義の宣言を見る)
```

## 2. 契約
宣言は、前後の空白を除いた行が `規模: 小` と一致すること。D.a と D.f は対象の版の要件書を、K.d は比較先の版の要件書を読む。順序のフックは作業中の問題の定義を読む。

K.d は、承認を調べる変更のときだけ動く。`Repo.since(承認ファイル)` は、対象はそのままで、比較先を「比較先の履歴(first-parent)で承認ファイルを最後に変えたコミット」にした `Repo` を返す。見つからなければ自分を返す。K.d は、その差分の `src/` のファイルごとに足した行を数えて合計する。名前を変えたファイルは元の内容と比べ、追加の `.py` は新しいモジュールとして指摘する。

## 3. 振る舞い
宣言のない要件の判定は、今までと同じ。
