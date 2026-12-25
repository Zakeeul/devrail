---
name: review
description: Advisory review of the diff after verify passes, in three lenses, with developer decision per group, and the fix-now loop.
---
# Review
Before starting, record the verified commit sha(s) in `state.json` as `verified_sha`.

## Findings
Start three `advisor` agents in parallel on the diff: simplicity and reuse, bugs, conventions. Each finding has a confidence score: 80 and above is critical, 50 to 79 optional, below 50 dropped. Write `advisory.md`: one row per finding with an ID `ADV-nn`, lens, file:line, what and why, confidence, and a `decision` column. Ask the developer per group: **Fix now**, **Defer** (mentioned in the handoff) or **Accept**. Record each decision in `advisory.md`. Advisory findings never change the verify verdict.

## Fix now
1. Scope check: a fix that would change behaviour the spec does not describe (typical for the bugs lens) needs a spec amendment first. Show the amended criterion and get the developer's approval in `spec.md`, or move the finding to Defer.
2. Hand the Fix-now findings to the `implementer` as tasks, one per ID, with `advisory.md`, the spec and the pack guides. Behaviour changes are test-first like any task; refactors keep the existing tests green.
3. Fold the changes into the ticket's commit (`git commit --amend --no-edit` while unpushed).
4. Run `verify` again on the whole diff, with the Fix-now IDs. These rounds count toward the same implement and verify limit (`iteration` in `state.json`).
5. If verify fails and the limit is reached, or the same failure repeats twice: stop, show the failure and ask the developer to **revert the fix-now changes** or **keep going** themselves. To revert, give them `git reset --hard <verified_sha>` to run (the guard blocks it for agents), confirm `HEAD` is back at `verified_sha`, and mark the findings Defer. Never leave a failed verify behind for handoff.
6. Review is not run again on the fixed diff; verify covers it. Then go to handoff.
