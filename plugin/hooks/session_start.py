#!/usr/bin/env python3
"""SessionStart hook: tells the model whether the project is configured. Output goes into the session context."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import devrail  # noqa: E402

root = devrail.find_root()
if not root:
    print("devrail: this project is not set up. Before any devrail command, ask the developer to run /devrail:setup.")
else:
    cfg = devrail.load(root)
    todo = devrail.pending(cfg)
    if todo:
        print("devrail: %d required setting(s) are not set (%s). Tell the developer: please set them with /devrail:setup. Do not guess values."
              % (len(todo), ", ".join(q["key"] for q in todo)))
    else:
        print("devrail: configured for project '%s'. Settings: python3 ${CLAUDE_PLUGIN_ROOT}/scripts/devrail.py status" % devrail.get(cfg, "project.name"))
