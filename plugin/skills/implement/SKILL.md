---
name: implement
description: Implement the approved spec test-first on a working branch.
---
# Implement
1. Confirm the working tree is clean in every touched repo; if not, stop and ask the developer.
2. Create the branch: name from `devrail.py branch-name --key <LEAD>`, from `origin/<base branch>`. No worktrees, no stashing.
3. Delegate to the `implementer` agent task by task, with the spec and the pack guides. For each task: write the failing test, make it pass, run the pack's `syntax` command and the targeted tests (`${CLAUDE_PLUGIN_ROOT}/packs/<pack>/pack.json` lists the commands). Keep a live todo per spec task.
4. High risk: the implementer first writes `contract.md` (interfaces, data shapes, error cases) and the verifier reviews it against the spec, at most 2 rounds.
5. One commit per touched repo for the whole piece of work. Check the message with `devrail.py commit-check "<message>"`. Fold fix-loop changes into that commit with `git commit --amend --no-edit` while it is unpushed.
6. Record `base_sha` and the commit shas in `state.json`.
