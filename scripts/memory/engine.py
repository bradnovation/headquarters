"""engine.py - the index behind memory.py. Standard library only.
# file-class: DOCTRINE

The plain files stay the record. This builds a disposable index over them AND
over every committed version of them, so each passage knows when it first
appeared, when it stopped being true, and what replaced it. Delete the index
at any time; it is rebuilt from the files.

vault/ is never read (gate G5). Git is only ever run against the repository
this file is pointed at (gate G2). Nothing here touches the network.
"""
import json, math, os, re, sqlite3, subprocess, hashlib, difflib
from datetime import datetime, timezone

VERSION = 12
TEXT_EXT = {".md", ".yml", ".yaml", ".json", ".py", ".sh", ".js", ".txt", ""}
# vault: G5. scripts/memory: the tool must not cite itself as the record.
SKIP = ("vault/", ".git/", ".memory/", "node_modules/", "scripts/memory/")
MAX_BYTES = 2_000_000

# --------------------------------------------------------------- text -> terms
STOP = set("""a an and are as at be been but by can could did do does for from had has have how i if in into is it its
me my no not of on or our out s so than that the their them then there these they this those to up us was we were what
when where which who whom why will with would you your about any ever just should t re""".split())
# Business words an owner uses -> the words a record uses. Symmetric groups.
SYN = [g.split() for g in """price cost rate fee charge multiple pricier expensive
spend spending budget money
cap limit ceiling maximum max
ruling rule decision decide decided ruled
promise commit guarantee pledge commitment
model tier
agent subagent worker helper fan-out fleet spawn
job mission task
lawyer legal counsel attorney
customer client buyer account
email outbound send message
deploy ship release publish
delete remove erase
private confidential sensitive secret
schedule daemon cron background recurring timer automatic heartbeat unattended
meeting convene
close end finish seal
pause park idle
start open begin arm launch
stop halt disarm
contribution contribute improvement pull
review check audit verify
country state jurisdiction governing
hire convene nest spawn
error fail failure
boss owner operator founder
staff seat role
effort thinking
default standard
transcript recording call
ask question
allow permit permission may
forecast projection projected estimate expect
actual real
remember memory record
word wording term phrase
weekly week
vault locked
folder directory""".splitlines()]

def stem(w):
    if len(w) > 4:
        for a, b in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("edly", ""), ("ed", ""), ("ly", ""), ("es", "e"), ("s", "")):
            if w.endswith(a) and len(w) - len(a) >= 3 and not w.endswith("ss"):
                w = w[: len(w) - len(a)] + b
                break
        if len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiouls":
            w = w[:-1]
        if len(w) > 4 and w.endswith("e"):
            w = w[:-1]
    return w

TOK = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")
VER = re.compile(r"(?<![0-9-])([0-9]{1,2})-([0-9]{1,2})(?![0-9-])")   # opus-5-6 and Opus 5.6 are one name
def terms(s):
    return [stem(w) for w in TOK.findall(VER.sub(r"\1.\2", s.lower())) if w not in STOP]

SYNMAP = {}
for g in SYN:
    st = [stem(w) for w in g]
    for w in st:
        SYNMAP.setdefault(w, set()).update(x for x in st if x != w)

# ------------------------------------------------------------- file -> passages
HEAD = re.compile(r"^(#{1,6})\s+(.*)")
EXAMPLE_HEAD = re.compile(r"\bEXAMPLE\b\s*[-:(]|\bWORKED EXAMPLE\b")
PLACE = re.compile(r"\[(?:YYYY|[A-Z][A-Z0-9 /,;'-]{3,}|UNSET|DATE)[^\]]*\]|\(none recorded yet")
RULING = re.compile(r"^(R-\d+)\b\s*[-:]?\s*(.*?)(?:\((\d{4}-\d\d-\d\d)\))?\s*$")

