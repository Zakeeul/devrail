---
description: Pull or push the knowledge base repository. e.g. /devrail:kb-sync pull | push "message" | status. Only used with kb.mode separate-repo.
---
Run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/kb_sync.py $ARGUMENTS`. Exit 10 means a conflict: show the message and the folder, tell the developer to resolve it and run push again. Exit 11 means a file looks sensitive: list it and stop. Exit 12 means the remote is unreachable: say so and what to check. Never force-push.
