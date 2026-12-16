# Manual tickets

No tracker. The developer supplies the ticket as free text, a file path, or a paste. Write it to `ticket.md` with `templates/ticket.md`; ask for anything the template requires that is missing (type, acceptance notes, target branch if the strategy needs one).

- **fetch**: read what the developer gave. Use `--input` text as authoritative instructions.
- **comment** and **hold**: not available. Write the text to `handoff.md` and ask questions in chat; unanswered questions become assumptions in the spec.
- **target**: ask the developer, or use the strategy's own rule.
- The ticket key is whatever the developer chooses; for ad-hoc work use `LOCAL-<yyyymmdd>-<slug>`.