def split_md(text):
    """Yield (line0, line1, trail, block). A block is a paragraph, one bullet, or one table row."""
    stack, buf, b0, fence, front = [], [], 0, False, False
    header = None
    lines = text.split("\n")
    out = []
    def flush(end):
        nonlocal buf
        body = "\n".join(buf).strip("\n")
        if body.strip() and not re.fullmatch(r"\s*<!--[^>]*-->\s*", body):
            out.append((b0, end, " > ".join(h for _, h in stack), body))
        buf = []
    for i, ln in enumerate(lines, 1):
        if i == 1 and ln.strip() == "---":
            front = True; continue
        if front:
            if ln.strip() == "---": front = False; flush(i - 1); continue
            if buf and not re.match(r"^\w[\w-]*:", ln): buf.append(ln)
            else:
                flush(i - 1); b0 = i; buf = [ln]
            continue
        if ln.lstrip().startswith("```"):
            fence = not fence
        h = None if fence else HEAD.match(ln)
        if h:
            flush(i - 1); header = None
            d = len(h.group(1))
            stack = [x for x in stack if x[0] < d] + [(d, h.group(2).strip())]
            continue
        s = ln.strip()
        if not fence and s.startswith("|"):
            if not (buf and buf[0].lstrip().startswith("|")): flush(i - 1)
            if set(s) <= set("|-: "): continue
            if header is None: header = s; continue
            flush(i - 1); b0 = i; buf = [ln]; flush(i)
            l0, l1, t, b = out[-1]; out[-1] = (l0, l1, (t + " > " if t else "") + header.strip("| "), b)
            continue
        if not s and not fence:
            flush(i - 1); header = None; continue
        if not fence and re.match(r"^(?:[-*]|\d+\.)\s+", ln):
            flush(i - 1)
        if not buf: b0 = i
        buf.append(ln)
        if len(buf) >= 30: flush(i)
    flush(len(lines))
    return out

def split_code(text):
    out, buf, b0 = [], [], 0
    lines = text.split("\n")
    for i, ln in enumerate(lines + [""], 1):
        if not ln.strip() or ln.strip() == "#" or len(buf) >= 14:
            if "".join(buf).strip():
                out.append((b0, i - 1, "", "\n".join(buf)))
            buf = [] if (not ln.strip() or ln.strip() == "#") else [ln]
            b0 = i; continue
        if not buf: b0 = i
        buf.append(ln)
        if re.match(r"^\s*[\]})]+,?;?\s*$", ln) and len(buf) > 2:   # one entry of a table of data
            out.append((b0, i, "", "\n".join(buf))); buf = []
    return out

def passages(path, text):
    md = path.endswith(".md")
    raw = split_md(text) if md else split_code(text)
    ex_from = None
    in_ex = path.startswith("examples/") and not path.startswith("examples/settings/") or "/templates/" in path
    if md and not in_ex:
        for i, ln in enumerate(text.split("\n"), 1):
            h = HEAD.match(ln)
            if h and EXAMPLE_HEAD.search(h.group(2)): ex_from = i; break
    res, seen = [], {}
    for l0, l1, trail, body in raw:
        kind, edate = "text", None
        leaf = trail.split(" > ")
        for seg in leaf:
            m = RULING.match(seg)
            if m: kind = "ruling"; edate = m.group(3)
        if not edate:
            m = re.search(r"\b(20\d\d-\d\d-\d\d)\b", trail)
            edate = m.group(1) if m else None
        flag = "example" if in_ex or (ex_from and l0 > ex_from) else "template" if PLACE.search(body) else "live"
        if re.search(r"superseded by\s+R-\d+", body, re.I): flag = "superseded"
        norm = " ".join(body.split())
        key = hashlib.sha1((path + "\0" + flag + "\0" + trail + "\0" + norm).encode()).hexdigest()[:16]
        n = seen.get(key, 0); seen[key] = n + 1
        if n: key += f"-{n}"
        res.append(dict(key=key, l0=l0, l1=l1, trail=trail, text=body, kind=kind, edate=edate, flag=flag))
    # a superseded note marks the whole ruling, not only the line that carries it
    dead = {p["trail"] for p in res if p["flag"] == "superseded" and p["kind"] == "ruling"}
    for p in res:
        if p["trail"] in dead: p["flag"] = "superseded"
    return res

# ------------------------------------------------------------------ git walking
def git(root, *a, inp=None):
    return subprocess.run(["git", "-C", root, *a], input=inp, capture_output=True, check=True).stdout

def wanted(p):
    return not p.startswith(SKIP) and os.path.splitext(p)[1] in TEXT_EXT and "/." not in "/" + p.replace(".claude-plugin", "x")

