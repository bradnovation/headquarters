#!/usr/bin/env python3
# render.py
# <!-- file-class: DOCTRINE -->
"""Turn the operator's board data into one page (protocol: ops/BOARD.md).

  python3 scripts/board/render.py                       registers/BOARD.json -> registers/BOARD.html
  python3 scripts/board/render.py --data FILE --out FILE
  python3 scripts/board/render.py --check               check the data, write nothing
  python3 scripts/board/render.py --selftest            prove every check can fail

Reads one JSON file, writes one HTML file, touches nothing else and no
network. The page is finished HTML with no script in it: open it in a browser,
or put the same file wherever you keep private pages.

It refuses to write when the data breaks a rule of ops/BOARD.md that a script
can test: a missing field, an id used twice, a step that waits on an id that is
not there, or text that looks like a money figure, an email address or a phone
number. The last three are patterns. They catch a slip; they do not make the
page safe to share."""
import argparse
import html
import json
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
URGENCY = (("now", "Now"), ("soon", "Soon"), ("later", "When you can"))
NOT_ON_A_BOARD = (
    ("a money figure", re.compile(r"[$\u20ac\u00a3]\s?\d|\b\d[\d,.]*\s?(?:USD|CAD|EUR|GBP|dollars|euros|pounds)\b", re.I)),
    ("an email address", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
    ("a phone number", re.compile(r"(?<!\d)(?:\+?\d{1,3}[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)")),
)


def strings(value, where="board"):
    """Every piece of text in the data, with the place it sits."""
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, dict):
        for key, inner in value.items():
            yield from strings(inner, "%s.%s" % (where, key))
    elif isinstance(value, list):
        for n, inner in enumerate(value):
            yield from strings(inner, "%s[%d]" % (where, n))


def check(data):
    """The list of problems; empty means the page may be written."""
    if not isinstance(data, dict):
        return ["the data is not a JSON object"]
    bad = []
    if not data.get("refreshed"):
        bad.append("no refreshed time: a board with no date cannot be trusted")
    shape = {"waiting": ("id", "title", "urgency"), "upcoming": ("date", "title"), "projects": ("name", "stands", "last_seen")}
    for section, fields in shape.items():
        for n, item in enumerate(data.get(section, [])):
            if not isinstance(item, dict):
                bad.append("%s[%d] is not an object" % (section, n))
                continue
            bad += ["%s[%d] has no %s" % (section, n, f) for f in fields if not item.get(f)]
    waiting = [w for w in data.get("waiting", []) if isinstance(w, dict)]
    ids = [w.get("id") for w in waiting]
    bad += ["id used twice: %s" % i for i in sorted({i for i in ids if i and ids.count(i) > 1})]
    for w in waiting:
        if w.get("urgency") and w["urgency"] not in dict(URGENCY):
            bad.append("%s: urgency is %r, not now, soon or later" % (w.get("id"), w["urgency"]))
        bad += ["%s waits on %s, which is not on the board" % (w.get("id"), a) for a in w.get("after", []) if a not in ids]
    for where, text in strings(data):
        bad += ["%s holds what looks like %s" % (where, what) for what, pattern in NOT_ON_A_BOARD if pattern.search(text)]
    return bad


STYLE = """
:root{color-scheme:light dark;--ground:#faf8f4;--ink:#22252a;--soft:#5d636b;--line:#dcd7cd;--mark:#9a4a1f}
@media (prefers-color-scheme:dark){:root{--ground:#1b1d20;--ink:#eceae4;--soft:#a9adb3;--line:#3a3d42;--mark:#e59a6c}}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--ink);font:17px/1.5 system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:28px;line-height:1.2;margin:0 0 4px}
h2{font-size:20px;margin:0 0 12px;padding-bottom:8px;border-bottom:2px solid var(--ink)}
h3{font-size:16px;margin:20px 0 8px;color:var(--mark)}
p{margin:0 0 8px}ul,ol{margin:0;padding-left:20px}
.soft{color:var(--soft);font-size:15px}
.cols{display:grid;gap:40px;grid-template-columns:minmax(0,3fr) minmax(0,2fr);margin-top:32px}
.item{padding:12px 0;border-bottom:1px solid var(--line)}
.item b{display:block}
code{font-size:14px;overflow-wrap:anywhere}
section{margin-bottom:36px}
@media (max-width:760px){.cols{grid-template-columns:minmax(0,1fr);gap:8px}}
"""


