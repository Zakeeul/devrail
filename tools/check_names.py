#!/usr/bin/env python3
"""Fails when a tracked file contains a term from tools/forbidden-terms.txt. Keeps internal names out of the open-source repo."""
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
terms = [l.strip() for l in (root / "tools" / "forbidden-terms.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
rx = re.compile("|".join("(?:%s)" % t for t in terms), re.I)
files = subprocess.run(["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.splitlines()
bad = 0
for f in files:
    if f == "tools/forbidden-terms.txt":
        continue
    p = root / f
    try:
        text = p.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        continue
    for n, line in enumerate(text.splitlines(), 1):
        m = rx.search(line)
        if m:
            print("%s:%d: forbidden term '%s'" % (f, n, m.group(0)))
            bad += 1
sys.exit(1 if bad else 0)
