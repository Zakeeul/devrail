#!/usr/bin/env python3
"""PreToolUse guard. Reads the tool call as JSON on stdin; exit 2 blocks it.
Core checks cannot be switched off by a project. A project can only add deny patterns in .devrail/guard.json:
  {"deny": [{"pattern": "regex", "message": "why"}], "protected_branches": ["release/*"]}"""
import fnmatch
import json
import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import devrail  # noqa: E402
import secret_scan  # noqa: E402

CORE_PROTECTED = ["main", "master", "develop", "release/*", "release-*"]

CORE_DENY = [
    (r"(curl|wget)\b[^|;]*\|\s*(sudo\s+)?(sh|bash|zsh)\b", "do not pipe a download into a shell"),
    (r"--no-verify\b", "do not skip git hooks"),
    (r"\bdocker\s+push\b", "no image pushes"),
    (r"--privileged\b", "no privileged containers"),
    (r"(/\.ssh/|/\.aws/|/\.gnupg/|\.git-credentials|/\.docker/config\.json)", "do not read credential stores"),
    (r"\bgit\s+reset\s+--hard\b", "destructive git command: ask the developer to do it"),
    (r"\bgit\s+clean\s+-[a-z]*f", "destructive git command: ask the developer to do it"),
    (r"\bgit\s+(checkout\s+--\s+\.|restore\s+\.)", "would discard the developer's changes: ask first"),
    (r"\bgit\s+stash\b", "do not stash the developer's changes: ask first"),
    (r"(?i)\bDROP\s+(DATABASE|SCHEMA)\b", "destructive database command"),
    (r"(?i)\b(mysqldump|pg_dump|mongodump)\b", "no database dumps: they copy real data out"),
]


def deny(msg):
    print("devrail guard: " + msg, file=sys.stderr)
    sys.exit(2)


def segments(cmd):
    return [s.strip() for s in re.split(r"&&|\|\||;|\n", cmd) if s.strip()]


def protected_patterns(cfg_extra):
    return CORE_PROTECTED + list(cfg_extra.get("protected_branches", []))


def check_push(seg, patterns):
    try:
        toks = shlex.split(seg)
    except ValueError:
        return
    if "git" not in toks or "push" not in toks:
        return
    rest = toks[toks.index("push") + 1:]
    if any(t in ("-f", "--force", "--force-with-lease", "--mirror", "--delete") or t.startswith("--force") for t in rest):
        deny("no force, mirror or delete pushes")
    args = [t for t in rest if not t.startswith("-")]
    refs = args[1:] if len(args) > 1 else []
    for ref in refs:
        dst = ref.split(":")[-1].lstrip("+")
        for p in patterns:
            if fnmatch.fnmatch(dst, p):
                deny("no pushes to protected branch '%s'" % dst)


def check_rm(seg):
    try:
        toks = shlex.split(seg)
    except ValueError:
        return
    if toks and toks[0] == "rm" and any(t.startswith("-") and "r" in t and "f" in t for t in toks[1:]):
        for t in toks[1:]:
            if t in ("/", "/*", "~", "~/", "$HOME", "$HOME/", "."):
                deny("rm -rf on '%s'" % t)


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    ti = data.get("tool_input", {}) or {}
    cmd = ti.get("command", "") or ""
    root = devrail.find_root(data.get("cwd"))
    extra = {}
    if root:
        gf = root / devrail.CONFIG_DIR / "guard.json"
        if gf.is_file():
            try:
                extra = json.loads(gf.read_text(encoding="utf-8"))
            except ValueError:
                extra = {}
    patterns = protected_patterns(extra)
    if cmd:
        for seg in segments(cmd):
            check_push(seg, patterns)
            check_rm(seg)
        for rx, msg in CORE_DENY:
            if re.search(rx, cmd):
                deny(msg)
        for item in extra.get("deny", []):
            if re.search(item["pattern"], cmd):
                deny(item.get("message", "blocked by .devrail/guard.json"))
    body = (ti.get("content", "") or "") + "\n" + (ti.get("new_string", "") or "")
    if body.strip():
        strict = os.environ.get("DEVRAIL_PROFILE", "standard") == "strict"
        found = secret_scan.scan(body, strict)
        if found:
            deny("content looks like it contains a credential (%s): use an environment variable and an example file" % found[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
