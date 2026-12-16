#!/usr/bin/env python3
"""Code map: symbols and reference edges for any repo, stored in SQLite. Standard library only.
"uses" edges are kept only for types that exist in the indexed repos; use --full to refresh them after many new types.
Built from a git ref (default HEAD) so the working tree and branch checkout do not matter; incremental by blob sha.
Provider comes from index.provider in .devrail/project.json (regex | ctags | none). No default: unset means "please set".

  devrail_index.py build [--ref REF] [--repo NAME ...] [--full]
  devrail_index.py sym TEXT            symbols whose name contains TEXT
  devrail_index.py outline PATH        symbols of files whose path contains PATH
  devrail_index.py uses NAME           files that mention type NAME
  devrail_index.py extends NAME        subclasses and implementers
  devrail_index.py status

The regex provider is for navigation, not exact call graphs. Every answer says which provider produced it."""
import argparse
import json
import re
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import devrail  # noqa: E402

SKIP = ("vendor/", "node_modules/", "dist/", "bin/", "obj/", "storage/", ".min.", ".d.ts", "/migrations/", "/Migrations/")
MAX_BYTES = 400000
EXT = {".php": "php", ".ts": "ts", ".tsx": "ts", ".cs": "cs", ".java": "java", ".py": "py", ".kt": "java"}

