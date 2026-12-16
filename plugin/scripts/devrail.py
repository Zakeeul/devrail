#!/usr/bin/env python3
"""devrail project configuration: setup wizard, validation, branch rules. Standard library only (Python 3.8+).

Nothing is defaulted. A setting that has not been chosen is reported as "please set" and the flow refuses to run.

  devrail.py status                      show every setting: value or PLEASE SET
  devrail.py check                       exit 1 and list what is missing
  devrail.py next [--json]               next unanswered setup question
  devrail.py set KEY VALUE               set one value (VALUE is JSON if it parses, else text)
  devrail.py add-repo --name N --path P --role R --pack K
  devrail.py setup                       interactive wizard in the terminal
  devrail.py detect [--depth N]          find candidate repositories and suggest packs (JSON)
  devrail.py get KEY                     print one value
  devrail.py base-branch [--field V] [--type T] [--label L ...] [--repo PATH]
  devrail.py branch-name --key K [--slug S]
  devrail.py commit-check "message"
"""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CONFIG_DIR = ".devrail"
CONFIG_FILE = "project.json"
LOCAL_FILE = "local.json"

STRATEGIES = {
    "fixed": "Every ticket branches from one fixed branch (for example main).",
    "trunk": "Trunk-based: short branches from one trunk branch, merged back quickly.",
    "ticket-field": "The base branch comes from a ticket field (fix version, milestone, label).",
    "gitflow": "Features from a develop branch, hotfixes from the main branch.",
    "release-branch": "Branch from the newest branch that matches a release pattern.",
    "ask": "Ask the developer for the base branch every time.",
}


def _always(cfg):
    return True


def _repo_path(cfg, name):
    for r in cfg.get("repos", []):
        if r.get("name") == name:
            return str(r.get("path", ".")).rstrip("/") or "."
    return "."


def _is(key, *values):
    return lambda cfg: get(cfg, key) in values


QUESTIONS = [
    {"key": "project.name", "type": "text", "prompt": "Project name?"},
    {"key": "repos", "type": "repos", "prompt": "Which repositories or folders does the project have? Add each one with a role and a pack."},
    {"key": "tracker.type", "type": "choice", "choices": ["jira", "github", "gitlab", "manual"],
     "prompt": "Where do tickets come from?"},
    {"key": "vcs.type", "type": "choice", "choices": ["github", "gitlab", "none"], "prompt": "Which git host?"},
    {"key": "vcs.handoff", "type": "choice", "choices": ["local", "push", "pr"],
     "prompt": "What happens at the end of a ticket? local = commits stay local, push = push the branch after you confirm, pr = also open a pull or merge request after you confirm.",
     "when": _is("vcs.type", "github", "gitlab")},
    {"key": "branching.strategy", "type": "choice", "choices": list(STRATEGIES), "prompt": "How is the base branch chosen? " + " ".join(
        "%s: %s" % (k, v) for k, v in STRATEGIES.items())},
    {"key": "branching.base", "type": "text", "prompt": "Name of the base branch?", "when": _is("branching.strategy", "fixed", "trunk")},
    {"key": "branching.field", "type": "text", "prompt": "Which ticket field holds the target (for example fixVersion, milestone)?",
     "when": _is("branching.strategy", "ticket-field")},
    {"key": "branching.base_template", "type": "text", "suggest": "{value}",
     "prompt": "How does the field value become a branch name? Use {value}, for example release/{value}.",
     "when": _is("branching.strategy", "ticket-field")},
    {"key": "branching.develop", "type": "text", "prompt": "Name of the develop branch?", "when": _is("branching.strategy", "gitflow")},
    {"key": "branching.main", "type": "text", "prompt": "Name of the main branch (hotfix base)?", "when": _is("branching.strategy", "gitflow")},
    {"key": "branching.release_pattern", "type": "text", "suggest": "release/*",
     "prompt": "Pattern for release branches?", "when": _is("branching.strategy", "release-branch")},
    {"key": "branching.feature_template", "type": "text", "suggest": "feature/{key}",
     "prompt": "Name template for the working branch? Placeholders: {key}, {slug}."},
    {"key": "commit.format", "type": "choice", "choices": ["conventional", "template", "free"],
     "prompt": "Commit message format?"},
    {"key": "commit.template", "type": "text", "suggest": "{type}({module}): {summary} [{key}]",
     "prompt": "Commit template. Placeholders: {type}, {module}, {summary}, {key}.", "when": _is("commit.format", "template")},
    {"key": "kb.mode", "type": "choice", "choices": ["in-repo", "separate-repo"],
     "prompt": "Where does the knowledge base live? in-repo = a folder inside one of your repositories, committed with the code. separate-repo = its own git repository with its own remote, pulled at the start and pushed at the end of every ticket (only the knowledge base is ever pushed automatically)."},
    {"key": "kb.repo", "type": "choice", "choices": lambda cfg: [r["name"] for r in cfg.get("repos", [])],
     "prompt": "Which repository holds the knowledge base folder?", "when": _is("kb.mode", "in-repo")},
    {"key": "kb.path", "type": "text",
     "prompt": lambda cfg: "Folder of the knowledge base, relative to the project root, inside the repository's own folder." if get(cfg, "kb.mode") == "in-repo"
     else "Local folder for the knowledge base repository, relative to the project root (it is created or cloned there).",
     "suggest": lambda cfg: (_repo_path(cfg, get(cfg, "kb.repo")) + "/docs/kb") if get(cfg, "kb.mode") == "in-repo" else "../" + str(get(cfg, "project.name", "project")) + "-knowledge"},
    {"key": "kb.remote", "type": "text", "prompt": "Git remote URL of the knowledge base repository. Type none if you will add it later; nothing is pushed until you do.",
     "when": _is("kb.mode", "separate-repo")},
    {"key": "kb.write_policy", "type": "choice", "choices": ["ticket-keyed", "lead-curated", "open"],
     "prompt": "Who may write to shared knowledge files? ticket-keyed = agents write only files named after their ticket or topic, lead-curated = agents propose and a lead merges, open = agents may edit any file."},
    {"key": "index.provider", "type": "choice", "choices": ["regex", "ctags", "none"],
     "prompt": "How should the code map be built? regex = built in, no install, approximate; ctags = needs universal-ctags, more languages; none = no code map."},
    {"key": "tests.e2e", "type": "choice", "choices": ["playwright", "none"], "prompt": "End-to-end test tool?"},
    {"key": "tests.dir", "type": "text", "suggest": "e2e", "prompt": "Folder for the end-to-end tests?", "when": _is("tests.e2e", "playwright")},
]

