---
name: verify
description: Independent verification against the spec, with a rubric. Use after implement.
---
# Verify
Run in a fresh context (agent `verifier`), given only `spec.md`, the branch diff and `contract.md`, plus after review the Fix-now rows of `advisory.md` (IDs and what to change, never the advisors' reasoning). The verifier never edits source.

Rubric (the only pass or fail gate):
1. Every acceptance criterion has at least one test and the test passes.
2. The tests would fail without the change (spot check by reverting the key line in the working copy, then restoring it).
3. No behaviour outside the spec: every changed line traces to a criterion, a task or a Fix-now finding ID. A Fix-now change that alters behaviour must trace to an approved criterion.
4. Project rules and pack rubric (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/rubric.md`, `.devrail/rules/*.md` with `enforced_by` including verifier) are met.
5. Security and data handling: no secrets, no real personal data in tests, inputs validated at the boundary.
6. Strict tier only: contract matches spec, edge cases (empty, duplicate, concurrent, permission denied) covered, a run against a real database if the spec touches persistence.

Verdict: ALL-PASS, PASS-WITH-CONDITIONS or FAIL, with each failure tied to a criterion. FAIL goes back to implement.
