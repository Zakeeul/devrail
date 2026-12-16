---
name: learn
description: Record what this ticket taught, in the knowledge base, within the configured write policy.
---
# Learn
Write only what a later ticket would need: a new module card or a correction, a pattern that worked, a gotcha, a decision (ADR). Obey `kb.write_policy`: `ticket-keyed` means new files named for this ticket or topic and never edits to shared files; `lead-curated` means write proposals to `<kb.path>/proposals/<KEY>.md`; `open` allows edits. Stamp new or changed cards with `verified_at` and the commit sha. Sync is done by the flow with `kb_sync.py push` (separate-repo mode); with an in-repo knowledge base the durable files are committed with the code and `tickets/` stays untracked.
