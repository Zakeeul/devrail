# Tracker adapters

The flow never calls a tracker directly. It uses four operations and a fixed file, `ticket.md` (see `templates/ticket.md`).

| Operation | Meaning |
|---|---|
| `fetch(id)` | read the ticket and write `ticket.md` |
| `comment(id, text)` | post a plain-text comment (handoff, approval note) |
| `hold(id, questions)` | post questions for the product owner and mark the ticket as waiting; the developer names the status to move to |
| `target(ticket)` | the value used by the `ticket-field` branching strategy (for example the fix version) |

A tracker that cannot do an operation says so in its file and the flow falls back to chat or to `handoff.md`.
To add a tracker, copy one of these files, name it after the new `tracker.type` value, and add the value to the choices in `scripts/devrail.py`.
