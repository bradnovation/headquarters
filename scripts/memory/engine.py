"""engine.py - the index behind memory.py. Standard library only.
# file-class: DOCTRINE

The plain files stay the record. This builds a disposable index over them AND
over every committed version of them, so each passage knows when it first
appeared, when it stopped being true, and what replaced it. Delete the index
at any time; it is rebuilt from the files.

vault/ is never read (gate G5). Git is only ever run against the repository
this file is pointed at (gate G2). Nothing here touches the network.
"""
import math, os, re, sqlite3, subprocess, hashlib
from datetime import datetime, timezone

VERSION = 16
TEXT_EXT = {".md", ".yml", ".yaml", ".json", ".py", ".sh", ".js", ".txt", ""}
# vault: G5. scripts/memory: the tool must not cite itself as the record.
SKIP = ("vault/", ".git/", ".memory/", "node_modules/", "scripts/memory/")
MAX_BYTES = 2_000_000

# --------------------------------------------------------------- text -> terms
STOP = set("""a an and are as at be been but by can could did do does for from had has have how i if in into is it its
me my no not of on or our out s so than that the their them then there these they this those to up us was we were what
when where which who whom why will with would you your about any ever just should t re much many""".split())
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

OLD_NOTE = re.compile(r"\b(?:superseded|replaced|reversed|overruled)\b[^.\n]{0,30}?\bby\s+R-\d+", re.I)
NEW_NOTE = re.compile(r"\b(supersedes|replaces|reverses|overrules)\b((?:[^.\n]{0,40}?\bR-\d+)+)", re.I)
PARTLY = re.compile(r"\b(part|partly|partially|in part|only)\b", re.I)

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
        if len(buf) >= 3 and buf[-1].lstrip().startswith("#") and not ln.lstrip().startswith("#"):
            out.append((b0, i - 1, "", "\n".join(buf))); buf = []      # a long comment stands on its own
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
        res.append(dict(l0=l0, l1=l1, trail=trail, text=body, kind=kind, edate=edate, flag=flag))
    # A replaced ruling is dead as a whole, whether the note sits on the old entry
    # ("Superseded by R-9") or only on the new one ("Supersedes R-4").
    num = lambda p: next((m.group(1) for m in map(RULING.match, p["trail"].split(" > ")) if m), None)
    gone, part = {}, {}
    for p in res:
        if p["kind"] != "ruling": continue
        me = num(p)
        if OLD_NOTE.search(p["text"]): (part if PARTLY.search(p["text"]) else gone).setdefault((me, p["flag"]), re.findall(r"by\s+(R-\d+)", p["text"], re.I)[0])
        for m in NEW_NOTE.finditer(p["text"]):
            for r in re.findall(r"R-\d+", m.group(2)):
                if r != me: (part if PARTLY.search(m.group(0)) else gone).setdefault((r, p["flag"]), me)
    for p in res:
        k = (num(p), p["flag"]) if p["kind"] == "ruling" else None
        p["by"] = gone.get(k) or part.get(k)
        if k in gone and p["flag"] == "live": p["flag"] = "superseded"
        elif k in part and p["flag"] == "live": p["flag"] = "amended"
        key = hashlib.sha1("\0".join((path, p["flag"], p["trail"], " ".join(p["text"].split()))).encode()).hexdigest()[:16]
        n = seen.get(key, 0); seen[key] = n + 1
        p["key"] = key + (f"-{n}" if n else "")
    return res

# ------------------------------------------------------------------ git walking
def git(root, *a, inp=None):
    return subprocess.run(["git", "-C", root, *a], input=inp, capture_output=True, check=True).stdout

def wanted(p):
    return not p.startswith(SKIP) and os.path.splitext(p)[1] in TEXT_EXT and "/." not in "/" + p.replace(".claude-plugin", "x")

