#!/usr/bin/env python3
"""test_memory.py - the memory against an invented ledger, in a throwaway repository.
# file-class: DOCTRINE
Invented records only find bugs; they are never a score. Run: python3 scripts/memory/test_memory.py"""
import os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))

def sh(d, *a, date=None):
    env = dict(os.environ, TZ="UTC")
    if date: env.update(GIT_AUTHOR_DATE=date + "T12:00:00Z", GIT_COMMITTER_DATE=date + "T12:00:00Z")
    r = subprocess.run(a, cwd=d, env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

def put(d, p, s):
    os.makedirs(os.path.dirname(os.path.join(d, p)) or d, exist_ok=True); open(os.path.join(d, p), "w").write(s)

HEADER = "# DECISIONS\n\n## Rulings\n\n"
def r(n, title, date, words, extra=""):
    return f"## R-{n} - {title} ({date})\n\n**Ruling.** *\"{words}\"*\n{extra}\n"

def main():
    d = tempfile.mkdtemp(prefix="memtest-"); fails = []
    def ok(name, cond, out=""):
        print(("ok   " if cond else "FAIL ") + name)
        if not cond: fails.append(name); print("     | " + out.replace("\n", "\n     | ")[:1500])
    try:
        sh(d, "git", "init", "-q", "-b", "main"); sh(d, "git", "config", "user.email", "t@t"); sh(d, "git", "config", "user.name", "t")
        sh(d, "git", "config", "commit.gpgsign", "false")
        os.makedirs(d + "/scripts"); shutil.copytree(HERE, d + "/scripts/memory", ignore=shutil.ignore_patterns("__pycache__", "exams"))
        put(d, ".gitignore", ".memory/\nvault/\n__pycache__/\n")
        put(d, "vault/call.md", "The buyer said zanzibar is the code word.\n")
        r1 = r(1, "Plan price", "2026-01-05", "The starter plan is 79 dollars a month")
        r2 = r(2, "Plan price raised", "2026-02-10", "Starter goes to 99 dollars a month, for now", "\nSupersedes R-1.\n")
        r3 = r(3, "Plan price settled", "2026-03-20", "Starter is 119 dollars a month from April", "\nSupersedes R-2.\n")
        sup = lambda s, n: s + f"*Superseded by R-{n}*\n\n" if n == 2 else s   # R-3 only says it itself
        put(d, "DECISIONS.md", HEADER + r1); put(d, "PRICES.md", "# Prices\n\n| Plan | Price |\n|---|---|\n| Starter | 79 |\n| Pro | 200 |\n")
        sh(d, "git", "add", "-A"); sh(d, "git", "commit", "-qm", "1", date="2026-01-05")
        put(d, "DECISIONS.md", HEADER + r2 + sup(r1, 2)); put(d, "PRICES.md", "# Prices\n\n| Plan | Price |\n|---|---|\n| Starter | 99 |\n| Pro | 200 |\n")
        sh(d, "git", "commit", "-qam", "2", date="2026-02-10")
        put(d, "DECISIONS.md", HEADER + r3 + sup(r2, 3) + sup(r1, 2)); put(d, "PRICES.md", "# Prices\n\n| Plan | Price |\n|---|---|\n| Starter | 119 |\n| Pro | 200 |\n")
        sh(d, "git", "commit", "-qam", "3", date="2026-03-20")
        def m(*a):
            c, o = sh(d, sys.executable, "scripts/memory/memory.py", *a)
            return c, re.sub(r"@[0-9a-f]{7}", "", o)      # commit ids are random digits; keep them out of the checks
        c, o = m("ask", "what does the starter plan cost a month"); first = o.split("[2]")[0]
        ok("newest price comes first", "119" in first and "current" in first, o)
        ok("no replaced price is shown as current", not any(("79" in b.split("was, until")[0] or "99" in b.split("was, until")[0]) and b.split("|")[0].strip().endswith("current") for b in o.split(" places,")[0].split("\n[")), o)
        c, o = m("ask", "what does the starter plan cost a month", "--asof", "2026-02-15"); first = o.split("[2]")[0]
        ok("as of February: 99", "99" in first and "119" not in o, o)
        c, o = m("ask", "what does the starter plan cost a month", "--asof", "2026-01-20"); o = o.split(" places,")[0]
        ok("as of January: 79, nothing later leaks", "79" in o and "99" not in o and "119" not in o, o)
        c, o = m("settled", "how much should we charge for starter")
        ok("a settled question is caught", "POSSIBLY SETTLED" in o and "119" in o and "79 dollars" not in o, o)
        c, o = m("settled", "should we open an office in Lisbon")
        ok("an open question is not called settled", "NOT SETTLED" in o, o)
        c, o = m("ask", "zanzibar code word")
        ok("vault is never read", "zanzibar" not in o.lower().replace("not recorded", ""), o)
        c, o = m("check", "PRICES.md", "Starter | 119"); ok("a true quote checks out", c == 0, o)
        c, o = m("check", "PRICES.md", "Starter | 99"); ok("a replaced quote is flagged", c == 2, o)
        c, o = m("check", "PRICES.md", "Starter | 500"); ok("an invented quote is refused", c == 1, o)
        put(d, "DECISIONS.md", HEADER + r(4, "Refund window", "2026-03-25", "Refunds within 30 days, no questions") + r3 + sup(r2, 3) + sup(r1, 2))
        c, o = m("ask", "how long is the refund window"); ok("a ruling written a second ago is found, marked uncommitted", "30 days" in o and "not committed yet" in o, o)
        c, o = m("settled", "refund window"); ok("and it settles the question", "30 days" in o, o)
        sh(d, "git", "commit", "-qam", "4", date="2026-03-25")
        put(d, "DECISIONS.md", HEADER + "Nothing here.\n"); sh(d, "git", "commit", "-qam", "5", date="2026-03-26")
        c, o = m("ask", "how long is the refund window"); ok("a deleted ruling is never current", "removed 2026-03-26" in o or "replaced 2026-03-26" in o, o)
        c, o = m("history", "starter plan price"); ok("history shows the older values", "79" in o and "99" in o and "119" in o, o)
        put(d, "HANDOFF.md", "# HANDOFF\n\n## Entry format\n\n```\n## YYYY-MM-DD - <title>\n```\n\n## Entries\n\n## 2026-03-26 - Prices moved\n\n**Where things stand.** Starter is live.\n\n**Next.** Nothing sends yet.\n\n## 2026-02-01 - Older\n\n**Where things stand.** Old picture.\n")
        put(d, "registers/BLOCKED_ON_OPERATOR.md", "# B\n\n*Status values: resolved, superseded*\n\n## 2026-03-20 - Domain - done\n\n**Status:** resolved. Bought.\n\n## 2026-03-10 - Bank form - needs a signature\n\n**What:** sign it. **Urgency:** Friday.\n\n## 2026-03-01 - Domain - buy it\n\n**What:** pay for it.\n")
        put(d, "WORKING_WITH_OPERATOR.md", "# W\n\n## How to report to me\n\n- **Halifax time, never UTC.** It misleads. (2026-03-14, close)\n\n## EXAMPLE - not real rules\n\n- **Odile gets French.** x\n")
        put(d, "DECISIONS.md", HEADER + r3 + r2 + r1)
        c, o = m("open")
        ok("opening: newest handoff only", "Starter is live" in o and "Nothing sends yet" in o and "Old picture" not in o, o)
        ok("opening: only live rulings", "Plan price settled" in o and "Plan price raised" not in o, o)
        ok("opening: open blocks shown, closed ones not", "Bank form" in o and "Domain" not in o, o)
        ok("opening: real corrections, not the example", "Halifax" in o and "Odile" not in o, o)
        put(d, "registers/TASKS.md", "# T\n\n## 2026-03-24 - Site - x\n\n**Status:** in-flight.\n\n## 2026-03-22 - Site - x\n\n**Status:** sealed.\n\n## 2026-03-21 - Logo - x\n\n**Status:** sealed.\n")
        os.makedirs(d + "/scripts/token-audit"); [shutil.copy(os.path.join(HERE, "..", "token-audit", f), d + "/scripts/token-audit") for f in ("prices.py",)]
        c, o = sh(d, sys.executable, "scripts/memory/measure.py", "week", "--since", "2026-03-16", "--until", "2026-03-31", "--projects", "no-such-project")
        ok("a task reopened within a week is not finished work", '"finished": 1,' in o, o)
    finally: shutil.rmtree(d, ignore_errors=True)
    print(f"{len(fails)} failed" if fails else "all passed"); sys.exit(bool(fails))
if __name__ == "__main__": main()
