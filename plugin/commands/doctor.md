---
description: Check what is missing for this project to run tickets (settings, repos, tools, knowledge base, code map, tests). Add --offline to skip remote checks.
---
Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/doctor.py $ARGUMENTS`. For each FAIL and WARN explain in one line what to do and offer to do it when it is safe (for example `/devrail:kb-init`, `/devrail:index build`). Do not change settings without asking.
