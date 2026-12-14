# L2 アーキテクチャ: push の検査を merge 1 件ずつにする

対になるテスト仕様: [03_integration_tests.md](03_integration_tests.md)。要件: [01_req_spec.md](01_req_spec.md)。

## 1. 配置
```
src/jtc_gov/adapters/
  repo_git.py      (変更: push の単位を列挙する関数を足す)
  claude_hook.py   (変更: push の検査を単位ごとに回し、結果をまとめる)
```
`checks`・`derive`・`domain` は変えない。

## 2. 契約
| モジュール | 関数 | 契約 |
|---|---|---|
| `repo_git.py` | `push_units(root) -> list[tuple[str, Repo]]` | 今の枝が `DEFAULT_BASE` のとき、`PUSH_BASE..HEAD` の first-parent のコミットを古い順に返す。各要素は、短いコミット ID と、第 1 親を比較先・そのコミットを対象にする `GitRepo`。それ以外と git の失敗は空 |
| `claude_hook.py` | push の検査 | 先に今までの全体の `Repo` を作る(`origin/main` が無ければ取得する)。単位が空でなければ単位を、空なら全体を検査する |

## 3. 振る舞い
git の失敗で単位が取れないときは、全体の検査に戻る(厳しい側)。検査そのものが例外になるときは、今までどおり許可して警告する。
