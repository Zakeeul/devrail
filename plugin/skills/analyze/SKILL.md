---
name: analyze
description: Explore the code and the knowledge base, then propose risk, size and open questions. Use after intake.
---
# Analyze
Work from `origin/<base>` (`git show`, `git grep <ref>`) when the checkout is elsewhere.
1. Read the knowledge base first: module cards, ADRs, API files, patterns that match the ticket (`<kb.path>`). List them under **Sources**.
2. Start 2-3 `explorer` agents in parallel: the entry path of the feature, the closest similar feature, and the other consumers of anything that will change. Each uses `devrail_index.py` before reading files.
3. Write `analysis.md`: what exists, what must change, files and symbols, data or API contracts touched, consumers, test approach, `risk: high|low` with reasons, `size: small|medium|large`, open questions each tagged `CAN-ASSUME` or `NEEDS-PRODUCT`.
4. High risk means: money, permissions or security, shared schema, public API contracts, data migration, or anything the project rules call high risk.
