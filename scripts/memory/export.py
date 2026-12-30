#!/usr/bin/env python3
"""export.py OUTDIR [--allow-private] - write the record as one file for the page.
# file-class: DOCTRINE
Everyone who can open a page can read all of its data. So this refuses a repository
whose fork posture is PRIVATE unless told otherwise, and never holds vault/ (the
index does not either)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine, memory
KEEP = "id path l0 l1 trail text kind edate flag by born bdate seen died ddate prev next".split()

def main():
    out = sys.argv[1]; r = memory.root(); m = engine.Memory(r)
    if re.search(r"Fork posture:\s*PRIVATE", open(os.path.join(r, "CLAUDE.md"), encoding="utf8").read()) and "--allow-private" not in sys.argv:
        sys.exit("This record is PRIVATE. A page holding it needs the operator's yes: --allow-private.")
    rows = [m.row(n) for n in range(int(m.meta["n"]))]
    head = dict(stop=sorted(engine.STOP), syn=engine.SYN, sect=engine.SECT, head=m.meta["head"], hdate=m.meta["hdate"],
                commits=int(m.meta["commits"]), files=len({p["path"] for p in rows if not p["died"]}), live=sum(not p["died"] for p in rows))
    with open(os.path.join(out, "record.json"), "w", encoding="utf8") as f:
        f.write("[\n" + ",\n".join([json.dumps(head)] + [json.dumps({k: p[k] for k in KEEP if p[k] is not None}, ensure_ascii=False) for p in rows]) + "\n]\n")
    print(head["files"], "files,", len(rows), "passages,", os.path.getsize(os.path.join(out, "record.json")) // 1024, "KB")
main()
