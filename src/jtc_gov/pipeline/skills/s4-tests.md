Read the frozen specification (scenarios and designs) and write the test code. Do not read the implementation. Do not change the specification.

Language: write test code, names, and docstrings in English.

Rules
- For every test-plan ID (`L1-Exx`, `L2-Ixx`, `L3-Uxx`) write at least one test marked `@pytest.mark.spec("<ID>")` and `@pytest.mark.requirement("<REQ>-Fnn")`.
- Placement: system `L1-` in `tests/e2e/`, integration `L2-` in `tests/integration/`, unit `L3-` in `tests/unit/`.
- Each test asserts the planned expected result with `assert` or `pytest.raises`. Never write a test without an assertion. Take expected values from the plan; do not recompute them.
- One test checks one plan row. Build test data inside the test; no external files, network, or clock. No `if`, `for`, or `sleep` inside a test. Tests do not depend on each other.
- Never compare objects by their string form. Never assert facts about the environment.
- To replace a name, patch it in the module that looks it up.
- Write only under `tests/`. Reply with the files written and anything you could not do.
- Check your work by running the gate (`bash scripts/gate.sh`), within the allowed number of runs. The implementation does not exist yet, so import failures from missing modules are expected; fix everything else.
