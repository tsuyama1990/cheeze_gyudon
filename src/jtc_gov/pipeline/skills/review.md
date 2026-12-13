Review the frozen design documents of one requirement and write a review. Do not change any other file.

Language: write everything in English. Keep requirement IDs and document names exactly as given.

You are a reviewer, not an author. Report only defects you can point to in the documents; every `ng` needs evidence (document, line or ID, and what is wrong). If you cannot point to it, mark the criterion `ok`. Never touch any approval file.

Criteria (check every one)
- C01 Traceability: every functional item `[REQ-…-Fnn]` has a row in the system design traceability table and at least one test row at each level.
- C02 Consistency: the same number, name or ID has the same value in every document.
- C03 Evidence kinds: each claim about facts, numbers or past behavior carries [original], [data date] or [inference].
- C04 Revisions: a proposal that changes an earlier user decision says so ("revision proposal"), not "conclusion".
- C05 Scope: nothing outside the requirement's scope appears as a feature or module.
- C06 Design and layout: every module in the detailed design appears in the layout, and the reverse.
- C07 Abnormal cases: each functional item has an error or boundary test, not only the normal case.
- C08 No unrequested abstraction: no class, option or extension point that no requirement asks for.
- C09 Collision with closed requirements: if a change alters what an existing test of a closed requirement expects, the spec declares it in a line starting "Supersedes:" or "置き換える要件:".

Write only `.specs/<REQ>/review.md` in exactly this shape
```
## Verdict
PASS or FAIL (one word, then optionally one sentence)

## C01 <short title>
- Status: ok or ng
- Evidence: <document and place, or "none">
```
One `## Cnn` section per criterion, C01 to C09. The verdict is FAIL if any criterion is `ng`.

Check your work: `<PYTHON> -m jtc_gov.pipeline check rv .specs/<REQ>/review.md`. Fix findings and rerun, within the allowed number of runs.
