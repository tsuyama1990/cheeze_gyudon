# L3 詳細設計: 開発パイプラインの取り込み

対になるテスト仕様: [04_unit_tests.md](04_unit_tests.md)(L3 ↔ 単体)。入力: [03_architecture.md](03_architecture.md)。
定数と調整値は `pipeline.toml` と、各モジュールの先頭の `Final`(既存の流儀)。ロジックの中に文字列・数を直接書かない。

### 1. `pipeline/config.py`
```python
@dataclass(frozen=True)
class Stage:
    name: str; spec: tuple[str, ...]; outputs: tuple[str, ...]
    gate: tuple[str, ...]; gate_runs: int; skill: str; tools: tuple[str, ...]; model: str

@dataclass(frozen=True)
class Config:
    stages: dict[str, Stage]; runs_csv: str; prompts_dir: str
    claude_bin: str; permission_mode: str; setting_sources: tuple[str, ...]
    launch_flags: tuple[str, ...]; env: dict[str, str]; env_remove: tuple[str, ...]
    exit_gate_failed: int; exit_refused: int; exit_spec_changed: int

def load(path: Path) -> Config
```
- パスの中の `<REQ>` は `run_stage` が要件 ID に置き換える(`str.replace`)。`stages` の既定値(モデル・ツール・関門の回数)は、`[defaults]` の表から引き、工程の表が上書きする。
- 足りないキー・型の違いは `ConfigError(キー名)`。

### 2. `pipeline/freeze.py`
- `uncommitted(root, paths)`: `git status --porcelain --untracked-files=all -- *paths` の各行の 4 文字目以降。`paths` が空なら空リスト。git の失敗は例外(呼び出し側が終了コード 2 にする)。
- `digest(root, paths)`: 各エントリについて、ディレクトリなら `rglob("*")` のファイル(`__pycache__` を含むものを除く、名前の昇順)、ファイルならそのもの、無ければ飛ばす。`"<相対パス>\t<sha256>"` を昇順に `\n` で連結して sha256。

### 3. `pipeline/prompt.py`
- `system_text(root, skill_path)`: スキル 1 つを読み、`<!-- doc: <path> sha256=<先頭12桁> -->` の行を前に付ける。末尾は `\n` 1 つ。
- `user_text(spec, gate_runs)`: 「Frozen specification (read only; do not change):」と `- <path>` の列。`gate_runs > 0` なら「at most N times」の行を足す。

### 4. `pipeline/launcher.py`
- `command(cfg, stage, system)`: `[bin, -p, --model, M, --output-format, stream-json, --verbose, --permission-mode, P, --append-system-prompt, system, --tools=T, --setting-sources=S, *launch_flags]`。`tools` が空でなければ `--allowedTools=T` を足す。
- `run(cfg, cmd, prompt, root)`: `env = {os.environ から cfg.env_remove を除いたもの} | cfg.env`。`subprocess.run(input=prompt, capture_output=True, text=True, cwd=root, check=False)`。標準出力を `parse` で解析。`result` イベントが無ければ失敗で、`error="no result event"`。
- `parse(stdout)`: PoC の `parse` と同じ(JSON でない行は飛ばす。アシスタントの用量はメッセージ ID ごと。`result` の `total_cost_usd`)。

### 5. `pipeline/approval.py`
```python
def state(root: Path, req: str) -> str | None   # approval.json の "state"。壊れた JSON は None 扱いにせず ValueError
def snapshot(root: Path, req: str) -> str | None  # 内容の sha256。無ければ None
```
どちらも読むだけ(`read_text`)。`open("w")`、`write_text`、`unlink` を持たない。

### 6. `pipeline/formats.py`
- PoC の `check_format.py` の `blocks`・`field`・`normalize`・`check` を移す。`pipeline.toml` の `[formats.<kind>]`(見出し、必須欄、件数の上限、重複の禁止)を読む。種類は 5 つ(`at` は `.feature`、`bd`→`arch`、`it`、`dd`、`ut`)。
- `at` の検査は `.feature` に合わせる: `Feature:` が 1 つ、`Scenario:` ごとに `Given`・`When`・`Then`、直前の行に `# [REQ-…-Fnn]` のタグ。
- 指摘は 1 件 1 文字列。終了コードの決定は `cli` が行う(関数は決めない)。

### 7. `pipeline/runlog.py`
- `HEADER = ["at","label","model","cost_usd","seconds","launches","system_sha256","spec_sha256","spec_intact","gate_exit"]`。`append(path, row)` は、ファイルが無ければ親ディレクトリを作り、見出しを書いてから行を書く。

### 8. `pipeline/runner.py`
```python
@dataclass(frozen=True)
class Outcome:
    code: int; reason: str; cost_usd: float; seconds: float

def run_stage(cfg: Config, stage: str, req: str, root: Path) -> Outcome
```
- §2 の流れ(03_architecture)の通り。断りの理由は `Outcome.reason` に 1 行。`stage` が `cfg.stages` に無いときは `ConfigError`。
- 承認の検査: s4・s5 は `approval.state(...) == "open"` でなければ断る。s1〜s3 は `state(...)` が `None` でなければ断る。
- 関門は `subprocess.run(stage.gate, cwd=root, check=False)`。

### 9. `pipeline/cli.py`
- `run <stage> --req REQ-… [--root DIR] [--model M] [--tag T]`、`check <kind> <path>...`、`status [--req]`(実行記録の最後の行)、`list`。`--root` の既定はカレントディレクトリ。git のリポジトリでなければ、終了コード 2。
- 例外(`ConfigError`、git の失敗)は、標準エラーに 1 行を出して終了コード 2。トレースバックは出さない。