def log(root, span):
    """[(sha, date, [(path, blob or None)])], oldest first, along the first-parent line."""
    out = git(root, "log", "--first-parent", "-m", "--reverse", "--raw", "--no-renames", "--no-abbrev", "-z",
              "--date=format-local:%Y-%m-%d", "--format=%x01%H %cd", span).decode("utf8", "replace")
    commits = []
    for chunk in out.split("\x01")[1:]:
        parts = chunk.split("\0")
        sha, date = parts[0].strip().split(" ")
        files, i, rest = [], 0, [x.lstrip("\n") for x in parts[1:]]
        while i < len(rest) - 1:
            if rest[i].startswith(":"):
                f = rest[i].split(" "); gone = f[4].startswith("D")
                if wanted(rest[i + 1]) and (gone or f[1] in ("100644", "100755")):
                    files.append((rest[i + 1], None if gone else f[3]))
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
        body = raw[j + 1:j + 1 + size]; i = j + 2 + size
        res[s] = None if size > MAX_BYTES or b"\0" in body[:4000] else body.decode("utf8", "replace")
    return res

def dirty(root):
    """[(path, text or None)] for wanted files whose disk state differs from the last commit."""
    st, out, i = git(root, "status", "--porcelain", "-uall", "--no-renames", "-z").decode("utf8", "replace").split("\0"), [], 0
    for ln in st:
        p = ln[3:]
        if not p or not wanted(p): continue
        f = os.path.join(root, p)
        if os.path.islink(f): continue
        if not os.path.isfile(f): out.append((p, None))
        elif os.path.getsize(f) <= MAX_BYTES: out.append((p, open(f, encoding="utf8", errors="replace").read()))
    return out

COLS = "n id key path l0 l1 trail text kind edate flag by born bdate seen died ddate prev next len".split()

def weigh(p):
    tf = {}
    for w in terms(p["text"]): tf[w] = tf.get(w, 0) + 1.0
    for w in set(terms(p["trail"])): tf[w] = tf.get(w, 0) + 1.0
    for w in set(terms(re.sub(r"[/_.-]", " ", p["path"]))): tf[w] = tf.get(w, 0) + 0.5
    return tf

class Ledger:
    """Applies file versions in order. Holds only the files it touches, so one new commit costs one commit."""
    def __init__(self, load, taken, n):
        self.load, self.taken, self.n = load, taken, n   # path -> live rows; is this id used; next row number
        self.tree, self.new, self.old = {}, {}, {}
    def note(self, p):
        if p["n"] not in self.new: self.old[p["n"]] = p
    def apply(self, path, text, sha, date):
        if path not in self.tree: self.tree[path] = {p["key"]: p for p in self.load(path)}
        old, new = self.tree[path], {}
        for p in (passages(path, text) if text is not None else []):
            q = old.get(p["key"])
            if q: q.update(l0=p["l0"], l1=p["l1"], seen=sha); self.note(q)
            else:
                i = p["key"]
                if self.taken(i) or i in self.ids: i += "@" + sha[:7] + str(self.n)
                self.ids.add(i)
                q = dict(p, n=self.n, id=i, path=path, born=sha, bdate=date, seen=sha, died=None, ddate=None, prev=None, next=None, len=0)
                self.new[self.n] = q; self.n += 1
            new[p["key"]] = q
        gone = [q for k, q in old.items() if k not in new]
        for q in gone: q.update(died=sha, ddate=date); self.note(q)
        born = [q for k, q in new.items() if k not in old]
        pair(gone, born); self.tree[path] = new
        return gone, born
    ids = None
    def commit(self, sha, date, files):
        lost, fresh = [], {}
        for path, text in files:
            g, b = self.apply(path, text, sha, date)
            lost += [q for q in g if not q["next"] and len(q["text"]) > 60]
            for p in b: fresh[" ".join(p["text"].split())] = p
        for q in lost:                       # text that moved to another file in the same commit
            p = fresh.get(" ".join(q["text"].split()))
            if p: q["next"] = p["id"]; p["prev"] = p["prev"] or q["id"]
        for p in [p for t in (self.tree[f] for f, _ in files) for p in t.values()]: p.pop("_t", None)

SCHEMA = """create table p(n integer primary key,id text unique,key text,path text,l0 int,l1 int,trail text,text text,kind text,
  edate text,flag text,by text,born text,bdate text,seen text,died text,ddate text,prev text,next text,len real);
  create index pp on p(path,died);
  create table t(term text,n int,tf real,primary key(term,n)) without rowid;
  create table m(k text primary key,v text);"""

