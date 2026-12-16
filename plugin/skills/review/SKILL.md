---
name: review
description: Advisory review of the diff after verify passes, in three lenses, with developer decision per group.
---
# Review
Start three `advisor` agents in parallel on the diff: simplicity and reuse, bugs, conventions. Each finding has a confidence score: 80 and above is critical, 50 to 79 optional, below 50 dropped. Write `advisory.md`. Ask the developer per group: **Fix now** (one more implement and verify loop), **Defer** (stays in `advisory.md` and is mentioned in the handoff) or **Accept**. Advisory findings never change the verify verdict.
