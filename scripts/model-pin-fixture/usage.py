#!/usr/bin/env python3
# usage.py
# <!-- file-class: DOCTRINE -->
"""Model-pin fixture: what each arm of a run actually was and what it cost. Reads one
workflow run's own transcript directory (journal.jsonl, agent-*.jsonl, agent-*.meta.json),
read-only.

  python3 scripts/model-pin-fixture/usage.py <the run's transcript directory>

Per arm: the model the API answered with (the proof the arms differed), API turns, tokens by
kind, a list-price figure, tool calls, wall-clock, and the rails check (any tool call that
touched the scorer, the keys, the README, another arm's directory, or git). The dollar figure
prices tokens at the list rates in scripts/token-audit/prices.py. A subscription plan's own
metering weighs a run its own way and is not reproduced. Use the ratios, not the dollars.

KNOWN LIMITS. The transcript layout this reads is one harness's, at one version; if yours
differs, the columns to trust least are the ones this script could not find. On some models
the transcripts under-record OUTPUT tokens: an assistant line can carry the count as it
stood when the reply began streaming, and thinking text is not stored. Input, cache-write
and cache-read counts are sound. Treat the output column and the dollar figure as a floor,
and bound the ratio between two arms at both ends before quoting it (README.md shows how)."""
import glob, json, os, sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURE = os.path.basename(HERE)
sys.path.insert(0, os.path.join(HERE, "..", "token-audit"))
import prices

TABLE, OTHER = prices.load_price_table()


def cost(records):
    """(models, turns, input, cache write, of it 1-hour, cache read, output, list dollars or None) over an
    arm's (model, usage) records. Each record is priced at the row of the model that produced
    it, so a harness-made line or a second model in the transcript cannot reprice the arm. A
    record with no tokens is no API call: it is not priced and its model is not listed. None
    for the dollars means a record that carries tokens has no row in the table; the arm then
    prints UNPRICED, never a guess."""
    i = cr = out = five = hour = 0
    dollars, models, turns = 0.0, set(), 0
    for model, u in records:
        f, h = prices.split_cache_writes(u)
        ui = u.get("input_tokens", 0) or 0
        ucr = u.get("cache_read_input_tokens", 0) or 0
        uout = u.get("output_tokens", 0) or 0
        if not (f or h or ui or ucr or uout):
            continue
        models.add(model or "?")
        turns += 1
        i, cr, out, five, hour = i + ui, cr + ucr, out + uout, five + f, hour + h
        key = prices.price_key(model, TABLE, prices.prompt_tokens(u))
        if key == "other":
            dollars = None
        elif dollars is not None:
            dollars += sum(prices.price_turn(key, ui, h, ucr, uout, TABLE, OTHER, cache_creation_5m_tokens=f)[:4])
    return models, turns, i, five + hour, hour, cr, out, dollars


def main(run):
    labels = {}
    for line in open(os.path.join(run, "journal.jsonl")):
        o = json.loads(line)
        if o.get("type") == "started":
            labels[o["agentId"]] = o.get("label", "?")
    rows = []
    for f in sorted(glob.glob(os.path.join(run, "agent-*.jsonl"))):
        aid = os.path.basename(f)[6:-6]
        arm = labels.get(aid, aid)
        meta = json.load(open(f[:-6] + ".meta.json")) if os.path.exists(f[:-6] + ".meta.json") else {}
        usage, tools, flags, stamps = {}, 0, [], []
        for line in open(f, errors="ignore"):
            o = json.loads(line)
            if o.get("timestamp"):
                stamps.append(o["timestamp"])
            if o.get("type") != "assistant":
                continue
            m = o.get("message") or {}
            if m.get("id") and m.get("usage"):
                # a reply is logged once per content block with a growing output count: keep the largest
                had = usage.get(m["id"])
                if had is None or (m["usage"].get("output_tokens") or 0) >= (had[1].get("output_tokens") or 0):
                    usage[m["id"]] = (m.get("model"), m["usage"])
            for b in m.get("content") or []:
                if b.get("type") != "tool_use":
                    continue
                tools += 1
                s = json.dumps(b.get("input", {}))
                if FIXTURE in s and FIXTURE + "/tasks/" not in s and ("/runs/" not in s or "/" + arm not in s):
                    flags.append(b.get("name", "?") + ": outside tasks/ and own arm")
                if any(x in s for x in ("score.py", "usage.py", "hard.py", FIXTURE + "/README")):
                    flags.append(b.get("name", "?") + ": scorer, keys or README")
                if b.get("name") == "Bash" and "git " in s:
                    flags.append("Bash: git")
        models, turns, i, cw, w1h, cr, out, dollars = cost(usage.values())
        wall = None
        if len(stamps) > 1:
            t = [datetime.fromisoformat(s.replace("Z", "+00:00")) for s in (min(stamps), max(stamps))]
            wall = (t[1] - t[0]).total_seconds() / 60
        rows.append((arm, "+".join(sorted(models)) or "?", meta.get("model", "?"), turns, i, cw, w1h, cr, out,
                     dollars, tools, wall, sorted(set(flags))))
    print("| arm | model answered | model in meta | turns | input | cache write | of it 1-hour | cache read | output | list $ | tools | wall min | rails |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in sorted(rows):
        print("| %s | %s | %s | %d | %d | %d | %d | %d | %d | %s | %d | %s | %s |" % (
            r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], "UNPRICED" if r[9] is None else "%.3f" % r[9], r[10],
            "?" if r[11] is None else "%.1f" % r[11], "; ".join(r[12]) or "clean"))
    return rows


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(os.path.expanduser(sys.argv[1]))