def advance(c, root, span, n0):
    """Bring database c forward over the commits in span."""
    commits = log(root, span)
    data = blobs(root, sorted({b for _, _, fs in commits for _, b in fs if b}))
    row = lambda r: dict(zip(COLS, r))
    cols = ",".join(COLS)
    load = lambda path: [row(r) for r in c.execute(f"select {cols} from p where path=? and died is null", (path,))]
    L = Ledger(load if n0 else lambda path: [], (lambda i: c.execute("select 1 from p where id=?", (i,)).fetchone()) if n0 else lambda i: False, n0)
    L.ids = set()
    for sha, date, files in commits:
        L.commit(sha, date, [(p, data[b] if b else None) for p, b in files if not b or data[b] is not None])
    total, post = 0.0, []
    for n, p in L.new.items():
        tf = weigh(p); p["len"] = sum(tf.values()); total += p["len"]
        post += [(w, n, v) for w, v in tf.items()]
    q = f"insert or replace into p({cols}) values({','.join('?' * len(COLS))})"
    c.executemany(q, ([p[k] for k in COLS] for p in list(L.old.values()) + list(L.new.values())))
    post.sort(); c.executemany("insert into t values(?,?,?)", post)
    return commits, L.n, total

def sync(root, db):
    os.environ["TZ"] = "UTC"
    head = git(root, "rev-parse", "HEAD").decode().strip()
    def meta(c): return dict(c.execute("select k,v from m").fetchall())
    def put(c, **kv): c.executemany("insert or replace into m values(?,?)", ((k, str(v)) for k, v in kv.items()))
    if os.path.exists(db):
        c = sqlite3.connect(db, timeout=60, isolation_level=None)
        try:
            m = meta(c)
            if m.get("version") == str(VERSION) and m["head"] == head: return c
            if m.get("version") == str(VERSION) and subprocess.run(
                    ["git", "-C", root, "merge-base", "--is-ancestor", m["head"], head], capture_output=True).returncode == 0:
                c.execute("begin immediate"); m = meta(c)      # another session may have just done it
                if m["head"] != head:
                    commits, n, total = advance(c, root, f"{m['head']}..{head}", int(m["n"]))
                    put(c, head=head, n=n, total=float(m["total"]) + total, commits=int(m["commits"]) + len(commits), hdate=commits[-1][1])
                c.execute("commit"); return c
        except (sqlite3.Error, KeyError): pass
        c.close()
    os.makedirs(os.path.dirname(db), exist_ok=True)
    tmp = f"{db}.{os.getpid()}.tmp"
    if os.path.exists(tmp): os.remove(tmp)
    c = sqlite3.connect(tmp, isolation_level=None); c.executescript("pragma journal_mode=off; pragma synchronous=off;" + SCHEMA)
    c.execute("begin"); commits, n, total = advance(c, root, "HEAD", 0)
    put(c, version=VERSION, head=head, n=n, total=total, commits=len(commits), hdate=commits[-1][1])
    c.execute("commit"); c.close(); os.replace(tmp, db)
    return sqlite3.connect(db, timeout=60, isolation_level=None)

def pair(gone, born):
    """Link each replaced passage to the one that took its place in the same file and commit."""
    if not gone or not born: return
    cand = []
    for p in gone + born:
        if "_t" not in p: p["_t"] = set(terms(p["text"]))
    for q in gone:
        for p in born:
            a, b = q["_t"], p["_t"]
            if not a or not b: continue
            s = len(a & b) / min(len(a), len(b)) * 0.5 + len(a & b) / len(a | b) * 0.5 + (0.08 if q["trail"] == p["trail"] else 0)
            if s >= 0.42: cand.append((s, id(q), id(p), q, p))
    used = set()
    for s, a, b, q, p in sorted(cand, key=lambda x: -x[0]):
        if a in used or b in used: continue
        used |= {a, b}; q["next"] = p["id"]; p["prev"] = q["id"]

# -------------------------------------------------------------------- searching
HIST = re.compile(r"\b(used to|previous\w*|before|earlier|former\w*|old|original\w*|chang\w+|history|was|were|first|when did|since when|until)\b", re.I)
EXQ = re.compile(r"\b(example|sample|worked|fictional|demo|template|skeleton)\b", re.I)

