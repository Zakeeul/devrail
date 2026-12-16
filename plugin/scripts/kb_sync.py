#!/usr/bin/env python3
"""Knowledge base scaffold and git sync. Standard library only.

  kb_sync.py init            create the folders, guide and templates; set up the git repository for separate-repo mode
  kb_sync.py pull            separate-repo: fetch and rebase onto the remote. in-repo: nothing to do
  kb_sync.py push [MESSAGE]  separate-repo: scan, commit only the knowledge base, rebase, push. in-repo: nothing to do
  kb_sync.py status

Only the knowledge base repository is ever pushed by this script, and only in separate-repo mode.
Exit codes: 0 ok, 10 rebase conflict (resolve it, then run push again), 11 refused because a file looks sensitive,
12 remote or network problem, 2 not configured.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import devrail  # noqa: E402
import secret_scan  # noqa: E402

TEMPLATES = Path(__file__).resolve().parent.parent / "templates" / "kb"
FOLDERS = ["architecture", "domain", "modules", "apis", "data-model", "adr", "patterns", "testing", "tickets", "rca", "onboarding"]
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
SAFE_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "example.test", "users.noreply.github.com")
TEXT_SUFFIX = {".md", ".txt", ".json", ".yml", ".yaml", ".csv", ".sql", ".html", ".xml", ""}


class KbError(Exception):
    def __init__(self, msg, code=2):
        super().__init__(msg)
        self.code = code


def git(d, *args, check=True, timeout=90):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    p = subprocess.run(["git", "-C", str(d)] + list(args), capture_output=True, text=True, env=env, timeout=timeout)
    if check and p.returncode != 0:
        raise subprocess.CalledProcessError(p.returncode, args, p.stdout, p.stderr)
    return p


def is_repo(d):
    return (Path(d) / ".git").exists()


def setup_of(root, cfg):
    mode = devrail.get(cfg, "kb.mode")
    kb = devrail.kb_dir(root, cfg)
    if not mode or kb is None:
        raise KbError("kb.mode and kb.path are not set: please set them with /devrail:setup")
    remote = devrail.get(cfg, "kb.remote")
    if mode == "separate-repo" and not remote:
        raise KbError("kb.remote is not set: please set it with /devrail:setup (type none to add it later)")
    return mode, kb, (None if remote in (None, "", "none") else remote)


def branch_of(d):
    return git(d, "rev-parse", "--abbrev-ref", "HEAD", check=False).stdout.strip()


def has_commits(d):
    return git(d, "rev-parse", "--verify", "HEAD", check=False).returncode == 0


def remote_has_branch(d, branch):
    p = git(d, "ls-remote", "--heads", "origin", branch, check=False)
    if p.returncode != 0:
        tail = (p.stderr.strip().splitlines() or ["no reason given"])[-1]
        raise KbError("cannot reach the remote of the knowledge base repository: %s" % tail, 12)
    return bool(p.stdout.strip())


def scaffold(kb):
    made = []
    for f in FOLDERS:
        d = kb / f
        if not d.exists():
            d.mkdir(parents=True)
            made.append(f + "/")
        if f != "tickets" and not any(d.iterdir()):
            (d / ".gitkeep").write_text("")
    guide = kb / "KB-GUIDE.md"
    if not guide.exists() and (TEMPLATES / "KB-GUIDE.md").exists():
        shutil.copy(str(TEMPLATES / "KB-GUIDE.md"), str(guide))
        made.append("KB-GUIDE.md")
    tpl = kb / "_templates"
    tpl.mkdir(exist_ok=True)
    for t in sorted(TEMPLATES.glob("*.md")):
        if t.name != "KB-GUIDE.md" and not (tpl / t.name).exists():
            shutil.copy(str(t), str(tpl / t.name))
    return made


def init(root, cfg):
    mode, kb, remote = setup_of(root, cfg)
    lines = []
    if mode == "in-repo":
        repo = next((r for r in cfg.get("repos", []) if r["name"] == devrail.get(cfg, "kb.repo")), None)
        kb.mkdir(parents=True, exist_ok=True)
        made = scaffold(kb)
        gi = kb / ".gitignore"
        if not gi.exists():
            gi.write_text("tickets/\n")
        lines.append("knowledge base (in-repo) at %s: created %s" % (kb, ", ".join(made) or "nothing new"))
        lines.append("ticket working files in tickets/ are git-ignored; commit the other knowledge files with your code")
        if repo and not is_repo((Path(root) / repo["path"]).resolve()):
            lines.append("warning: %s is not a git repository, so the knowledge base is not under version control yet" % repo["path"])
        return "\n".join(lines)
    if not kb.exists() or not any(kb.iterdir()):
        if remote:
            kb.parent.mkdir(parents=True, exist_ok=True)
            p = git(kb.parent, "clone", remote, str(kb), check=False, timeout=180)
            if p.returncode == 0:
                lines.append("cloned %s" % remote)
            else:
                lines.append("could not clone %s (%s): starting a new repository and adding the remote" % (remote, (p.stderr.strip().splitlines() or ["no reason given"])[-1]))
    kb.mkdir(parents=True, exist_ok=True)
    if not is_repo(kb):
        git(kb, "init", "-q")
        if not has_commits(kb):
            git(kb, "symbolic-ref", "HEAD", "refs/heads/main")
        lines.append("created a new git repository at %s" % kb)
    if remote and git(kb, "remote", "get-url", "origin", check=False).returncode != 0:
        git(kb, "remote", "add", "origin", remote)
    made = scaffold(kb)
    lines.append("scaffold: %s" % (", ".join(made) or "nothing new"))
    git(kb, "add", "-A")
    if git(kb, "diff", "--cached", "--quiet", check=False).returncode != 0:
        c = git(kb, "commit", "-q", "-m", "chore(kb): scaffold knowledge base", check=False)
        lines.append("committed the scaffold" if c.returncode == 0 else "could not commit (set git user.name and user.email): " + c.stderr.strip())
    lines.append("remote: %s" % (remote or "none yet; nothing will be pushed until kb.remote is set"))
    lines.append("run push to publish it: python3 kb_sync.py push")
    return "\n".join(lines)


def pull(root, cfg):
    mode, kb, remote = setup_of(root, cfg)
    if mode == "in-repo":
        return "in-repo knowledge base: nothing to pull"
    if not is_repo(kb):
        raise KbError("knowledge base repository not found at %s: run /devrail:kb-init" % kb)
    if not remote:
        return "no remote set: working with the local knowledge base only"
    br = branch_of(kb)
    if not has_commits(kb):
        return "knowledge base has no commits yet: nothing to pull"
    if not remote_has_branch(kb, br):
        return "remote has no branch %s yet: nothing to pull" % br
    p = git(kb, "pull", "--rebase", "--autostash", "origin", br, check=False, timeout=180)
    if p.returncode != 0:
        if "conflict" in (p.stdout + p.stderr).lower():
            raise KbError("conflict while updating the knowledge base. Resolve it in %s (git status), run 'git rebase --continue', then run push again.\n%s" % (kb, p.stderr.strip()), 10)
        raise KbError("could not update the knowledge base: %s" % p.stderr.strip(), 12)
    return "knowledge base up to date on %s" % br


def sensitive(kb):
    out = git(kb, "status", "--porcelain", "-uall").stdout.splitlines()
    bad = []
    for line in out:
        rel = line[3:].strip().strip('"')
        if " -> " in rel:
            rel = rel.split(" -> ")[-1]
        f = kb / rel
        if not f.is_file() or f.suffix.lower() not in TEXT_SUFFIX:
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        reasons = secret_scan.scan(text, strict=True)
        for m in EMAIL.finditer(text):
            dom = m.group(0).split("@")[1].lower()
            if not dom.endswith(SAFE_EMAIL_DOMAINS):
                reasons.append("real-looking email address")
                break
        if reasons:
            bad.append("%s: %s" % (rel, ", ".join(sorted(set(reasons)))))
    return bad


def push(root, cfg, message=None):
    mode, kb, remote = setup_of(root, cfg)
    if mode == "in-repo":
        return "in-repo knowledge base: changes go with your normal commits, nothing to push"
    if not is_repo(kb):
        raise KbError("knowledge base repository not found at %s: run /devrail:kb-init" % kb)
    bad = sensitive(kb)
    if bad:
        raise KbError("refusing to commit: these knowledge base files look sensitive. Remove or anonymise them, then run push again.\n  " + "\n  ".join(bad), 11)
    git(kb, "add", "-A")
    lines = []
    if git(kb, "diff", "--cached", "--quiet", check=False).returncode != 0:
        c = git(kb, "commit", "-q", "-m", message or "chore(kb): update knowledge base", check=False)
        if c.returncode != 0:
            raise KbError("could not commit (set git user.name and user.email): " + c.stderr.strip(), 2)
        lines.append("committed")
    if not remote:
        lines.append("no remote set: committed locally only")
        return "; ".join(lines)
    if git(kb, "remote", "get-url", "origin", check=False).returncode != 0:
        git(kb, "remote", "add", "origin", remote)
    br = branch_of(kb)
    if remote_has_branch(kb, br):
        p = git(kb, "pull", "--rebase", "--autostash", "origin", br, check=False, timeout=180)
        if p.returncode != 0:
            if "conflict" in (p.stdout + p.stderr).lower():
                raise KbError("conflict while updating the knowledge base. Resolve it in %s (git status), run 'git rebase --continue', then run push again.\n%s" % (kb, p.stderr.strip()), 10)
            raise KbError("could not update the knowledge base before pushing: %s" % p.stderr.strip(), 12)
    p = git(kb, "push", "-u", "origin", "HEAD", check=False, timeout=180)
    if p.returncode != 0:
        raise KbError("push failed: %s. The commit stays local." % p.stderr.strip(), 12)
    lines.append("pushed %s to origin" % br)
    return "; ".join(lines)


def status(root, cfg):
    mode, kb, remote = setup_of(root, cfg)
    out = ["mode: %s" % mode, "path: %s" % kb, "exists: %s" % kb.exists()]
    if mode == "separate-repo" and is_repo(kb):
        out.append("branch: %s" % branch_of(kb))
        out.append("remote: %s" % (remote or "none"))
        out.append("uncommitted files: %d" % len(git(kb, "status", "--porcelain").stdout.splitlines()))
    return "\n".join(out)


def main(argv):
    if not argv or argv[0] not in ("init", "pull", "push", "status"):
        print(__doc__)
        return 2
    root = devrail.find_root()
    if not root:
        print("not a devrail project: please run /devrail:setup", file=sys.stderr)
        return 2
    cfg = devrail.load(root)
    try:
        cmd = argv[0]
        if cmd == "init":
            print(init(root, cfg))
        elif cmd == "pull":
            print(pull(root, cfg))
        elif cmd == "push":
            print(push(root, cfg, " ".join(argv[1:]) or None))
        else:
            print(status(root, cfg))
    except KbError as e:
        print("kb_sync: %s" % e, file=sys.stderr)
        return e.code
    except subprocess.TimeoutExpired:
        print("kb_sync: git timed out (network?)", file=sys.stderr)
        return 12
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