def render(data):
    e = lambda x: html.escape(str(x))
    title_of = {w["id"]: w["title"] for w in data.get("waiting", [])}
    out = ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           "<title>The board</title><style>%s</style></head><body><main>" % STYLE,
           "<h1>%s</h1>" % e(data.get("headline") or "The board"),
           '<p class="soft">Refreshed %s</p>' % e(data["refreshed"]), '<div class="cols"><div>']
    out.append("<section><h2>Waiting on you</h2>")
    if not data.get("waiting"):
        out.append("<p>Nothing.</p>")
    for key, label in URGENCY:
        rows = [w for w in data.get("waiting", []) if w["urgency"] == key]
        if rows:
            out.append("<h3>%s</h3>" % label)
        for w in rows:
            out.append('<div class="item"><b>%s</b>' % e(w["title"]))
            if w.get("detail"):
                out.append("<p>%s</p>" % e(w["detail"]))
            notes = []
            if w.get("minutes"):
                notes.append("About %s min" % e(w["minutes"]))
            if w.get("after"):
                notes.append("After: " + "; ".join(e(title_of[a]) for a in w["after"]))
            if notes:
                out.append('<p class="soft">%s</p>' % ". ".join(notes))
            if w.get("path"):
                out.append("<p><code>%s</code></p>" % e(w["path"]))
            out.append("</div>")
    out.append("</section></div><div>")
    out.append("<section><h2>Coming up</h2>")
    for u in sorted(data.get("upcoming", []), key=lambda u: str(u["date"])) or [None]:
        out.append("<p>Nothing dated.</p>" if u is None else
                   '<div class="item"><b>%s</b><span class="soft">%s %s</span></div>' % (e(u["title"]), e(u["date"]), e(u.get("time", ""))))
    out.append("</section>")
    for key, label in (("drifting", "Drifting"), ("not_covered", "Not checked for this refresh")):
        if data.get(key):
            out.append("<section><h2>%s</h2><ul>%s</ul></section>" % (label, "".join("<li>%s</li>" % e(x) for x in data[key])))
    out.append("</div></div><section><h2>The work</h2>")
    for p in data.get("projects", []):
        out.append('<div class="item"><b>%s</b><p>%s</p>' % (e(p["name"]), e(p["stands"])))
        if p.get("next"):
            out.append("<ol>%s</ol>" % "".join("<li>%s</li>" % e(x) for x in p["next"]))
        out.append('<p class="soft">Last seen %s</p></div>' % e(p["last_seen"]))
    out.append("</section></main></body></html>")
    return "\n".join(out) + "\n"


def selftest():
    good = {"refreshed": "2027-03-01 08:10", "waiting": [
        {"id": "a", "title": "Pick a name", "urgency": "now", "minutes": 5},
        {"id": "b", "title": "Sign <the> form", "urgency": "soon", "after": ["a"]}],
        "upcoming": [{"date": "2027-03-04", "title": "Supplier visit"}],
        "projects": [{"name": "Market stall", "stands": "Open Saturdays.", "last_seen": "2027-03-01"}]}

    def broken(**change):
        d = json.loads(json.dumps(good))
        d.update(change)
        return d
    cases = [
        ("no refreshed time", broken(refreshed="")),
        ("a missing field", broken(waiting=[{"id": "a", "urgency": "now"}])),
        ("an id used twice", broken(waiting=[good["waiting"][0]] * 2)),
        ("an unknown urgency", broken(waiting=[dict(good["waiting"][0], urgency="urgent")])),
        ("a step waiting on nothing", broken(waiting=[good["waiting"][1]])),
        ("a money figure", broken(drifting=["the $1,200 quote"])),
        ("a money figure in words", broken(drifting=["a 1200 CAD quote"])),
        ("an email address", broken(drifting=["write to someone@example.com"])),
        ("a phone number", broken(drifting=["call 555-010-0199 back"])),
    ]
    ok = check(good) == []
    print("%s the good board passes" % ("ok  " if ok else "FAIL"))
    for name, data in cases:
        caught = bool(check(data))
        ok = ok and caught
        print("%s %s is refused" % ("ok  " if caught else "FAIL", name))
    page = render(good)
    escaped = "Sign &lt;the&gt; form" in page and "<the>" not in page and "After: Pick a name" in page
    print("%s text is escaped and the waiting order is shown" % ("ok  " if escaped else "FAIL"))
    ok = ok and escaped
    print("SELFTEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    parser = argparse.ArgumentParser(description="Render the operator's board (ops/BOARD.md).")
    parser.add_argument("--data", default=os.path.join(ROOT, "registers", "BOARD.json"))
    parser.add_argument("--out", default=os.path.join(ROOT, "registers", "BOARD.html"))
    parser.add_argument("--check", action="store_true", help="check the data and write nothing")
    parser.add_argument("--selftest", action="store_true", help="prove every check can fail")
    args = parser.parse_args()
    if args.selftest:
        return selftest()
    try:
        with open(args.data, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as err:
        print("cannot read the board data: %s" % err)
        return 1
    problems = check(data)
    if problems:
        print("NOT WRITTEN. The board data has %d problem(s):" % len(problems))
        for p in problems:
            print("- " + p)
        return 1
    if args.check:
        print("the board data passes")
        return 0
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(render(data))
    print("written: %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
