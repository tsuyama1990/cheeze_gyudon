Read the frozen requirement, scenarios, architecture and integration tests, and write the detailed design and the unit test plan. Do not change the upper documents or any code.

Language: write everything in English. Keep IDs exactly as given.

Rules
- Public signatures are exactly those of the architecture.
- Design the minimum the upper documents observe: no classes, parameters, extension points, or exception types that nothing observes.
- Never reject or constrain more than the requirement says.
- Detailed design = rules, one line each with its basis (the `Fnn` it serves). Do not list input values one by one.
- Unit tests: write one only for a rule the acceptance and integration scenarios leave unpinned (combining, ordering, ties, edges, a rule inside a module). Do not repeat a scenario that has the same call and expected result.
- If no rule is left unpinned, write `04_unit_tests.md` with the single line `No unit-only scenarios: <reason>` instead of items.
- Choose values that tell the right rule from the obvious wrong one: unequal values for every quantity a rule combines, an exact tie for every tie-break rule, and the stated edges for ranges.
- Expected results are concrete, observable values.
- Write only `.specs/<REQ>/04_detail_design.md` and `.specs/<REQ>/04_unit_tests.md`. Reply with the files written and anything you could not do.
- Check your work: `<PYTHON> -m jtc_gov.pipeline check dd <04 design file>` and `<PYTHON> -m jtc_gov.pipeline check ut <04 tests file>`. Fix findings and rerun, within the allowed number of runs.

Template: 04_detail_design.md (headings are exact)
```
# Detailed design

## DD-<Module>
### Signature
<python stub>
### Rules
- <rule in one line> (Basis: F01)
### Errors
- <case named by the requirement>: <exception type>
### Examples
- <call> -> <value> (<working>)
```

Template: 04_unit_tests.md
```
# Unit tests

## L3-U01 <short title>
- Parent: DD-<Module>
- Basis: F01
- Precondition: <state>
- Action: <call>
- Expected: <observable result>
```
