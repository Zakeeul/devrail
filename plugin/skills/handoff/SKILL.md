---
name: handoff
description: Finish the ticket according to vcs.handoff, and write a plain-English handoff.
---
# Handoff
Write `handoff.md` in plain language: what was implemented, how to check it, who is affected (QA impact), deferred findings, and a table of repo, branch, base, commit.
Then act on `vcs.handoff` (read it with `devrail.py get vcs.handoff`; if unset, stop and say PLEASE SET):
- `local`: stop. Print the table and the text. Post the text to the ticket through the tracker adapter if the tracker has one.
- `push`: ask the developer to confirm pushing `<branch>` to `origin`; then push it with plain `git push -u origin <branch>`.
- `pr`: after the push, ask once more to confirm, then open the request with the CLI in `${CLAUDE_PLUGIN_ROOT}/adapters/vcs/<vcs.type>.md` using `handoff.md` as the description. Print the URL.
Never merge. Never push to a protected branch. A confirmation applies to one action only.
