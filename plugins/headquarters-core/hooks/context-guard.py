#!/usr/bin/env python3
"""context-guard.py - Claude Code hook on UserPromptSubmit.
# file-class: DOCTRINE

Turns the park rule from a habit into a prompt. It reads the last usage figures in
this session's own transcript (numbers only, never the words) and says one line to
the session when:
  - the session carries more than CONTEXT_PARK_AT tokens (default 150000), or
  - it has been idle past the cache window with more than CONTEXT_WARM_AT (default
    60000) aboard, so the next turn re-writes all of it at the dear rate, or
  - on its first turn, it opened heavier than CONTEXT_OPEN_AT (default 40000):
    connectors and skills loaded before any work, and paid for again on every turn.
It never blocks. Any error: silent, exit 0.
"""
import json, os, sys
from datetime import datetime, timezone

def main():
    ev = json.load(sys.stdin); path = ev.get("transcript_path") or ""
    n = lambda k, d: int(os.environ.get(k, d))
    with open(path, "rb") as f:
        f.seek(0, 2); f.seek(max(0, f.tell() - 3_000_000)); lines = f.read().split(b"\n")
    ctx, when, turns = 0, None, set()
    for ln in lines:
        if b'"usage"' not in ln: continue
        try: r = json.loads(ln)
        except ValueError: continue
        if r.get("type") != "assistant" or r.get("isSidechain"): continue
        u = r["message"].get("usage") or {}
        c = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
        if c: ctx, when = c, r.get("timestamp"); turns.add(r["message"].get("id"))
    if not ctx: return
    idle = (datetime.now(timezone.utc) - datetime.fromisoformat(when.replace("Z", "+00:00"))).total_seconds() / 60 if when else 0
    say = []
    if ctx > n("CONTEXT_PARK_AT", 150000):
        say.append(f"This session carries {ctx:,} tokens, over the {n('CONTEXT_PARK_AT', 150000):,} park line, and pays for them again on every turn. "
                   "Finish the step in hand, write state to disk, and park (skill:session-park). Nothing is lost: the next session asks the record "
                   "(skill:recall) for what it needs.")
    elif idle > 60 and ctx > n("CONTEXT_WARM_AT", 60000):
        say.append(f"Idle {idle:.0f} minutes with {ctx:,} tokens aboard: the cache has lapsed and this turn re-writes all of it. "
                   "If the new request does not need this conversation, park and open a fresh session.")
    if len(turns) <= 2 and ctx > n("CONTEXT_OPEN_AT", 40000):
        say.append(f"This session opened at about {ctx:,} tokens before real work. Most of that is connectors and skills, not the record. "
                   "Tell the operator once, in one line, which are switched on and unused here.")
    if say:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": " ".join(say)}}))

try: main()
except Exception: pass
sys.exit(0)