def history(root, asof=None):
    """[(sha, date, [(path, blob or None)])], oldest first, along the first-parent line."""
    out = git(root, "log", "--first-parent", "-m", "--reverse", "--raw", "--no-renames", "--no-abbrev", "-z",
              "--date=format-local:%Y-%m-%d", "--format=%x01%H %cd").decode("utf8", "replace")
    commits = []
    for chunk in out.split("\x01")[1:]:
        parts = chunk.split("\0")
        sha, date = parts[0].strip().split(" ")
        files, i, rest = [], 0, [x.lstrip("\n") for x in parts[1:]]
        while i < len(rest) - 1:
            if rest[i].startswith(":"):
                f = rest[i].split(" ")
                if f[1] in ("100644", "100755") or f[4].startswith("D"):
                    files.append((rest[i + 1], None if f[4].startswith("D") else f[3]))
                i += 2
            else: i += 1
        commits.append((sha, date, files))
    return commits

def blobs(root, shas):
    if not shas: return {}
    raw = git(root, "cat-file", "--batch", inp=("\n".join(shas) + "\n").encode())
    res, i = {}, 0
    for s in shas:
        j = raw.index(b"\n", i); size = int(raw[i:j].split()[2])
        res[s] = raw[j + 1:j + 1 + size]; i = j + 2 + size
    return res

def stamp(root):
    """Changes whenever a commit lands or a file on disk differs from the last commit."""
    head = git(root, "rev-parse", "HEAD").decode().strip()
    st = git(root, "status", "--porcelain", "-uall").decode("utf8", "replace")
    bits = [str(VERSION), head]
    for ln in st.splitlines():
        p = ln[3:].strip('"').split(" -> ")[-1]; f = os.path.join(root, p)
        if wanted(p): bits.append(ln + (str(os.stat(f).st_mtime_ns) if os.path.exists(f) else "gone"))
    return hashlib.sha1("\n".join(bits).encode()).hexdigest()

def build(root, db):
    os.environ["TZ"] = "UTC"
    commits = history(root)
    need = sorted({b for _, _, fs in commits for p, b in fs if b and wanted(p)})
    data = blobs(root, need)
    tree, dead = {}, []          # path -> {key: passage}
    def apply(path, text, sha, date):
        old = tree.get(path, {}); new = {}
        for p in (passages(path, text) if text is not None else []):
            q = old.get(p["key"])
            if q: q.update(l0=p["l0"], l1=p["l1"], seen=sha); new[p["key"]] = q
            else: new[p["key"]] = dict(p, path=path, born=sha, bdate=date, seen=sha, died=None, ddate=None, prev=None, next=None)
        gone = [q for k, q in old.items() if k not in new]
        born = [p for k, p in new.items() if k not in old]
        for q in gone: q.update(died=sha, ddate=date); dead.append(q)
        pair(gone, born)
        tree[path] = new
    for sha, date, files in commits:
        gone_all = len(dead)
        for path, b in files:
            if not wanted(path): continue
            if b is None: apply(path, None, sha, date)
            elif len(data[b]) <= MAX_BYTES and b"\0" not in data[b][:4000]:
                apply(path, data[b].decode("utf8", "replace"), sha, date)
        # text that moved to another file in the same commit
        lost = [q for q in dead[gone_all:] if not q["next"] and len(q["text"]) > 60]
        if lost:
            fresh = {" ".join(p["text"].split()): p for t in tree.values() for p in t.values() if p["born"] == sha}
            for q in lost:
                p = fresh.get(" ".join(q["text"].split()))
                if p: q["next"] = p["key"]; p["prev"] = p["prev"] or q["key"]
    # what is on disk but not committed yet: real, and labelled so
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    st = git(root, "status", "--porcelain", "-uall", "-z").decode("utf8", "replace").split("\0")
    for ln in st:
        p = ln[3:]
        if not p or not wanted(p): continue
        f = os.path.join(root, p)
        if os.path.islink(f): continue
        if os.path.isfile(f):
            if os.path.getsize(f) <= MAX_BYTES:
                apply(p, open(f, encoding="utf8", errors="replace").read(), "disk", today)
        elif p in tree: apply(p, None, "disk", today)
    rows = [p for t in tree.values() for p in t.values()] + dead
    ids, uniq = {}, []
    for p in rows:                # a passage can die and be reborn with the same key
        k = p["key"] if p["key"] not in ids else p["key"] + "@" + p["born"][:7]
        p["id"] = k; ids[k] = 1; uniq.append(p)
    os.makedirs(os.path.dirname(db), exist_ok=True)
    tmp = db + f".{os.getpid()}.tmp"
    if os.path.exists(tmp): os.remove(tmp)
    c = sqlite3.connect(tmp)
    c.executescript("""create table p(n integer primary key,id text,path text,l0 int,l1 int,trail text,text text,kind text,
      edate text,flag text,born text,bdate text,seen text,died text,ddate text,prev text,next text,len int);
      create table t(term text primary key,df int,post text) without rowid; create table m(k text primary key,v text);""")
    inv, total = {}, 0
    for n, p in enumerate(uniq):
        tf = {}
        for w in terms(p["text"]): tf[w] = tf.get(w, 0) + 1
        for w in set(terms(p["trail"])): tf[w] = tf.get(w, 0) + 1.0
        for w in set(terms(re.sub(r"[/_.-]", " ", p["path"]))): tf[w] = tf.get(w, 0) + 0.5
        ln = sum(tf.values()); total += ln
        for w, v in tf.items(): inv.setdefault(w, []).append((n, v))
        c.execute("insert into p values(" + ",".join("?" * 18) + ")", (n, p["id"], p["path"], p["l0"], p["l1"], p["trail"], p["text"],
                  p["kind"], p["edate"], p["flag"], p["born"], p["bdate"], p["seen"], p["died"], p["ddate"], p["prev"], p["next"], ln))
    c.executemany("insert into t values(?,?,?)", ((w, len(v), json.dumps(v, separators=(",", ":"))) for w, v in inv.items()))
    c.execute("create index pi on p(id)"); c.execute("create index pp on p(path)")
    meta = dict(stamp=stamp(root), n=len(uniq), avg=total / max(1, len(uniq)), commits=len(commits),
                head=commits[-1][0] if commits else "", hdate=commits[-1][1] if commits else "", live=sum(1 for p in uniq if not p["died"]))
    c.executemany("insert into m values(?,?)", ((k, str(v)) for k, v in meta.items()))
    c.commit(); c.close(); os.replace(tmp, db)

