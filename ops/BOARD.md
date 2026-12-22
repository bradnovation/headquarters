# BOARD - one page for the operator
<!-- file-class: DOCTRINE -->

*Optional. A staff that keeps good registers can still leave its operator opening
five files to learn what needs them today. The board is the answer to that: one
page, read in a minute, rebuilt from the registers and never a record of its own.*

---

## 1. What is on it

| Part | What it answers |
|---|---|
| Waiting on you | What needs a word or a hand, most urgent first, with how long each takes |
| Coming up | What has a date |
| Drifting | What has gone quiet for longer than it should |
| The work | One entry for each project: where it stands, what is next, when it was last looked at |
| Not checked | What this refresh did not read. Never left out when something was skipped |

`registers/BOARD.json` holds the content and `scripts/board/render.py` turns it
into `registers/BOARD.html`, which is ignored by version control because it can
always be rebuilt. `examples/board/` shows a filled one.

## 2. When it is refreshed

At session open, at park and at close, plus any time the operator asks. Nothing
refreshes it between sessions: this product runs no daemons, and the time printed
at the top of the page is what keeps that honest.

A refresh rebuilds from the files that hold the facts: `HANDOFF.md` topmost entry,
`registers/BLOCKED_ON_OPERATOR.md`, `registers/TASKS.md`, `registers/PROJECTS.md`
and any `registers/*_MAP.md`. Patch the existing data. A page regenerated from
memory loses the items nobody happened to remember.

## 3. Writing an item

- The title says what the operator does, in plain words: "Pick the oat milk
  supplier", not "W-4 pending".
- `detail` holds enough to act without opening anything else.
  `skill:asking-the-operator` is the standard.
- `minutes` is the operator's own time. It never includes waiting on somebody
  else.
- `after` lists the ids that have to be done first. An item that cannot be
  started yet should look like one.
- `urgency` is `now`, `soon` or `later`. If everything is `now`, the board has
  stopped sorting.
- The register's id stays in the `id` field and out of the words.

## 4. What never goes on it

A page is easier to leave open, screenshot and share than a register is. So:

- Nothing classed C2 or C3: no money figures, contract terms, account or tax
  numbers, and nothing from `vault/`.
- No email addresses, phone numbers or home addresses.
- No verdict about a person.

The render script refuses the patterns it can recognise. The rest is judgment.

## 5. The operator's side

If the operator keeps notes for the staff, they go in `registers/BOARD-NOTES.md`
(PERSONAL), and that file has one author. The staff reads it at every refresh,
acts on it, and reports what it did in the session. It never edits it, tidies it
or ticks anything off in it. What it says there is information from the operator's
own hand, and anything consequential in it is still confirmed in the session, as
the approval doctrine asks.

When an item leaves the board, the register is updated first. The board never
closes anything.

## 6. If you put it on a private web page

Some harnesses can publish a private page and keep data behind it, which lets the
operator tick items and leave notes from a phone. The rules above carry over: one
writer for each part, the operator's part is never written by the staff, and the
registers stay the record. Publishing the page is the operator's decision, made
once and recorded in `DECISIONS.md`, and section 4 is why it can be a comfortable
one.
