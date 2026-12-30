# memory
<!-- file-class: DOCTRINE -->

*Ask the record a question and get the words, the file, the line and the date. The
files stay the record; this only finds the place in them.*

```bash
python3 scripts/memory/memory.py ask "what is the subagent cap" --also "how many helpers before it asks"
```

Python 3 and git, nothing to install, no network, no model. The index lives in
`.memory/` (gitignored), builds on the first question, and follows every commit and
every unsaved change by itself. Delete it whenever you like.

| Command | What it is for |
|---|---|
| `ask "..."` | the best places, each labelled current, replaced, superseded, example or blank |
| `ask "..." --asof 2026-09-20` | how things stood at the end of that date (UTC) |
| `settled "..."` | is there a live ruling on this? Run it before any question to the operator |
| `history "..."` | the older values too, with the dates they held |
| `check PATH "words"` | is this quote really in that file (exit 0 yes, 1 no, 2 only in an old version) |
| `open` | a short session opening: handoff, ruling titles, open blocks, corrections |

`skill:recall` is how a session uses it. `agents/archivist.md` is a helper that does
the asking and returns three lines, so the seat that asked never loads the files.

## What it can and cannot tell

- **It finds words and dates. It does not judge.** Whether a passage answers the
  question is the reader's job, and so is "not recorded".
- **A replaced ruling** is dead if either entry says so: *Superseded by R-9* on the
  old one, or *Supersedes R-4* on the new one. If neither does, both show as current
  and the reader has to notice. "In part" keeps the old one alive, labelled.
- **An example block** (a heading with `EXAMPLE`, or anything under `examples/`) is
  never presented as this organization's own fact.
- **`vault/` is never read** (G5). Git is only run on this repository (G2).
- Dates are commit dates in UTC, or the date in a ruling's own heading.
- The first build takes about a second here, and about a minute on an invented record
  of 1.5 million words and 600 commits. After that a question takes about 0.1 s.

## Is it worth it? Two measures

`measure.py week` prints finished work and what carrying text cost, from your own
transcripts. **Finished** is defined at the top of that file and must not move between
the "before" and "after" windows. `measure.py asked` counts questions that went to
the operator while a live ruling was already on record. Both print numbers only.

Claude Code deletes transcripts after `cleanupPeriodDays`, 30 by default. Raise it in
`~/.claude/settings.json` before you start, or there is no "before".

## The page

`export.py OUTDIR` writes `record.json` beside `page/index.html` and `page/engine.js`,
a browser port of the same ranking. Anyone who can open the page can read all of it,
so it refuses a PRIVATE record unless told `--allow-private`.

`test_memory.py` runs the whole thing against an invented ledger in a throwaway repository.