ROLES = ["backend", "frontend", "schema", "library", "infra", "other"]
BASE_CHOICES = {q["key"]: q["choices"] for q in QUESTIONS if q["type"] == "choice" and not callable(q["choices"])}


def resolve(q, cfg):
    out = {k: v for k, v in q.items() if k != "when"}
    for k in ("choices", "suggest", "prompt"):
        if callable(out.get(k)):
            out[k] = out[k](cfg)
    return out


def kb_dir(root, cfg):
    p = get(cfg, "kb.path")
    if not p:
        return None
    pp = Path(p)
    return pp if pp.is_absolute() else (Path(root) / pp).resolve()


class NeedsInput(Exception):
    pass


def find_root(start=None):
    p = Path(start or os.environ.get("DEVRAIL_PROJECT") or os.getcwd()).resolve()
    for d in [p] + list(p.parents):
        if (d / CONFIG_DIR / CONFIG_FILE).is_file():
            return d
    return None


def config_path(root=None):
    base = Path(root) if root else Path(os.environ.get("DEVRAIL_PROJECT") or os.getcwd()).resolve()
    return base / CONFIG_DIR / CONFIG_FILE


def load(root=None):
    r = Path(root) if root else find_root()
    cfg = {}
    if r:
        f = r / CONFIG_DIR / CONFIG_FILE
        try:
            cfg = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        local = r / CONFIG_DIR / LOCAL_FILE
        if local.is_file():
            try:
                cfg = merge(cfg, json.loads(local.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
    return cfg


def load_raw(root=None):
    r = Path(root) if root else find_root()
    if not r:
        return {}
    try:
        return json.loads((r / CONFIG_DIR / CONFIG_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def get(cfg, key, default=None):
    cur = cfg
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def put(cfg, key, value):
    cur = cfg
    parts = key.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def save(cfg, root=None):
    f = config_path(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(cfg, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    gi = f.parent / ".gitignore"
    if not gi.exists():
        gi.write_text(LOCAL_FILE + "\n", encoding="utf-8")


def is_set(cfg, q):
    v = get(cfg, q["key"])
    if q["type"] == "repos":
        return isinstance(v, list) and len(v) > 0
    return v not in (None, "")


def applicable(cfg):
    return [q for q in QUESTIONS if q.get("when", _always)(cfg)]


def pending(cfg):
    return [q for q in applicable(cfg) if not is_set(cfg, q)]


def validate(key, value, cfg=None):
    cfg = cfg or {}
    if key == "kb.repo" and value not in [r["name"] for r in cfg.get("repos", [])]:
        raise ValueError("kb.repo must be one of the repositories you added")
    if key == "kb.path" and get(cfg, "kb.mode") == "in-repo" and get(cfg, "kb.repo"):
        rp = _repo_path(cfg, get(cfg, "kb.repo"))
        norm = os.path.normpath(str(value))
        if rp != "." and not (norm == os.path.normpath(rp) or norm.startswith(os.path.normpath(rp) + os.sep)):
            raise ValueError("kb.path must be inside the repository folder '%s'" % rp)
    ch = BASE_CHOICES.get(key)
    if ch is not None and value not in ch:
        raise ValueError("%s must be one of: %s" % (key, ", ".join(ch)))
    if key == "branching.feature_template" and "{key}" not in str(value):
        raise ValueError("branching.feature_template must contain {key}")
    if key == "branching.base_template" and "{value}" not in str(value):
        raise ValueError("branching.base_template must contain {value}")
    if key == "commit.template" and "{summary}" not in str(value):
        raise ValueError("commit.template must contain {summary}")


def parse_value(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def natural_key(s):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]


def remote_branches(repo):
    out = subprocess.run(["git", "-C", repo, "branch", "-r", "--format=%(refname:short)"], capture_output=True, text=True)
    names = []
    for line in out.stdout.splitlines():
        line = line.strip()
        if "/" in line and not line.endswith("/HEAD"):
            names.append(line.split("/", 1)[1])
    return names


def resolve_base(cfg, field_value=None, ticket_type=None, labels=None, repo="."):
    s = get(cfg, "branching.strategy")
    if not s:
        raise NeedsInput("branching.strategy is not set: run /devrail:setup")
    if s in ("fixed", "trunk"):
        return get(cfg, "branching.base")
    if s == "ticket-field":
        v = field_value
        if isinstance(v, list):
            v = v[0] if v else None
        if not v:
            raise NeedsInput("the ticket has no %s value: ask the developer for the base branch" % get(cfg, "branching.field", "target"))
        return get(cfg, "branching.base_template", "{value}").format(value=v)
    if s == "gitflow":
        hot = (ticket_type or "").lower() == "hotfix" or "hotfix" in [l.lower() for l in (labels or [])]
        return get(cfg, "branching.main") if hot else get(cfg, "branching.develop")
    if s == "release-branch":
        pat = get(cfg, "branching.release_pattern")
        found = sorted([b for b in remote_branches(repo) if fnmatch.fnmatch(b, pat)], key=natural_key)
        if not found:
            raise NeedsInput("no remote branch matches %s: ask the developer for the base branch" % pat)
        return found[-1]
    raise NeedsInput("strategy 'ask': ask the developer for the base branch")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:40]


def branch_name(cfg, key, slug=""):
    t = get(cfg, "branching.feature_template")
    if not t:
        raise NeedsInput("branching.feature_template is not set: run /devrail:setup")
    return t.format(key=key, slug=slugify(slug))


CONVENTIONAL = re.compile(r"^(feat|fix|refactor|perf|test|docs|style|build|ci|chore|revert)(\([^)]+\))?!?: \S.*")


def commit_ok(cfg, msg):
    fmt = get(cfg, "commit.format")
    if not fmt:
        raise NeedsInput("commit.format is not set: run /devrail:setup")
    first = msg.splitlines()[0] if msg else ""
    if fmt == "free":
        return bool(first.strip())
    if fmt == "conventional":
        return bool(CONVENTIONAL.match(first))
    tpl = get(cfg, "commit.template", "")
    rx = re.escape(tpl)
    for name in ("type", "module", "summary", "key"):
        rx = rx.replace(re.escape("{%s}" % name), "(?P<%s>.+?)" % name)
    return bool(re.match("^" + rx + "$", first))


def status_lines(cfg):
    lines = []
    for q in applicable(cfg):
        v = get(cfg, q["key"])
        if is_set(cfg, q):
            shown = ", ".join("%s(%s,%s)" % (r.get("name"), r.get("role"), r.get("pack")) for r in v) if q["type"] == "repos" else v
            lines.append("  ok          %-28s %s" % (q["key"], shown))
        else:
            lines.append("  PLEASE SET  %-28s run /devrail:setup" % q["key"])
    return lines


SKIP_DIRS = {"node_modules", "vendor", ".git", "bin", "obj", "dist", "build", "target", "__pycache__", ".venv", "venv", ".devrail", "storage"}
PACK_DIR = Path(__file__).resolve().parent.parent / "packs"


def available_packs(root=None):
    names = set()
    for base in [PACK_DIR] + ([Path(root) / CONFIG_DIR / "packs"] if root else []):
        if base.is_dir():
            names.update(d.name for d in base.iterdir() if d.is_dir())
    return sorted(names)


def detect(top, depth=3):
    """Find candidate repositories or projects below top, with a suggested pack."""
    found = []
    top = Path(top).resolve()

    def markers(d, files):
        m = []
        if "composer.json" in files and "artisan" in files:
            m.append(("laravel", "backend"))
        if "angular.json" in files or "nx.json" in files:
            m.append(("angular", "frontend"))
        if any(f.endswith(".sln") for f in files):
            m.append(("dotnet", "backend"))
        elif any(f.endswith(".csproj") for f in files):
            m.append(("dotnet", "backend"))
        if "pom.xml" in files or "build.gradle" in files or "build.gradle.kts" in files:
            m.append(("spring", "backend"))
        if "pyproject.toml" in files or "requirements.txt" in files or "manage.py" in files:
            m.append(("python", "backend"))
        if "package.json" in files and not any(k == "angular" for k, _ in m):
            m.append(("node", "other"))
        return m

    def walk(d, level):
        try:
            entries = sorted(os.listdir(str(d)))
        except OSError:
            return
        files = [e for e in entries if (d / e).is_file()]
        for kind, role in markers(d, files):
            rel = os.path.relpath(str(d), str(top)) or "."
            if any(f["pack_hint"] == kind and (rel == f["path"] or rel.startswith(f["path"] + os.sep)) for f in found):
                continue
            found.append({"path": rel, "pack_hint": kind, "role": role, "is_git": (d / ".git").exists(), "name": (d.name if rel != "." else top.name)})
        if level >= depth:
            return
        for e in entries:
            c = d / e
            if c.is_dir() and e not in SKIP_DIRS and not e.startswith("."):
                walk(c, level + 1)

    walk(top, 0)
    packs = available_packs(top)
    for f in found:
        f["pack"] = f["pack_hint"] if f["pack_hint"] in packs else "none"
        f["pack_available"] = f["pack_hint"] in packs
    return found


def ask(prompt, choices=None, suggest=None):
    print("\n" + prompt)
    if choices:
        for i, c in enumerate(choices, 1):
            print("  %d) %s" % (i, c))
    if suggest:
        print("  suggestion: %s (type ! to use it, or type your own)" % suggest)
    while True:
        raw = input("> ").strip()
        if choices:
            if raw.isdigit() and 1 <= int(raw) <= len(choices):
                return choices[int(raw) - 1]
            if raw in choices:
                return raw
            print("  choose a number or a name from the list")
        elif raw == "!" and suggest:
            return suggest
        elif raw:
            return raw
        else:
            print("  this has no default: please enter a value")


def wizard(root):
    cfg = load_raw(root)
    print("devrail setup. Every answer is saved at once; stop any time and run it again to continue.")
    while True:
        todo = pending(cfg)
        if not todo:
            break
        q = resolve(todo[0], cfg)
        if q["type"] == "repos":
            repos = []
            base = Path(root) if root else Path(os.environ.get("DEVRAIL_PROJECT") or os.getcwd()).resolve()
            print("\n" + q["prompt"])
            for c in detect(base):
                print("  found: %s (%s, suggested pack %s)" % (c["path"], c["role"], c["pack"]))
                if ask("Use it as a repository?", ["yes", "no"]) == "yes":
                    name = ask("Repository name?", None, c["name"])
                    role = ask("Role?", ROLES)
                    pack = ask("Pack?", None, c["pack"])
                    repos.append({"name": name, "path": c["path"], "role": role, "pack": pack})
            while not repos or ask("Add another repository by hand?", ["yes", "no"]) == "yes":
                name = ask("Repository name?")
                path = ask("Path relative to the project root?")
                role = ask("Role?", ROLES)
                pack = ask("Pack (a pack name, or none)?")
                repos.append({"name": name, "path": path, "role": role, "pack": pack})
            put(cfg, "repos", repos)
        else:
            while True:
                v = ask(q["prompt"], q.get("choices"), q.get("suggest"))
                try:
                    validate(q["key"], v, cfg)
                    break
                except ValueError as e:
                    print("  " + str(e))
            put(cfg, q["key"], v)
        save(cfg, root)
    print("\nAll required settings are set.")
    try:
        import kb_sync
        print(kb_sync.init(Path(root) if root else Path(os.environ.get("DEVRAIL_PROJECT") or os.getcwd()).resolve(), load(root)))
    except Exception as e:
        print("knowledge base not created: %s" % e)
    print("Next: run /devrail:setup in Claude Code to describe the project (architecture, rules), or just start a ticket.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="devrail.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("check")
    n = sub.add_parser("next"); n.add_argument("--json", action="store_true")
    s = sub.add_parser("set"); s.add_argument("key"); s.add_argument("value")
    g = sub.add_parser("get"); g.add_argument("key")
    r = sub.add_parser("add-repo")
    for a in ("name", "path", "role", "pack"):
        r.add_argument("--" + a, required=True)
    sub.add_parser("setup")
    dt = sub.add_parser("detect"); dt.add_argument("--depth", type=int, default=3)
    b = sub.add_parser("base-branch")
    b.add_argument("--field"); b.add_argument("--type"); b.add_argument("--label", action="append", default=[]); b.add_argument("--repo", default=".")
    bn = sub.add_parser("branch-name"); bn.add_argument("--key", required=True); bn.add_argument("--slug", default="")
    cc = sub.add_parser("commit-check"); cc.add_argument("message")
    args = ap.parse_args(argv)

    root = find_root()
    cfg = load(root)
    try:
        if args.cmd == "status":
            print("devrail settings" + ("" if root else " (no %s/%s yet)" % (CONFIG_DIR, CONFIG_FILE)))
            print("\n".join(status_lines(cfg)))
        elif args.cmd == "check":
            todo = pending(cfg)
            if todo:
                print("devrail: %d setting(s) not set. Please set them with /devrail:setup:" % len(todo), file=sys.stderr)
                for q in todo:
                    print("  PLEASE SET  " + q["key"], file=sys.stderr)
                return 1
        elif args.cmd == "next":
            todo = pending(cfg)
            if not todo:
                print(json.dumps({"done": True}) if args.json else "all set")
            else:
                q = resolve(todo[0], cfg)
                print(json.dumps(q) if args.json else "%s: %s" % (q["key"], q["prompt"]))
        elif args.cmd == "set":
            v = parse_value(args.value)
            validate(args.key, v, cfg)
            base = load_raw(root)
            put(base, args.key, v)
            save(base, root)
            print("set %s" % args.key)
        elif args.cmd == "get":
            v = get(cfg, args.key)
            if v is None:
                print("PLEASE SET %s (run /devrail:setup)" % args.key, file=sys.stderr)
                return 1
            print(v if isinstance(v, str) else json.dumps(v))
        elif args.cmd == "add-repo":
            if args.role not in ROLES:
                raise ValueError("role must be one of: " + ", ".join(ROLES))
            base = load_raw(root)
            repos = [x for x in base.get("repos", []) if x.get("name") != args.name]
            repos.append({"name": args.name, "path": args.path, "role": args.role, "pack": args.pack})
            base["repos"] = repos
            save(base, root)
            print("added repo %s" % args.name)
        elif args.cmd == "setup":
            try:
                return wizard(root)
            except (EOFError, KeyboardInterrupt):
                print("\nStopped. Your answers so far are saved; run setup again to continue.")
                return 1
        elif args.cmd == "detect":
            base = root or Path(os.environ.get("DEVRAIL_PROJECT") or os.getcwd()).resolve()
            print(json.dumps(detect(base, args.depth), indent=2))
        elif args.cmd == "base-branch":
            print(resolve_base(cfg, args.field, args.type, args.label, args.repo))
        elif args.cmd == "branch-name":
            print(branch_name(cfg, args.key, args.slug))
        elif args.cmd == "commit-check":
            ok = commit_ok(cfg, args.message)
            print("ok" if ok else "commit message does not match the configured format")
            return 0 if ok else 1
    except NeedsInput as e:
        print("NEEDS INPUT: %s" % e, file=sys.stderr)
        return 3
    except ValueError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
