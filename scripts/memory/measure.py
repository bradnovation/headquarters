#!/usr/bin/env python3
"""measure.py - is the same plan finishing more work? Numbers only, from this machine.
# file-class: DOCTRINE

  measure.py week  [--since D] [--until D] [--projects SUBSTR]   finished work, and what carrying cost
  measure.py asked [--since D] [--until D] [--show]              questions put to the operator that were already settled

FINISHED, fixed before the first measurement and not to be changed between "before" and "after":
a task in registers/TASKS.md whose status becomes `sealed` inside the window, and that is
not reopened within 7 days. Tokens saved are never counted as work finished.

`asked` prints counts. --show prints the questions too: on your own screen only, never in a public file.
"""
import argparse, collections, json, os, re, sys
from datetime import date, datetime, timedelta, timezone
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "..", "token-audit")]
import engine, memory
import prices

def records(since, until, sub):
    base = os.path.expanduser("~/.claude/projects")
    for d in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        if sub and sub not in d: continue
        for dp, _, fs in os.walk(os.path.join(base, d)):
            for f in fs:
                if not f.endswith(".jsonl"): continue
                p = os.path.join(dp, f)
                with open(p, encoding="utf8", errors="replace") as h:
                    for ln in h:
                        try: r = json.loads(ln)
                        except ValueError: continue
                        if since <= (r.get("timestamp") or "")[:10] <= until: yield p, r

def sealed(m, since, until):
    """Tasks sealed in the window and not reopened within a week, read from the register's own history."""
    seen = collections.defaultdict(list)
    for p in m.every("registers/TASKS.md"):
        s = re.search(r"\*\*Status:\*\*\s*(proposed|ruled|in-flight|blocked|sealed)", p["text"])
        if s and p["flag"] == "live":
            h = re.split(r"\s+-\s+", p["trail"].split(" > ")[-1])
            seen[h[1] if len(h) > 1 else h[0]].append((p["edate"] or p["bdate"], p["bdate"], s.group(1)))
    n = 0
    for name, ev in seen.items():
        ev.sort()
        for i, (d, _, st) in enumerate(ev):
            if st == "sealed" and since <= d <= until:
                lim = (date.fromisoformat(d) + timedelta(days=7)).isoformat()
                if not any(x[2] != "sealed" and d < x[0] <= lim for x in ev[i + 1:]): n += 1; break
    return n

def week(m, o):
    table, other = prices.DEFAULT_PRICE_TABLE, prices.OTHER_PRICE
    turns, first = {}, {}
    for p, r in records(o.since, o.until, o.projects):
        if r.get("type") != "assistant": continue
        g = r["message"]; u = g.get("usage")
        if not u or g.get("model") == "<synthetic>": continue
        k = (p, g.get("id")); old = turns.get(k)
        if not old or (u.get("output_tokens") or 0) > old[1]: turns[k] = (g.get("model") or "", u.get("output_tokens") or 0, u, r.get("timestamp"))
    carry = new = 0.0; big = 0
    for (p, _), (model, out, u, ts) in turns.items():
        i, w, r = (u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        w5 = (u.get("cache_creation") or {}).get("ephemeral_5m_input_tokens") or 0
        key = prices.price_key(model, table, i + w + r); t = table.get(key, other)
        rate = t["input"] / 1e6
        carry += rate * (i + (w - w5) * t["cache_write_multiplier"] + w5 * t["cache_write_5m_multiplier"] + r * t["cache_read_multiplier"])
        new += out * t["output"] / 1e6
        c = i + w + r; big += c > 200000
        if p not in first or ts < first[p][0]: first[p] = (ts, c, "subagents" in p)
    days = (date.fromisoformat(o.until) - date.fromisoformat(o.since)).days + 1
    med = lambda v: sorted(v)[len(v) // 2] if v else None
    n = sealed(m, o.since, o.until); tot = carry + new
    out = dict(window=f"{o.since} to {o.until}", days=days, finished=n, finished_per_week=round(n * 7 / days, 2),
               turns=len(turns), list_price_usd=round(tot, 2), carrying_share=round(carry / tot, 3) if tot else None,
               usd_per_finished=round(tot / n, 2) if n else None, turns_over_200k=big,
               session_opens_at=med([c for _, c, s in first.values() if not s]), helper_opens_at=med([c for _, c, s in first.values() if s]))
    print(json.dumps(out, indent=1))
    if tot and carry / tot < 0.6: print("\nCarrying is under 60% of cost: three times the work is NOT reachable by carrying less. Tell the operator.", file=sys.stderr)

def asked(m, o):
    n, rep = 0, []
    for _, r in records(o.since, o.until, o.projects):
        if r.get("type") != "assistant": continue
        for b in r["message"].get("content") or []:
            if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("name") != "AskUserQuestion": continue
            for q in b["input"].get("questions") or []:
                n += 1
                day = (date.fromisoformat(r["timestamp"][:10]) - timedelta(days=1)).isoformat()   # only what was on record the day before
                hits = [p for p in m.search([q["question"]], day, 40) if p["kind"] == "ruling" and p["flag"] in ("live", "amended") and p["cover"] >= 0.45]
                if hits: rep.append((r["timestamp"][:10], q["question"], hits[0]))
    print(json.dumps(dict(window=f"{o.since} to {o.until}", questions_asked=n, maybe_already_settled=len(rep)), indent=1))
    print("Each candidate needs a reader: does that ruling answer that question? Only confirmed ones count.")
    if o.show:
        for d, q, p in rep: print(f"\n{d} ASKED: {q}\n   RULING: {memory.cite(p)} {memory.clip(p['text'], 200)}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["week", "asked"]); today = datetime.now(timezone.utc).date()
    ap.add_argument("--since", default=(today - timedelta(days=20)).isoformat()); ap.add_argument("--until", default=today.isoformat())
    ap.add_argument("--projects"); ap.add_argument("--show", action="store_true")
    o = ap.parse_args(); m = engine.Memory(memory.root()); (week if o.cmd == "week" else asked)(m, o)
