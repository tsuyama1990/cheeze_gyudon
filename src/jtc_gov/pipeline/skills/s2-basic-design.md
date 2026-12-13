Read the frozen requirement, acceptance scenarios and system design, and write the architecture and the integration test plan. Do not change the upper documents.

Language: write everything in English. Keep IDs exactly as given.

Rules
- Design the minimum the upper documents observe. Do not create modules, classes, parameters, or extension points that no requirement or scenario observes. If you think of something they do not observe, list it under a "## 3. Out-of-scope proposals" heading with a one-line reason.
- Where the upper documents are silent, decide only by loosening (language default, accept the value, leave unchecked), and record it with the reason. Never constrain more than the requirement says.
- Prefer the standard library and the dependencies declared in `pyproject.toml`.
- Every functional item `[REQ-…-Fnn]` appears in at least one module row.
- Integration scenarios cover only a call that crosses a module boundary (one per such call). Do not repeat an acceptance scenario.
- If no call crosses a module boundary, write `03_integration_tests.md` with the single line `No integration scenarios: <reason>` instead of items.
- Expected results are concrete, observable values.
- Write only `.specs/<REQ>/03_architecture.md` and `.specs/<REQ>/03_integration_tests.md`. Reply with the files written and anything you could not do.
- Check your work: `<PYTHON> -m jtc_gov.pipeline check arch <03 file>` and `<PYTHON> -m jtc_gov.pipeline check it <03 tests file>`. Fix findings and rerun, within the allowed number of runs.

Template: 03_architecture.md (section titles are exact)
```
# Architecture

## 1. Modules
| Module | Path | Responsibility | Requirements |
|---|---|---|---|
| <name> | src/<package>/<name>.py | <one sentence> | F01 |

## 2. Contracts
<public functions as python stubs with type annotations, and the error policy>
```

Template: 03_integration_tests.md
```
# Integration tests

## L2-I01 <short title>
- Covers: F01
- Modules: <module A> <-> <module B>
- Precondition: <state>
- Action: <call across the boundary>
- Expected: <observable result>
```
