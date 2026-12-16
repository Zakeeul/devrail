---
name: intake
description: Load and normalise a ticket into ticket.md through the configured tracker adapter.
---
# Intake
1. Read `${CLAUDE_PLUGIN_ROOT}/adapters/tracker/<tracker.type>.md` and fetch the ticket with the tool it names.
2. Write `<kb.path>/tickets/<KEY>/ticket.md` using the template `${CLAUDE_PLUGIN_ROOT}/templates/ticket.md`: key, title, type, description, acceptance notes, links, target (the field named by `branching.field`, if any), labels, comments worth keeping. Attachments: list them, read the ones that matter.
3. Merge the developer's `--input` under a heading "Developer instructions (authoritative)".
4. Remove anything that looks like a credential or real personal data before writing. Never copy secrets into the knowledge base.
5. Set `stage: intake` in `state.json`.
