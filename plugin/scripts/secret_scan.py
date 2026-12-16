#!/usr/bin/env python3
"""Flags text that looks like a credential. Standard library only.
usage: secret_scan.py [--strict] [--stdin | FILE ...]   exit 1 when something is found."""
import re
import sys

HIGH = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY")),
    ("AWS access key id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("GitLab token", re.compile(r"\bglpat-[A-Za-z0-9_\-]{20,}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Anthropic or OpenAI key", re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_\-]{32,}\b")),
]
STRICT = [
    ("assigned secret", re.compile(r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*['\"][^'\"\s$<{]{12,}['\"]")),
]
PLACEHOLDER = re.compile(r"(?i)(example|changeme|placeholder|your[_-]|xxxx|<.+>|\*{4,})")


def scan(text, strict=False):
    found = []
    for name, rx in HIGH + (STRICT if strict else []):
        for m in rx.finditer(text):
            if not PLACEHOLDER.search(m.group(0)):
                found.append(name)
                break
    return found


def main(argv):
    strict = "--strict" in argv
    argv = [a for a in argv if a != "--strict"]
    if "--stdin" in argv or not argv:
        texts = [("stdin", sys.stdin.read())]
    else:
        texts = []
        for f in argv:
            try:
                texts.append((f, open(f, encoding="utf-8", errors="ignore").read()))
            except OSError:
                pass
    bad = False
    for name, text in texts:
        for kind in scan(text, strict):
            print("secret-scan: %s looks like %s" % (name, kind), file=sys.stderr)
            bad = True
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
