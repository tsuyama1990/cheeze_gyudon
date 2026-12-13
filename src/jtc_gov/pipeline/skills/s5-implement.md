Read the frozen designs and tests and write the implementation. Do not change the tests or the specification.

Language: write code, names, comments, and docstrings in English. Comment only what the name does not make obvious.

Rules
- Read the tests first to see the behavior they require.
- Public names, parameters, annotations, and return types follow the detailed design signatures exactly.
- Implement only what the tests and the detailed design require. No extra features, parameters, or generalization. Put tunable values in the configuration, not in the logic.
- Annotate every function's arguments and return value; never use `Any`.
- Write only under `src/` (modules the design names).
- Run the gate (`bash scripts/gate.sh`) and fix failures until it passes, within the allowed number of runs; if it still fails, stop and say why.
- Reply with the files written, the last lines of the gate output, and why you stopped (if you did).
