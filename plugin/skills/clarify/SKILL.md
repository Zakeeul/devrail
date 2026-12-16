---
name: clarify
description: Turn open questions into answers: developer now, or the product owner through the tracker.
---
# Clarify
Every question has a suggested answer and the reason for it.
1. Ask the developer the questions they can answer now (AskUserQuestion, suggested answer first).
2. For the rest: tracker `jira`, `github` or `gitlab` posts one comment with the questions through the adapter's `hold` operation and the flow stops at `waiting-product`. Tracker `manual` or local mode: ask in chat; anything still unanswered becomes an explicit assumption in the spec.
3. Resume (`/devrail:resume KEY`): re-read the new replies through the adapter, fold them into `analysis.md`, continue.
