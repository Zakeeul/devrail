---
name: spec
description: Write the spec with acceptance criteria and tasks, then stop for approval.
---
# Spec
Write `spec.md`: goal, acceptance criteria (each `AC-n`, Given/When/Then, with its test layer), tasks (`Tn: step -> verify: <test or check>`), files expected to change, out of scope, assumptions, risk tier, sources.
Stop and show it. Do nothing until the developer approves or amends it. On approval record `approved_by` and the time in `state.json` and, if the tracker supports it, post "Acceptance criteria approved" through the adapter (skipped for `--quick` and local mode).
