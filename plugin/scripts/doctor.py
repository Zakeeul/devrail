#!/usr/bin/env python3
"""Checks that a project is ready to run tickets. Prints ok / WARN / FAIL per check; exit 1 if any FAIL.
usage: doctor.py [--offline]   (--offline skips checks that contact a remote)"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import devrail  # noqa: E402
import kb_sync  # noqa: E402

LANG_TOOL = {"laravel": "php", "dotnet": "dotnet", "angular": "node", "spring": "java", "python": "python3", "node": "node"}


class Report:
    def __init__(self):
        self.rows = []

    def add(self, level, what, hint=""):
        self.rows.append((level, what, hint))

    def show(self):
        for level, what, hint in self.rows:
            print("  %-4s %s%s" % (level, what, ("  -> " + hint) if hint else ""))
        fails = sum(1 for r in self.rows if r[0] == "FAIL")
        warns = sum(1 for r in self.rows if r[0] == "WARN")
        print("\n%d failed, %d warnings" % (fails, warns))
        return 1 if fails else 0


def run(cmd, timeout=15):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None


def have(tool):
    return shutil.which(tool) is not None


def cli_login(rep, tool, what):
    if not have(tool):
        rep.add("FAIL", "%s is not installed (needed for %s)" % (tool, what), "install it, then run: %s auth login" % tool)
        return
    p = run([tool, "auth", "status"])
    if p is None or p.returncode != 0:
        rep.add("FAIL", "%s is not logged in" % tool, "run: %s auth login" % tool)
    else:
        rep.add("ok", "%s is installed and logged in" % tool)


def pack_dir(root, name):
    for base in (Path(root) / devrail.CONFIG_DIR / "packs", devrail.PACK_DIR):
        if (base / name / "pack.json").is_file():
            return base / name
    return None


def main(argv):
    offline = "--offline" in argv
    rep = Report()
    root = devrail.find_root()
    if not root:
        rep.add("FAIL", "no .devrail/project.json found", "run /devrail:setup in the project folder")
        return rep.show()
    cfg = devrail.load(root)
    rep.add("ok", "project root: %s" % root)
    if not have("git"):
        rep.add("FAIL", "git is not installed")
    else:
        rep.add("ok", "git is installed")
    if not have("python3") and not have("python"):
        rep.add("FAIL", "python3 is not on the PATH (the guard hook needs it)")
    todo = devrail.pending(cfg)
    if todo:
        rep.add("FAIL", "%d setting(s) not set: %s" % (len(todo), ", ".join(q["key"] for q in todo)), "run /devrail:setup")
    else:
        rep.add("ok", "all required settings are set")

    for r in cfg.get("repos", []):
        p = (root / r["path"]).resolve()
        if not p.is_dir():
            rep.add("FAIL", "repo %s: folder %s does not exist" % (r["name"], r["path"]))
            continue
        if not (p / ".git").exists():
            rep.add("WARN", "repo %s is not a git repository" % r["name"], "branching, commits and the code map need git")
        else:
            origin = run(["git", "-C", str(p), "remote", "get-url", "origin"])
            if origin is None or origin.returncode != 0:
                rep.add("WARN", "repo %s has no 'origin' remote" % r["name"], "needed for base branches, push and pull requests")
            dirty = run(["git", "-C", str(p), "status", "--porcelain"])
            if dirty and dirty.stdout.strip():
                rep.add("WARN", "repo %s has uncommitted changes" % r["name"], "a ticket needs a clean working tree to start")
            else:
                rep.add("ok", "repo %s: git repository, clean" % r["name"])
            s = devrail.get(cfg, "branching.strategy")
            base = devrail.get(cfg, "branching.base") if s in ("fixed", "trunk") else (devrail.get(cfg, "branching.develop") if s == "gitflow" else None)
            if base:
                ok = run(["git", "-C", str(p), "rev-parse", "--verify", "--quiet", "refs/remotes/origin/" + base])
                rep.add("ok" if ok and ok.returncode == 0 else "WARN", "repo %s: base branch origin/%s %s" % (r["name"], base, "found" if ok and ok.returncode == 0 else "not found"),
                        "" if ok and ok.returncode == 0 else "run git fetch, or check the branch name")
        pk = r.get("pack", "none")
        if pk and pk != "none":
            d = pack_dir(root, pk)
            if not d:
                rep.add("FAIL", "repo %s: pack '%s' not found" % (r["name"], pk), "use one of %s, or add .devrail/packs/%s/pack.json" % (", ".join(devrail.available_packs(root)), pk))
            else:
                tool = LANG_TOOL.get(json.loads((d / "pack.json").read_text()).get("name", pk))
                if tool and not have(tool):
                    rep.add("WARN", "repo %s: '%s' is not installed, so the %s pack commands cannot run" % (r["name"], tool, pk))

    t = devrail.get(cfg, "tracker.type")
    if t == "github":
        cli_login(rep, "gh", "GitHub issues")
    elif t == "gitlab":
        cli_login(rep, "glab", "GitLab issues")
    elif t == "jira":
        rep.add("WARN", "Jira needs the Atlassian MCP server; this check cannot see it", "in Claude Code run /mcp and confirm an atlassian server is connected")
    v = devrail.get(cfg, "vcs.type")
    if v and v != "none" and devrail.get(cfg, "vcs.handoff") in ("push", "pr"):
        cli_login(rep, "gh" if v == "github" else "glab", "pull or merge requests")

    kb = devrail.kb_dir(root, cfg)
    mode = devrail.get(cfg, "kb.mode")
    if kb is not None and mode:
        if not kb.is_dir():
            rep.add("FAIL", "knowledge base folder %s does not exist" % kb, "run /devrail:kb-init")
        elif not (kb / "KB-GUIDE.md").exists():
            rep.add("WARN", "knowledge base at %s is not scaffolded" % kb, "run /devrail:kb-init")
        else:
            rep.add("ok", "knowledge base (%s) at %s" % (mode, kb))
        if mode == "separate-repo" and kb.is_dir():
            if not kb_sync.is_repo(kb):
                rep.add("FAIL", "%s is not a git repository" % kb, "run /devrail:kb-init")
            else:
                remote = devrail.get(cfg, "kb.remote")
                if remote in (None, "", "none"):
                    rep.add("WARN", "knowledge base has no remote: it is not shared or backed up", "set kb.remote with: devrail.py set kb.remote <url>")
                elif not offline:
                    p = kb_sync.git(kb, "ls-remote", "--exit-code", "origin", "HEAD", check=False, timeout=20)
                    rep.add("ok" if p.returncode in (0, 2) else "FAIL", "knowledge base remote %s" % ("reachable" if p.returncode in (0, 2) else "not reachable"),
                            "" if p.returncode in (0, 2) else "check the URL and your git credentials")
    prov = devrail.get(cfg, "index.provider")
    if prov == "ctags" and not (have("universal-ctags") or have("ctags")):
        rep.add("FAIL", "index.provider is ctags but universal-ctags is not installed", "install it or set index.provider to regex")
    elif prov in ("regex", "ctags"):
        db = devrail.find_root() and (root / devrail.CONFIG_DIR / "index" / "codemap.db")
        rep.add("ok" if db and db.exists() else "WARN", "code map %s" % ("built" if db and db.exists() else "not built yet"),
                "" if db and db.exists() else "run /devrail:index build")
    if devrail.get(cfg, "tests.e2e") == "playwright":
        td = root / str(devrail.get(cfg, "tests.dir", "e2e"))
        if not td.is_dir():
            rep.add("WARN", "end-to-end test folder %s does not exist" % td.name, "run /devrail:qa-init")
        elif not (td / "node_modules").is_dir():
            rep.add("WARN", "end-to-end tests are not installed", "run npm install and npx playwright install chromium in %s" % td.name)
        else:
            rep.add("ok", "end-to-end tests installed in %s" % td.name)
        if not have("npx"):
            rep.add("FAIL", "node/npx is not installed (needed for Playwright)")
    if not (root / devrail.CONFIG_DIR / "architecture.md").exists():
        rep.add("WARN", "no project context yet (.devrail/architecture.md)", "run /devrail:setup and answer the context questions")
    return rep.show()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
