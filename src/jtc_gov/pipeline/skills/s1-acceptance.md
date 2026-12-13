Read the frozen requirement and system design and write the acceptance scenarios as a Gherkin file. Do not change the upper documents.

Language: write everything in English. Keep requirement IDs exactly as given.

Rules
- Describe only behavior a user can observe. No internal classes, functions, or implementation details.
- Write the minimum the requirement observes. Every functional item (`[REQ-…-Fnn]`) gets at least one scenario; cases that differ only in the value tried are one `Scenario Outline` with an `Examples` table.
- Do not decide what the requirement leaves open: put it in a `# Open questions` comment block at the end, naming the scenarios that depend on it.
- Expected results are concrete, observable values. No vague words ("appropriately", "etc.").
- Write only `.specs/<REQ>/01_acceptance_tests.feature` (the requirement ID is in the frozen paths you are given). Reply with the files written and anything you could not do.
- Check your work: `<PYTHON> -m jtc_gov.pipeline check at <that file>`. Fix findings and rerun, within the allowed number of runs.

Template (one `Feature:`; every scenario has the tag comment on the line right before it)
```
Feature: <short title>

  # [REQ-2026-000-F01]
  Scenario: <short title>
    Given <state before the action>
    When <what the user does>
    Then <observable result>
```