SECT = 0.25   # chosen on the open practice set, never on a sealed one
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
            s *= 1 + 0.5 * cov + SECT * scov(p["path"] + "\0" + p["trail"])
            if p["died"] and not asof: s *= 0.8 if hist else 0.45
            if p["flag"] == "example" and not exq: s *= 0.6
            if p["flag"] == "superseded": s *= 0.8 if hist else 0.45
            if p["kind"] == "ruling" and p["flag"] in ("live", "amended"): s *= 1.35
            ranked.append((s, n, cov))
        ranked.sort(key=lambda x: (-x[0], x[1]))
        for r, (s, n, cov) in enumerate(ranked[:max(60, k)]):
            fused[n] = fused.get(n, 0) + 1.0 / (8 + r) + 0.02 * s / (ranked[0][0] or 1)
            cover[n] = max(cover.get(n, 0), cov)
    order = sorted(fused, key=lambda n: (-fused[n], n))
    return [(n, fused[n], cover[n]) for n in order[:k]]

class Memory:
    """The committed index, plus whatever is on disk and not committed yet, laid over it in memory."""
    def __init__(self, root, db=None):
        self.root = root; self.c = sync(root, db or os.path.join(root, ".memory", "index.db"))
        self.meta = dict(self.c.execute("select k,v from m").fetchall())
        self.rows, self.extra = {}, {}
        n0 = n = int(self.meta["n"]); total = float(self.meta["total"])
        d = dirty(root)
        if d:
            load = lambda path: self.select("path=? and died is null", (path,))
            L = Ledger(load, lambda i: self.by_id(i), n); L.ids = set()
            L.commit("disk", datetime.now(timezone.utc).strftime("%Y-%m-%d"), d)
            for k, p in L.new.items():
                tf = weigh(p); p["len"] = sum(tf.values()); total += p["len"]
                for w, v in tf.items(): self.extra.setdefault(w, []).append((k, v))
            self.rows = {**L.old, **L.new}; n = L.n
        self.over = {p["id"]: p for p in self.rows.values()}; self.n0 = n0
        self.meta.update(n=n, avg=total / max(1, n))
    def select(self, where, args=()):
        out = [dict(zip(COLS, r)) for r in self.c.execute(f"select {','.join(COLS)} from p where {where}", args)]
        return out
    def live(self, path=None):
        """Passages in force now, disk included, in file order."""
        rows = self.select("died is null" + (" and path=?" if path else ""), (path,) if path else ())
        rows = [self.rows.get(p["n"], p) for p in rows] + [p for p in self.rows.values() if p["n"] >= self.n0]
        return sorted((p for p in rows if not p["died"] and (not path or p["path"] == path)), key=lambda p: (p["path"], p["l0"]))
    def every(self, path):
        rows = [self.rows.get(p["n"], p) for p in self.select("path=?", (path,))]
        return rows + [p for p in self.rows.values() if p["n"] >= self.n0 and p["path"] == path]
    def row(self, n):
        if n not in self.rows: self.rows[n] = self.select("n=?", (n,))[0]
        return self.rows[n]
    def by_id(self, i):
        if not i: return None
        if i in getattr(self, "over", {}): return self.over[i]
        r = self.select("id=?", (i,))
        return r[0] if r else None
    def get(self, w):
        r = self.c.execute("select n,tf from t where term=?", (w,)).fetchall() + self.extra.get(w, [])
        return (len(r), r) if r else None
    def search(self, queries, asof=None, k=8):
        out, seen = [], {}
        for n, s, c in score(self.get, self.meta, self.row, queries, asof, k * 4):
            p = dict(self.row(n), score=s, cover=c, also=[])
            old = bool(p["died"]) or p["flag"] == "superseded"
            t = (" ".join(re.sub(r"^[#>*\s-]+", "", x) for x in p["text"].split("\n")).split(), old)
            t = (" ".join(t[0]), t[1])
            if t in seen and old and not asof:             # prefer the entry that says what replaced it
                q = seen[t]
                if q["died"] and not p["died"]: out[out.index(q)] = seen[t] = p
                continue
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
    if asof and p["flag"] in ("live", "amended"): return f"in force on {asof}" + (f", changed {p['ddate']}" if p["died"] else "")
    if p["flag"] == "example": s = "example, not a real ruling"
    elif p["flag"] == "template": s = "blank, not filled in"
    elif p["flag"] == "superseded": s = f"superseded by {p['by']}"
    elif p["flag"] == "amended": s = f"current, but {p['by']} replaced part of it"
    else: s = "current"
    if p["died"]: s = f"replaced {p['ddate']}" if p["next"] else f"removed {p['ddate']}"
    return s
