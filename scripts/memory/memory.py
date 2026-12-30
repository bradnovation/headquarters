#!/usr/bin/env python3
"""memory.py - ask the record, get the words and where they are written.
# file-class: DOCTRINE

  memory.py ask "question" [--also "other wording"] [--asof YYYY-MM-DD] [-k 6]
  memory.py settled "question for the operator" [--also ...]   before asking them anything
  memory.py check PATH "exact words" [--asof YYYY-MM-DD]       is this quote really there?
  memory.py history "subject"                                  every value it has had, dated
  memory.py open                                               a small session opening
  memory.py stats

The files are the record; this only finds the place in them. See README.md.
"""
import argparse, json, os, re, signal, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine

def root():
    return subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=os.path.dirname(os.path.abspath(__file__)),
                          capture_output=True, text=True, check=True).stdout.strip()

def cite(p):
    at = "not committed yet" if p["seen"] == "disk" and not p["died"] else "@" + (p["seen"][:7] if p["seen"] != "disk" else p["born"][:7])
    return f"{p['path']}:{p['l0']}" + (f"-{p['l1']}" if p["l1"] != p["l0"] else "") + f" {at}"

def clip(s, n):
    s = s.strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + " [...]"

HEDGE = re.compile(r"\b(for now|until|unless|temporar\w+|provisional\w*|maybe|probably|leaning|to be decided|tbd|revisit)\b", re.I)

def show(m, hits, chars=700, asof=None):
    for i, p in enumerate(hits, 1):
        when = p["edate"] or p["bdate"]
        print(f"[{i}] {engine.status(p, asof)} | {'ruled' if p['kind'] == 'ruling' else 'on record since'} {when} | {cite(p)}" + "".join("  also " + cite(x) for x in p.get("also", [])[:2]))
        if p["trail"]: print("    under: " + clip(p["trail"].replace("\n", " "), 160))
        print("    " + clip(p["text"], chars).replace("\n", "\n    "))
        h = HEDGE.search(p["text"])
        if h and p["kind"] == "ruling": print(f"    ! conditional or time-limited: \"{h.group(0)}\"")
        if p["died"] and p["next"] and not asof:
            q = m.by_id(p["next"])
            if q: print(f"    -> now reads ({cite(q)}): {clip(' '.join(q['text'].split()), 260)}")
        else:
            for q in m.trail_of(p)[:2]:
                print(f"    was, until {q['ddate']} (@{q['seen'][:7]}): {clip(' '.join(q['text'].split()), 260)}")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ("ask", "settled", "history"):
        a = sp.add_parser(n); a.add_argument("q"); a.add_argument("--also", action="append", default=[])
        a.add_argument("--asof"); a.add_argument("-k", type=int, default=6); a.add_argument("--json", action="store_true")
    a = sp.add_parser("check"); a.add_argument("path"); a.add_argument("quote"); a.add_argument("--asof")
    sp.add_parser("open"); sp.add_parser("stats")
    o = ap.parse_args()
    t = time.time(); r = root(); m = engine.Memory(r)
    if getattr(o, "asof", None) and not re.fullmatch(r"\d{4}-\d\d-\d\d", o.asof): ap.error("--asof takes YYYY-MM-DD")

    if o.cmd == "stats":
        print(json.dumps(dict(m.meta, live=len(m.live())), indent=1)); return
    if o.cmd == "check":
        want = " ".join(o.quote.split()).lower(); got = []
        for p in m.every(o.path):
            if o.asof and (p["bdate"] > o.asof or (p["ddate"] and p["ddate"] <= o.asof)): continue
            if want and want in " ".join((p["trail"] + " " + p["text"]).split()).lower(): got.append(p)
        got.sort(key=lambda p: (bool(p["died"]), p["l0"]))
        if not got: print("NOT FOUND: those words are not in that file."); sys.exit(1)
        p = got[0]; print(f"FOUND: {engine.status(p)} | {cite(p)}"); sys.exit(0 if o.asof or not p["died"] else 2)
    if o.cmd == "open": return opening(m, r)

    qs = [o.q] + o.also
    hits = m.search(qs, o.asof, 40 if o.cmd == "settled" else o.k + 8)
    more, hits = ([], hits) if o.cmd == "settled" else (hits[o.k:], hits[:o.k])
    if o.cmd == "settled":
        # only the operator's own words settle a question: live rulings, then recorded corrections
        hits = [p for p in hits if not p["died"] and p["flag"] in ("live", "amended") and
                (p["kind"] == "ruling" or p["path"].endswith(("WORKING_WITH_OPERATOR.md", "04-ruling.md"))) and p["cover"] >= 0.3][:o.k]
        if not hits:
            print("NOT SETTLED: no live ruling or recorded correction matches. Try two other wordings with --also before asking the operator."); return
        print("POSSIBLY SETTLED. Read these; if one answers the question, use it and do not ask again.\n"
              "A past yes never approves a new send, payment, deploy or publication.\n")
    if getattr(o, "json", False): print(json.dumps(hits)); return
    if not hits: print("NOT RECORDED: nothing in the record matches these words."); return
    show(m, hits, asof=o.asof)
    if more:
        print("\nFurther down, first words only (open the lines if one looks closer):")
        for p in more: print(f"  - {engine.status(p, o.asof)} | {cite(p)} | {clip(' '.join(re.sub('^[#*> -]+', '', p['text']).split()), 110)}")
    if o.cmd != "settled":
        best = max(p["cover"] for p in hits)
        print(f"\n{len(hits)} places, {time.time() - t:.2f}s. Best match covers {best:.0%} of the question."
              + (" WEAK: try --also with other words; if that fails too the answer is \"not recorded\"." if best < 0.5 else "")
              + "\nIs this the thing asked, or only its neighbour? If a neighbour, ask again in other words."
              + "\nAnswer only from the words above, with the file and line. If they do not say it: \"not recorded\".")

