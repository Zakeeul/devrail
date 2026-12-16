---
description: Show setup status and the state of every ticket in the knowledge base.
---
Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/devrail.py status`. Then list every `<kb.path>/tickets/*/state.json` with key, stage, risk and updated time, one line each. Mark tickets that are waiting for product answers or approval.
