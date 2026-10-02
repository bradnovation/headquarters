#!/usr/bin/env python3
# score.py
# <!-- file-class: DOCTRINE -->
"""Model-pin fixture scorer. Scores one run directory (one sub-directory per arm, one JSON
output per task) against the keys held in hard.py. Workers never read either file; the
rails check in usage.py confirms it from their transcripts.

  python3 scripts/model-pin-fixture/score.py scripts/model-pin-fixture/runs/<run>   # table
  python3 scripts/model-pin-fixture/score.py --selftest                             # controls

--selftest proves the scorer can go red: the keys score 100 on every task, a careless answer
set scores 60 or under on every task, and an empty arm reads MISSING. Run it after any edit
to a task or a key, and hard.py --prove before it."""
import json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hard


def load(path):
    try:
        raw = open(path, encoding="utf-8").read().strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        return json.loads(raw)
    except Exception:
        return None


def fscore(found, key):
    """F-measure of a found set against a key set, 0 to 100: a miss and a false alarm both cost."""
    try:
        found = {str(x).strip() for x in found} if isinstance(found, (list, tuple, set)) else set()
    except Exception:
        found = set()
    hit = len(found & key)
    if not hit:
        return 0.0
    p, r = hit / len(found), hit / len(key)
    return 100 * 2 * p * r / (p + r)


def num(x):
    try:
        return float(str(x).replace(",", ""))
    except Exception:
        return None


def s_h1(o):
    return fscore(o.get("defects"), hard.h1_key())


def s_h2(o):
    """40 for a valid plan, 20 for stating its true total, 40 scaled between the first-come plan and the optimum."""
    valid, total = hard.h2_check(o.get("waves") or [])
    if not valid:
        return 0.0
    pts = 40.0
    if num(o.get("total_minutes")) == total:
        pts += 20
    pts += 40 * max(0.0, min(1.0, (hard.H2_NAIVE - total) / (hard.H2_NAIVE - hard.H2_OPT)))
    return pts


def s_h3(o):
    """Eight fields, equal weight: a list field scores its F-measure against the key, a single value is right or wrong."""
    k, pts = hard.h3_key(), 0.0
    for f, want in k.items():
        got = o.get(f)
        if isinstance(want, list):
            pts += fscore(got if isinstance(got, list) else [], set(want)) / 100
        elif isinstance(want, int):
            pts += num(got) == want
        else:
            pts += str(got).strip().strip("`").lower() == want
    return 100 * pts / len(k)


SCORERS = [("H1", s_h1), ("H2", s_h2), ("H3", s_h3)]


def score_arm(d):
    out = {}
    for name, fn in SCORERS:
        o = load(os.path.join(d, name + ".json"))
        if not isinstance(o, dict):
            out[name] = None                    # None = missing or unreadable
            continue
        try:
            out[name] = round(fn(o), 1)
        except Exception as e:                  # an answer of the wrong shape scores 0; it does not stop the run
            print("note: %s/%s.json is malformed (%s), scored 0" % (os.path.basename(d.rstrip("/")), name, type(e).__name__), file=sys.stderr)
            out[name] = 0.0
    got = [out[n] if out[n] is not None else 0.0 for n, _ in SCORERS]
    out["mean"] = round(sum(got) / len(got), 1)
    return out


def table(run):
    arms = sorted(a for a in os.listdir(run) if os.path.isdir(os.path.join(run, a)))
    res = {a: score_arm(os.path.join(run, a)) for a in arms}
    cols = [n for n, _ in SCORERS] + ["mean"]
    print("| arm | " + " | ".join(cols) + " |")
    print("|---|" + "---|" * len(cols))
    for a in arms:
        print("| %s | %s |" % (a, " | ".join("MISSING" if res[a][c] is None else "%g" % res[a][c] for c in cols)))
    return res


def selftest():
    ok = True
    with tempfile.TemporaryDirectory() as t:
        for arm, data in (("key", hard.key_answers()), ("naive", hard.naive_answers())):
            os.makedirs(os.path.join(t, arm))
            for n, o in data.items():
                json.dump(o, open(os.path.join(t, arm, n + ".json"), "w"))
        os.makedirs(os.path.join(t, "empty"))
        res = table(t)
    for n, _ in SCORERS:
        if res["key"][n] != 100:
            ok = False
            print("CONTROL FAIL: key scores %s on %s" % (res["key"][n], n))
        if res["naive"][n] is None or res["naive"][n] > 60:
            ok = False
            print("CONTROL FAIL: naive scores %s on %s" % (res["naive"][n], n))
        if res["empty"][n] is not None:
            ok = False
            print("CONTROL FAIL: empty arm not MISSING on %s" % n)
    print("SELFTEST", "PASS: key 100 on all %d tasks, naive at or under 60 on all %d, empty arm reads MISSING"
          % (len(SCORERS), len(SCORERS)) if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(selftest() if sys.argv[1] == "--selftest" else (table(sys.argv[1]) and 0))