def opening(m, r):
    """What a session needs to begin, and no more. Everything else is one ask away."""
    def top_entry(path):
        live = [p for p in m.live(path) if re.match(r"\[?20\d\d-\d\d-\d\d", p["trail"].split(" > ")[1:2] and p["trail"].split(" > ")[1] or "") and p["flag"] != "example"]
        if not live: return None
        first = live[0]["trail"].split(" > ")[1]
        return first, "\n".join(p["text"] for p in live if p["trail"].split(" > ")[1] == first)
    h = top_entry("HANDOFF.md")
    print("## Handoff\n" + (f"{h[0]}\n{clip(h[1], 2400)}" if h else "No entry written yet."))
    rows = [p for p in m.live() if p["kind"] == "ruling" and p["flag"] in ("live", "amended")]
    rows.sort(key=lambda p: (p["path"] != "DECISIONS.md", p["l0"]))
    titles = list(dict.fromkeys(p["trail"].split(" > ")[-1] for p in rows))
    print(f"\n## Live rulings: {len(titles)}" + ("" if titles else " (none recorded yet)"))
    for x in titles[:12]: print("- " + x)
    if len(titles) > 12: print(f"- and {len(titles) - 12} older ones: ask for them by subject")
    # One dated section per item, newest on top; an item closes by a newer section that says so.
    items = {}
    for p in m.live("registers/BLOCKED_ON_OPERATOR.md"):
        leaf = p["trail"].split(" > ")[-1]
        d = re.match(r"\[?(20\d\d-\d\d-\d\d)\]?\s*-\s*(.*)", leaf)
        if d and p["flag"] != "example":
            name = re.split(r"\s+-\s+", d.group(2))[0].strip().lower()
            items.setdefault(name, {}).setdefault(leaf, []).append(p["text"])
    b = []
    for secs in items.values():
        leaf, body = next(iter(secs.items())); body = "\n".join(body)       # newest section wins
        if not re.search(r"\*\*(?:status:?)?\s*:?\*\*:?\s*\*{0,2}(resolved|superseded)|^\W*(resolved|superseded)\b", body, re.I | re.M) \
           and not re.search(r"\b(resolved|superseded)\b", leaf, re.I): b.append(f"- {leaf}. {' '.join(body.split())}")
    print(f"\n## Waiting on the operator: {len(b)}" + ("" if b else " (none on the board)"))
    for x in b[:12]: print(clip(x, 300))
    if len(b) > 12: print(f"- and {len(b) - 12} more on registers/BLOCKED_ON_OPERATOR.md")
    w = [p for p in m.live("WORKING_WITH_OPERATOR.md") if p["flag"] == "live"]
    w = [p["text"].strip() for p in w if p["text"].lstrip().startswith("- **")]
    print(f"\n## How the operator wants to be worked with: {len(w)}" + ("" if w else " (none recorded yet)"))
    for x in w: print(clip(x, 260))
    print("\n## For anything else\npython3 scripts/memory/memory.py ask \"...\"  (settled \"...\" before any question to the operator)")

if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL) if hasattr(signal, "SIGPIPE") else None
    main()