def pair(gone, born):
    """Link each replaced passage to the one that took its place in the same file and commit."""
    if not gone or not born: return
    cand = []
    toks = {id(p): set(terms(p["text"])) for p in gone + born}
    for q in gone:
        for p in born:
            a, b = toks[id(q)], toks[id(p)]
            if not a or not b: continue
            s = len(a & b) / min(len(a), len(b)) * 0.5 + len(a & b) / len(a | b) * 0.5 + (0.08 if q["trail"] == p["trail"] else 0)
            if s >= 0.42: cand.append((s, id(q), id(p), q, p))
    used = set()
    for s, a, b, q, p in sorted(cand, key=lambda x: -x[0]):
        if a in used or b in used: continue
        used |= {a, b}; q["next"] = p["key"]; p["prev"] = q["key"]

# -------------------------------------------------------------------- searching
HIST = re.compile(r"\b(used to|previous\w*|before|earlier|former\w*|old|original\w*|chang\w+|history|was|were|first|when did|since when|until)\b", re.I)
EXQ = re.compile(r"\b(example|sample|worked|fictional|demo|template|skeleton)\b", re.I)

SECT = 0.5   # chosen on the open practice set, never on a sealed one
def score(get, meta, rowof, queries, asof=None, k=8):
    """BM25 with weighted synonyms, one ranking per phrasing, fused. Ported line for line to the page's engine.js."""
    N, avg = float(meta["n"]), float(meta["avg"])
    fused, cover = {}, {}
    for q in queries:
        qt = list(dict.fromkeys(terms(q)))
        hist, exq = bool(HIST.search(q)), bool(EXQ.search(q))
        want = {}
        for w in qt: want[w] = (1.0, w)
        for w in qt:
            for s in sorted(SYNMAP.get(w, ())):
                if s not in want: want[s] = (0.45, w)
        acc, hit, idfs = {}, {}, {}
        for w, (wt, src) in want.items():
            r = get(w)
            if not r: continue
            df, post = r
            idf = math.log(1 + (N - df + 0.5) / (df + 0.5))
            idfs[src] = max(idfs.get(src, 0), idf if wt == 1.0 else idf * 0.8)
            for n, tf in post:
                L = rowof(n)["len"]
                acc[n] = acc.get(n, 0) + wt * idf * tf * 2.2 / (tf + 1.2 * (0.35 + 0.65 * L / avg))
                hit.setdefault(n, {}); hit[n][src] = max(hit[n].get(src, 0), wt)
        # a term nobody ever wrote still counts against coverage
        full = sum(idfs.get(w, math.log(1 + (N + 0.5) / 0.5)) for w in qt) or 1.0
        # how much of the question the whole section around a passage answers
        sect = {}
        for n in acc:
            p = rowof(n)
            if p["died"] and not asof: continue
            d = sect.setdefault(p["path"] + "\0" + p["trail"], {})
            for w, v in hit[n].items(): d[w] = max(d.get(w, 0), v)
        scov = lambda key: sum(idfs[w] * v for w, v in sect.get(key, {}).items()) / full
        ranked = []
        for n, s in acc.items():
            p = rowof(n)
            if asof:
                if p["bdate"] > asof or (p["ddate"] and p["ddate"] <= asof): continue
            cov = sum(idfs[w] * v for w, v in hit[n].items()) / full
            s *= 0.4 + cov + SECT * scov(p["path"] + "\0" + p["trail"])
            if p["died"] and not asof: s *= 0.8 if hist else 0.45
            if p["flag"] == "example" and not exq: s *= 0.6
            if p["flag"] == "superseded": s *= 0.8 if hist else 0.45
            if p["kind"] == "ruling" and p["flag"] == "live": s *= 1.35
            ranked.append((s, n, cov))
        ranked.sort(key=lambda x: (-x[0], x[1]))
        for r, (s, n, cov) in enumerate(ranked[:60]):
            fused[n] = fused.get(n, 0) + 1.0 / (8 + r) + 0.02 * s / (ranked[0][0] or 1)
            cover[n] = max(cover.get(n, 0), cov)
    order = sorted(fused, key=lambda n: (-fused[n], n))
    return [(n, fused[n], cover[n]) for n in order[:k]]