PATTERNS = {
    "php": (re.compile(r"^[ \t]*(?:(?:abstract|final|readonly)\s+)*(class|interface|trait|enum)\s+(\w+)(?:\s+extends\s+([\w\\]+))?(?:\s+implements\s+([\w\\, ]+))?", re.M),
            re.compile(r"^[ \t]*(?:(?:public|protected|private|static|abstract|final)\s+)*function\s+&?(\w+)\s*\(", re.M)),
    "ts": (re.compile(r"^[ \t]*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?(class|interface|enum)\s+(\w+)(?:<[^>{]*>)?(?:\s+extends\s+([\w.]+))?(?:\s+implements\s+([\w., ]+))?", re.M),
           re.compile(r"^[ \t]+(?:(?:public|private|protected|static|async|readonly)\s+)*(\w+)\s*(?:<[^>]*>)?\([^)]*\)\s*(?::\s*[^{;=]+)?\{", re.M)),
    "cs": (re.compile(r"^[ \t]*(?:\[[^\]]*\]\s*)*(?:(?:public|internal|protected|private|static|abstract|sealed|partial|readonly|unsafe)\s+)*(class|interface|struct|record|enum)\s+(\w+)(?:<[^>{]*>)?(?:\s*:\s*([\w.<>, ]+?))?\s*(?:where\b[^{]*)?(?:\{|$|\()", re.M),
           re.compile(r"^[ \t]*(?:(?:public|internal|protected|private|static|virtual|override|abstract|async|sealed)\s+)+[\w<>\[\]?,. ]+?\s+(\w+)\s*(?:<[^>]*>)?\(", re.M)),
    "java": (re.compile(r"^[ \t]*(?:(?:public|protected|private|static|abstract|final)\s+)*(class|interface|enum|record)\s+(\w+)(?:<[^>{]*>)?(?:\s+extends\s+([\w.]+))?(?:\s+implements\s+([\w., ]+))?", re.M),
             re.compile(r"^[ \t]*(?:(?:public|protected|private|static|abstract|final|synchronized)\s+)+[\w<>\[\]?,. ]+?\s+(\w+)\s*\(", re.M)),
    "py": (re.compile(r"^(class)\s+(\w+)(?:\(([^)]*)\))?", re.M),
           re.compile(r"^[ \t]*(?:async\s+)?def\s+(\w+)\s*\(", re.M)),
}
TYPE_REF = re.compile(r"\b([A-Z][A-Za-z0-9_]{2,})\b")
NOISE = {"String", "Int32", "Task", "List", "Dictionary", "Object", "Exception", "Array", "Boolean", "Number", "Promise", "Observable", "Date",
         "True", "False", "None", "Null", "Error", "Map", "Set", "Optional", "Collection", "Request", "Response", "Route", "Log"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS files(repo TEXT, path TEXT, sha TEXT, lang TEXT, PRIMARY KEY(repo,path));
CREATE TABLE IF NOT EXISTS symbols(repo TEXT, path TEXT, kind TEXT, name TEXT, parent TEXT, line INT);
CREATE TABLE IF NOT EXISTS edges(repo TEXT, path TEXT, kind TEXT, src TEXT, dst TEXT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE INDEX IF NOT EXISTS i_sym ON symbols(name); CREATE INDEX IF NOT EXISTS i_edge ON edges(dst,kind);
CREATE INDEX IF NOT EXISTS i_sym_path ON symbols(repo,path); CREATE INDEX IF NOT EXISTS i_edge_path ON edges(repo,path);
"""


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def parse_regex(lang, text):
    syms, edges = [], []
    tp, fp = PATTERNS[lang]
    types = []
    for m in tp.finditer(text):
        kind, name = m.group(1), m.group(2)
        syms.append((kind, name, None, line_of(text, m.start())))
        types.append((m.start(), name))
        base = m.group(3) if m.lastindex and m.lastindex >= 3 else None
        impl = m.group(4) if m.lastindex and m.lastindex >= 4 else None
        for part in re.split(r"[,\s]+", ((base or "") + "," + (impl or "")).strip(",")):
            part = re.sub(r"<.*", "", part).split(".")[-1].split("\\")[-1]
            if part and part[0].isupper() or (lang == "py" and part and part not in ("object",)):
                edges.append(("extends", name, part))
    for m in fp.finditer(text):
        owner = None
        for pos, n in types:
            if pos <= m.start():
                owner = n
        if m.group(1) not in ("if", "for", "while", "switch", "catch", "return", "constructor", "using", "lock", "foreach"):
            syms.append(("method", m.group(1), owner, line_of(text, m.start())))
    seen = {s[1] for s in syms}
    for ref in set(TYPE_REF.findall(text)):
        if ref not in NOISE and ref not in seen:
            edges.append(("uses", "", ref))
    return syms, edges


def parse_ctags(path, text):
    exe = shutil.which("universal-ctags") or shutil.which("ctags")
    if not exe:
        raise RuntimeError("index.provider is ctags but universal-ctags is not installed")
    out = subprocess.run([exe, "--output-format=json", "--fields=+nKs", "-f", "-", "--stdin-filename=" + path],
                         input=text, capture_output=True, text=True)
    syms = []
    for line in out.stdout.splitlines():
        try:
            t = json.loads(line)
        except ValueError:
            continue
        syms.append((t.get("kind", "symbol"), t.get("name"), t.get("scope"), t.get("line", 0)))
    return syms, []


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo)] + list(args), capture_output=True, text=True, check=True).stdout


class BlobReader:
    def __init__(self, repo):
        self.p = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def read(self, sha):
        self.p.stdin.write((sha + "\n").encode())
        self.p.stdin.flush()
        head = self.p.stdout.readline().split()
        if len(head) < 3 or head[1] != b"blob":
            return ""
        size = int(head[2])
        data = self.p.stdout.read(size)
        self.p.stdout.read(1)
        return data[:MAX_BYTES].decode("utf-8", "ignore")

    def close(self):
        self.p.stdin.close()
        self.p.stdout.close()
        self.p.wait()


def db_path(root):
    return root / devrail.CONFIG_DIR / "index" / "codemap.db"


def provider(cfg):
    p = devrail.get(cfg, "index.provider")
    if not p:
        print("PLEASE SET index.provider (run /devrail:setup)", file=sys.stderr)
        sys.exit(1)
    return p


def build(root, cfg, ref, only, full=False):
    prov = provider(cfg)
    if prov == "none":
        print("index.provider is none: nothing to build")
        return
    dbf = db_path(root)
    if full and dbf.is_file():
        dbf.unlink()
    dbf.parent.mkdir(parents=True, exist_ok=True)
    (dbf.parent / ".gitignore").write_text("*\n", encoding="utf-8")
    db = sqlite3.connect(str(dbf))
    db.executescript(SCHEMA)
    total = changed = 0
    for repo in cfg.get("repos", []):
        if only and repo["name"] not in only:
            continue
        rp = (root / repo["path"]).resolve()
        try:
            tree = git(rp, "ls-tree", "-r", ref).splitlines()
        except subprocess.CalledProcessError:
            print("skip %s: no git ref %s at %s" % (repo["name"], ref, rp), file=sys.stderr)
            continue
        old = dict(((p), s) for p, s in db.execute("SELECT path,sha FROM files WHERE repo=?", (repo["name"],)))
        live = set()
        blobs = BlobReader(rp)
        for line in tree:
            meta, path = line.split("\t", 1)
            sha = meta.split()[2]
            lang = EXT.get(Path(path).suffix)
            if not lang or any(s in path for s in SKIP):
                continue
            live.add(path)
            total += 1
            if old.get(path) == sha:
                continue
            text = blobs.read(sha)
            syms, edges = parse_ctags(path, text) if prov == "ctags" else parse_regex(lang, text)
            if path in old:
                for t in ("symbols", "edges"):
                    db.execute("DELETE FROM %s WHERE repo=? AND path=?" % t, (repo["name"], path))
            db.executemany("INSERT INTO symbols VALUES(?,?,?,?,?,?)", [(repo["name"], path, k, n, p, l) for k, n, p, l in syms])
            db.executemany("INSERT INTO edges VALUES(?,?,?,?,?)", [(repo["name"], path, k, s, d) for k, s, d in edges])
            db.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?)", (repo["name"], path, sha, lang))
            changed += 1
        blobs.close()
        for path in set(old) - live:
            for t in ("files", "symbols", "edges"):
                db.execute("DELETE FROM %s WHERE repo=? AND path=?" % t, (repo["name"], path))
    db.execute("DELETE FROM edges WHERE kind='uses' AND dst NOT IN (SELECT name FROM symbols WHERE kind != 'method')")
    db.execute("INSERT OR REPLACE INTO meta VALUES('provider',?)", (prov,))
    db.execute("INSERT OR REPLACE INTO meta VALUES('ref',?)", (ref,))
    db.commit()
    db.execute("VACUUM")
    print("indexed %d files (%d changed) with provider %s at %s" % (total, changed, prov, ref))


def query(root, kind, arg):
    dbf = db_path(root)
    if not dbf.is_file():
        print("no code map yet: run devrail_index.py build", file=sys.stderr)
        sys.exit(1)
    db = sqlite3.connect(str(dbf))
    prov = (db.execute("SELECT v FROM meta WHERE k='provider'").fetchone() or ["?"])[0]
    print("# provider: %s (approximate: verify by reading the file before relying on it)" % prov)
    if kind == "sym":
        rows = db.execute("SELECT repo,path,line,kind,name,parent FROM symbols WHERE name LIKE ? ORDER BY name LIMIT 60", ("%" + arg + "%",))
        for r, p, l, k, n, par in rows:
            print("%s:%s:%s  %s %s%s" % (r, p, l, k, (par + "::") if par else "", n))
    elif kind == "outline":
        for r, p, l, k, n, par in db.execute("SELECT repo,path,line,kind,name,parent FROM symbols WHERE path LIKE ? ORDER BY path,line LIMIT 200", ("%" + arg + "%",)):
            print("%s:%s:%s  %s %s%s" % (r, p, l, k, (par + "::") if par else "", n))
    elif kind in ("uses", "extends"):
        k = "uses" if kind == "uses" else "extends"
        for r, p, s in db.execute("SELECT DISTINCT repo,path,src FROM edges WHERE kind=? AND dst=? ORDER BY path LIMIT 100", (k, arg)):
            print("%s:%s%s" % (r, p, ("  " + s) if s else ""))
    elif kind == "status":
        for k, v in db.execute("SELECT k,v FROM meta"):
            print("%s: %s" % (k, v))
        print("files: %d  symbols: %d" % (db.execute("SELECT count(*) FROM files").fetchone()[0], db.execute("SELECT count(*) FROM symbols").fetchone()[0]))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build"); b.add_argument("--ref", default="HEAD"); b.add_argument("--repo", action="append"); b.add_argument("--full", action="store_true", help="rebuild from scratch (needed to see references to types added since the last build)")
    for c in ("sym", "outline", "uses", "extends"):
        sub.add_parser(c).add_argument("arg")
    sub.add_parser("status")
    a = ap.parse_args()
    root = devrail.find_root()
    if not root:
        print("not a devrail project: run /devrail:setup", file=sys.stderr)
        return 1
    cfg = devrail.load(root)
    if a.cmd == "build":
        build(root, cfg, a.ref, a.repo, a.full)
    else:
        provider(cfg)
        query(root, a.cmd, getattr(a, "arg", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