class Memory:
    def __init__(self, root, db=None):
        self.root = root; self.db = db or os.path.join(root, ".memory", "index.db")
        self.c = None
        want = stamp(root)
        try:
            self._open()
            if self.meta.get("stamp") != want: raise LookupError
        except (sqlite3.Error, LookupError):
            build(root, self.db); self._open()
    def _open(self):
        if not os.path.exists(self.db): raise LookupError
        self.c = sqlite3.connect(self.db); self.c.row_factory = sqlite3.Row
        self.meta = dict(self.c.execute("select k,v from m").fetchall()); self.rows = {}
    def row(self, n):
        if n not in self.rows: self.rows[n] = dict(self.c.execute("select * from p where n=?", (n,)).fetchone())
        return self.rows[n]
    def by_id(self, i):
        r = self.c.execute("select * from p where id=?", (i,)).fetchone() if i else None
        return dict(r) if r else None
    def get(self, w):
        r = self.c.execute("select df,post from t where term=?", (w,)).fetchone()
        return (r["df"], json.loads(r["post"])) if r else None
    def search(self, queries, asof=None, k=8):
        out, seen = [], {}
        for n, s, c in score(self.get, self.meta, self.row, queries, asof, k * 4):
            p = dict(self.row(n), score=s, cover=c, also=[])
            t = (" ".join(re.sub(r"^[#>*\s-]+", "", x) for x in p["text"].split("\n")).split(), bool(p["died"]))
            t = (" ".join(t[0]), t[1])
            if t in seen: seen[t]["also"].append(p)       # the same words filed twice: one result, both places
            elif len(out) < k: seen[t] = p; out.append(p)
        return out
    def trail_of(self, p):
        """Older versions of a passage, newest first."""
        out, seen = [], {p["id"]}
        q = self.by_id(p["prev"])
        while q and q["id"] not in seen and len(out) < 8:
            out.append(q); seen.add(q["id"]); q = self.by_id(q["prev"])
        return out

def status(p, asof=None):
    if asof and p["flag"] == "live": return f"in force on {asof}" + (f", changed {p['ddate']}" if p["died"] else "")
    if p["flag"] == "example": s = "example, not a real ruling"
    elif p["flag"] == "template": s = "blank, not filled in"
    elif p["flag"] == "superseded": s = "superseded"
    else: s = "current"
    if p["died"]: s = f"replaced {p['ddate']}" if p["next"] else f"removed {p['ddate']}"
    return s
